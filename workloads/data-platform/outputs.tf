output "resource_group_name" {
  description = "Resource group name for the data platform workload."
  value       = azurerm_resource_group.this.name
}

output "storage_account_name" {
  description = "ADLS Gen2 storage account name."
  value       = azurerm_storage_account.datalake.name
}

output "adls_dfs_endpoint" {
  description = "ADLS Gen2 DFS endpoint for Fabric OneLake Shortcut."
  value       = azurerm_storage_account.datalake.primary_dfs_endpoint
}

output "medallion_containers" {
  description = "Provisioned Medallion containers."
  value       = sort(keys(azurerm_storage_data_lake_gen2_filesystem.medallion))
}

output "data_factory_name" {
  description = "Azure Data Factory instance name."
  value       = azurerm_data_factory.this.name
}

output "data_factory_principal_id" {
  description = "System-assigned Managed Identity Principal ID of ADF."
  value       = azurerm_data_factory.this.identity[0].principal_id
}

output "log_analytics_workspace_id" {
  description = "Shared Log Analytics Workspace receiving ADF and ADLS diagnostic logs."
  value       = data.azurerm_log_analytics_workspace.shared.id
}

output "databricks_workspace_url" {
  description = "Optional Databricks workspace URL (null when enable_databricks = false)."
  value       = var.enable_databricks ? azurerm_databricks_workspace.this[0].workspace_url : null
}

output "azure_sql_server_fqdn" {
  description = "Optional Azure SQL Server FQDN (null when enable_azure_sql = false)."
  value       = var.enable_azure_sql ? azurerm_mssql_server.this[0].fully_qualified_domain_name : null
}
