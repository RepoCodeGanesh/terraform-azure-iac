# Module 04 — AI Compute & Agentic / RAG Workloads

> **Weight:** `15%` | **Reading Time:** `~45 min` | **Level:** Senior / Staff | **Lab:** AKS Triage & Hybrid RAG Inspection
>
> **Navigation:** [← Module 03](03-foundry-and-ai-gateway.md) · [Course Hub](README.md) · [Next: Module 05 →](05-governance-and-cicd.md)

### Learning Objectives
By the end of this module, you will be able to:
1. Pick the right compute runtime (**Azure Functions**, **ACA**, **AKS**, or **Data/Classic MLOps**) with clear architectural justification.
2. Troubleshoot **AKS filter-round failures** (`Pending`, `CrashLoopBackOff`, `max_surge`, Workload Identity, CSI disk tag blocks, NetworkPolicy).
3. Design a **Production Multi-Agent Hybrid RAG** stack (**Qdrant vs. AI Search**, **RRF math**, **L1/L2 Semantic Cache**, **LangGraph**, **Streamable HTTP FastMCP**).
4. Decide **RAG vs. Prompt Engineering vs. Fine-Tuning (LoRA/SFT)** and explain **batch vs. real-time inference**.

---

![Pick the Right Azure AI Platform — Serverless vs Cloud-Native AKS vs Data and Classic MLOps](../../images/ai-04-serverless-vs-aks-ai-platforms.jpg)

## 4.1 Analogy: Pick the Right Kitchen for the Meal

You wouldn't rent a 5-star hotel banquet kitchen (**AKS**) just to make one cup of tea (a simple RAG API). Senior engineers pick the **simplest runtime** that satisfies latency, networking, state, and scaling requirements.

| Runtime | Cold Start | Idle Cost | Network Control | Best For | Avoid When |
| :--- | :---: | :---: | :---: | :--- | :--- |
| **Azure Functions** *(TaxBot)* | 1–5s (Flex/Consumption) | **$0** | Good (VNet int.) | Simple RAG APIs, ingestion triggers, webhooks | Long-running stateful agents or custom vector DB sidecars |
| **Azure Container Apps (ACA)** | Fast (min=0) | **$0** | Good | Microservice APIs, FastMCP, containerized LiteLLM | Custom DaemonSets, GPU tuning, fine-grained NetworkPolicies |
| **AKS + KEDA** *(BankCompliance)* | Warm or stopped | `$0` VM when stopped (small LB fee) | **Full** | Multi-agent LangGraph + Qdrant + LiteLLM + self-hosted SLMs/vLLM | Tiny team with 1 simple API & zero K8s ops appetite |
| **Batch vs. Real-Time** | — | Batch = spot/off-peak | — | **Batch:** nightly doc chunking, bulk Ragas evals | **Real-Time:** live chat (optimize **TTFT** + streaming!) |

---

## 4.2 Production Multi-Agent Hybrid RAG Architecture

![Production Multi-Agent Hybrid RAG Pipeline — Guardrails, Semantic Cache, LangGraph, Qdrant Hybrid RRF, LiteLLM and FastMCP](../../images/ai-02-multi-agent-rag-architecture.jpg)

### Why Hybrid Search (Dense + BM25 Sparse + RRF) Beats Pure Vectors

Pure dense embeddings understand *meaning* ("tax deduction for employer NPS") but miss **exact codes** (`"Section 80CCD(2)"`, `"RBI/2024-25/38"`). Pure BM25 keyword search nails exact codes but misses paraphrasing. **Reciprocal Rank Fusion (RRF)** combines both rankings cleanly with zero fragile score normalization:

$$\text{RRF}(d) = \sum_{r \in \{\text{dense}, \text{bm25}\}} \frac{1}{k + \text{rank}_r(d)} \quad (\text{typically } k = 60)$$

* A chunk ranked **#1 in Dense** and **#2 in BM25** beats a chunk ranked #1 in only one list!

### Azure AI Search vs. Qdrant (Staff Trade-Off Table)
| Factor | Azure AI Search | Qdrant (on AKS / Cloud) |
| :--- | :--- | :--- |
| **Ops Overhead** | **Low** (fully managed PaaS, SLA) | Medium (StatefulSet, 4Gi PVC, backups, upgrades) |
| **Security & Auth** | Native **Entra RBAC** + Private Endpoint + CMK | NetworkPolicy + API key / internal cluster DNS |
| **Semantic Ranking** | Built-in Microsoft semantic reranker | Custom reranker (BGE/Cohere/cross-encoder) |
| **Portability & Cost** | Azure lock-in; fixed S1/Basic pricing | **100% OSS portable**; runs on 4Gi disk inside existing AKS (`$0` extra SaaS bill!) |
| **Dual Duty** | Search index | **Hybrid RRF vector DB + persistent L2 semantic cache!** |

### 2-Tier Semantic Cache (L1 RAM + L2 Qdrant)
1. Embed incoming sanitized query (`768-dim`).
2. Check **L1 in-memory LRU** (sub-ms, pod-local).
3. Check **L2 Qdrant** `semantic_cache_entries` collection with **cosine threshold ≥ 0.90**.
4. **Hit:** Return cached determination instantly (`$0.00` LLM cost!) — **still emit a lightweight Langfuse OTel `cache_hit` trace + `trace_id` so UI 👍/👎 feedback keeps working!** *(Real Incident #81!)*

### 4-Agent LangGraph State Machine
```text
[Supervisor] --> routes intent / checks complexity
     |
     v
[Retriever]  --> Hybrid RRF (Qdrant / AI Search) + RBAC filter
     |
     v
[Auditor]    --> Reflection loop: verifies citations & flags unsupported claims!
     |           (loops back to Retriever up to max_retries if weak!)
     v
[Synthesizer] -> Produces grounded final determination + citations + confidence
```
* **Always set `recursion_limit`** on StateGraph! Without it, a confused Auditor↔Retriever loop burns tokens forever (OWASP LLM10!).

### FastMCP (`/mcp`) — Production Tool Server Standard
* Prefer **Streamable HTTP (`/mcp`)** over legacy SSE or raw unauthenticated stdio bridges.
* Require **Bearer token authentication** (`StaticTokenVerifier` / Entra JWT) with narrow scopes (e.g., `rbi:read`).
* Restrict Kubernetes egress via `NetworkPolicy` so only authorized backends call MCP and Qdrant.

### RAG vs. Prompt Engineering vs. Fine-Tuning (LoRA / SFT)
| Need | Best Approach |
| :--- | :--- |
| Fast behavior tweak / output format | **Prompt Engineering** (versioned in Git!) |
| **Fresh facts, policy PDFs, citations, low hallucination** | **RAG** (Hybrid RRF + reranker) |
| Consistent specialized tone, strict schema, **shrinking big model → cheap sovereign SLM** | **PEFT / LoRA Fine-Tuning** (CPU/GPU self-hosted vLLM or Foundry FT) |

---

## 4.3 AKS Operations Deep Dive (The Platform Filter Round!)

### Real YAML Pattern: Tag-Compliant CSI StorageClass (Incident #82!)
When Azure Policy requires tags (`Environment`, `ManagedBy`, `Project`) on Managed Disks, default `managed-csi` **fails PVC creation with `403 RequestDisallowedByPolicy`**! Fix:

```yaml
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: managed-csi-tagged
provisioner: disk.csi.azure.com
parameters:
  skuName: StandardSSD_LRS
  tags: "Environment=p,ManagedBy=Terraform,Project=ht,Workload=bankc,Company=HappyTechies"
reclaimPolicy: Retain
volumeBindingMode: WaitForFirstConsumer
```

### Real YAML Pattern: Low-Request Burstable cgroups on Single-Node AKS
On a single-node cluster where system addons (CoreDNS, Gatekeeper, AMA Logs, KEDA) reserve a big chunk of allocatable CPU:
```yaml
resources:
  requests:
    cpu: "10m"
    memory: "64Mi"
  limits:
    cpu: "250m"
    memory: "256Mi"
```
And always match Azure ARM defaults in Terraform (`upgrade_settings { max_surge = "10%" }`) so drift detection stays green (Incident #79!).

### AKS Troubleshooting Matrix (Memorize These 6!)
| Pod / Cluster State | First Command | Common Root Causes |
| :--- | :--- | :--- |
| **`Pending`** | `kubectl describe pod <p>` | Insufficient CPU/RAM (`B2ms` 99% full → `D4als_v6`), PVC policy block, taint/toleration mismatch, regional quota |
| **`CrashLoopBackOff`** | `kubectl logs <p> --previous` | Bad env/secret, missing ConfigMap key, import error, aggressive liveness probe |
| **`ImagePullBackOff`** | `kubectl describe pod <p>` | Missing `AcrPull` role on kubelet identity, wrong image tag, Private ACR DNS issue |
| **Workload Identity `401`** | `kubectl get sa <sa> -o yaml` | Missing `azure.workload.identity/client-id` annotation or mismatched FIC subject |
| **Pod can't reach Qdrant/MCP** | `kubectl get networkpolicy` | Missing ingress/egress allow rule (`allow-backend-to-qdrant.yaml`) |
| **Node upgrade hangs** | `kubectl get pdb -A` | `PodDisruptionBudget` blocks draining single replica or zero surge quota |

---

## 4.4 Spot the Production Bug!

> [!WARNING]
> **Scenario:** Your single-node `Standard_B2ms` AKS cluster (`1900m` allocatable CPU) has `CoreDNS`, `Gatekeeper`, `KEDA`, and `AMA Container Insights` consuming `1884m` CPU requests. You deploy a new backend pod requesting `cpu: 100m`. **What happens, and what are your two fixes?**
>
> <details>
> <summary><b>Reveal Answer</b></summary>
> Pod stays <b><code>Pending</code> (<code>Insufficient cpu</code>)</b> even though actual CPU utilization might be only 10% — the Kubernetes scheduler schedules on <b>requests</b>, not real usage! <b>Two fixes:</b> (1) Short-term: right-size burstable requests (`10m` request / `250m` limit). (2) Proper fix: upgrade to a larger quota-approved SKU like <b><code>Standard_D4als_v6</code> (`3860m` allocatable CPU, 4 vCPU / 8 GiB)</b> (real Incident #80!).
> </details>

---

## 4.5 Hands-On Lab 4 — Inspect BankCompliance Helm & Network Policies (`$0` Cost)

1. **Inspect the tag-compliant StorageClass and Qdrant manifest:**
   ```powershell
   Get-Content app\bank-compliance\chart\templates\qdrant-storageclass.yaml
   ```
2. **Check NetworkPolicy isolation between Backend, MCP, and Qdrant:**
   ```powershell
   Get-ChildItem app\bank-compliance\k8s -Recurse -Filter "*.yaml" | Select-Object FullName
   ```
3. **Verify `liteLLM` router settings & `semantic_cache` code:**
   ```powershell
   Select-String -Path "app\bank-compliance\**\*.py","app\bank-compliance\**\*.yaml" -Pattern "least-busy|semantic_cache|recursion_limit" -ErrorAction SilentlyContinue
   ```
4. **Confirm dormant `0/0` inference manifests stay at `$0` idle:**
   ```powershell
   Get-ChildItem app\bank-compliance\k8s\inference -ErrorAction SilentlyContinue | Select-Object Name
   ```

---

## 4.6 Knowledge Check (10 Questions)

<details><summary><b>Q1. Kubernetes schedules pods based on CPU *usage* or CPU *requests*?</b></summary>
<b>Answer:</b> <b>CPU requests!</b> A pod can sit <code>Pending</code> with <code>Insufficient cpu</code> even when the node looks 90% idle in metrics.
</details>
<details><summary><b>Q2. Why did `qdrant` PVC creation fail with `403 RequestDisallowedByPolicy` on default `managed-csi`?</b></summary>
<b>Answer:</b> Dynamic Managed Disks created by `managed-csi` didn't carry mandatory Azure Policy governance tags (`Environment`, `ManagedBy`, etc.). Fix: define `managed-csi-tagged` StorageClass with `tags:` parameter.
</details>
<details><summary><b>Q3. What problem does Reciprocal Rank Fusion (RRF) solve in Hybrid Search?</b></summary>
<b>Answer:</b> Combines <b>rank positions</b> (not raw incompatible scores) from dense vector search and BM25 keyword search — capturing both semantic intent and exact codes/circular numbers.
</details>
<details><summary><b>Q4. Why must a semantic cache HIT still emit an OpenTelemetry / Langfuse trace?</b></summary>
<b>Answer:</b> Otherwise you lose observability on cache hit rate, latency, and `trace_id` — which breaks downstream UI 👍/👎 feedback scoring (Incident #81!).
</details>
<details><summary><b>Q5. Why is `recursion_limit` mandatory on a LangGraph Auditor↔Retriever reflection loop?</b></summary>
<b>Answer:</b> Prevents runaway infinite loops that spike latency and burn huge token bills (OWASP LLM10: Unbounded Consumption).
</details>
<details><summary><b>Q6. When would you choose Azure Container Apps (ACA) over AKS for an AI backend?</b></summary>
<b>Answer:</b> When you have containerized APIs or MCP servers that benefit from simple scale-to-zero and managed Envoy ingress without needing DaemonSets, custom StorageClasses, NetworkPolicies, or GPU node tuning.
</details>
<details><summary><b>Q7. What does `volumeBindingMode: WaitForFirstConsumer` do on an Azure Managed Disk StorageClass?</b></summary>
<b>Answer:</b> Delays creating the Managed Disk until a pod is scheduled so the disk is provisioned in the <b>exact same Availability Zone</b> as the node (prevents cross-zone attach failures!).
</details>
<details><summary><b>Q8. You need your compliance bot to cite brand-new RBI circulars published yesterday with zero retraining. Use RAG or LoRA?</b></summary>
<b>Answer:</b> <b>RAG!</b> Fine-tuning/LoRA is terrible for fast-changing facts and citations; use LoRA for style, strict formatting, or distilling a large model into a compact SLM.
</details>
<details><summary><b>Q9. Why add `upgrade_settings { max_surge = "10%" }` explicitly in `modules/aks/main.tf`?</b></summary>
<b>Answer:</b> Azure injects `max_surge = "10%"` by default on VMSS-backed default node pools; omitting it in Terraform causes perpetual false drift alerts (`"10%" -> null`).
</details>
<details><summary><b>Q10. What command shows why a pod crashed on its *previous* run during `CrashLoopBackOff`?</b></summary>
<b>Answer:</b> <code>kubectl logs &lt;pod&gt; --previous</code> (standard `kubectl logs` only shows the newly restarting container, which may already be empty!).
</details>

---

**Navigation:** [← Module 03](03-foundry-and-ai-gateway.md) · [Course Hub](README.md) · [Next: Module 05 — Governance & Zero-Secret CI/CD →](05-governance-and-cicd.md)
