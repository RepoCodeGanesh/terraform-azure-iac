# 📚 Azure AI Landing Zone Documentation Hub

Welcome to the **Enterprise Azure AI Landing Zone** documentation repository. This directory contains architectural specifications, subscription maps, CI/CD branching & SemVer guides, and operational runbooks for **TaxBot India** and **BankCompliance AI**.

---

## 🧭 Master Navigation Map

### 1. 🏗️ Architecture & Single Source of Truth
* **[PROJECT_CONTEXT.md](PROJECT_CONTEXT.md)**: **The primary repository source of truth**. Contains subscription IDs, Entra ID app registrations, dual CI/CD auth mappings (WIF), network CIDR subnets, cost optimization matrix, and multi-root Terraform state rules.
* **[ROADMAP.md](../ROADMAP.md)**: Master 12-phase technical delivery roadmap (Phases 1–12 Complete).
* **[Platform Guide Visual Suite](platform-guide/README.md)**: Operational runbook suite (`01`–`13`) with architecture diagrams.
* **[TROUBLESHOOTING.md](TROUBLESHOOTING.md)**: Full historical incident catalog (#1–#87), root causes, and remediations.

> **Learning Guides & Interview Prep:** Self-paced study courses, Databricks Platform Architect guide, custom infographics, and the interactive course portal live in the dedicated **`azure-ai-platform-study`** repository (`index.html`).

---

### 2. 🔄 CI/CD, Governance & Observability (`docs/workflows-and-governance/`)
* **[Workflows & Governance Index](workflows-and-governance/README.md)**: Directory overview and standards guide.
* **[BRANCHING_STRATEGY.md](workflows-and-governance/BRANCHING_STRATEGY.md)**: Git branching strategy (`main`, `develop`, `feature/*`, `release/*`, `hotfix/*`), pull request merge requirements, and environment deployments.
* **[AUTOMATED_VERSIONING_GUIDE.md](workflows-and-governance/AUTOMATED_VERSIONING_GUIDE.md)**: Automated Semantic Versioning (SemVer) guide via Conventional Commits.
* **[REUSABLE_APP_WORKFLOW_GUIDE.md](workflows-and-governance/REUSABLE_APP_WORKFLOW_GUIDE.md)**: Enterprise Caller/Called Reusable Workflow Pattern guide for GitHub Actions applications.
* **[AKS_HYBRID_OBSERVABILITY_GUIDE.md](workflows-and-governance/AKS_HYBRID_OBSERVABILITY_GUIDE.md)**: Lean 2-layer AKS & LLMOps observability guide (`Azure Container Insights` + `Langfuse OTel`).
* **[TROUBLESHOOTING.md](TROUBLESHOOTING.md)**: Authoritative engineering learnings, root causes, and fixes for AKS, APIM, LiteLLM, Data Platform, FinOps, Governance, and Static Web Apps.

---

### 3. 📘 Platform Operations Runbooks (`docs/platform-guide/`)

Detailed step-by-step operational guides for provisioning and operating the Azure AI Landing Zone:

| Runbook File | Description / Topic |
| :--- | :--- |
| **[01-platform-overview.md](platform-guide/01-platform-overview.md)** | High-level landing zone overview, CAF subscriptions, and component topology. |
| **[02-terraform-iac-guide.md](platform-guide/02-terraform-iac-guide.md)** | Multi-root Terraform workflow, backend state storage (`sthtbootpcin01`), and CLI commands. |
| **[03-cicd-pipelines-guide.md](platform-guide/03-cicd-pipelines-guide.md)** | Azure DevOps & GitHub Actions CI/CD pipelines, OIDC/WIF auth, and pipeline sequence diagrams. |
| **[04-naming-and-standards.md](platform-guide/04-naming-and-standards.md)** | Resource naming conventions (CAF pattern `rg-ht-taxb-p-cin-01`), region codes, and tagging rules. |
| **[TROUBLESHOOTING.md](TROUBLESHOOTING.md)** | Full incident catalog (#1–#87), APIM, AKS, OTel, FinOps, billing & governance drift. |
| **[06-blue-green-deployment-guide.md](platform-guide/06-blue-green-deployment-guide.md)** | Zero-downtime Function App & Static Web App deployment strategies. |
| **[07-monitoring-telemetry-guide.md](platform-guide/07-monitoring-telemetry-guide.md)** | Langfuse OTel, Container Insights AMA, Log Analytics queries, and APIM telemetry. |
| **[08-azure-rag-architectural-patterns.md](platform-guide/08-azure-rag-architectural-patterns.md)** | Master RAG taxonomy, 6 architectures, adoption lifecycle matrix, and architectural decision tree. |
| **[09-multi-cloud-ai-gateway-and-fallback-guide.md](platform-guide/09-multi-cloud-ai-gateway-and-fallback-guide.md)** | Multi-Cloud AI Gateway (Gemini Primary $0 + Azure OpenAI Standby Fallback). |
| **[10-enterprise-ai-engineering-backlog-and-roadmap.md](platform-guide/10-enterprise-ai-engineering-backlog-and-roadmap.md)** | Enterprise AI Platform Engineering Roadmap & Phased Gap Analysis. |
| **[11-enterprise-genai-evaluation-and-testing-framework.md](platform-guide/11-enterprise-genai-evaluation-and-testing-framework.md)** | **Enterprise GenAI Evaluation, Ragas Triad, Golden Benchmarks & Testing Pyramid Runbook**. |
| **[12-fine-tuning-and-private-slm-guide.md](platform-guide/12-fine-tuning-and-private-slm-guide.md)** | **PEFT/LoRA Fine-Tuning, Sovereign In-Cluster SLMs & Decoupled MLOps Architecture Runbook**. |
| **[13-kubernetes-daily-operations-runbook.md](platform-guide/13-kubernetes-daily-operations-runbook.md)** | **Enterprise Kubernetes Daily Operations Runbook (kubectl/helm commands with purpose & 10 triage tiers)**. |

---

### 4. 🧱 Component-Level Technical Documentation

* **[Platform Infrastructure README](../platform/README.md)**: `platform/bootstrap`, `platform/hub`, and `platform/shared-services` Terraform roots.
* **[Workloads Infrastructure README](../workloads/README.md)**: `workloads/tax-advisor` & `workloads/bank-compliance-ai-aks` specifications.
* **[TaxBot Application README](../app/tax-advisor/README.md)**: TaxBot India React SPA + Python Functions.
* **[BankCompliance Application README](../app/bank-compliance/README.md)**: BankCompliance AI React SPA + FastAPI + Helm + Eval Harness.
* **[Azure DevOps Pipelines README](../pipelines/README.md)**: Azure DevOps pipeline YAML specifications.
