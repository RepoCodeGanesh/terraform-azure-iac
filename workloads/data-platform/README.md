# Enterprise Data & Classic MLOps Platform (`workloads/data-platform`)

Independent CAF Terraform root implementing the **6-pillar Data + Classic MLOps foundation** at **`$0.00` idle cost**.

## Architecture
- **Storage:** ADLS Gen2 (`sthtdatppcin01`, HNS enabled, LRS, `shared_access_key_enabled = false`, TLS 1.2) with **`bronze` / `silver` / `gold`** Medallion filesystems.
- **Orchestration:** Azure Data Factory (`adf-ht-datp-p-cin-01`, System-Assigned Managed Identity, linked service `ls_adls_gen2_medallion` using zero static keys).
- **Security & RBAC:** Least-privilege `Storage Blob Data Contributor` for ADF MI and GitHub Actions OIDC WIF (`app-prod`).
- **Observability (`AI-300`):** Diagnostic settings streaming ADF (`PipelineRuns`, `ActivityRuns`, `TriggerRuns`) + ADLS (`StorageRead`, `StorageWrite`, `StorageDelete`) to **`law-ht-ss-p-cin-01`**.
- **FinOps Toggles (all `false` by default):**
  - `enable_databricks = false` (companion `databricks.yml` DABs enforces single-node + `15-min` auto-termination).
  - `enable_azure_sql = false` (Entra-only `GP_S_Gen5_1` Serverless SQL; primary cloud SQL is **Microsoft Fabric Lakehouse SQL Analytics Endpoint** in the 60-day Free Trial).

## Remote State
- Storage Account: `sthtbootpcin01` (`use_azuread_auth = true`)
- State Key: `workloads/data-platform/prod.tfstate`
