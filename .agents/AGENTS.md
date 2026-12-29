# Repository Configuration & AI Agent Context

## Purpose
This is the **Enterprise Azure Landing Zone monorepo** for HappyTechies Cloud & AI Platform.
It contains all Terraform infrastructure, Azure DevOps / GitHub Actions pipelines, and application code for all workloads.

---

## Workspace Layout

```
terraform-azure-iac/
├── platform/
│   ├── governance/             # Enterprise Management Groups & Policy-as-Code (HappieTechies-root-MG)
│   ├── bootstrap/              # Bootstrap sub (7689ad81) — remote state SA, Key Vault
│   ├── hub/                    # Hub-prod sub (3eb8cc01) — Azure Firewall, Bastion, Gateway
│   └── shared-services/        # Shared-services sub (859a785c) — APIM, Log Analytics, Key Vault
├── workloads/
│   ├── tax-advisor/            # TaxBot IaC — Apps-prod sub (f4ffefe1)
│   ├── bank-compliance-ai-aks/ # BankCompliance IaC — Apps-prod sub (f4ffefe1)
│   └── data-platform/          # ADLS Gen2 + ADF + Databricks DABs IaC — Apps-prod sub (f4ffefe1)
├── app/
│   ├── tax-advisor/            # TaxBot app code (React + Python Function App)
│   ├── data-platform/          # Medallion pipeline, Fabric T-SQL, Classic MLOps (MLflow + PSI)
│   └── bank-compliance/        # BankCompliance app code (React + FastAPI + Helm/k8s manifests)
│       ├── backend/            # FastAPI backend + Dockerfile
│       ├── frontend/           # React Vite SPA (bank.mytaxbot.site)
│       ├── k8s/                # Kubernetes manifests (incl. dormant 0/0 k8s/inference/ for Phase A3 & LoRA)
│       ├── chart/              # Helm chart package
│       └── eval/               # CI/CD evaluation & golden dataset
├── modules/                    # Reusable Terraform modules
├── pipelines/                  # Azure DevOps pipeline YAMLs + reusable templates
└── docs/                       # Architecture docs, PROJECT_CONTEXT.md, TROUBLESHOOTING.md (#1–#80)
```

---

## Management Group & Subscription Map (CAF Enterprise Hierarchy)

* **Root MG:** `HappieTechies-root-MG` (`HappyTechies Root`)
  * **Platform MG (`mg-ht-platform`):**
    * `bootstrap` (`7689ad81-71ba-481b-a17c-e1b6be61bab1`)
    * `Hub-prod` (`3eb8cc01-50c6-473e-8d5f-f8d532ae1f5b`)
    * `Shared-services` (`859a785c-bd38-402d-b595-1f44f40fb9bf`)
  * **Landing Zones MG (`mg-ht-landingzones`):**
    * `Apps-prod` (`f4ffefe1-d689-4059-969c-ccc73e2a11d4`)

Tenant ID: `4cef0d84-84d6-4ed0-8abe-773b015bcf99`

---

## Active Workloads

### Workload 1: TaxBot India
- **Domain:** https://www.mytaxbot.site
- **IaC:** `workloads/tax-advisor/`
- **App:** `app/tax-advisor/`
- **CI/CD:** `pipelines/azure-cicd-tax-advisor.yml` + `.github/workflows/workload-tax-advisor.yml` / `app-tax-advisor.yml`

### Workload 2: BankCompliance AI
- **Domain:** https://bank.mytaxbot.site
- **IaC:** `workloads/bank-compliance-ai-aks/` (`Standard_D4als_v6`, `4 vCPU / 8 GiB`, `$0.104/hr` active / `$0` idle when stopped)
- **App:** `app/bank-compliance/`
- **CI/CD:** `pipelines/azure-cicd-app-bank-compliance.yml` + `.github/workflows/workload-bank-compliance-aks.yml` / `.github/workflows/app-bank-compliance.yml`
- **Stack:** AKS Free Tier (`aks-ht-bankc-p-cin-01`), LiteLLM Proxy (`least-busy`), Qdrant (4GB CSI disk), KEDA scale-to-zero, Langfuse OTel v4/v5 tracing + UI feedback
- **Key IaC Outputs needed by app:**
  - `aks_workload_identity_client_id` → annotate `k8s/serviceaccount.yaml` / Helm values
  - `content_safety_endpoint` → set in backend ConfigMap
  - `static_web_app_api_key` → GitHub Secret `AZURE_STATIC_WEB_APPS_API_TOKEN`

### Workload 3: Enterprise Data & Classic MLOps Platform
- **IaC:** `workloads/data-platform/` (`rg-ht-datp-p-cin-01`, `$0` idle)
- **App:** `app/data-platform/` (`pipeline.py`, `sql/fabric_analytics_queries.sql`, `train_classic_ml.py`, `test_data_platform.py`)
- **CI/CD:** `.github/workflows/workload-data-platform.yml` / `.github/workflows/app-data-platform.yml`
- **Stack:** ADLS Gen2 HNS (`sthtdatppcin01`, `shared_access_key_enabled = false`, `bronze/silver/gold`), ADF (`adf-ht-datp-p-cin-01`, MI, `ls_kv_shared`, `pl_medallion_bronze_audit_copy`, weekly trigger `tr_weekly_medallion_audit`), optional Azure Databricks Premium (`enable_databricks = false` when idle — managed NAT Gateway + Public IP bills ~₹1,109/mo even with zero clusters; DABs auto-discovers `DATABRICKS_HOST` and skips when off), Microsoft Fabric Free Trial (`ht-data-ai-platform` / `lh_ht_datp_gold`, OneLake Shortcut + T-SQL Endpoint), `scikit-learn` + `MLflow` + PSI drift gate.

---

## CI/CD Authentication (Workload Identity Federation)

| ADO Service Connection | GitHub Secret | App Registration Client ID | Enterprise App Object ID (Principal ID) |
|----------------------|---------------|---------------------------|------------------------------------------|
| `bootstrap` | `BOOTSTRAP_CLIENT_ID` | `934ab83b-2f61-475e-bdbc-85c9eaed83e6` | `f3a1b19b-11b8-4e13-8499-7f83ea39547a` |
| `hub-prod` | `HUB_CLIENT_ID` | `78960c14-26d2-4a0c-ab21-579c3030155e` | `14cfc7b4-c3a2-4994-9f5c-0ce4d8db0f57` |
| `shared-services` | `SHARED_CLIENT_ID` | `580ffcfd-51ee-4dc3-9204-d03cb438ff82` | `c5a24473-2bad-41a7-b0b1-b79b94621252` |
| `app-prod` | `APP_CLIENT_ID` | `99ab7987-3989-46c3-bae9-92279be16608` | `9630f661-27e7-42f0-8377-5565ba7db7cd` |

GitHub Secrets required for BankCompliance GHA: `APP_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`, `AZURE_STATIC_WEB_APPS_API_TOKEN`

---

## Terraform State (Remote — Azure Blob)

All roots use Azure AD auth (`use_azuread_auth = true`) against `sthtbootpcin01` in the bootstrap subscription.
State files are path-keyed — **git repo location does not affect state**.

| Root | State Key |
|------|-----------|
| `platform/governance` | `governance/prod.tfstate` |
| `platform/bootstrap` | `bootstrap/prod.tfstate` |
| `platform/hub` | `hub/prod.tfstate` |
| `platform/shared-services` | `shared-services/prod.tfstate` |
| `workloads/tax-advisor` | `workloads/tax-advisor/prod.tfstate` |
| `workloads/bank-compliance-ai-aks` | `workloads/bank-compliance-ai-aks/prod.tfstate` |
| `workloads/data-platform` | `workloads/data-platform/prod.tfstate` |

---

## Agent Rules

1. **Continuous Documentation Maintenance:** Always proactively update project documentation (`AGENTS.md`, READMEs, architecture runbooks, and roadmap docs) whenever code, infrastructure, workflows, or policies change.
2. When working on `app/bank-compliance/`, always cross-check `workloads/bank-compliance-ai-aks/outputs.tf` for resource names and endpoints that must be wired into k8s ConfigMaps.
3. Never hardcode subscription IDs — use `${{ secrets.AZURE_SUBSCRIPTION_ID }}` in GHA and `var.subscription_id` in Terraform.
4. Terraform roots are independent — do not merge state files or add cross-root `terraform_remote_state` without explicit instruction.
5. The ADO environment for BankCompliance infra approvals is `bank-compliance-prod`. Do not use `tax-advisor-prod`.
6. LiteLLM image must be pinned to a specific version tag — never use `:main-latest`.
7. **Document All Incident Learnings:** Whenever a bug, workflow failure, or edge-case is resolved, immediately add the root cause and remediation steps to [`docs/TROUBLESHOOTING.md`](../docs/TROUBLESHOOTING.md).
8. **Visual Presentation Standard:** Prefer clean ASCII box diagrams, Unicode structured flowcharts, and comparative Markdown tables over raw Mermaid blocks to guarantee 100% reliable rendering across all chat interfaces, IDE panels, and web viewers.
9. **Frequent Documentation Maintenance:** Proactively update local markdown docs (`README.md`, `docs/PROJECT_CONTEXT.md`, `docs/platform-guide/`) whenever code, infrastructure, or policies evolve. (`docs/confluence/` and `sync-confluence-docs.yml` were retired.)
10. **Strict Declarative Infrastructure Lifecycle (Zero Out-of-Band Cloud Deletions):** Never perform manual or out-of-band resource deletions via Azure CLI (`az resource delete`, `az group delete`) or Portal clicks. All resource deprecations and deletions must be executed strictly declaratively: remove the resource from the `.tf` code and let Terraform destroy it via `terraform plan` and `terraform apply` (or through the unified CI/CD pipeline) to preserve remote state integrity and prevent out-of-band drift.
11. **Strict Variable Separation (Zero Hardcoding in `variables.tf`):** Never define environment-specific values, Entra ID Principal Object IDs, subscription IDs, or tenant credentials as `default = "..."` inside `variables.tf`. `variables.tf` must strictly define schema and types only; all concrete values must reside exclusively in environment `.tfvars` files (`prod.tfvars`, `dev.tfvars`) and passed via `-var-file`.
12. **Mandatory Visual Browser Verification:** Whenever changes affect the frontend UI, API responses rendered in the browser, or live endpoints (`bank.mytaxbot.site`, `www.mytaxbot.site`), always run an actual browser visual test (verifying rendered elements, network requests, and interactive flows) before closing the task.

---

## Core Architecture & Platform Standards

* **AI Platform & Security (`CAF` + `WIF`):** 4-Subscription CAF Enterprise Landing Zone (`bootstrap`, `hub`, `shared-services`, `apps-prod`) using Entra ID OIDC WIF zero-secret pipelines, private DNS zones in Hub (`privatelink.vaultcore.azure.net`, `cognitiveservices`, `search`), Defender for Cloud Free CSPM, Key Vault `AuditEvent` streaming to `law-ht-ss-p-cin-01`, and $15/mo budgets across all 4 subscriptions alerting `richtextforganesh@outlook.com`.
* **GenAIOps & Multi-Agent RAG:** 4-microagent LangGraph StateGraph (Supervisor → Retriever → Auditor Reflection → Synthesizer), 2-tier L1 RAM + L2 Qdrant semantic cache, LiteLLM (`least-busy`, Gemini primary + Azure OpenAI `gpt-5.4-nano` failover on 429), authenticated Streamable HTTP FastMCP server (`/mcp`), and dormant `0/0` inference manifests (`k8s/inference/`) kept for Phase A3 / LoRA pipelines.
* **LLMOps, DataOps & DevSecOps:** Langfuse OTel v4/v5 waterfall tracing (`gen_ai.*` attributes) + UI `POST /compliance/feedback`, Ragas Triad CI/CD gate (pyramid in [`docs/platform-guide/11-enterprise-genai-evaluation-and-testing-framework.md`](../docs/platform-guide/11-enterprise-genai-evaluation-and-testing-framework.md)), DPDP PII masking, 3-layer domain centroid guardrail, Qdrant 4GB `managed-csi-tagged` Hybrid RRF (`768-dim` dense + sparse) disk, Checkov `.checkov.yaml` (`#checkov:skip=CKV_AZURE_XX: "justification"`), and hybrid AVM (`modules/search_service`) + hardened native `azurerm ~> 4.0` modules (`aks`, `key_vault`, `network`, etc.).

---

## 🛠️ Operational Troubleshooting & Critical Guardrails

> **Full Historical Incident Catalog (#1–#85):** Archived cleanly in [`docs/TROUBLESHOOTING.md`](../docs/TROUBLESHOOTING.md) (keep `.agents/AGENTS.md` concise so agent context is never truncated).

| Area | Critical Guardrail (Summary of #1–#85) |
|---|---|
| **Terraform Roots** | Always run `terraform init -reconfigure -backend-config=backend.hcl -input=false` (`ARM_USE_OIDC=true`) and pass `-var-file=prod.tfvars`. Keep `variables.tf` schema-only (Rule #11). |
| **APIM OpenAPI Sync** | Keep `workloads/bank-compliance-ai-aks/apim.tf` with `display_name = "BankCompliance AI API"` and `operations = {}`; CI/CD `az apim api import` owns live routes. Keep `enable_llm_token_policies = false` on `Consumption_0` (`llm-token-limit` requires `Basic v2+`). |
| **AKS & Databricks Power/FinOps** | Start stopped AKS (`az aks start`) before any `terraform apply` or Helm upgrade; stop AKS (`az aks stop`) after verification so VM compute is `$0.00/hr` idle. Keep `enable_databricks = false` in `workloads/data-platform/prod.tfvars` when idle (managed NAT Gateway + PIP bills 24/7 even with zero clusters; #85). |
| **LiteLLM & Observability** | Never use `latency-based-routing` (Enterprise license crash); use `least-busy` or `simple-shuffle`. Keep internal web app routing (no public LB IP) and use the two-layer observability stack (**Langfuse Cloud US** OTel v4/v5 + **Azure Container Insights** `law-ht-ss-p-cin-01`). |
| **Cognitive Soft-Delete** | If OpenAI / Content Safety creation hits `FlagMustBeSetForRestore`, purge with `az cognitiveservices account purge`. |
| **GitHub Actions** | Single quotes only in `${{ '...' }}`; no dynamic `secrets[matrix.*]`; pass values via step `env:`; resolve matrix targets in a setup job (`$GITHUB_OUTPUT` compact JSON); grant caller `actions: read` when calling reusable Checkov/SARIF workflows. |
| **Azure SWA & Storage** | Keep `staticwebapp.config.json` inside Vite `public/`; pass exact secret name (`taxb-swa-deployment-token`); assign `Storage Blob Data Contributor` for WIF OIDC `azcopy`/blob sync. |
| **Platform Policies** | Target root policy assignments only when required by DINE tags; do not hand-write raw Gatekeeper `ConstraintTemplate` CRDs (`byovalidation.policy.azure.com` blocks them); use cross-sub Action Group RBAC. |

---

## 🤖 Developer AI Tooling & Environment Context
- **Primary Focus:** Enterprise Cloud, Data & AI Platform Engineering, GenAIOps, Classic MLOps (`AI-300`), and Cloud-Native DataOps (`DP-600/DP-700`, `SC-500`).
- **AI Ecosystem:** Google AI Plus (Gemini Pro long-context analysis), Antigravity IDE, NotebookLM (regulatory PDF analysis), Azure AI Services, Microsoft Fabric Trial (`MyTaxBot` tenant).
