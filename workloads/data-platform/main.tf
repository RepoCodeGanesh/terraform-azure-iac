data "azurerm_client_config" "current" {}

data "azurerm_log_analytics_workspace" "shared" {
  provider            = azurerm.shared
  name                = var.shared_law_name
  resource_group_name = var.shared_resource_group_name
}

# ── Resource Group ────────────────────────────────────────────────────────────
resource "azurerm_resource_group" "this" {
  name     = local.rg_name
  location = var.location
  tags     = local.tags
}

# ── ADLS Gen2 Data Lake (Medallion: bronze / silver / gold) ───────────────────
#checkov:skip=CKV_AZURE_59: "Public network access required for GitHub Actions OIDC upload and Fabric OneLake Shortcut in $0 idle lab; key auth is disabled (Entra ID RBAC only)."
#checkov:skip=CKV2_AZURE_1: "Platform-managed encryption used to avoid paid HSM/CMK overhead in $0 idle lab."
#checkov:skip=CKV2_AZURE_18: "Platform-managed encryption used for $0 idle lab."
resource "azurerm_storage_account" "datalake" {
  name                             = local.st_name
  resource_group_name              = azurerm_resource_group.this.name
  location                         = azurerm_resource_group.this.location
  account_tier                     = "Standard"
  account_replication_type         = "LRS"
  account_kind                     = "StorageV2"
  is_hns_enabled                   = true
  https_traffic_only_enabled       = true
  min_tls_version                  = "TLS1_2"
  allow_nested_items_to_be_public  = false
  shared_access_key_enabled        = false
  cross_tenant_replication_enabled = false
  public_network_access_enabled    = true

  blob_properties {
    delete_retention_policy {
      days = 7
    }
    container_delete_retention_policy {
      days = 7
    }
  }

  tags = local.tags
}

# ── Medallion Containers (Bronze -> Silver -> Gold) ───────────────────────────
resource "azurerm_storage_data_lake_gen2_filesystem" "medallion" {
  for_each           = toset(["bronze", "silver", "gold"])
  name               = each.key
  storage_account_id = azurerm_storage_account.datalake.id

  depends_on = [azurerm_role_assignment.cicd_storage_blob_contributor]
}

# ── FinOps Lifecycle Policy (Cool after 30d, delete raw temp after 90d) ───────
resource "azurerm_storage_management_policy" "finops" {
  storage_account_id = azurerm_storage_account.datalake.id

  rule {
    name    = "bronze-tier-and-expire"
    enabled = true
    filters {
      prefix_match = ["bronze/"]
      blob_types   = ["blockBlob"]
    }
    actions {
      base_blob {
        tier_to_cool_after_days_since_modification_greater_than = 30
        delete_after_days_since_modification_greater_than       = 90
      }
    }
  }
}

# ── Azure Data Factory (Serverless PaaS, $0 idle, Managed Identity auth) ──────
resource "azurerm_data_factory" "this" {
  name                            = local.adf_name
  location                        = azurerm_resource_group.this.location
  resource_group_name             = azurerm_resource_group.this.name
  public_network_enabled          = true
  managed_virtual_network_enabled = false

  identity {
    type = "SystemAssigned"
  }

  tags = local.tags
}

resource "azurerm_data_factory_linked_service_data_lake_storage_gen2" "datalake" {
  name                 = "ls_adls_gen2_medallion"
  data_factory_id      = azurerm_data_factory.this.id
  url                  = azurerm_storage_account.datalake.primary_dfs_endpoint
  use_managed_identity = true

  depends_on = [azurerm_role_assignment.adf_storage_blob_contributor]
}

# ── Optional Azure Databricks Workspace (default false = $0 idle) ─────────────
resource "azurerm_databricks_workspace" "this" {
  count                       = var.enable_databricks ? 1 : 0
  name                        = local.dbw_name
  resource_group_name         = azurerm_resource_group.this.name
  location                    = azurerm_resource_group.this.location
  sku                         = "standard"
  managed_resource_group_name = "${local.rg_name}-dbw-managed"
  tags                        = local.tags
}

# ── Optional Azure SQL Serverless (default false; primary SQL is Fabric) ──────
resource "azurerm_mssql_server" "this" {
  count                         = var.enable_azure_sql ? 1 : 0
  name                          = local.sql_name
  resource_group_name           = azurerm_resource_group.this.name
  location                      = azurerm_resource_group.this.location
  version                       = "12.0"
  minimum_tls_version           = "1.2"
  public_network_access_enabled = true

  azuread_administrator {
    login_username              = var.azure_sql_admin_login
    object_id                   = var.azure_sql_admin_object_id
    azuread_authentication_only = true
  }

  tags = local.tags
}

resource "azurerm_mssql_database" "this" {
  count                       = var.enable_azure_sql ? 1 : 0
  name                        = local.sqldb_name
  server_id                   = azurerm_mssql_server.this[0].id
  sku_name                    = "GP_S_Gen5_1"
  min_capacity                = 0.5
  auto_pause_delay_in_minutes = 60
  max_size_gb                 = 2
  storage_account_type        = "Local"
  tags                        = local.tags
}
