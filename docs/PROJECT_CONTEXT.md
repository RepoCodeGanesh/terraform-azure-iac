# Project Context & Architecture

This is the canonical source of truth for the **Enterprise Azure AI Landing Zone Monorepo**, hosting infrastructure and application code for **TaxBot India** (Serverless PaaS) and **BankCompliance AI** (Cloud-Native AKS).

---

## 🎯 Repository Goal

Provision an enterprise-style Azure AI Landing Zone using Terraform and Dual CI/CD (Azure DevOps & GitHub Actions), following Microsoft Cloud Adoption Framework (CAF) patterns while maintaining low running costs with serverless and scale-to-zero architectures.

Core outcomes:
- Build enterprise-grade Azure DevOps and Terraform IaC practices.
- Provide a resilient, multi-subscription AI platform for Azure OpenAI, LiteLLM Multi-Model Gateway, APIM security, private networking, and AI Search / Qdrant RAG workloads.
- Host **TaxBot India (AI Income Tax Advisor)** on Serverless PaaS ([www.mytaxbot.site](https://www.mytaxbot.site)).
- Host **BankCompliance AI Copilot** on AKS Free Tier ([bank.mytaxbot.site](https://bank.mytaxbot.site)).
- Maintain near-zero idle cost using low-cost SKUs: APIM `Consumption_0`, Functions `Consumption Y1`, AKS Free Tier on Ephemeral OS with auto-shutdown, Qdrant on 4GB CSI disk, and Cosmos DB Serverless Free Tier.

---

## 🏗️ Architectural Topology

```
                  ┌─────────────────────────────────────────┐
                  │       Dual CI/CD (ADO & GHA WIF)        │
                  └────────────────────┬────────────────────┘
                                       │ (Workload Identity Federation)
                                       ▼
 ┌───────────────────────────────────────────────────────────────────────────┐
 │                            Azure Subscriptions                            │
 ├───────────────────┬───────────────────┬───────────────────┬───────────────┤
 │     Bootstrap     │     Hub-prod      │  Shared-services  │   Apps-prod   │
 │   7689ad81-...    │   3eb8cc01-...    │   859a785c-...    │  f4ffefe1-... │
 ├───────────────────┼───────────────────┼───────────────────┼───────────────┤
 │ • Remote state    │ • Hub VNet        │ • Log Analytics   │ • Spoke 1:    │
 │   Storage Account │   (10.0.0.0/16)   │   (law-ht-ss...)  │   TaxBot PaaS │
 │   (sthtbootpcin01)│ • Azure Firewall  │ • APIM Gateway    │   (10.41.0/16)│
 │ • Key Vault       │   Subnet          │   (Consumption)   │ • Spoke 2:    │
 │   (kv-ht-boot...) │ • Bastion Subnet  │ • Shared Key Vault│   Bankc AKS   │
 │                   │ • Gateway Subnet  │   (kv-ht-ss...)   │   (10.42.0/16)│
 └───────────────────┴───────────────────┴───────────────────┴───────────────┘
```

---

## 🚀 Active Workload Portfolio

### Workload 1: TaxBot India (`workloads/tax-advisor` & `app/tax-advisor`)
* **Production Domain:** [https://www.mytaxbot.site](https://www.mytaxbot.site)
* **Architecture:** Serverless PaaS (Python Function App `func-ht-taxb-p-cin-01`, Azure OpenAI `gpt-5.4-nano`, Azure AI Search, Cosmos DB).
* **Resource Group:** `rg-ht-taxb-p-cin-01` (`Apps-prod`) with Spoke VNet `10.41.0.0/16`.
* **CI/CD:** `pipelines/azure-cicd-tax-advisor.yml` & `.github/workflows/workload-tax-advisor.yml`.

### Workload 2: BankCompliance AI (`workloads/bank-compliance-ai-aks` & `app/bank-compliance`)
* **Industry Sector:** RegTech (Regulatory Technology / BFSI)
* **Production Domain:** [https://bank.mytaxbot.site](https://bank.mytaxbot.site)
* **APIM Gateway Endpoint:** `https://apim-ht-ss-p-cin-01.azure-api.net/bankc`
* **Architecture Stack:**
  * **Frontend:** React Vite SPA with Split-Screen Regulatory Clause Viewer & Citation Chips.
  * **API Gateway:** Azure API Management (`apim-ht-ss-p-cin-01`) Consumption Tier for SSL offloading & CORS.
  * **Compute:** Azure Kubernetes Service (AKS Free Tier `aks-ht-bankc-p-cin-01` on `Standard_B4ms` 4 vCPUs).
  * **Multi-Agent State Graph Orchestrator:**
    * 🎯 **Supervisor / Planner:** `gemini-2.0-flash-lite` (Intent classification & query decomposition)
    * 🔍 **Retriever Agent:** Autonomous Qdrant hybrid vector search
    * 🧠 **Auditor / Reflection Agent:** `gemini-2.0-flash-thinking` (Chain-of-Thought statutory verification & anti-hallucination)
    * ✍️ **Synthesizer Agent:** `gemini-2.0-flash` with automatic cross-cloud failover to Azure OpenAI `gpt-5.4-nano`
  * **Vector Database:** Qdrant Vector DB on 4GB CSI Azure Managed Disk with Governed Semantic Caching.
  * **Sovereign In-Cluster SLM Tier:** Lightweight CPU-optimized pod (`Qwen-2.5-0.5B` / `Phi-3.5-mini`) on AKS for zero-egress sovereign inference.
  * **LoRA/PEFT Fine-Tuning Engine:** HuggingFace `peft` + `trl` SFTTrainer specializing SLMs on RBI Master Directions (+34.25% groundedness lift).
  * **Governance & Safety:** DPDP Act PII Sanitizer, Deterministic Hallucination Shield, & OpenTelemetry GenAI (v1.26+) distributed tracing.
  * **GenAIOps Command Center:** Prometheus & Grafana 6-Pillar Operational Dashboard (UID: `bank-compliance-ai-overview`).
* **Resource Group:** `rg-ht-bankc-p-cin-01` (`Apps-prod`) with Spoke VNet `10.42.0.0/16` (Azure CNI Overlay `192.168.0.0/16`).
* **CI/CD:** 3-Tier Decoupled CI/CD (`app-bank-compliance.yml`, `dataops-regulatory-sync.yml`, `mlops-lora-training.yml`).

```mermaid
flowchart TD
    User([Compliance User / Auditor]) -->|HTTPS| Frontend["bank.mytaxbot.site (React SPA)"]
    Frontend -->|POST /api/v1/compliance/query| APIM["Azure APIM Gateway<br/>(apim-ht-ss-p-cin-01)"]
    APIM -->|LoadBalanced HTTP| Backend["FastAPI Backend Pod<br/>(bankc-backend:8000)"]

    subgraph MultiAgentStateGraph ["🧠 Multi-Agent State Graph Orchestrator"]
        PII["🛡️ DPDP PII Shield & Out-of-Scope Filter"]
        Cache{"⚡ Semantic Vector Cache"}
        Supervisor["🎯 Supervisor Agent<br/>(gemini-2.0-flash-lite)"]
        Retriever["🔍 Retriever Agent"]
        Auditor["🧠 Auditor / Reflection Agent<br/>(gemini-2.0-flash-thinking)"]
        Synthesizer["✍️ Synthesizer Agent<br/>(gemini-2.0-flash)"]
    end

    Backend --> PII
    PII --> Cache
    Cache -->|Cache Miss| Supervisor
    Supervisor --> Retriever
    Retriever -->|Tool Query| Qdrant[("Qdrant Vector DB<br/>4GB CSI Disk")]
    Qdrant --> Auditor
    Auditor -->|Reflection / Self-Correction| Retriever
    Auditor -->|Evidence Verified| Synthesizer
    
    subgraph AIGateway ["🌐 LiteLLM Multi-Model Gateway Proxy"]
        LiteLLM["LiteLLM Pod (:4000)"]
        GeminiFleet["Google Cloud Fleet<br/>(flash / flash-lite / thinking)"]
        AzureFailover["Azure OpenAI Service<br/>(gpt-5.4-nano)"]
    end

    Synthesizer --> LiteLLM
    Supervisor -.-> LiteLLM
    Auditor -.-> LiteLLM
    LiteLLM -->|Primary Tier| GeminiFleet
    LiteLLM -.->|Cross-Cloud DR Fallback| AzureFailover

    subgraph Observability ["📊 10/10 GenAIOps Command Center"]
        Prometheus["Prometheus Server"]
        Grafana["Grafana Dashboard<br/>(bank-compliance-ai-overview)"]
    end

    Backend -->|/metrics (Custom PII & RAGOps)| Prometheus
    LiteLLM -->|/metrics (Tokens, Spend, 429s)| Prometheus
    Prometheus --> Grafana
```

---

## 📚 Central Confluence Space
* **HappyTechies Cloud & AI Platform:** [https://happytechies.atlassian.net/wiki/spaces/HT/overview](https://happytechies.atlassian.net/wiki/spaces/HT/overview)

Current status:
- `platform/bootstrap`: complete.
- `platform/hub`: complete.
- `platform/shared-services`: complete (Key Vault with dynamic AI endpoint registry, APIM, Log Analytics, Content Safety, OpenAI live; RBAC Admin role assigned).
- `workloads/tax-advisor`: complete (Serverless Function App + Cosmos + AI Search + Cloudflare DNS `www.mytaxbot.site` automated).
- `workloads/bank-compliance-ai-aks`: complete (AKS `Standard_D4als_v6` + Spoke VNet + APIM Gateway + Cloudflare DNS `bank.mytaxbot.site` automated).
- `app/tax-advisor`: complete (React UI + Python backend + APIM rate limiting + custom domain live).
- `app/bank-compliance`: complete (React SPA + FastAPI backend + LiteLLM + Qdrant Vector DB live).
- `pipelines/`: active and verified across both GitHub Actions and Azure DevOps with dedicated OIDC federated credentials.
- `dns_automation`: 100% automated via Cloudflare Terraform provider across both workloads with 10s `time_sleep` buffer.

---

## 🔑 Subscription Map & Dual CI/CD Authentication (WIF)

Tenant ID: `4cef0d84-84d6-4ed0-8abe-773b015bcf99`

| Scope | Subscription | Subscription ID | Azure DevOps Service Connection | GitHub Actions Secret | App Registration (Client ID & Object ID) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Bootstrap** | `bootstrap` | `7689ad81-71ba-481b-a17c-e1b6be61bab1` | `bootstrap` | `BOOTSTRAP_CLIENT_ID` | `DevOpsUniverse-Terraform- bootstrap`<br>App ID: `934ab83b-2f61-475e-bdbc-85c9eaed83e6`<br>Obj ID: `f3a1b19b-11b8-4e13-8499-7f83ea39547a` |
| **Hub Network** | `Hub-prod` | `3eb8cc01-50c6-473e-8d5f-f8d532ae1f5b` | `hub-prod` | `HUB_CLIENT_ID` | `DevOpsUniverse-Terraform- hub-prod`<br>App ID: `78960c14-26d2-4a0c-ab21-579c3030155e`<br>Obj ID: `14cfc7b4-c3a2-4994-9f5c-0ce4d8db0f57` |
| **Shared Services** | `Shared-services` | `859a785c-bd38-402d-b595-1f44f40fb9bf` | `shared-services` | `SHARED_CLIENT_ID` | `DevOpsUniverse-Terraform-shared-services`<br>App ID: `580ffcfd-51ee-4dc3-9204-d03cb438ff82`<br>Obj ID: `c5a24473-2bad-41a7-b0b1-b79b94621252` |
| **Apps / AI Workloads** | `Apps-prod` | `f4ffefe1-d689-4059-969c-ccc73e2a11d4` | `app-prod` | `APP_CLIENT_ID` | `DevOpsUniverse-Terraform-app-prod`<br>App ID: `99ab7987-3989-46c3-bae9-92279be16608`<br>Obj ID: `9630f661-27e7-42f0-8377-5565ba7db7cd` |

---

## 🌐 Network CIDR Architecture (Hub & Spoke)

* **Hub Network**: `10.0.0.0/16` (`platform/hub`)
  * `AzureFirewallSubnet`: `10.0.0.0/26`
  * `AzureBastionSubnet`: `10.0.0.64/27`
  * `GatewaySubnet`: `10.0.0.96/27`
* **Spoke 1 (TaxBot PaaS)**: `10.41.0.0/16` (`workloads/tax-advisor`)
  * `snet-app-integration`: `10.41.1.0/24` (Subnet delegation for Function App VNet integration)
  * `PrivateEndpoints`: `10.41.2.0/24` (Private Link endpoints for OpenAI & Storage)
* **Spoke 2 (BankCompliance AKS)**: `10.42.0.0/16` (`workloads/bank-compliance-ai-aks`)
  * `snet-aks-nodes`: `10.42.1.0/24` (AKS Node Pool subnet with Azure CNI Overlay `192.168.0.0/16`)
  * `snet-ingress`: `10.42.2.0/24` (Internal/External Ingress LoadBalancer)

---

## 💰 Cost Optimization Matrix

| Resource Type | Resource Role | Selected SKU | Idle Running Cost |
| :--- | :--- | :--- | :--- |
| **API Management** | AI Prompt Gateway & Rate Limiting | `Consumption_0` | **$0 / month** |
| **App Service Plan** | Function App Host | `F1` (Free) / `B1` | **$0 – $13 / month** |
| **AKS Cluster** | BankCompliance Multi-Agent Host | `Free` tier (`Standard_D4als_v6`, 4 vCPU / 8 GiB, Ephemeral OS) | **$0 idle** (`$0.104/hr` active) |
| **Container Storage** | Qdrant Vector DB Persistent Disk | Azure Managed Disk CSI (`4Gi`) | **~$0.15 / month** (₹12/mo) |
| **Log Analytics** | Central Application Telemetry | `PerGB2018` (30-day retention) | Pay-as-you-go |
| **Storage Account** | Terraform `.tfstate` & Functions | `Standard_LRS` | Pennies / month |
| **Cosmos DB** | Session Chat History Storage | Manual `400 RU/s` (Free Tier) | **$0 / month** |
| **Azure AI Content Safety** | Jailbreak Shield & PII Sanitizer | `F0` (5,000 calls/mo Free) | **$0 / month** |
| **Azure OpenAI** | LLM Inferences & Embeddings | Pay-As-You-Go (`S0` + `gpt-5.4-nano`) | Cap per token |

---

## 🔒 Terraform Multi-Root State Rules

Keep Terraform roots separate. Do not merge state:
- `platform/bootstrap`              → `sthtbootpcin01/tfstate/bootstrap/prod.tfstate`
- `platform/hub`                    → `sthtbootpcin01/tfstate/hub/prod.tfstate`
- `platform/shared-services`        → `sthtbootpcin01/tfstate/shared-services/prod.tfstate`
- `workloads/tax-advisor`           → `sthtbootpcin01/tfstate/workloads/tax-advisor/prod.tfstate`
- `workloads/bank-compliance-ai-aks` → `sthtbootpcin01/tfstate/workloads/bank-compliance-ai-aks/prod.tfstate`

---

## 📚 Documentation & Governance Reference Hub

- **Master Documentation Index:** [docs/README.md](README.md)
- **Confluence Enterprise Suite:** [docs/confluence/README.md](confluence/README.md)
- **Platform Operations Guides (12 Modules):** [docs/platform-guide/README.md](platform-guide/README.md)
- **Git Branching Strategy:** [docs/workflows-and-governance/BRANCHING_STRATEGY.md](workflows-and-governance/BRANCHING_STRATEGY.md)
- **Automated Versioning (SemVer) Guide:** [docs/workflows-and-governance/AUTOMATED_VERSIONING_GUIDE.md](workflows-and-governance/AUTOMATED_VERSIONING_GUIDE.md)
- **Reusable App Workflow Guide:** [docs/workflows-and-governance/REUSABLE_APP_WORKFLOW_GUIDE.md](workflows-and-governance/REUSABLE_APP_WORKFLOW_GUIDE.md)
- **AKS Hybrid Observability Guide:** [docs/workflows-and-governance/AKS_HYBRID_OBSERVABILITY_GUIDE.md](workflows-and-governance/AKS_HYBRID_OBSERVABILITY_GUIDE.md)
- **Operational Troubleshooting Runbook (#1–#80):** [docs/TROUBLESHOOTING.md](TROUBLESHOOTING.md)
- **BankCompliance Troubleshooting & Learnings:** [docs/confluence/11-bank-compliance-troubleshooting-learnings.md](confluence/11-bank-compliance-troubleshooting-learnings.md)
- **Milestone Archives (Phases 9 & 10):** [docs/archive/README.md](archive/README.md)

---

## 🤖 Developer AI Tooling & Environment Context

* **AI Subscription:** **Google AI Plus** (India tier)
* **Primary AI Models & Capabilities:** Gemini Pro flagship models with high rate limits and long-context reasoning.
* **Integrated Tooling Ecosystem:** Antigravity IDE, NotebookLM (used for analyzing large regulatory PDFs, Master Directions, and Tax Acts), Google Workspace AI integrations, and 200 GB Google One cloud storage.

---

## 🏆 Phase 11 LLMOps Capabilities (Skill Bridge — September 2026)

The following capabilities were added as part of the LLMOps Skill Bridge to qualify for Lead AI Platform / LLMOps Architect roles (₹60L–₹85L+ CTC):

| Capability | Component | File(s) |
|---|---|---|
| **S3 — Trivy CVE Scanning** | CI/CD container image security scan → GitHub Code Scanning | `.github/workflows/app-bank-compliance.yml` |
| **S1 — Pod Security Context** | CIS K8s: non-root, drop ALL caps, no escalation | `k8s/backend-deployment.yaml` |
| **O2 — Azure Monitor KQL Workbook** | 4-panel: Request Rate, Latency P50/P95/P99, Qdrant, Pod Timeline | `platform/shared-services/observability.tf` |
| **O1 — Langfuse LLM Tracing** | Per-agent OTel v4/v5 waterfall traces, latency/cost attribution & `POST /compliance/feedback` UI thumbs up/down (50k free/month, graceful no-op if keys absent) | `backend/app/services/telemetry.py`, `core/telemetry.py`, `orchestrator.py`, `orchestrator_v2.py`, `frontend/src/components/ChatWindow.jsx`, `chart/templates/langfuse-secret.yaml` |
| **A3 — Ollama SLM initContainer** | `qwen2.5:0.5b` pre-pulled via initContainer; sub-second inference post-init | `k8s/inference/private-slm-deployment.yaml` |
| **G2 — Token Budget Circuit Breaker** | In-memory daily token counter; auto-resets UTC midnight | `backend/app/services/agents/orchestrator.py` |
| **A2 — FastMCP Server** | Helm-managed internal **Streamable HTTP** (`/mcp`) server with Bearer token verification (`StaticTokenVerifier`); backend proxies RBI tools over MCP and CI/CD smoke-tests calls | `backend/app/services/mcp_server.py`, `mcp_client.py`, `chart/templates/mcp-server.yaml`, `mcp-secret.yaml` |
| **S5 — AI Red-Team Report** | 10 attack patterns, 4-layer defence documented, 100% interception | `docs/ai-red-team-report.md` |

### New Resume Headline (Phase 11)
```
Enterprise AI Platform & LLMOps Architect
Azure (AKS • LiteLLM • Qdrant • MCP) | Terraform | Langfuse | Trivy | Red-Teaming
9+ years | CKA | AZ-400 | HashiCorp Terraform Certified
Live: bank.mytaxbot.site | mytaxbot.site
```

---

## 🏆 Phase 12 LLMOps Capabilities (Skill Bridge Phase 2 — September 2026)

| Capability | Component | File(s) |
|---|---|---|
| **A1 — LangGraph StateGraph Orchestrator** | Multi-agent cyclic graph with Supervisor, Retriever, Auditor (reflection loop), and Synthesizer nodes | `backend/app/services/agents/orchestrator_v2.py` |
| **A1 — REST API v2 Routing** | Dual `/api/v2` router prefix and `/v2/compliance/query` endpoints | `backend/app/api/routes.py` & `main.py` |
| **A3 Phase 2 — GPU Node Pool IaC** | On-demand `Standard_NC4as_T4_v3` Spot pool (`sku=gpu:NoSchedule` taint, ₹0 default) | `workloads/bank-compliance-ai-aks/aks_cluster.tf` |
| **A3 Phase 2 — vLLM Benchmark Manifest** | High-throughput GPU inference serving Qwen2.5-0.5B / Llama-3.2-1B | `k8s/inference/vllm-benchmark.yaml` |
| **A3 Phase 2 — Inference Benchmarking Harness** | Measures TTFT, throughput (tokens/s), latency P50/P95/P99 across concurrency | `scripts/benchmark_vllm.py` |

### New Resume Headline (Phase 12 Lead Architect)
```
Lead Enterprise AI Platform & LLMOps Architect
Azure (AKS • LiteLLM • Qdrant • vLLM) | LangGraph | Langfuse | MCP | Terraform | Trivy | Red-Teaming
9+ years | CKA | AZ-400 | HashiCorp Terraform Certified
Live: bank.mytaxbot.site | mytaxbot.site
```

