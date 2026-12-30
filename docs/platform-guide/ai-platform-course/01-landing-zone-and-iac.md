# Module 01 — CAF AI Landing Zone & Infrastructure as Code

> **Weight:** `15%` | **Reading Time:** `~35 min` | **Level:** Senior / Staff | **Lab:** Safe Terraform Inspection & `AzAPI` Pattern
>
> **Navigation:** [← Course Hub](README.md) · [Next: Module 02 →](02-identity-networking-and-ai-security.md)

### Learning Objectives
By the end of this module, you will be able to:
1. Architect a **4-subscription Cloud Adoption Framework (CAF) AI Landing Zone** with proper Management Groups and blast-radius isolation.
2. Decide cleanly between **Terraform `AzureRM`**, **`AzAPI`**, and **Bicep** — with real side-by-side examples.
3. Operate **remote Terraform state securely** (Azure AD auth, locking, cross-subscription RBAC, zero hardcoding).
4. Safely refactor live infrastructure using **`moved`**, **`import`**, **`for_each` vs `count`**, and automated **drift detection**.

---

![Enterprise Azure AI Landing Zone — 4-Subscription CAF Isolation and OIDC WIF](../../images/ai-01-caf-4-sub-landing-zone.jpg)

## 1.1 Analogy: City Zoning & Building Blueprints

Imagine building an entire city inside one giant backyard: if the power station catches fire, the hospital and bank burn too. **Subscriptions are city zones**, **Management Groups are the city council**, and **Terraform/Bicep are the version-controlled blueprints**.

| CAF Layer | Real Example in This Repo | Why Isolate It? |
| :--- | :--- | :--- |
| **Root Management Group** | `HappieTechies-root-MG` | Applies enterprise guardrails (tags, Defender, allowed regions) once at the top |
| **Platform MG → `bootstrap`** | `sthtbootpcin01` (`tfstate`) + `kv-ht-boot-p-cin-01` | Protects state files from app-team write access; if a workload team breaks, state survives |
| **Platform MG → `hub`** | `vnet-ht-hub-p-cin-01` (`10.0.0.0/16`), Private DNS | Central routing, Firewall/Bastion/Gateway subnets, single egress chokepoint |
| **Platform MG → `shared-services`** | `apim-ht-ss-p-cin-01`, `law-ht-ss-p-cin-01`, `kv-ht-ss-p-cin-01` | Amortizes expensive shared tools across all AI teams; central audit logging |
| **Landing Zones MG → `apps-prod`** | `tax-advisor`, `bank-compliance-ai-aks`, `data-platform` | Independent lifecycle, independent budgets (`$15/mo`), independent service principals |

> [!TIP]
> **Why keep Terraform roots independent (NO `terraform_remote_state` sprawl)?**
> Tight coupling via `terraform_remote_state` breaks when one root renames an output or hits a lock. Prefer **data sources** (`data "azurerm_log_analytics_workspace" "shared"`) or explicit `.tfvars` values for clean, loosely coupled roots!

---

## 1.2 Choosing the Right IaC Tool: `AzureRM` vs. `AzAPI` vs. `Bicep`

In Azure AI engineering, **new features appear almost every month** (APIM `llm-token-limit`, Foundry Hosted Agents, new API versions). Choosing the right provider saves weeks of workarounds.

| Dimension | Terraform `AzureRM` | Terraform `AzAPI` | Azure `Bicep` |
| :--- | :--- | :--- | :--- |
| **Best For** | Stable core Azure infra (VNets, AKS, KV, SA) | **Brand-new AI / preview APIs** not yet in `AzureRM` | Azure-only shops, Microsoft Learn / AVM alignment |
| **Day-0 API Support** | Lags ARM REST by weeks–months | **Day-0!** Calls raw ARM REST schema directly | **Day-0!** Native ARM compiler |
| **Multi-Cloud** | Yes (AWS/GCP/Databricks/Qdrant/GitHub) | Azure ARM only | Azure only |
| **State Management** | External (`tfstate` blob) | External (`tfstate` blob — **mixes right inside `AzureRM`!**) | Azure Deployment History (no state file) |
| **This Repo Uses** | Core modules (`aks`, `key_vault`, `network`, `data-platform`) | `modules/apim_api` (APIM XML policies & AI routes) | Referenced for TCS / Foundry parity |

### Real Side-by-Side Example: APIM API Policy with `AzAPI` (inside Terraform!)

```hcl
# modules/apim_api/main.tf — Why AzAPI shines when AzureRM lacks a field/control
resource "azapi_resource" "policy" {
  type      = "Microsoft.ApiManagement/service/apis/policies@2023-05-01-preview"
  name      = "policy"
  parent_id = azurerm_api_management_api.this.id

  body = {
    properties = {
      format = "rawxml"
      value  = local.policy_xml
    }
  }

  # APIM canonicalizes XML whitespace with tabs — ignore formatting-only drift!
  lifecycle {
    ignore_changes = [body.properties.value]
  }
}
```

> [!IMPORTANT]
> **Notice that real production trick:** `lifecycle { ignore_changes = [body.properties.value] }` prevents perpetual false drift caused by APIM replacing spaces with tabs (`\t`). Remember: when you *intentionally* change the policy XML, run with `-replace=module.<name>.azapi_resource.policy` (or remove `ignore_changes` temporarily).

### Strict Variable Separation (Zero Hardcoding in `variables.tf`)

```hcl
# BAD — leaks environment values into reusable schema!
variable "subscription_id" {
  type    = string
  default = "f4ffefe1-d689-4059-969c-ccc73e2a11d4" # Don't do this!
}

# GOOD — schema only in variables.tf; concrete values in prod.tfvars / dev.tfvars
variable "subscription_id" {
  description = "Target Azure subscription ID for this environment."
  type        = string
}
```

---

## 1.3 Remote State Internals, Locking & Cross-Sub RBAC

Every Terraform command against Azure Blob Storage follows a strict 4-step HTTP dance:

```text
terraform init / plan / apply (with use_azuread_auth = true)
   |
   | 1. ARM Control Plane: GET /subscriptions/.../storageAccounts/sthtbootpcin01
   |    --> Needs: Reader on the Storage Account!
   |
   | 2. Data Plane: GET  .../tfstate/workloads/data-platform/prod.tfstate
   | 3. Data Plane: HEAD .../tfstate/workloads/data-platform/prod.tfstate
   |    --> Needs: Storage Blob Data Reader (or Contributor) on container
   |
   | 4. Data Plane: PUT  .../prod.tfstate?comp=lease   (acquires state lock!)
   |                PUT  .../prod.tfstate?comp=metadata (writes terraformlockid)
   |    --> Needs: Storage Blob Data Contributor on container/storage account
   |    --> Fails if subscription is Warned/ReadOnly!
```

| Error You See | Exact Layer | Instant Diagnosis |
| :--- | :--- | :--- |
| `403 AuthorizationFailed` (`storageAccounts/read`) | **Control Plane** | Missing **`Reader`** role on `sthtbootpcin01` in `bootstrap` sub |
| `403 AuthorizationPermissionMismatch` (`GET/PUT`) | **Data Plane** | Missing **`Storage Blob Data Contributor`** OR **`bootstrap` sub is `Warned`/read-only** |
| `Error acquiring the state lock` + non-empty `terraformlockid` | **Concurrency** | Another pipeline is running (wait!) or crashed (verify *zero* active runs, then `terraform force-unlock <LOCK_ID>`) |
| `FlagMustBeSetForRestore` | **Soft-Delete** | Cognitive Services / Key Vault soft-deleted with same name → purge first |

---

## 1.4 `count` vs `for_each`, `moved`, `import` & Drift Detection

### `count` vs `for_each` — The Million-Dollar Difference

```hcl
# DANGEROUS with lists: removing "silver" shifts "gold" from index [2] -> [1]
# Terraform DESTROYS "gold" and recreates it!
variable "containers" { default = ["bronze", "silver", "gold"] }
resource "azurerm_storage_data_lake_gen2_filesystem" "bad" {
  count = length(var.containers)
  name  = var.containers[count.index]
}

# SAFE: keyed by string ("bronze", "silver", "gold").
# Removing "silver" touches ONLY "silver"!
resource "azurerm_storage_data_lake_gen2_filesystem" "good" {
  for_each           = toset(["bronze", "silver", "gold"])
  name               = each.key
  storage_account_id = azurerm_storage_account.datalake.id
}

# Use `count` ONLY for boolean on/off toggles:
resource "azurerm_databricks_workspace" "this" {
  count = var.enable_databricks ? 1 : 0
  # ...
}
```

### Zero-Downtime Refactoring with `moved {}` and `import {}`

```hcl
# Moving a resource into a module WITHOUT destroying production storage!
moved {
  from = azurerm_storage_account.tfstate_new
  to   = module.bootstrap_storage.azurerm_storage_account.this
}

# Adopting an existing Portal-created resource into Terraform 1.5+ declaratively:
import {
  to = azurerm_resource_group.legacy
  id = "/subscriptions/<sub-id>/resourceGroups/rg-legacy"
}
```

### Automated Daily Drift Detection Pattern
Schedule GitHub Actions (`cron: '0 2 * * *'`) running:
```bash
terraform init -reconfigure -backend-config=backend.hcl -input=false
terraform plan -detailed-exitcode -no-color -var-file=prod.tfvars
# Exit code 0 = IN_SYNC | 2 = DRIFTED (open GitHub Issue!) | 1 = ERROR
```

---

## 1.5 Spot the Production Bug!

> [!WARNING]
> **Scenario:** A teammate removes an unused resource from Azure by running `az resource delete` in the Portal/CLI because "it's faster than waiting for the pipeline." Two days later, the scheduled Terraform apply runs. **What happens, and why is Rule #10 strict?**
>
> <details>
> <summary><b>Reveal Answer</b></summary>
> The resource still exists in <code>.tf</code> code, so Terraform detects it missing during refresh and either <b>recreates it unexpectedly</b> (costing money again) or breaks downstream resources that assumed it existed. <b>Fix:</b> Always remove from <code>.tf</code> / set toggle to <code>false</code>, review <code>terraform plan</code>, and let Terraform destroy declaratively so remote state and cloud stay 100% in sync!
> </details>

---

## 1.6 Hands-On Lab 1 — Safe Terraform Validation & Drift Inspection (`$0` Cost)

**Goal:** Validate a real Terraform root end-to-end without modifying a single Azure resource.

1. **Check formatting & syntax locally:**
   ```powershell
   terraform -chdir=workloads/data-platform fmt -check -recursive
   terraform -chdir=workloads/data-platform init -backend=false
   terraform -chdir=workloads/data-platform validate
   ```
2. **Inspect remote state key isolation across roots:**
   ```powershell
   Get-Content workloads/*/backend.hcl | Select-String "key|use_azuread_auth"
   ```
   *Expected:* Every workload has its **own** unique `key` and `use_azuread_auth = true`.
3. **Check live ARM subscription state (remember Incident #86!):**
   ```powershell
   az rest --method get `
     --url "https://management.azure.com/subscriptions/7689ad81-71ba-481b-a17c-e1b6be61bab1?api-version=2022-12-01" `
     --query "{name:displayName,state:state}" -o json
   ```
   *Expected:* `"state": "Enabled"`.
4. **Verify toggle safety (`enable_databricks = false`):** Open `workloads/data-platform/prod.tfvars` and confirm the FinOps toggle matches your desired state.

---

## 1.7 Knowledge Check (10 Questions)

<details><summary><b>Q1. Why separate `bootstrap`, `hub`, `shared-services`, and `apps-prod` into 4 subscriptions?</b></summary>
<b>Answer:</b> Blast-radius isolation, independent RBAC boundaries, clean per-subscription budgets/chargeback, and protecting remote state/network/audit logs from workload deployments.
</details>
<details><summary><b>Q2. Your team needs to deploy a brand-new Azure AI Foundry preview property released yesterday. `AzureRM` doesn't support it yet. What do you use?</b></summary>
<b>Answer:</b> <b><code>AzAPI</code></b> (inside the same Terraform root and state file) — it talks directly to ARM REST schemas with Day-0 API support, so you avoid fragile `local-exec` CLI scripts.
</details>
<details><summary><b>Q3. A Service Principal has `Storage Blob Data Contributor` on container `tfstate` in `bootstrap`, but `terraform init` still fails with `403 AuthorizationFailed` on `storageAccounts/read`. Why?</b></summary>
<b>Answer:</b> `Storage Blob Data Contributor` is a <i>data-plane</i> role. `terraform init` with `use_azuread_auth = true` also queries ARM control plane for storage account properties — grant <b><code>Reader</code></b> on the Storage Account scope.
</details>
<details><summary><b>Q4. Both `Owner` and `Storage Blob Data Contributor` get `403 AuthorizationPermissionMismatch` ONLY on `PUT ...?comp=lease` (`GET`/`HEAD` succeed). What should you check FIRST?</b></summary>
<b>Answer:</b> Check the live ARM state of the <code>bootstrap</code> subscription (`api-version=2022-12-01`) — a <b><code>Warned</code> / <code>ReadOnlyDisabledSubscription</code></b> billing state blocks write/lease calls even for Owners! (Also check immutability policies / legal holds.)
</details>
<details><summary><b>Q5. What happens when you remove index `[1]` from a list used with `count` in Terraform?</b></summary>
<b>Answer:</b> Every resource after index `[1]` shifts down (`[2] → [1]`), causing Terraform to <b>destroy and recreate</b> unaffected production resources! Use <code>for_each</code> with stable string keys instead.
</details>
<details><summary><b>Q6. You move `azurerm_storage_account.old` into `module.storage.azurerm_storage_account.this`. How do you prevent destroying the live storage account?</b></summary>
<b>Answer:</b> Add a declarative <b><code>moved { from = ...; to = ... }</code></b> block in `.tf` and run `terraform plan` (it should show `0 to add, 0 to change, 0 to destroy`).
</details>
<details><summary><b>Q7. What does exit code `2` mean from `terraform plan -detailed-exitcode`?</b></summary>
<b>Answer:</b> <b>Drift detected</b> (plan succeeded and has changes). Exit `0` = no changes (`IN_SYNC`); exit `1` = error.
</details>
<details><summary><b>Q8. Why should `variables.tf` never contain environment-specific `default = "..."` values like subscription IDs?</b></summary>
<b>Answer:</b> Mixing schema with concrete prod values risks accidentally applying prod IDs into dev/staging and violates clean environment separation. Keep `variables.tf` schema-only and pass values via `-var-file=prod.tfvars`.
</details>
<details><summary><b>Q9. Why is `terraform apply -lock=false` dangerous when the backend subscription is read-only?</b></summary>
<b>Answer:</b> Even if locking is bypassed, Terraform also fails writing the updated `.tfstate` back to the read-only blob — destroying real cloud resources while remote state still records them as alive (severe drift).
</details>
<details><summary><b>Q10. When should you pin a Terraform AVM module version (e.g., `= 0.24.1` instead of `~> 0.24`)?</b></summary>
<b>Answer:</b> Whenever a minor bump introduces schema/telemetry churn that threatens accidental replacement of stateful prod resources (as happened with `avm-res-web-site` `0.25.1` in TaxBot — Incident #83!).
</details>

---

**Next:** [Module 02 — Identity, Zero-Trust Networking & AI Security →](02-identity-networking-and-ai-security.md)
