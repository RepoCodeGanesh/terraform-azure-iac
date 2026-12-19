# Enterprise Data & Classic MLOps Platform (`app/data-platform`)

End-to-end **Medallion (`Bronze → Silver → Gold`) + Classic MLOps (`scikit-learn` + `MLflow` + PSI Drift) + Microsoft Fabric T-SQL** pipeline aligned to **`AI-300`**, **`DP-600/DP-700`**, and **`SC-500`**.

- **Zero `sqlite3`:** Primary SQL engine is **Microsoft Fabric Lakehouse SQL Analytics Endpoint (`T-SQL`)** in your 60-day Free Trial (`$0.00`).
- **Traceability:** Every row carries `source_file_sha256`, `bronze_sha256`, `transform_run_id`, `trace_id`, and `git_commit`.
- **Security:** Regex DPDP PII masking runs in `Silver` before any `Gold` CSV or ML training.
- **FinOps:** Runs fully serverless/CI-driven at **`$0.00` idle cost**.

## Sample KQL Queries (`law-ht-ss-p-cin-01`)

```kql
// Failed ADF pipeline runs (last 7d)
ADFPipelineRun
| where TimeGenerated > ago(7d) and Status == "Failed"
| project TimeGenerated, PipelineName, RunId, FailureType, Message
| order by TimeGenerated desc

// ADLS Gen2 Gold/Silver audit trail
StorageBlobLogs
| where TimeGenerated > ago(7d) and AccountName == "sthtdatppcin01"
| summarize Ops = count() by OperationName, StatusCode, AuthenticationType
| order by Ops desc
```

## Fabric Lakehouse Live Test (60-Day Free Trial — `$0.00`)
1. Open `https://app.fabric.microsoft.com` → create workspace **`ht-data-ai-platform`** (assign to **Trial** capacity).
2. Create Lakehouse **`lh_ht_datp_gold`**.
3. Create a **OneLake Shortcut** to ADLS Gen2 (`sthtdatppcin01`, container `gold`, auth: Entra ID) — or upload `compliance_eval_gold.csv` → **Load to Tables → `compliance_eval_gold`**.
4. Open **SQL Analytics Endpoint** → run [`sql/fabric_analytics_queries.sql`](./sql/fabric_analytics_queries.sql) and verify all 3 T-SQL queries succeed with `missing_lineage_rows = 0` and `security_failures = 0`.
