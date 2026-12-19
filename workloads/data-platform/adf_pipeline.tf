# ==============================================================================
# ADF Zero-Cost Additions:
#   1. Shared Key Vault Linked Service (ls_kv_shared — MI auth, reuses existing KV)
#   2. ADLS Gen2 Binary Datasets (bronze input & silver audit output)
#   3. Copy Pipeline (pl_medallion_bronze_audit_copy)
#   4. Weekly Schedule Trigger (Sundays 02:00 UTC / 07:30 IST)
# Idle Cost: $0.00 (weekly 4 KB copy < $0.01/month)
# ==============================================================================

data "azurerm_key_vault" "shared" {
  provider            = azurerm.shared
  name                = var.shared_key_vault_name
  resource_group_name = var.shared_resource_group_name
}

# ── 1. Shared Key Vault Linked Service (Managed Identity, zero static keys) ───
resource "azurerm_data_factory_linked_service_key_vault" "shared" {
  name            = "ls_kv_shared"
  data_factory_id = azurerm_data_factory.this.id
  key_vault_id    = data.azurerm_key_vault.shared.id
}

# ── 2. ADLS Gen2 Binary Datasets (AzureBlobFSLocation over existing HNS LS) ──
resource "azurerm_data_factory_custom_dataset" "bronze_eval_jsonl" {
  name            = "ds_bronze_eval_jsonl"
  data_factory_id = azurerm_data_factory.this.id
  type            = "Binary"

  linked_service {
    name = azurerm_data_factory_linked_service_data_lake_storage_gen2.datalake.name
  }

  type_properties_json = jsonencode({
    location = {
      type       = "AzureBlobFSLocation"
      fileName   = "eval_events.jsonl"
      fileSystem = "bronze"
    }
  })
}

resource "azurerm_data_factory_custom_dataset" "silver_audit_jsonl" {
  name            = "ds_silver_audit_jsonl"
  data_factory_id = azurerm_data_factory.this.id
  type            = "Binary"

  linked_service {
    name = azurerm_data_factory_linked_service_data_lake_storage_gen2.datalake.name
  }

  type_properties_json = jsonencode({
    location = {
      type       = "AzureBlobFSLocation"
      fileName   = "adf_verified_eval_events.jsonl"
      fileSystem = "silver"
    }
  })
}

# ── 3. Medallion Audit Copy Pipeline (Bronze -> Silver via Managed Identity) ──
resource "azurerm_data_factory_pipeline" "medallion_bronze_audit_copy" {
  name            = "pl_medallion_bronze_audit_copy"
  data_factory_id = azurerm_data_factory.this.id
  description     = "Copies Bronze eval_events.jsonl to Silver adf_verified_eval_events.jsonl using ADF Managed Identity."

  activities_json = jsonencode([
    {
      name = "CopyBronzeToSilverAudit"
      type = "Copy"
      typeProperties = {
        source = {
          type = "BinarySource"
          storeSettings = {
            type      = "AzureBlobFSReadSettings"
            recursive = false
          }
        }
        sink = {
          type = "BinarySink"
          storeSettings = {
            type = "AzureBlobFSWriteSettings"
          }
        }
      }
      inputs = [
        {
          referenceName = azurerm_data_factory_custom_dataset.bronze_eval_jsonl.name
          type          = "DatasetReference"
        }
      ]
      outputs = [
        {
          referenceName = azurerm_data_factory_custom_dataset.silver_audit_jsonl.name
          type          = "DatasetReference"
        }
      ]
    }
  ])
}

# ── 4. Weekly Schedule Trigger (Every Sunday 02:00 UTC / 07:30 IST) ───────────
resource "azurerm_data_factory_trigger_schedule" "weekly_medallion_audit" {
  name            = "tr_weekly_medallion_audit"
  data_factory_id = azurerm_data_factory.this.id
  description     = "Runs pl_medallion_bronze_audit_copy once weekly (Sunday 02:00 UTC / 07:30 IST)."
  start_time      = "2026-12-20T02:00:00Z"
  time_zone       = "UTC"
  frequency       = "Week"
  interval        = 1
  activated       = true

  schedule {
    days_of_week = ["Sunday"]
    hours        = [2]
    minutes      = [0]
  }

  pipeline {
    name = azurerm_data_factory_pipeline.medallion_bronze_audit_copy.name
  }
}
