# Module 04 — AI Compute & Agentic / RAG Workloads

> **Exam Weight:** `15%` | **Reading Time:** `~55 min` | **Level:** Complete Foundation → Senior / Staff | **Format:** What Is It → Types → When to Use → How It Works → Lab → Quiz
>
> **Navigation:** [← Module 03](03-foundry-and-ai-gateway.md) · [Course Hub](README.md) · [Next: Module 05 →](05-governance-and-cicd.md)

### Learning Objectives
By the end of this module, you will be able to:
1. Compare **all 4 Azure AI compute types** (Functions, ACA, AKS, Hosted Agents), **all 3 inference types** (Real-time, Streaming, Batch), and **AKS node pool types** (System, User, Spot, GPU).
2. Explain **what RAG is** and compare **all 5 RAG types** (Naive, Hybrid RRF, Semantic Rerank, GraphRAG, Agentic) plus **Azure AI Search vs. Qdrant**.
3. Explain **all cache types** (Exact, L1 RAM, L2 Semantic Qdrant), **MCP transport types** (stdio, SSE, Streamable HTTP), and **all customization types** (Prompt, RAG, Full FT, LoRA, QLoRA, DPO).
4. Debug **AKS filter-round issues** (`Pending`, `CrashLoopBackOff`, `ImagePullBackOff`, CSI tag denials, `max_surge`).

---

![Pick the Right Azure AI Platform — Serverless vs Cloud-Native AKS vs Data and Classic MLOps](../../images/ai-04-serverless-vs-aks-ai-platforms.jpg)

## 4.1 Azure AI Compute & Inference Types

### Types of Azure Compute for AI Workloads
| Compute Type | What It Is | Idle Cost | When to Use |
| :--- | :--- | :---: | :--- |
| **Azure Functions** *(TaxBot)* | Event-driven serverless code runtime (no containers/K8s required) | **$0** | Simple RAG APIs, webhooks, scheduled ingestion |
| **Azure Container Apps (ACA)** | Serverless managed containers on Envoy + KEDA (no cluster ops) | **$0** (`min=0`) | FastAPI/FastMCP microservices needing easy scale-to-zero |
| **AKS (Kubernetes)** *(BankCompliance)* | Full managed Kubernetes cluster with complete network/storage/GPU control | `$0` VM stopped (small LB fee) | Multi-agent stacks (LangGraph + Qdrant + LiteLLM), GPU/SLM hosting |
| **Foundry Hosted Agents** | Managed agent runtime inside Microsoft Foundry | Managed tier | Rapid Azure-native agent prototyping with built-in tracing |

### Types of AI Inference Patterns
1. **Real-Time (Sync HTTP):** Returns full response in 1 payload (best for short structured JSON outputs/tool calls).
2. **Streaming (SSE / Token-by-Token):** Streams words as generated — makes **TTFT feel `< 1s`** (best for user chat!).
3. **Batch (Async):** Processes thousands of documents/evals offline at discounted rates with relaxed latency (best for indexing, summarization, bulk scoring).

### Types of AKS Node Pools
| Node Pool Type | Purpose | Cost Strategy |
| :--- | :--- | :--- |
| **System Node Pool** | Runs critical cluster add-ons (`CoreDNS`, `KEDA`, `Gatekeeper`, `AMA`) | Always **On-Demand** (never Spot!) |
| **User Node Pool** | Runs your AI/app pods (`backend`, `litellm`, `qdrant`) | Autoscale or KEDA scale-to-zero |
| **Spot Node Pool** | Cheap spare Azure capacity (`60–80%` off, can be evicted!) | Stateless batch workers / eval runners only |
| **GPU Node Pool** | NVIDIA GPUs (`NC`/`ND` series) for vLLM / self-hosted SLMs / LoRA | Scale to `0` when idle — bills heavily per hour! |

---

## 4.2 RAG, Vector Search & Caching

![Production Multi-Agent Hybrid RAG Pipeline — Guardrails, Semantic Cache, LangGraph, Qdrant Hybrid RRF, LiteLLM and FastMCP](../../images/ai-02-multi-agent-rag-architecture.jpg)

### What Is RAG (Retrieval-Augmented Generation)?
**RAG** searches your own trusted documents *first*, attaches the relevant snippets into the prompt, and tells the LLM: *"Answer using ONLY these facts and cite your sources."* It reduces hallucinations and handles new documents instantly without retraining!

### The 5 Types of RAG Architectures
| RAG Type | How It Works | Best For |
| :--- | :--- | :--- |
| **1. Naive (Vector-Only)** | Embed query → cosine match top-k chunks → LLM | Quick weekend prototypes (misses exact codes!) |
| **2. Hybrid (Dense + BM25 + RRF)** *(This Repo)* | Combines semantic vectors + keyword BM25 fused via **Reciprocal Rank Fusion** | **Best production default** (exact codes like `80CCD(2)` + meaning!) |
| **3. Hybrid + Semantic Reranker** | Hybrid fetches top 20 → cross-encoder reranks to best 5 | High-accuracy regulatory/legal Q&A |
| **4. GraphRAG** | Extracts entities + relationships into a knowledge graph | Multi-hop *"how does A connect to B across 50 PDFs?"* questions |
| **5. Agentic RAG** *(BankCompliance)* | LangGraph **Supervisor → Retriever → Auditor → Synthesizer** with reflection loop | Complex compliance determinations needing self-checking |

### RRF Formula (Zero Fragile Score Normalization)
$$\text{RRF}(d) = \sum_{r \in \{\text{dense}, \text{bm25}\}} \frac{1}{k + \text{rank}_r(d)} \quad (\text{typically } k = 60)$$

### Azure AI Search vs. Qdrant
| Factor | Azure AI Search | Qdrant (Self-Hosted / Cloud) |
| :--- | :--- | :--- |
| **Ops** | Fully managed PaaS, SLA | StatefulSet + 4Gi PVC + upgrades |
| **Auth / Security** | Native Entra RBAC + Private Endpoint + CMK | NetworkPolicy + API key |
| **Cost / Portability** | Azure lock-in; fixed tier fee | **100% OSS portable**; runs inside AKS (`$0` extra SaaS!) |

### Types of AI Caches
| Cache Type | What Matches | Hit Speed | Cost Saved |
| :--- | :--- | :---: | :--- |
| **Exact-Match Cache** | Identical string hash (`SHA-256` of prompt) | `< 1ms` | 100% on identical repeats |
| **L1 RAM Semantic Cache** | Cosine similarity `>= 0.90` in pod memory | `~1–5ms` | 100% (lost on pod restart) |
| **L2 Qdrant Semantic Cache** | Cosine similarity `>= 0.90` in persistent Qdrant collection | `~15–40ms` | 100% (shared across pods/restarts!) |

> **Security Rule:** Always scope semantic cache keys by **tenant ID + RBAC group hash + prompt version + index version** so one user never receives another's restricted answer!

---

## 4.3 MCP (Model Context Protocol) & Model Customization Types

### What Is MCP?
**MCP** is an open standard ("USB-C port for AI") letting any LLM/agent discover and call external tools (calculators, SQL lookup, RBI circular fetchers) through one consistent interface.

### Types of MCP Transports
| Transport Type | How It Runs | Production Verdict |
| :--- | :--- | :--- |
| **`stdio`** | Spawns local child process via stdin/stdout | Local desktop/IDE tools only |
| **Legacy `HTTP + SSE`** | Older dual-endpoint streaming transport | Being replaced |
| **Streamable HTTP (`/mcp`)** *(This Repo)* | Single standard HTTP endpoint supporting streaming + **Bearer auth** | ✅ **Production standard** |

### Types of Model Customization (Prompt vs. RAG vs. Fine-Tuning)
| Approach | What It Changes | Fresh Facts? | Cost / Effort | When to Use |
| :--- | :--- | :---: | :---: | :--- |
| **Prompt Engineering** | Instructions/examples at call time | ❌ | Very Low | Quick format, tone, or rule tweaks |
| **RAG** | Adds external context at call time | ✅ **Yes!** | Low–Medium | **Policies, PDFs, citations, frequent updates** |
| **Full Fine-Tuning** | Updates *all* model weights | Poor | Very High | Rare — huge GPU & dataset budget |
| **LoRA (PEFT)** | Trains tiny low-rank adapter weights (`< 1%` params) | Poor | Medium | Specialized style, schema, **distilling to compact SLM** |
| **QLoRA** | LoRA on **4-bit quantized** base model | Poor | Low–Medium | Fine-tuning on 1 consumer/cheap cloud GPU |
| **DPO** | Aligns model using *chosen vs. rejected* preference pairs | Poor | Medium | Teaching brand tone / safety preference |

---

## 4.4 AKS Operations & Troubleshooting (Platform Filter Round!)

### Tag-Compliant CSI StorageClass (Incident #82)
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

### AKS Failure Types & Instant Triage
| Status | First Command | Common Root Causes |
| :--- | :--- | :--- |
| **`Pending`** | `kubectl describe pod <p>` | Scheduler CPU/RAM **requests** full (`B2ms` 99% used → `D4als_v6`), PVC Policy tag block, taint mismatch |
| **`CrashLoopBackOff`** | `kubectl logs <p> --previous` | Exit `137` (`OOMKilled`), exit `1` (missing env/secret/import error), failing probe |
| **`ImagePullBackOff`** | `kubectl describe pod <p>` | Missing `AcrPull` on kubelet MI, bad tag, private ACR DNS |
| **Workload Identity `401`** | `kubectl get sa <sa> -o yaml` | Wrong/missing `azure.workload.identity/client-id` or FIC mismatch |
| **Timeout to Qdrant/MCP** | `kubectl get networkpolicy` | Missing ingress/egress allow rule |
| **Upgrade stalls** | `kubectl get pdb -A` | PDB blocks draining single replica or zero surge quota (`max_surge = "10%"`) |

---

## 4.5 Spot the Production Bug!

> [!WARNING]
> **Scenario:** Single-node `Standard_B2ms` (`1900m` allocatable CPU) has platform addons reserving `1884m` CPU requests. Actual CPU usage is only 12%. A new pod requesting `100m` deploys. **What happens?**
>
> <details>
> <summary><b>Reveal Answer</b></summary>
> Pod stays <b><code>Pending</code> (<code>Insufficient cpu</code>)</b> because Kubernetes schedules on <b>requests</b>, not real usage! Fix: tune burstable requests (<code>10m</code> req / <code>250m</code> limit) or upgrade to <b><code>Standard_D4als_v6</code> (`3860m` allocatable CPU)</b> (Incident #80!).
> </details>

---

## 4.6 Hands-On Lab 4 — Inspect Helm, StorageClass & NetworkPolicies (`$0` Cost)

```powershell
Get-Content app\bank-compliance\chart\templates\qdrant-storageclass.yaml
Get-ChildItem app\bank-compliance\k8s -Recurse -Filter "*.yaml" | Select-Object FullName
Select-String -Path "app\bank-compliance\**\*.py","app\bank-compliance\**\*.yaml" -Pattern "least-busy|semantic_cache|recursion_limit" -ErrorAction SilentlyContinue
```

### Part B — Practical Build Deliverable (Hands-On)
* **Deliverable:** Build and run the BankCompliance FastAPI container **locally with Docker**, call `/healthz` + 1 sample RAG query (mock or live key), and verify Hybrid RRF ranking returns the exact clause code (`Section` / `RBI circular`) ahead of a purely semantic distraction chunk.
* **Acceptance Criteria:** Container runs with non-root user & low memory, `/healthz` returns `200`, and repeating the query hits the semantic cache (`cached: true`) while emitting a non-null `trace_id`.
* **Estimated Cost & Cleanup:** `$0.00` locally (`docker rm -f` when done). If testing on AKS (`Standard_D4als_v6`, `~$0.104/hr`), run `az aks stop` immediately after verification!

### Official Microsoft Learn References
* [Azure Kubernetes Service (AKS) Workload Identity](https://learn.microsoft.com/en-us/azure/aks/workload-identity-overview)
* [Hybrid Search & Reciprocal Rank Fusion in Azure AI Search](https://learn.microsoft.com/en-us/azure/search/hybrid-search-ranking)

---

## 4.7 Knowledge Check (10 Questions)

<details><summary><b>Q1. What are the 3 types of AI inference, and when do you use each?</b></summary>
<b>Answer:</b> <b>Real-time</b> (short sync JSON/tool calls), <b>Streaming</b> (token-by-token chat for fast TTFT), and <b>Batch</b> (async bulk indexing/evals at lower cost).
</details>
<details><summary><b>Q2. Why must an AKS System Node Pool NEVER use Spot VMs?</b></summary>
<b>Answer:</b> Spot VMs can be evicted with short notice, which would kill `CoreDNS`, `KEDA`, and cluster control-plane agents for the entire cluster.
</details>
<details><summary><b>Q3. What are the 5 types of RAG architectures?</b></summary>
<b>Answer:</b> Naive (vector-only), Hybrid (Dense + BM25 + RRF), Hybrid + Semantic Reranker, GraphRAG, and Agentic RAG.
</details>
<details><summary><b>Q4. Why does Hybrid RRF beat pure vector search on regulatory PDFs?</b></summary>
<b>Answer:</b> Vectors miss exact codes (`80CCD(2)`, `RBI/2024-25/38`), while BM25 misses paraphrased meaning. RRF fuses both rank positions cleanly.
</details>
<details><summary><b>Q5. What is the difference between Exact Cache, L1 Semantic Cache, and L2 Semantic Cache?</b></summary>
<b>Answer:</b> Exact matches identical hashed strings; L1 stores vectors in pod RAM (ultra-fast, non-shared); L2 persists vectors in Qdrant/Redis (shared across pods & restarts).
</details>
<details><summary><b>Q6. Which MCP transport is recommended for production remote servers?</b></summary>
<b>Answer:</b> <b>Streamable HTTP (`/mcp`)</b> with Bearer token auth and scoped permissions (`rbi:read`).
</details>
<details><summary><b>Q7. Compare RAG vs LoRA vs QLoRA vs DPO.</b></summary>
<b>Answer:</b> <b>RAG</b> adds fresh facts/citations. <b>LoRA</b> trains tiny adapters for style/format/distillation. <b>QLoRA</b> is LoRA on a 4-bit quantized model (low GPU RAM). <b>DPO</b> aligns outputs using chosen-vs-rejected preference pairs.
</details>
<details><summary><b>Q8. What does `WaitForFirstConsumer` prevent on Azure Managed Disk PVCs?</b></summary>
<b>Answer:</b> Prevents cross-Availability-Zone attach errors by creating the disk only after the pod is scheduled to a node's zone.
</details>
<details><summary><b>Q9. Kubernetes schedules pods on CPU *requests* or actual *usage*?</b></summary>
<b>Answer:</b> <b>CPU requests!</b> Even an idle node blocks scheduling if total requests hit allocatable CPU.
</details>
<details><summary><b>Q10. Why emit an OTel trace on L2 semantic cache hits?</b></summary>
<b>Answer:</b> Preserves cache hit-rate metrics, latency observability, and `trace_id` for UI 👍/👎 feedback (Incident #81!).
</details>

---

**Navigation:** [← Module 03](03-foundry-and-ai-gateway.md) · [Course Hub](README.md) · [Next: Module 05 — Governance & Zero-Secret CI/CD →](05-governance-and-cicd.md)
