# Platform Guide 07 — Enterprise Monitoring, Telemetry & KQL Playbook

[← Back to Master Index](../README.md) | [View Platform Guide Index](README.md)

---

## 📊 Telemetry Architecture Overview

The monitoring infrastructure aggregates logs, metrics, traces, and diagnostic telemetry from all platform layers into a single central **Log Analytics Workspace** (`law-ht-ss-p-cin-01`).

```mermaid
flowchart TD
    subgraph Apps_Prod ["Apps-prod Subscription"]
        FUNC["func-ht-taxb-p-cin-01<br>(Function App Backend)"]
        OAI["oai-ht-taxb-p-eus-01<br>(Azure OpenAI)"]
        SRCH["srch-ht-taxb-p-cin-01<br>(AI Search)"]
        COSMOS["cosmos-ht-taxb-p-cin-01<br>(Cosmos DB)"]
        APPI["appi-ht-taxb-p-cin-01<br>(Workspace-based Application Insights)"]
    end

    subgraph Shared_Services ["Shared-services Subscription"]
        APIM["apim-ht-ss-p-cin-01<br>(Consumption Gateway)"]
        KV["kv-ht-ss-p-cin-01<br>(Key Vault)"]
        LAW["law-ht-ss-p-cin-01<br><b>Central Log Analytics Workspace</b><br><i>(PerGB2018, 30-day retention)</i>"]
    end

    FUNC & APPI & OAI & SRCH & COSMOS & APIM & KV -.->|"Diagnostic Settings & Telemetry Stream"| LAW
```

---

## 🗺️ Component & Subscription Resource Map

| Component Name | Resource Type | Subscription | Resource Group | Purpose |
| :--- | :--- | :--- | :--- | :--- |
| **`law-ht-ss-p-cin-01`** | Log Analytics Workspace | `Shared-services` | `rg-ht-ss-p-cin-01` | Central telemetry & log aggregation store (`PerGB2018`, 30-day retention) |
| **`appi-ht-taxb-p-cin-01`** | Application Insights | `Apps-prod` | `rg-ht-taxb-p-cin-01` | Workspace-based APM for Python Function App traces & exception logs |
| **`apim-ht-ss-p-cin-01`** | API Management | `Shared-services` | `rg-ht-ss-p-cin-01` | Logs HTTP request status codes (200, 429, 500) and IP rate limiting |
| **`cs-ht-ss-p-sea-01`** | AI Content Safety | `Shared-services` | `rg-ht-ss-p-cin-01` | Enterprise guardrail moderation logs for hate, violence, self-harm, sexual content |
| **`aks-ht-bankc-p-cin-01`** | Kubernetes Cluster | `Apps-prod` | `rg-ht-bankc-p-cin-01` | Container Insights (`AMA` / `ContainerLogV2`) + Langfuse Cloud US (`OTel gen_ai.*` LLM tracing) |
| **`ds-oai-taxb-p-eus-01`** | Diagnostic Setting | `Apps-prod` | `rg-ht-taxb-p-cin-01` | Streams Azure OpenAI audit, request/response, and trace logs to LAW |
| **`ds-srch-taxb-p-cin-01`** | Diagnostic Setting | `Apps-prod` | `rg-ht-taxb-p-cin-01` | Streams AI Search query operation logs and latency metrics |
| **`ds-cosmos-taxb-p-cin-01`** | Diagnostic Setting | `Apps-prod` | `rg-ht-taxb-p-cin-01` | Streams Cosmos DB DataPlane requests and RU consumption |
| **`diag-aks-ht-bankc-p-cin-01`**| Diagnostic Setting | `Apps-prod` | `rg-ht-bankc-p-cin-01` | Streams AKS control plane logs (kube-apiserver, audit) & all metrics |

---

## 🔎 GenAIOps Observability Pillars (Langfuse OTel + Container Insights)

Telemetry is tracked without heavy in-cluster Prometheus/Grafana operators using **Langfuse Cloud US** (for LLM spans, token cost, and 👍/👎 feedback) alongside **Azure Monitor / Log Analytics (`law-ht-ss-p-cin-01`)** (for AKS logs, APIM `GatewayLogs`, and TaxBot `AppRequests`):

```
🏦 GenAIOps Observability Pillars (2-Layer Stack)
   ├── 1. Executive Health & SLA        ──► Azure Monitor Workbook + Container Insights (Pod health & 5xx rates)
   ├── 2. Multi-Cloud Model Routing     ──► Langfuse Generations + LiteLLM fallback logs (429 failover visibility)
   ├── 3. AI Latency Waterfall (OTel)   ──► Langfuse OTel Spans (Qdrant Hybrid Search, Cache Hit, TTFT, Synthesizer)
   ├── 4. RAGOps & Statutory Quality    ──► Langfuse Scores (citation_verified, audit_confidence, user_feedback 👍/👎)
   ├── 5. BFSI Safety & DPDP Masking    ──► Azure Content Safety logs + PII redaction counts in traces
   └── 6. AI FinOps & Cache Savings     ──► Langfuse USD cost attribution + Semantic Cache hit telemetry
```

---

## 🚨 Automated Azure Monitor Alerting & Budgets

| Alert / Budget Rule | Target Scope | Signal Monitored | Destination |
| :--- | :--- | :--- | :--- |
| **`alert-func-high-5xx-errors`** | `func-ht-taxb-p-cin-01` | `Http5xx` > 5 / 5m | `ag-ht-ss-p-cin-01` |
| **`alert-openai-throttled-429`** | `oai-ht-taxb-p-eus-01` | `BlockedCalls` > 1 / 5m | `ag-ht-ss-p-cin-01` |
| **`alert-cs-jailbreak-detected`** | `cs-ht-ss-p-sea-01` | Content Safety blocks > 5 / 15m | `ag-ht-ss-p-cin-01` |
| **`budget-*-p-cin-01`** | All 4 Subscriptions | Monthly spend > 70% / 90% / 100% of `$15` | `richtextforganesh@outlook.com` |

---

*Authored by HappyTechies AI Platform Engineering Team.*

