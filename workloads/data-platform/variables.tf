# Schema-only variables file (Rule #11: all concrete values live in prod.tfvars)

variable "subscription_id" {
  description = "Target Azure subscription ID for the data platform workload."
  type        = string
}

variable "shared_subscription_id" {
  description = "Shared Services subscription ID hosting law-ht-ss-p-cin-01."
  type        = string
}

variable "shared_resource_group_name" {
  description = "Resource group name of Shared Services platform."
  type        = string
}

variable "shared_law_name" {
  description = "Shared Log Analytics Workspace name for diagnostic logging."
  type        = string
}

variable "shared_key_vault_name" {
  description = "Shared Key Vault name for ADF zero-secret linked service."
  type        = string
}

variable "location" {
  description = "Primary Azure region."
  type        = string
}

variable "location_short" {
  description = "Short region code for CAF naming."
  type        = string
}

variable "project" {
  description = "CAF project prefix."
  type        = string
}

variable "workload" {
  description = "CAF workload short token."
  type        = string
}

variable "environment" {
  description = "CAF environment token (e.g., p)."
  type        = string
}

variable "instance" {
  description = "CAF instance number."
  type        = string
}

variable "company_name" {
  description = "Organization name tag."
  type        = string
}

variable "owner" {
  description = "Owner tag."
  type        = string
}

variable "cost_center" {
  description = "Cost center tag."
  type        = string
}

variable "app_prod_sp_object_id" {
  description = "Enterprise App Object ID (Principal ID) of the CI/CD OIDC identity."
  type        = string
}

variable "fabric_reader_object_id" {
  description = "Entra ID Object ID of the Microsoft Fabric user granted read-only OneLake Shortcut access."
  type        = string
}

variable "enable_databricks" {
  description = "Toggle optional Azure Databricks Workspace (default false for $0 idle)."
  type        = bool
}

variable "enable_azure_sql" {
  description = "Toggle optional Azure SQL Serverless database (default false; primary cloud SQL is Fabric Lakehouse)."
  type        = bool
}

variable "azure_sql_admin_login" {
  description = "Entra ID admin display name when enable_azure_sql is true."
  type        = string
}

variable "azure_sql_admin_object_id" {
  description = "Entra ID admin Object ID when enable_azure_sql is true."
  type        = string
}
