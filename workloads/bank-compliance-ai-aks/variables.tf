# ==============================================================================
# Workload: BankCompliance AI Variables (Schema Only — Values live in prod.tfvars)
# Defines the schema and validation for BankCompliance AKS, LiteLLM, Qdrant, & SWA.
# ==============================================================================

# ── Subscription & Core Region ───────────────────────────────────────────────

variable "subscription_id" {
  description = "Azure subscription ID where BankCompliance AI resources will be deployed (Apps-prod)."
  type        = string
}

variable "location" {
  description = "Azure region for main workload resources."
  type        = string
}

variable "location_short" {
  description = "Short code for the main Azure region (e.g. cin)."
  type        = string
}

variable "swa_location" {
  description = "Azure region for the Static Web App (e.g. eastus2)."
  type        = string
}

# ── CAF Resource Naming Tokens ──────────────────────────────────────────────

variable "project" {
  description = "Project code used in resource naming."
  type        = string
}

variable "workload" {
  description = "Workload code used in resource naming (bankc for Bank Compliance AI)."
  type        = string
}

variable "environment" {
  description = "Environment code (d = dev, p = prod)."
  type        = string

  validation {
    condition     = contains(["d", "p"], var.environment)
    error_message = "Environment must be either 'd' or 'p'."
  }
}

variable "instance" {
  description = "Instance number."
  type        = string
}

# ── Governance Tags ──────────────────────────────────────────────────────────

variable "company_name" {
  description = "Company name for tagging."
  type        = string
}

variable "owner" {
  description = "Owner tag value."
  type        = string
}

variable "cost_center" {
  description = "Cost center tag value."
  type        = string
}

# ── Network Architecture ────────────────────────────────────────────────────

variable "vnet_address_space" {
  description = "Address space for the spoke VNet."
  type        = list(string)
}

variable "aks_subnet_prefix" {
  description = "Subnet prefix for the AKS node pool."
  type        = string
}

variable "private_endpoints_subnet_prefix" {
  description = "Subnet prefix for private endpoints."
  type        = string
}

# ── Hub Network Peering Lookups ──────────────────────────────────────────────

variable "hub_subscription_id" {
  description = "Subscription ID of the Hub Network."
  type        = string
}

variable "hub_resource_group_name" {
  description = "Resource group name of the Hub Network."
  type        = string
}

variable "hub_vnet_name" {
  description = "VNet name of the Hub Network."
  type        = string
}

# ── Shared Services Platform Lookups ─────────────────────────────────────────

variable "shared_subscription_id" {
  description = "Subscription ID of Shared Services."
  type        = string
}

variable "shared_resource_group_name" {
  description = "Resource group name of Shared Services."
  type        = string
}

variable "shared_law_name" {
  description = "Name of the central Log Analytics Workspace in Shared Services."
  type        = string
}

variable "shared_apim_name" {
  description = "Name of the central API Management instance in Shared Services."
  type        = string
}

variable "shared_key_vault_name" {
  description = "Name of the central Key Vault in Shared Services."
  type        = string
}

variable "shared_content_safety_name" {
  description = "Name of the shared Azure AI Content Safety account in platform/shared-services."
  type        = string
}

# ── AKS Cluster Configuration ───────────────────────────────────────────────

variable "aks_sku_tier" {
  description = "Pricing tier of the AKS cluster (Free for $0 control plane)."
  type        = string
}

variable "aks_vm_size" {
  description = "VM size for the default AKS node pool (e.g. Standard_D4als_v6, Standard_B2ms, Standard_B4ms)."
  type        = string
}

variable "aks_node_count" {
  description = "Number of worker nodes in the default node pool."
  type        = number
}

variable "aks_os_disk_size_gb" {
  description = "OS disk size in GB for AKS nodes (30GB FinOps default in prod.tfvars)."
  type        = number
}

variable "enable_azure_policy" {
  description = "Whether to enable Azure Policy (OPA Gatekeeper) add-on for banking compliance."
  type        = bool
}

# ── Spot Node Pool Configurations (FinOps) ──────────────────────────────────

variable "enable_spot_node_pool" {
  description = "Whether to enable the secondary Spot instance node pool for cost savings (80%+ discount)."
  type        = bool
}

variable "aks_spot_vm_size" {
  description = "VM size for the secondary Spot node pool (e.g. Standard_B2ms or Standard_D2s_v5)."
  type        = string
}

variable "aks_spot_max_count" {
  description = "Maximum number of spot nodes to autoscale."
  type        = number
}

# ── GPU Node Pool Configurations (A3 Phase 2 vLLM Benchmark) ────────────────

variable "enable_gpu_node_pool" {
  description = "A3 Phase 2: Whether to provision on-demand GPU node pool (Standard_NC4as_T4_v3 Spot) for vLLM benchmarking."
  type        = bool
}

variable "aks_gpu_vm_size" {
  description = "VM SKU for the GPU node pool (e.g. Standard_NC4as_T4_v3)."
  type        = string
}

# ── Custom Domain & Governance Configurations ───────────────────────────────

variable "custom_domain_name" {
  description = "Custom domain for the BankCompliance AI frontend."
  type        = string
}

variable "cloudflare_zone_id" {
  description = "The Cloudflare Zone ID for DNS management."
  type        = string
}

variable "cloudflare_api_token" {
  description = "Cloudflare API Token. If null, fetched from Key Vault secret data source."
  type        = string
  default     = null
  sensitive   = true
}

variable "enable_custom_domain" {
  description = "Whether to bind the custom domain to the Static Web App."
  type        = bool
}

variable "enable_role_assignments" {
  description = "Whether to create RBAC role assignments for Managed Identities."
  type        = bool
}

variable "tags" {
  description = "Optional extra resource tags merged into local.tags."
  type        = map(string)
  default     = {}
}
