# AI-300 Observability: stream ADF + ADLS Gen2 logs into shared law-ht-ss-p-cin-01

resource "azurerm_monitor_diagnostic_setting" "adf" {
  name                       = "diag-${local.adf_name}"
  target_resource_id         = azurerm_data_factory.this.id
  log_analytics_workspace_id = data.azurerm_log_analytics_workspace.shared.id

  enabled_log {
    category = "PipelineRuns"
  }
  enabled_log {
    category = "ActivityRuns"
  }
  enabled_log {
    category = "TriggerRuns"
  }
  enabled_metric {
    category = "AllMetrics"
  }
}

resource "azurerm_monitor_diagnostic_setting" "adls_blob" {
  name                       = "diag-${local.st_name}-blob"
  target_resource_id         = "${azurerm_storage_account.datalake.id}/blobServices/default"
  log_analytics_workspace_id = data.azurerm_log_analytics_workspace.shared.id

  enabled_log {
    category = "StorageRead"
  }
  enabled_log {
    category = "StorageWrite"
  }
  enabled_log {
    category = "StorageDelete"
  }
  enabled_metric {
    category = "Transaction"
  }
}
