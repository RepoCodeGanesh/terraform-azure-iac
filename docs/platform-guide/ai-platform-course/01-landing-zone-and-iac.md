# Module 01 — CAF AI Landing Zone & Infrastructure as Code

> **Exam Weight:** `15%` | **Reading Time:** `~50 min` | **Level:** Complete Foundation → Senior / Staff | **Format:** What Is It → Types → When to Use → How to Build → Lab → Quiz
>
> **Navigation:** [← Course Hub](README.md) · [Next: Module 02 →](02-identity-networking-and-ai-security.md)

### Learning Objectives
By the end of this module, you will be able to:
1. Explain **what** an Azure Landing Zone, Management Group, and Subscription are — and **why** AI platforms isolate them into 4 subscriptions.
2. Compare **all types of Infrastructure as Code (IaC)** and **Terraform providers** (`AzureRM`, `AzAPI`, `AzureAD`, `Bicep`, `AVM`).
3. Understand **Terraform state, backend types, locking, and variables** from first principles.
4. Choose correctly between **`count` vs `for_each`**, **`moved` vs `import`**, and **all types of drift**.

---

![Enterprise Azure AI Landing Zone — 4-Subscription CAF Isolation and OIDC WIF](../../images/ai-01-caf-4-sub-landing-zone.jpg)

## 1.1 Cloud Adoption Framework (CAF) & Azure Landing Zone

### What is it?
An **Azure Landing Zone** is a pre-built, secure, governed starting environment in Azure — complete with networking, identity, security, logging, and billing guardrails — *before* you deploy a single AI app or model.

Without a Landing Zone, every team creates random resource groups, forgets logging, opens public endpoints, and shares one subscription until something breaks or the bill explodes.

### Analogy: City Zoning
You wouldn't build a bank vault, a power station, and a food stall inside one un-zoned backyard. **Management Groups** are the city council, **Subscriptions** are the city zones, and **Resource Groups** are individual buildings inside a zone.

### Types of Azure Hierarchy Containers
| Container Type | What It Is | Scope / Limit | Real Example in This Repo |
| :--- | :--- | :--- | :--- |
| **Tenant** | Your organization's Microsoft Entra ID directory | Top-most boundary (users, apps, groups) | `4cef0d84-84d6-4ed0-8abe-773b015bcf99` |
| **Management Group (MG)** | Logical folder holding subscriptions or child MGs to apply policies/RBAC once | Up to 6 levels deep | `HappieTechies-root-MG` → `mg-ht-platform`, `mg-ht-landingzones` |
| **Subscription** | Billing, quota, and security blast-radius boundary | Every Azure resource belongs to 1 sub | `bootstrap`, `Hub-prod`, `Shared-services`, `Apps-prod` |
| **Resource Group (RG)** | Lifecycle folder holding related resources (deploy/delete together) | Tied to 1 subscription | `rg-ht-datp-p-cin-01`, `rg-ht-taxb-p-cin-01` |

### Types of Subscriptions in a 4-Sub AI Landing Zone
1. **Bootstrap Subscription (`bootstrap`)** — Holds Terraform remote state storage (`sthtbootpcin01`) and bootstrap Key Vault. Workload teams never get write access here.
2. **Connectivity / Hub Subscription (`Hub-prod`)** — Holds central Hub VNet (`10.0.0.0/16`), reserved Firewall/Bastion/Gateway subnets, and **Private DNS Zones** (`privatelink.*`).
3. **Management / Shared-Services Subscription (`Shared-services`)** — Holds shared expensive services amortized across all teams: **APIM AI Gateway**, **Log Analytics Workspace**, **Shared Key Vault**, Defender CSPM.
4. **Workload / Landing Zone Subscription (`Apps-prod`)** — Holds actual AI apps & data workloads (`tax-advisor`, `bank-compliance-ai-aks`, `data-platform`). Each gets its own budget, RBAC, and blast radius.

### When to use which?
* **1 single subscription** → Personal test / weekend prototype only.
* **4-subscription CAF split** → Real enterprise AI platform (separates billing, security, state, and team ownership).

---

## 1.2 Infrastructure as Code (IaC) & Azure Providers

### What is IaC?
**Infrastructure as Code (IaC)** means describing your cloud resources (VNets, AKS, OpenAI, Key Vault, RBAC) in **declarative text files stored in Git** instead of clicking in the Azure Portal. Every change is reviewed in a PR, scanned automatically, repeatable across Dev/Staging/Prod, and auditable.

### Types of IaC Approaches
| Type | Meaning | Examples |
| :--- | :--- | :--- |
| **Declarative** *(Standard)* | You describe the **desired end state**; the tool figures out create/update/delete order | **Terraform**, **Bicep**, ARM JSON |
| **Imperative** | You write **step-by-step commands** (`if exists skip else create`) | `az` CLI scripts, PowerShell, Bash |

### Types of Azure IaC Tools & Providers
| Tool / Provider | What It Is | Strengths | Weaknesses |
| :--- | :--- | :--- | :--- |
| **Terraform `AzureRM`** | Main HashiCorp provider for Azure | Stable, readable schemas, huge community, multi-cloud | Lags brand-new Azure AI preview APIs by weeks–months |
| **Terraform `AzAPI`** | Official Microsoft provider calling raw **ARM REST APIs** directly inside Terraform | **Day-0 support** for new AI/APIM preview features; mixes in same state file as `AzureRM` | Slightly more verbose JSON-like `body = { ... }` syntax |
| **Terraform `AzureAD`** | Manages Entra ID apps, groups, SPs, Federated Credentials | Keeps identity & infra together as code | Requires Entra ID Graph permissions |
| **Azure Bicep** | Microsoft's native Azure-only declarative language (compiles to ARM JSON) | Day-0 Azure support, zero external state file | Azure-only (can't manage Databricks, GitHub, Qdrant, Cloudflare) |
| **Azure Verified Modules (AVM)** | Official Microsoft-curated reusable modules (Bicep & Terraform) | Fast best-practice defaults | Pin exact versions (`= 0.24.1`) — minor bumps can cause schema churn! |

### When to use which?
* Core stable Azure infra (VNets, AKS, Storage, Key Vault) → **`AzureRM`**.
* Brand-new Azure AI preview property missing in `AzureRM` (e.g., APIM AI XML policy) → **`AzAPI`** inside the same Terraform root.
* Pure Azure Microsoft-only shop with no multi-cloud needs → **`Bicep`**.

### Real Example: `AzAPI` Mixed Inside `AzureRM`
```hcl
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

  # APIM rewrites spaces to tabs (\t) — prevent perpetual false drift!
  lifecycle {
    ignore_changes = [body.properties.value]
  }
}
```

---

## 1.3 Terraform State & Backend Types

### What is Terraform State?
**Terraform State (`.tfstate`)** is a JSON mapping file linking each resource block in your `.tf` code to the **real resource ID in Azure** (plus metadata and dependencies). Without state, Terraform would not know whether to create, update, or delete resources.

### Types of Terraform Backends
| Backend Type | Where `.tfstate` Lives | Locking? | Encryption / Security | When to Use |
| :--- | :--- | :---: | :--- | :--- |
| **Local** (`terraform.tfstate`) | Your laptop disk | ❌ No | Plaintext on disk (dangerous!) | Tiny throwaway experiments only |
| **Azure Blob (`azurerm`)** *(This Repo)* | Azure Storage container (`sthtbootpcin01/tfstate`) | ✅ **Blob Lease** | Encrypted at rest + Entra ID RBAC (`use_azuread_auth = true`) | **Standard for Azure teams & CI/CD** |
| **HCP Terraform / Terraform Cloud** | HashiCorp SaaS | ✅ Yes | Managed SaaS + run history | Teams wanting managed remote runs |

### What Is State Locking (and Why It Exists)?
A **state lock** prevents two engineers or two pipelines from running `terraform apply` against the same state file at the exact same moment (which would corrupt the JSON). On Azure Blob Storage, Terraform acquires a **blob lease** (`PUT ...?comp=lease`) and writes `terraformlockid` into blob metadata.

### Exact Permissions Needed for `use_azuread_auth = true`
```text
Step 1 (Control Plane): GET storageAccounts/sthtbootpcin01      --> Needs: Reader (on Storage Account)
Step 2 (Data Plane):    GET/HEAD .../prod.tfstate                --> Needs: Storage Blob Data Reader
Step 3 (Data Plane):    PUT ...?comp=lease & PUT ...?comp=metadata --> Needs: Storage Blob Data Contributor
                        (Also requires subscription state = Enabled, NOT Warned/ReadOnly!)
```

### Types of Terraform Errors During State Access
| Error | Layer | Real Cause |
| :--- | :--- | :--- |
| `403 AuthorizationFailed` (`storageAccounts/read`) | Control Plane | Missing **`Reader`** role on storage account |
| `403 AuthorizationPermissionMismatch` (`GET`/`PUT`) | Data Plane | Missing **`Storage Blob Data Contributor`** OR **`bootstrap` sub is `Warned`/read-only** |
| `Error acquiring the state lock` (`terraformlockid` present) | Concurrency | Another pipeline is running (wait!) or crashed (verify zero runs, then `force-unlock`) |

---

## 1.4 Variables, Blocks, Refactoring & Drift Types

### What Are Terraform Variables (and All 3 Types)?
| Variable Kind | Purpose | Where Defined | Example |
| :--- | :--- | :--- | :--- |
| **Input Variables (`variable`)** | Parameterize code across environments | Schema in `variables.tf`; values in `prod.tfvars` / `dev.tfvars` | `enable_databricks = false` |
| **Local Values (`locals`)** | Computed/reused naming & tag expressions | `locals.tf` | `rg_name = "rg-${var.project}-${var.workload}-..."` |
| **Output Values (`output`)** | Expose created IDs/URLs to humans or CI/CD | `outputs.tf` | `content_safety_endpoint` |

> **Golden Rule (Zero Hardcoding):** Never place real subscription IDs, tenant IDs, or Principal Object IDs as `default = "..."` in `variables.tf`. Keep `variables.tf` **schema-only**!

### Types of Repetition & Lifecycle Blocks
| Block | What It Does | When to Use |
| :--- | :--- | :--- |
| **`count`** | Creates *N* copies indexed by number (`[0]`, `[1]`, `[2]`) | **Boolean on/off toggles ONLY** (`count = var.enable_databricks ? 1 : 0`) |
| **`for_each`** | Creates copies keyed by stable string (`["bronze"]`, `["gold"]`) | **Named lists/maps** — deleting `"silver"` never shifts `"gold"`! |
| **`moved {}`** | Tells Terraform a resource address changed (e.g., moved into a module) | **Zero-downtime refactoring** (`0 to add, 0 to change, 0 to destroy`) |
| **`import {}`** | Declaratively adopts an existing Portal-created resource into state | Onboarding legacy brownfield resources (Terraform 1.5+) |
| **`lifecycle { ignore_changes }`** | Ignores specific attribute diffs | Control-plane formatting noise (e.g., APIM tab-indented XML) |
| **`lifecycle { prevent_destroy }`** | Blocks Terraform from destroying the resource | Stateful production assets (Key Vault, ADLS, Cosmos DB) |

### Code Comparison: Dangerous `count` vs. Safe `for_each`
```hcl
# BAD: Removing "silver" shifts "gold" from [2] -> [1] => DESTROYS "gold"!
resource "azurerm_storage_data_lake_gen2_filesystem" "bad" {
  count = length(["bronze", "silver", "gold"])
  name  = ["bronze", "silver", "gold"][count.index]
}

# GOOD: Keyed by name — removing "silver" touches ONLY "silver"!
resource "azurerm_storage_data_lake_gen2_filesystem" "good" {
  for_each           = toset(["bronze", "silver", "gold"])
  name               = each.key
  storage_account_id = azurerm_storage_account.datalake.id
}
```

### What Is Configuration Drift (and the 3 Types of Drift)?
**Drift** happens when the **real resource in Azure** no longer matches your **`.tf` code in Git**.
1. **Intentional Out-of-Band Drift** — Emergency hotfix clicked in Portal at 2 AM → *codify it back into Git.*
2. **Unintentional Human Drift** — Someone manually tweaked an NSG rule or deleted a resource (`az resource delete`) → *revert via `terraform apply`.*
3. **Cloud Control-Plane Drift (False Drift)** — Azure injects default values (`upgrade_settings.max_surge = "10%"`) or reformats XML tabs → *align `.tf` to match Azure defaults or add `ignore_changes`.*

---

## 1.5 Spot the Production Bug!

> [!WARNING]
> **Scenario:** A teammate deletes an idle resource directly in the Azure Portal (`az resource delete`) because "it's faster than editing Terraform." Two days later, CI/CD runs `terraform apply`. **What happens?**
>
> <details>
> <summary><b>Reveal Answer</b></summary>
> The resource is still declared in <code>.tf</code> code, so Terraform detects it missing during refresh and <b>recreates it unexpectedly</b> (starting the bill again!) or breaks downstream dependencies. <b>Rule:</b> Always remove from <code>.tf</code> (or flip toggle to <code>false</code>) and let Terraform destroy declaratively.
> </details>

---

## 1.6 Hands-On Lab 1 — Safe Validation & State Inspection (`$0` Cost)

1. **Validate formatting & syntax locally:**
   ```powershell
   terraform -chdir=workloads/data-platform fmt -check -recursive
   terraform -chdir=workloads/data-platform init -backend=false
   terraform -chdir=workloads/data-platform validate
   ```
2. **Verify every workload has an isolated state key & Entra ID auth:**
   ```powershell
   Get-Content workloads/*/backend.hcl | Select-String "key|use_azuread_auth"
   ```
3. **Verify live ARM state of `bootstrap` (not cached CLI output!):**
   ```powershell
   az rest --method get `
     --url "https://management.azure.com/subscriptions/7689ad81-71ba-481b-a17c-e1b6be61bab1?api-version=2022-12-01" `
     --query "{name:displayName,state:state}" -o json
   ```
4. **Confirm FinOps toggle in `workloads/data-platform/prod.tfvars`:** `enable_databricks = false`.

### Part B — Practical Build Deliverable (Hands-On)
* **Deliverable:** Create a small reusable Terraform module (e.g., `rg` + `storage_account` with `shared_access_key_enabled = false`, `min_tls_version = "TLS1_2"`, and mandatory tags) consumed by a `dev.tfvars` file (schema-only `variables.tf`!).
* **Acceptance Criteria:** `terraform fmt -check`, `terraform validate`, and `terraform plan -var-file=dev.tfvars` pass with zero errors; switching a list to `for_each` proves deleting 1 item plans `1 to destroy` (not recreating siblings).
* **Estimated Cost & Cleanup:** `$0.00` (validate/plan only). If you run `apply`, run `terraform destroy -var-file=dev.tfvars` immediately after verifying in Portal.

### Official Microsoft Learn References
* [Cloud Adoption Framework — Azure Landing Zones](https://learn.microsoft.com/en-us/azure/cloud-adoption-framework/ready/landing-zone/)
* [AzAPI Terraform Provider Overview](https://learn.microsoft.com/en-us/azure/developer/terraform/overview-azapi-provider)

---

## 1.7 Knowledge Check (10 Questions)

<details><summary><b>Q1. What is the difference between a Management Group, Subscription, and Resource Group?</b></summary>
<b>Answer:</b> <b>MG</b> applies org-wide policies/RBAC across multiple subscriptions. <b>Subscription</b> is the billing, quota, and blast-radius boundary. <b>RG</b> groups resources that share one deployment/deletion lifecycle.
</details>
<details><summary><b>Q2. Why does Terraform use BOTH `AzureRM` and `AzAPI` on Azure AI projects?</b></summary>
<b>Answer:</b> `AzureRM` handles stable resources cleanly; `AzAPI` provides Day-0 ARM REST support for new/preview AI features missing from `AzureRM`, all within the same state file.
</details>
<details><summary><b>Q3. What is the difference between declarative and imperative IaC?</b></summary>
<b>Answer:</b> <b>Declarative</b> (Terraform/Bicep) specifies the <i>desired end state</i> and handles diff/ordering automatically. <b>Imperative</b> (Bash/`az` CLI) specifies exact step-by-step commands.
</details>
<details><summary><b>Q4. Why should `count` NOT be used for a list of named ADLS containers or subnets?</b></summary>
<b>Answer:</b> Deleting a middle element shifts list indexes (`[2] → [1]`), causing Terraform to destroy and recreate unaffected resources. Use <code>for_each</code> with stable string keys instead.
</details>
<details><summary><b>Q5. What RBAC roles are required on `sthtbootpcin01` when `use_azuread_auth = true`?</b></summary>
<b>Answer:</b> Control-plane <b><code>Reader</code></b> on the Storage Account + data-plane <b><code>Storage Blob Data Contributor</code></b> on the `tfstate` container (or storage account).
</details>
<details><summary><b>Q6. Both `Owner` and `Storage Blob Data Contributor` get `403` ONLY on `PUT ?comp=lease`. What's the hidden cause?</b></summary>
<b>Answer:</b> The <code>bootstrap</code> subscription may be in <b><code>Warned</code> / <code>ReadOnlyDisabledSubscription</code></b> state — verify via ARM API (`api-version=2022-12-01`) rather than cached `az account list`.
</details>
<details><summary><b>Q7. What does a `moved {}` block accomplish?</b></summary>
<b>Answer:</b> Updates a resource's Terraform address (e.g., moving it into a module) <b>without destroying or recreating</b> the live Azure resource.
</details>
<details><summary><b>Q8. What are the 3 types of Terraform drift?</b></summary>
<b>Answer:</b> (1) Intentional emergency Portal hotfix, (2) Unintentional human click-ops/delete, and (3) Cloud control-plane canonicalization / injected defaults (false drift).
</details>
<details><summary><b>Q9. What exit code does `terraform plan -detailed-exitcode` return when drift exists?</b></summary>
<b>Answer:</b> Exit code <b><code>2</code></b> (`0` = in sync, `1` = error).
</details>
<details><summary><b>Q10. Why pin exact AVM module versions (e.g., `= 0.24.1`) instead of `~> 0.24`?</b></summary>
<b>Answer:</b> Minor upgrades can introduce schema/telemetry diffs that threaten unintended replacement of stateful prod resources (e.g., TaxBot Incident #83 with `avm-res-web-site` `0.25.1`).
</details>

---

**Next:** [Module 02 — Identity, Zero-Trust Networking & AI Security →](02-identity-networking-and-ai-security.md)
