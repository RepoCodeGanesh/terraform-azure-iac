variable "name" {
  description = "Name of the Azure AI Search Service."
  type        = string
}

variable "location" {
  description = "Azure region for the Search Service."
  type        = string
}

variable "resource_group_name" {
  description = "Resource group name where the Search Service will be created."
  type        = string
}

variable "sku" {
  description = "SKU for the Search Service (default: free for $0/month)."
  type        = string
  default     = "free"
}

variable "local_authentication_enabled" {
  description = "Whether API key authentication is enabled alongside Entra ID RBAC."
  type        = bool
  default     = true
}

variable "authentication_failure_mode" {
  description = "Sets AAD RBAC auth options when non-null (http403 or http401WithBearerChallenge -> aadOrApiKey)."
  type        = string
  default     = null
}

variable "tags" {
  description = "Tags to apply to resources."
  type        = map(string)
  default     = {}
}
