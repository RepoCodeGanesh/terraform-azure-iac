# Bonus Tab [P] — Core Platform Revision: Terraform, Bicep, Helm, AKS & 2026–2027 Interview Trends

> **Purpose:** Fast **Round-2 Platform Filter** & **India GCC Senior/Lead Interview** revision hub — distilled from **real 2026–2027 hiring-manager expectations, Reddit (`r/AZURE`, `r/devops`, `r/dataengineersindia`), and GCC interview reports** (JPMorgan, Walmart, Target, Wells Fargo, Amex).
>
> **Navigation:** [← Resume Skills Hub](09-resume-skills-master-index.md) · [Course Hub](README.md) · [Module 08 Interviews](08-senior-staff-interview-mastery.md)

---

## 0. What Real 2026–2027 Interview Trends Show (Skip Syntax, Master These!)

| Shift Happening Right Now | What Interviewers Actually Test |
| :--- | :--- |
| **Syntax recall is dead** | Blast-radius isolation, state corruption recovery, trade-offs, and *"why NOT the other option?"* |
| **AI-drafted infra ("vibe-coded YAML/TF")** | Platform engineers are the **automated safety net** — Policy-as-Code, Checkov, Gatekeeper/Kyverno, approval gates |
| **Internal Developer Platform (IDP)** | Self-service paved roads: letting 20 teams deploy safely **without giving them `Owner`** |
| **Agentic & Token Identity** | Zero-trust short-lived **agent identities** (never shared dev creds!), scoped MCP tokens, SBOMs |
| **AI-Aware Kubernetes Ops** | Scaling on **queue depth / token latency / concurrent requests** (KEDA), not just CPU; **Azure CNI Overlay + Cilium**; knowing **vLLM / MIG / dynamic batching** conceptually |
| **Financial Accountability** | Cutting non-prod spend **30–40%**, **LAW ingestion cost traps**, GPU/token chargeback (`Kubecost` / APIM) |
| **Synthetic Telemetry Debugging** | Live debugging: *"API is timing out — isolate GPU OOM vs context limit vs CoreDNS vs LB timeout"* |

---

## 1. Terraform — Production Architecture & Day-2 Operations

### Production Layout
* Split state by **blast radius & lifecycle**: `governance` → `bootstrap` → `hub` → `shared-services` → per-workload roots (never one monolith!).
* Enable **Azure AD auth** (`use_azuread_auth = true`), **Blob Versioning** (for corrupted-state rollback!), and **exclusive CI locks** (GitHub `concurrency` / ADO Environment lock).
* Pin **Terraform version**, **provider constraints**, and **AVM module versions** (`= 0.24.1` when avoiding churn).

### Day-2 Operations Cheat Sheet
| Task | Exact Command | Safety Rule |
| :--- | :--- | :--- |
| Preview drift only (no changes) | `terraform plan -refresh-only -var-file=prod.tfvars` | Use before reconciling Portal click-ops |
| List managed resources in state | `terraform state list` | Read-only inspection |
| Inspect one resource's exact state | `terraform state show azurerm_resource_group.this` | Great for debugging diffs |
| Move into a module (zero destroy!) | Add `moved { from = ...; to = ... }` block | Verify `0 to destroy` in `plan`! |
| Adopt Portal-created resource | Add `import { to = ...; id = "..." }` block | Prefer declarative `import {}` over CLI |
| Break stale crashed lock | `terraform force-unlock <LOCK_ID>` | **Verify 0 active pipelines first!** |
| Emergency backup state before surgery | `terraform state pull > state-backup.json` | Never edit state without a backup |

---

## 2. Bicep — Production Architecture & Day-2 Operations

### Production Layout & Scopes
Bicep compiles cleanly to ARM JSON with **zero external state file** and **Day-0 Azure API support**:
| Scope (`targetScope`) | Used For |
| :--- | :--- |
| `'tenant'` / `'managementGroup'` | Enterprise Policy assignments, MG hierarchy |
| `'subscription'` | Landing zone Resource Groups, budgets, RBAC |
| `'resourceGroup'` *(default)* | Workloads (Foundry, Functions, AKS, Storage, KV) |

### Key Modern Feature: **Deployment Stacks**
Groups deployed resources under one managed lifecycle (`denySettings` prevents Portal edits/deletes AND deletes orphaned resources automatically when removed from `.bicep` — Azure's native answer to Terraform state tracking!).

### Bicep vs. Terraform (Instant Interview Answer!)
* **Bicep:** Pure Azure shops, Day-0 API support, no state storage to secure, Deployment Stacks for drift/deletion protection.
* **Terraform (`+ AzAPI`):** Multi-cloud (Azure + Databricks + GitHub + Cloudflare + Qdrant), mature module ecosystem, explicit `plan` diff artifact + cross-team state workflows.

### Day-2 Operations Cheat Sheet
```powershell
az bicep build --file main.bicep                                    # Validate compilation
az deployment sub what-if --location centralindia --template-file main.bicep --parameters prod.bicepparam
az deployment sub create  --location centralindia --template-file main.bicep --parameters prod.bicepparam
az stack sub create --name stack-ai-prod --location centralindia --template-file main.bicep --action-on-unmanage detachAll --deny-settings-mode denyDelete
```

---

## 3. Helm 3 — Production Architecture & Day-2 Operations

### Production Chart Structure
```text
chart/
├── Chart.yaml                  # Name, version, appVersion
├── values.yaml                 # Safe defaults (non-root, low requests, pinned tags)
├── values-prod.yaml            # Prod overrides (replicas, HPA, ingress host, limits)
└── templates/
    ├── deployment.yaml / statefulset.yaml
    ├── service.yaml / ingress.yaml / hpa.yaml / pdb.yaml
    ├── serviceaccount.yaml     # azure.workload.identity/client-id annotation!
    └── networkpolicy.yaml      # Default-deny + explicit allow rules
```
* **Release State:** Helm 3 stores release history as **Kubernetes Secrets** inside the release namespace (no Tiller!).
* **GitOps Pairing:** Helm packages the app; **ArgoCD / Flux** reconciles Git → AKS continuously and auto-heals drift!

### Day-2 Operations Cheat Sheet
```bash
helm lint ./chart -f values-prod.yaml                                      # Catch syntax errors
helm template bankc ./chart -f values-prod.yaml > rendered.yaml            # Render & inspect YAML locally
helm upgrade --install bankc ./chart -n bankc --create-namespace \
  -f values-prod.yaml --wait --atomic --timeout 5m                         # Auto-rollback if unhealthy!
helm history bankc -n bankc                                                # View revisions
helm rollback bankc <REV> -n bankc                                         # 1-command instant rollback!
```

---

## 4. AKS — Production Architecture & Day-2 Operations

### Production Architecture Checklist
* **Networking:** **Azure CNI Overlay** (solves classic subnet IP exhaustion!) + **Cilium eBPF** (fast L3/L4/L7 NetworkPolicies & observability).
* **Control Plane Security:** **Private API server** (or Authorized IP ranges), Entra ID RBAC, **Azure Key Vault Secrets Store CSI Driver**, **Workload Identity** (zero secrets in pods!).
* **Governance:** **OPA Gatekeeper** or **Kyverno** (block `:latest`, require resource limits, enforce non-root, block privileged pods) — remember: don't hand-write raw Gatekeeper `ConstraintTemplate` CRDs if Azure Policy `byovalidation` blocks them; use built-in policies!
* **Autoscaling:** **HPA** (CPU/RAM) + **KEDA** (queue depth / HTTP / AI latency / scale-to-zero) + **Cluster Autoscaler / Node Auto-Provisioning (NAP / Karpenter)**.
* **Upgrades:** `upgrade_settings { max_surge = "10%" }`, `PodDisruptionBudget` (`minAvailable`), System pool (On-Demand) isolated from User / Spot / GPU pools.
* **AI/GPU Awareness (Concept Level):** `vLLM` (PagedAttention + continuous batching), **Triton Inference Server**, **NVIDIA MIG** (partitioning 1 big GPU for multiple small models), Spot for batch training vs On-Demand/Reserved for live inference.

### Day-2 `kubectl` Triage Cheat Sheet
```bash
kubectl get nodes -o wide && kubectl top nodes                            # Node health & pressure
kubectl get pods -A --field-selector=status.phase!=Running                # Spot broken pods fast
kubectl describe pod <pod> -n <ns>                                        # Events: Pending / ImagePull / scheduling
kubectl logs <pod> -n <ns> --previous                                     # Exact crash reason before restart!
kubectl get events -n <ns> --sort-by='.lastTimestamp' | tail -n 20        # Recent cluster events
kubectl rollout status deploy/<name> -n <ns> && kubectl rollout undo deploy/<name> -n <ns>
kubectl run dns-test --rm -it --image=busybox:1.36 -- nslookup kubernetes.default  # Quick DNS test
```

---

## 5. High-Probability Interview Q&As — Security (8 Qs)

<details><summary><b>S1. How do you design a Private AKS Cluster where pods access Key Vault, AI Search & OpenAI with zero public exposure?</b></summary>
<b>Answer:</b> Enable Private AKS API server (Private Link to Hub/VNet), <b>Azure CNI Overlay</b>, <b>Workload Identity</b> (User-Assigned MI annotated on ServiceAccount), <b>Private Endpoints</b> for KV/Search/OpenAI with Hub <b>Private DNS Zones</b> (<code>privatelink.*</code>) linked to the Spoke VNet, and egress routed via UDR (<code>0.0.0.0/0</code>) to Hub Azure Firewall with strict FQDN allowlists.
</details>

<details><summary><b>S2. Secrets Store CSI Driver vs. reading Key Vault directly via SDK — when do you use which?</b></summary>
<b>Answer:</b> <b>CSI Driver</b> mounts secrets as files (or syncs K8s Secrets) at pod startup with auto-rotation — zero Key Vault SDK code needed inside containers (great for third-party images like LiteLLM). <b>Direct SDK + DefaultAzureCredential</b> works great for custom Python/FastAPI apps (and avoids copying secrets into etcd).
</details>

<details><summary><b>S3. How do you secure Kubernetes itself against misconfigured or "AI-drafted" YAML manifests?</b></summary>
<b>Answer:</b> Defense-in-depth: <b>Checkov / Trivy</b> in PR CI (shift-left) + <b>OPA Gatekeeper / Kyverno</b> admission control in cluster (reject <code>:latest</code>, root containers, missing CPU/RAM limits, privileged mode) + <b>GitOps (ArgoCD)</b> + <b>SHA-256 image attestation</b>.
</details>

<details><summary><b>S4. What is the difference between Azure RBAC and ADLS Gen2 POSIX ACLs?</b></summary>
<b>Answer:</b> <b>Azure RBAC</b> (coarse-grained: account/container scope, e.g., <code>Storage Blob Data Contributor</code>) is evaluated first; <b>POSIX ACLs</b> (fine-grained: directory/file <code>rwx</code>) give per-folder isolation inside a container when HNS is enabled. Remember: traversing a subfolder requires <code>Execute (x)</code> on all parent folders!
</details>

<details><summary><b>S5. Why does `ImagePullBackOff` happen even when the image tag definitely exists in ACR?</b></summary>
<b>Answer:</b> Usually missing <b><code>AcrPull</code></b> role assignment on AKS's <b>kubelet Managed Identity</b>, ACR firewall / Private Endpoint DNS blocking node pulls, or expired image pull secret if not using Managed Identity attachment.
</details>

<details><summary><b>S6. How do you enforce least-privilege network segmentation *inside* AKS?</b></summary>
<b>Answer:</b> Enable <b>Cilium</b> or Azure Network Policies → apply <b>default-deny ingress & egress</b> per namespace → add explicit allow policies only (e.g., <code>backend</code> & <code>mcp-server</code> → <code>qdrant:6333</code>, pods → <code>CoreDNS:53</code>, pods → external <code>443</code> only if required).
</details>

<details><summary><b>S7. How do you design identity for autonomous AI agents (2026–2027 hot question!)?</b></summary>
<b>Answer:</b> Never let agents reuse developer tokens or shared admin SPs! Give each agent runtime its own <b>least-privilege Workload Identity / scoped short-lived token</b> (e.g., <code>rbi:read</code>), enforce rate/tool allowlists at the gateway/MCP server, require human approval for mutating actions, and audit every tool call with caller identity + trace ID.
</details>

<details><summary><b>S8. What's the difference between Azure Firewall, NSG, UDR, and App Gateway WAF v2 in one breath?</b></summary>
<b>Answer:</b> <b>WAF v2</b> stops L7 web exploits at inbound edge. <b>NSG</b> filters L4 IP/port at subnet/NIC. <b>UDR</b> steers L3 next-hop routing (<code>0.0.0.0/0 → Firewall</code>). <b>Azure Firewall</b> inspects L4/L7 FQDNs/Service Tags on outbound egress to block data exfiltration.
</details>

---

## 6. High-Probability Interview Q&As — Monitoring & SRE (8 Qs)

<details><summary><b>M1. Pods in AKS intermittently drop connections to Azure Database or an external API. Walk through your exact triage.</b></summary>
<b>Answer:</b> (1) <b>CoreDNS logs/latency</b> inside cluster (DNS timeouts look like random drops). (2) <b>Azure CNI IP exhaustion</b> on subnet. (3) <b>NetworkPolicy / NSG / Firewall SNAT port exhaustion</b> or idle TCP timeout (Azure Firewall / NAT GW default idle timeout = 4 min → enable TCP keepalives!). (4) Connection pool exhaustion inside Python app.
</details>

<details><summary><b>M2. Explain Exit Code `137` (`OOMKilled`) vs `CrashLoopBackOff` vs `Pending`.</b></summary>
<b>Answer:</b> <b><code>137 (OOMKilled)</code></b> = Linux kernel killed the container for exceeding its memory <code>limit</code> (raise limit or fix memory leak). <b><code>CrashLoopBackOff</code></b> = container repeatedly exits & restarts (check <code>logs --previous</code>). <b><code>Pending</code></b> = scheduler can't place the pod (CPU/RAM <code>requests</code>, taints, PVC policy, zone/quota).
</details>

<details><summary><b>M3. Container Insights (Log Analytics) vs. Managed Prometheus & Grafana — how do you choose?</b></summary>
<b>Answer:</b> <b>Container Insights / LAW</b> excels at centralized **logs, KQL audits, diagnostics, and Azure-native RBAC** (great for compliance). <b>Managed Prometheus + Grafana</b> excels at high-cardinality **real-time metrics, PromQL alerts, and pod/GPU dashboards** (often much cheaper than ingesting huge noisy stdout into LAW!).
</details>

<details><summary><b>M4. How do you debug an AI app timing out when AKS CPU is only 15%?</b></summary>
<b>Answer:</b> CPU rarely bottlenecks LLM calls! Trace the <b>W3C <code>traceparent</code> / <code>operation_Id</code> waterfall</b> (APIM → Guardrail → Vector DB → LLM): check upstream <code>429</code> throttling, context-window bloat, silent failover hops (`401`/`404`!), NAT/DNS delay, hung HTTP call missing timeouts, or Python async event-loop blocking.
</details>

<details><summary><b>M5. How do you stop alert fatigue in a production platform?</b></summary>
<b>Answer:</b> Alert on <b>user-facing symptoms (SLOs)</b> — P95 TTFT, error rate, `429` failover spike, pod `OOMKilled` loops — not noisy transient CPU spikes. Route warnings to chat/tickets and page humans only for actionable SLO burn!
</details>

<details><summary><b>M6. Why does `log` volume in Azure Log Analytics silently become a huge bill?</b></summary>
<b>Answer:</b> LAW bills **per GB ingested**! Verbose debug logs, full un-truncated LLM prompts, or `kube-audit` noise can multiply daily GBs 10×. Fix: switch noisy tables to **Basic Logs**, filter verbose stdout via **Data Collection Rules (DCR)**, keep `INFO`/`WARN` in prod, and cap daily ingestion alerts!
</details>

<details><summary><b>M7. How do you monitor AKS upgrade safety before draining nodes?</b></summary>
<b>Answer:</b> Check <code>PodDisruptionBudget</code> (make sure `maxUnavailable` allows at least 1 pod to move!), verify regional VM quota headroom for `max_surge`, confirm app readiness probes work, drain one test node pool first (staging → prod), and watch error rate + restarts during surge.
</details>

<details><summary><b>M8. Why trace across *both* Azure Monitor and Langfuse / OTel instead of just one?</b></summary>
<b>Answer:</b> <b>Azure Monitor / LAW</b> sees infra truth (node pressure, pod restarts, APIM status, audit logs). <b>Langfuse OTel</b> sees AI truth (token usage, cost per query, `prompt_version`, cache hits, user 👍/👎). Linking both via <code>trace_id</code> / <code>operation_Id</code> eliminates blind spots.
</details>

---

## 7. High-Probability Interview Q&As — Cost / FinOps (6 Qs)

<details><summary><b>C1. Management wants to cut non-production AKS & cloud costs by 40% across 50 dev environments without hurting velocity. How?</b></summary>
<b>Answer:</b> Automate **off-hours scale-to-zero / stop** (nights & weekends = ~65% fewer billable hours!) via scheduled ADO/GitHub Actions or Logic Apps, enforce **TTL tags** for auto-cleanup of ephemeral PR environments, use **Spot node pools** for stateless dev/batch, enforce **Azure Policy SKU allowlists**, and consolidate shared APIM/LAW/KV instead of 50 copies!
</details>

<details><summary><b>C2. Why does a "stopped" Azure environment still surprise you with a ₹3,000+/mo bill?</b></summary>
<b>Answer:</b> Stopping compute only stops CPU/RAM billing. **Fixed/idle resources keep billing 24×7:** Managed OS Disks (`P10` SSDs), NAT Gateways + Static Public IPs (e.g., Databricks managed VNet + SCC), Basic/Standard ACRs, Standard Load Balancers, Azure Firewalls, and PTUs! Always inspect Cost Analysis by **Resource + Meter**.
</details>

<details><summary><b>C3. How do you explain *Azure CNI Overlay* as a FinOps AND reliability win?</b></summary>
<b>Answer:</b> Classic Azure CNI consumes 1 real VNet IP per pod (exhausting subnets fast and forcing oversized VNets/peering redesigns). **Azure CNI Overlay** assigns pod IPs from a private overlay CIDR (`/16`) while keeping node IPs small — saving VNet IP space and eliminating subnet-redesign outages.
</details>

<details><summary><b>C4. How do you design fine-grained AI + Kubernetes cost allocation across 15 teams?</b></summary>
<b>Answer:</b> Mandatory `CostCenter` / `Workload` tags via Azure Policy, **Kubecost / OpenCost** for AKS namespace-level CPU/RAM/GPU cost splitting, **APIM Products/Subscriptions** (`llm-emit-token-metric` on `Basic v2+`) + Langfuse metadata for per-team token spend, rolled into a monthly showback dashboard with soft/hard budgets.
</details>

<details><summary><b>C5. How do you cut LLM serving costs during unpredictable traffic spikes?</b></summary>
<b>Answer:</b> Combine **model-tier routing** (`nano`/`mini` first), **semantic caching** (`0.90` cosine), **dynamic/continuous batching** (if self-hosting `vLLM`), **PTU baseline + Pay-Go spillover** for predictable floors, and **APIM token caps** to block runaway loops.
</details>

<details><summary><b>C6. What FinOps check should run *inside* a Terraform PR before merge?</b></summary>
<b>Answer:</b> **Infracost** (or custom SKU Policy check) posting estimated monthly cost delta directly as a PR comment — catching accidental `$900/mo` Firewall or `Standard_NC` GPU deployments *before* `terraform apply` runs!
</details>

---

## 8. GCC Curveball Scenarios (4 Senior / Staff Qs)

<details><summary><b>G1. 20+ engineers push Terraform changes to the same foundational networking state. How do you prevent chaos?</b></summary>
<b>Answer:</b> (1) Split monolithic state into domain roots (`network`, `security`, `shared`, `workloads`). (2) Enable **Azure Blob lease locking** + **Blob Versioning**. (3) Serialize CI applies with **exclusive Environment locks / `concurrency: cancel-in-progress: false`**. (4) Move app teams off raw networking PRs via reusable self-service modules!
</details>

<details><summary><b>G2. Someone ran a bad `terraform apply` that deleted a critical subnet and left state locked & failing. Walk through recovery.</b></summary>
<b>Answer:</b> (1) Freeze all pipelines immediately. (2) Verify zero active runs, then inspect lock metadata and run <code>terraform force-unlock &lt;LOCK_ID&gt;</code>. (3) Pull a backup of current state (and inspect **Azure Blob version history** for the pre-incident snapshot). (4) Re-create the missing subnet/dependencies declaratively (or import if recreated out-of-band during incident response), verify with <code>terraform plan</code>, and add <code>lifecycle { prevent_destroy = true }</code> + prod approval locks afterward!
</details>

<details><summary><b>G3. Design an Internal Developer Platform (IDP) letting 20 teams spin up dev/test AI environments *without* giving them `Owner`.</b></summary>
<b>Answer:</b> Provide a **self-service catalog** (GitHub Actions workflow / Backstage / ADO form) backed by **versioned Terraform modules** + **Entra OIDC WIF**! Teams pick approved T-shirt sizes (`small`/`medium`), automatic TTL tag (`7 days`), Policy-enforced tags/SKUs/Private Endpoints, and zero raw Portal `Owner` rights — platform security is built into the paved road.
</details>

<details><summary><b>G4. Security says "block everything for 6 weeks to review"; Product says "ship Friday." How do you handle pushback?</b></summary>
<b>Answer:</b> Never pick a side blindly — **quantify risk and propose a phased path:** ship Phase 1 (internal/non-PII pilot) behind existing automated guardrails (OIDC, Private Endpoints, Checkov, PII masking, rate limits, `audit` logs) with clear time-bound gates before external PII launch. Build **reusable pre-approved Golden Paths** so the *next* team ships in 1 day instead of waiting 6 weeks!
</details>

---

**Navigation:** [← Resume Skills Hub](09-resume-skills-master-index.md) · [Course Hub](README.md) · [Module 08 Interviews](08-senior-staff-interview-mastery.md)
