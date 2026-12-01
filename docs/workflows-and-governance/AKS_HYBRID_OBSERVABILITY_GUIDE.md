# AKS Observability Architecture (Azure Container Insights + Langfuse OTel)

## 1. Architecture Overview

This enterprise repository implements a **Lean 2-Layer Observability Architecture** for Azure Kubernetes Service (`aks-ht-bankc-p-cin-01`) at **`$0.00` base cost** — removing heavy self-hosted `kube-prometheus-stack` / Grafana pods and redundant workload Application Insights agents:

```
  AKS Cluster (aks-ht-bankc-p-cin-01 | BankCompliance AI)
  ┌─────────────────────────────────────────────────────────────────────┐
  │  bankc-backend (FastAPI + LangGraph) ──► Langfuse Cloud US (OTLP)   │
  │  litellm-proxy / bankc-mcp-server / qdrant (Managed CSI 4Gi)        │
  │  ama-logs DaemonSet (MSI Auth) ──────► law-ht-ss-p-cin-01           │
  └─────────────────────────────────────────────────────────────────────┘
```

---

## 2. Division of Responsibilities

| Observability Layer | Tool | Primary Scope | Access |
|---|---|---|---|
| **Infra, Logs & K8s Health** | **Azure Container Insights (`AMA`) + `law-ht-ss-p-cin-01`** | Pod `stdout`/`stderr` (`ContainerLogV2`), K8s events, node CPU/RAM, APIM diagnostics | Azure Portal ➔ `aks-ht-bankc-p-cin-01` ➔ **Insights** or Workbook `HappyTechies Enterprise Platform Overview` |
| **LLM, Agent & Cost Traces** | **Langfuse Cloud US (OTel v4/v5)** | Multi-agent spans, MCP calls, token/USD cost, semantic cache hits, 👍/👎 user feedback | [https://us.cloud.langfuse.com](https://us.cloud.langfuse.com) (50k free traces/month) |
| **Spend Guardrails** | **Azure Consumption Budgets** | `$15/mo` cap alerts at 70% / 90% / 100% | Automated email alerts via Azure Monitor |

> **Why Prometheus/Grafana & App Insights (`appi-ht-bankc-p-cin-01`) were retired:** Self-hosted `kube-prometheus-stack` consumed scarce CPU/RAM on a single-node `4 vCPU / 8 GiB` cluster, and unwired App Insights duplicated Langfuse traces and Container Insights logs.

---

## 3. Azure Container Insights Setup & Curated KQL Queries

Container Insights is enabled declaratively via the `oms_agent` block and `MSCI-*` Data Collection Rule in [`modules/aks/main.tf`](../../modules/aks/main.tf) and [`workloads/bank-compliance-ai-aks/aks_cluster.tf`](../../workloads/bank-compliance-ai-aks/aks_cluster.tf).

### Key KQL Queries in `law-ht-ss-p-cin-01`

#### 1. Application Errors & Exceptions (`500`s / Traceback)
```kql
ContainerLogV2
| where TimeGenerated > ago(1h)
| where PodNamespace == "bank-compliance"
| where LogMessage has "error" or LogMessage has "exception" or LogMessage has "500"
| project TimeGenerated, PodName, ContainerName, LogMessage
| order by TimeGenerated desc
```

#### 2. OOMKilled or Crashing Pods
```kql
KubePodInventory
| where TimeGenerated > ago(24h)
| where Namespace == "bank-compliance"
| where PodStatus in ("Failed", "CrashLoopBackOff", "Terminating") or ContainerStatusReason == "OOMKilled"
| summarize RestartCount = max(ContainerRestartCount) by PodName = Name, ContainerStatusReason, bin(TimeGenerated, 1h)
| order by TimeGenerated desc
```

#### 3. Pod CPU & Memory Working Set
```kql
Perf
| where TimeGenerated > ago(1h)
| where ObjectName == "K8SContainer"
| where CounterName in ("cpuUsageNanoCores", "memoryWorkingSetBytes")
| summarize AvgValue = avg(CounterValue) by InstanceName, CounterName, bin(TimeGenerated, 5m)
| render timechart
```

---

## 4. Langfuse OTel v4/v5 Tracing & CLI Diagnostics

* **OpenTelemetry GenAI Attributes:** All backend agent, retrieval, cache-hit, and MCP spans emit standardized `gen_ai.*` attributes (`gen_ai.operation.name`, `gen_ai.provider.name`, `gen_ai.request.model`, `gen_ai.usage.*`) directly via Langfuse OTLP (`https://us.cloud.langfuse.com`).
* **User Feedback Loop:** In-chat 👍/👎 buttons (`ChatWindow.jsx`) call `POST /api/v1/compliance/feedback` with the trace's `trace_id` (for both fresh RAG runs and semantic cache hits) and record `user_feedback` scores (`1.0` / `0.0`).
* **Live Cluster Spot Checks:**
  ```powershell
  kubectl get pods -n bank-compliance -o wide
  kubectl top nodes
  kubectl logs -n bank-compliance -l app=bankc-backend --tail=100
  ```
