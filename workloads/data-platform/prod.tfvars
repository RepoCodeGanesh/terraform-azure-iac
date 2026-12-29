# ==============================================================================
# Workload: Enterprise Data & Classic MLOps Platform (Production / Lab)
# Target Subscription: Apps-prod (f4ffefe1-d689-4059-969c-ccc73e2a11d4)
# Idle Cost: $0.00 (ADLS Gen2 LRS + serverless ADF + optional toggles off)
# ==============================================================================

subscription_id            = "f4ffefe1-d689-4059-969c-ccc73e2a11d4"
shared_subscription_id     = "859a785c-bd38-402d-b595-1f44f40fb9bf"
shared_resource_group_name = "rg-ht-ss-p-cin-01"
shared_law_name            = "law-ht-ss-p-cin-01"
shared_key_vault_name      = "kv-ht-ss-p-cin-01"

location       = "centralindia"
location_short = "cin"

project     = "ht"
workload    = "datp"
environment = "p"
instance    = "01"

company_name = "HappyTechies"
owner        = "ai-platform-team"
cost_center  = "data-ai-platform"

# GitHub Actions / ADO WIF app-prod Enterprise App Object ID
app_prod_sp_object_id = "9630f661-27e7-42f0-8377-5565ba7db7cd"

# Microsoft Fabric Trial user (user1@alphaganesh101outlook.onmicrosoft.com) — read-only OneLake Shortcut
fabric_reader_object_id = "41c9ebdd-6294-4d60-976a-f83f9519844d"

# FinOps toggles (keep false when idle: Databricks Premium deploys a managed NAT Gateway + Public IP costing ~INR 1,109/mo even with zero running clusters)
enable_databricks = false
enable_azure_sql  = false

# Used only if enable_azure_sql = true (Entra-only auth, zero SQL passwords)
azure_sql_admin_login     = "app-prod-cicd"
azure_sql_admin_object_id = "9630f661-27e7-42f0-8377-5565ba7db7cd"
