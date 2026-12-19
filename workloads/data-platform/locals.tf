locals {
  name_prefix = "${var.project}-${var.workload}-${var.environment}-${var.location_short}-${var.instance}"
  rg_name     = "rg-${local.name_prefix}"
  st_name     = "st${var.project}${var.workload}${var.environment}${var.location_short}${var.instance}"
  adf_name    = "adf-${local.name_prefix}"
  dbw_name    = "dbw-${local.name_prefix}"
  sql_name    = "sql-${local.name_prefix}"
  sqldb_name  = "sqldb-${local.name_prefix}"

  tags = {
    Company     = var.company_name
    Workload    = "data-platform"
    Environment = "prod"
    Owner       = var.owner
    CostCenter  = var.cost_center
    ManagedBy   = "terraform"
    Governance  = "caf-landing-zone"
  }
}
