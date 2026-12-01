# ==============================================================================
# Workload: BankCompliance AI — API Management Routing Tier
# Purpose: APIM Backend, Regulatory API routes, Operations, and CORS Policy
# Cost:    $0.00 base cost (Consumption Tier APIM)
# ==============================================================================

module "bankc_apim_api" {
  source = "../../modules/apim_api"

  providers = {
    azurerm = azurerm.shared
  }

  apim_id                  = data.azurerm_api_management.shared.id
  apim_name                = data.azurerm_api_management.shared.name
  apim_resource_group_name = data.azurerm_resource_group.shared.name
  backend_name             = "aks-backend-${var.workload}"
  backend_url              = "http://bankc-api-ht-cin.centralindia.cloudapp.azure.com"
  backend_description      = "APIM backend for BankCompliance AKS backend"
  api_name                 = "bankc-compliance-api"
  display_name             = "BankCompliance AI API"
  path                     = "bankc"
  backend_timeout          = 180

  # FastAPI & FastMCP operations are published directly from /openapi.json via `az apim api import` in CI/CD.
  # Keeping Terraform operations empty prevents drift/overwrite against the live 42-route OpenAPI spec.
  operations = {}
}

# ─── State Migration: Move legacy top-level APIM resources into module ─────────

moved {
  from = azurerm_api_management_backend.bankc_backend
  to   = module.bankc_apim_api.azurerm_api_management_backend.this
}

moved {
  from = azapi_resource.apim_bankc_api
  to   = module.bankc_apim_api.azapi_resource.api
}

moved {
  from = azapi_resource.bankc_cors_policy
  to   = module.bankc_apim_api.azapi_resource.policy
}
