# Azure Databricks Platform Architect — Complete Reference & Learning Guide

> **Style & Purpose:** Official-docs-grade study and architecture reference aligned to the **Azure Databricks Platform Architect** learning plan (3 sections, all core lessons) and mapped directly to this repository (`workloads/data-platform/`, `platform/hub/`, `.github/workflows/app-data-platform.yml`).
>
> **Scope:** Platform Architecture, Identity, Governance, FinOps, Networking, and Security — **not** deep PySpark tuning or BI/DAX development.

---

## Table of Contents

- [Course-to-Repo Readiness Map](#course-to-repo-readiness-map)
- [Section 1: Workspace Administration Fundamentals](#section-1-workspace-administration-fundamentals)
  - [1.1 Azure Databricks Service Architecture](#11-azure-databricks-service-architecture)
  - [1.2 Workspace Types and Tiers](#12-workspace-types-and-tiers)
  - [1.3 Deploying Workspaces (IaC & Automation)](#13-deploying-workspaces-iac--automation)
  - [1.4 Account Administration on Azure](#14-account-administration-on-azure)
  - [1.5 Unity Catalog Setup on Azure](#15-unity-catalog-setup-on-azure)
  - [1.6 Operating Azure Databricks Estates (FinOps & DABs)](#16-operating-azure-databricks-estates-finops--dabs)
- [Section 2: Cloud Integrations](#section-2-cloud-integrations)
  - [2.1 Microsoft Entra ID Native Integration](#21-microsoft-entra-id-native-integration)
  - [2.2 Automatic Identity Management (SCIM)](#22-automatic-identity-management-scim)
  - [2.3 Service Principals, Managed Identities & API Auth](#23-service-principals-managed-identities--api-auth)
  - [2.4 Storage (ADLS Gen2) and Key Vault Integration](#24-storage-adls-gen2-and-key-vault-integration)
  - [2.5 Integrating Azure Services (ADF, Fabric, OneLake)](#25-integrating-azure-services-adf-fabric-onelake)
  - [2.6 Monitoring, Policy, and Cost Integrations](#26-monitoring-policy-and-cost-integrations)
- [Section 3: Networking and Security Fundamentals](#section-3-networking-and-security-fundamentals)
  - [3.1 Managed VNet vs. VNet Injection](#31-managed-vnet-vs-vnet-injection)
  - [3.2 Egress Control with UDRs and Firewalls](#32-egress-control-with-udrs-and-firewalls)
  - [3.3 Azure Private Link (Front-End vs. Back-End)](#33-azure-private-link-front-end-vs-back-end)
  - [3.4 Serverless Networking with NCCs](#34-serverless-networking-with-nccs)
  - [3.5 Customer-Managed Keys (CMK) vs. PMK vs. MI](#35-customer-managed-keys-cmk-vs-pmk-vs-mi)
  - [3.6 Perimeter and Compliance](#36-perimeter-and-compliance)
- [Production vs. Lab Decision Matrix](#production-vs-lab-decision-matrix)
- [Top 8 Operational Failure Modes (Quick Triage)](#top-8-operational-failure-modes-quick-triage)
- [Quiz & Interview Cheat Sheet](#quiz--interview-cheat-sheet)

---

## Course-to-Repo Readiness Map

| Section | Core Lessons | Repo Status | Where to Look in Repo |
| :--- | :--- | :--- | :--- |
| **1. Workspace Admin** | Architecture, Tiers, IaC Deploy, Account Admin, Unity Catalog, Estates | **Mostly Built** | `workloads/data-platform/main.tf`, `databricks.yml`, `prod.tfvars` |
| **2. Cloud Integrations** | Entra ID, SCIM, SP/MI Auth, ADLS/KV, ADF/Fabric, Monitoring/Policy/Cost | **Built** *(SCIM theory only)* | `workloads/data-platform/adf_pipeline.tf`, `security_rbac.tf`, `monitoring.tf`, `.github/workflows/app-data-platform.yml` |
| **3. Networking & Security** | Managed VNet vs Injection, UDR/Firewall, Private Link, NCC, CMK, Perimeter | **Lab Pattern / Theory** | `platform/hub/main.tf`, `platform/hub/security.tf`, `docs/TROUBLESHOOTING.md` (#85) |

---

## Section 1: Workspace Administration Fundamentals

### 1.1 Azure Databricks Service Architecture

Azure Databricks splits responsibilities into **two planes**:

```text
+-----------------------------------------------------------------------+
|  CONTROL PLANE  (Managed by Microsoft / Databricks in Azure sub)      |
|  - Web UI, REST API, Jobs Scheduler, Cluster Manager                  |
|  - Notebook metadata, Unity Catalog control logic, Audit routing      |
|  - Runs outside your subscription (no direct customer VM access)      |
+-----------------------------------+-----------------------------------+
                                    |  Secure Relay / Private Link
                                    v
+-----------------------------------------------------------------------+
|  COMPUTE / DATA PLANE  (Lives in YOUR Azure Subscription)             |
|  - Classic Compute: VMs in Managed RG (or your VNet-injected spoke)   |
|    e.g., rg-ht-datp-p-cin-01-dbw-managed                              |
|    * workers-vnet, workers-sg, nat-gateway, nat-gw-public-ip          |
|    * dbstorage* (workspace root DBFS storage)                         |
|    * unity-catalog-access-connector, dbmanagedidentity                |
|  - Serverless Compute: Managed in Databricks' Azure subscription      |
|    (connects to your private storage via NCCs — see Section 3.4)      |
|  - Customer Data: Always stays in YOUR ADLS Gen2 (sthtdatppcin01)     |
+-----------------------------------------------------------------------+
```

**Key Principle:** Your actual business data lives in **your ADLS Gen2** (`bronze/silver/gold`), *not* inside the control plane.

---

### 1.2 Workspace Types and Tiers

| Tier | Key Capabilities | When to Use |
| :--- | :--- | :--- |
| **Standard** | Legacy / basic Spark & notebooks | Rarely recommended for new enterprise builds; **lacks** key enterprise governance features |
| **Premium** *(this repo)* | **Unity Catalog**, role-based access control (RBAC), SCIM, IP Access Lists, Private Link, SQL Warehouses, Conditional Access, Cluster Policies | **Default choice** for production and serious labs (`sku = "premium"` in `workloads/data-platform/main.tf`) |
| **Trial** | Time-limited Premium evaluation | Short PoCs only |

> **Important FinOps Note:** A **Premium** workspace has a higher DBU rate than Standard *and* its default **No Public IP (NPIP)** deployment creates a billable **Standard NAT Gateway + Static Public IP** inside the managed resource group (`~INR 1,109/mo` even with zero clusters running — see [Troubleshooting #85](../TROUBLESHOOTING.md)).

---

### 1.3 Deploying Workspaces (IaC & Automation)

Every workspace should be deployed declaratively via **Terraform** (or Bicep) with an explicit environment toggle:

```hcl
# workloads/data-platform/main.tf
resource "azurerm_databricks_workspace" "this" {
  count                       = var.enable_databricks ? 1 : 0
  name                        = local.dbw_name
  resource_group_name         = azurerm_resource_group.this.name
  location                    = azurerm_resource_group.this.location
  sku                         = "premium"
  managed_resource_group_name = "${local.rg_name}-dbw-managed"
  tags                        = local.tags
}
```

**Critical Lifecycle Rules:**
1. **Managed Resource Group is Azure-owned:** Never delete resources inside `*-dbw-managed` manually in Portal/CLI. Always destroy the parent workspace declaratively via Terraform (`enable_databricks = false` → `terraform apply`).
2. **Recreating changes the workspace URL:** A recreated workspace gets a **new** `adb-<workspace_id>.<shard>.azuredatabricks.net` URL. Never hardcode it in `databricks.yml` — resolve `DATABRICKS_HOST` dynamically in CI/CD (as implemented in `.github/workflows/app-data-platform.yml`).
3. **Never hardcode environment values in `variables.tf`:** Keep `variables.tf` schema-only; put toggles in `prod.tfvars` / `dev.tfvars`.

---

### 1.4 Account Administration on Azure

The **Account Console** (`accounts.azuredatabricks.net`) sits **above** individual workspaces:

```text
Entra ID Tenant (4cef0d84-...)
  |
  v
Azure Databricks Account  (Account Console — 1 per Entra ID tenant)
  |--- Unity Catalog Metastore  (1 per region; attach multiple workspaces)
  |--- Identity Sync (SCIM)     (users, groups, service principals)
  |--- Workspaces: [Dev]  [Staging]  [Prod]
  |--- Billing / System Tables  (centralized usage & audit across workspaces)
```

| Role | Scope | Responsibility |
| :--- | :--- | :--- |
| **Account Admin** | Whole Databricks Account | Creates metastores, manages SCIM/identities, enables account-level policies, manages workspaces |
| **Workspace Admin** | Single Workspace | Manages workspace settings, cluster policies, tokens/PAT restrictions, local workspace assignments |
| **Metastore Admin** | Single UC Metastore | Manages top-level catalogs, external locations, storage credentials (delegated carefully) |

> **Best Practice:** Assign Account Admin via a dedicated **Entra ID security group** (not permanent personal accounts) and avoid leaving every developer as Workspace Admin.

---

### 1.5 Unity Catalog Setup on Azure

**Unity Catalog (UC)** is the unified governance layer for tables, volumes, files, models, and AI assets across workspaces in a region.

**3-Step Azure Setup Pattern:**
1. **Create an Azure Databricks Access Connector** (`Microsoft.Databricks/accessConnectors`) with a **Managed Identity**.
   - *(Note: Newer workspaces often auto-create `unity-catalog-access-connector` inside the managed RG.)*
2. **Grant that Access Connector's Managed Identity** `Storage Blob Data Contributor` on the ADLS Gen2 container used for the metastore / external locations.
3. **Create Storage Credentials → External Locations → Catalogs** using the 3-level namespace:

```text
catalog . schema . object
   |         |        |
   |         |        +--> table / view / volume / ML model / function
   |         +-----------> domain grouping (e.g., bronze, silver, gold)
   +---------------------> environment or BU (e.g., prod_bfsi, dev_lab)
```

| UC Object | What It Does |
| :--- | :--- |
| **Metastore** | Regional top-level container for metadata (1 per Azure region recommended) |
| **Storage Credential** | Wraps an Azure Managed Identity (Access Connector) — zero storage keys |
| **External Location** | Binds an ADLS Gen2 path (`abfss://container@account.dfs.core.windows.net/`) to a Storage Credential |
| **Catalog / Schema** | Logical isolation boundaries (`prod`, `dev`, `finance`, `compliance`) |
| **Volume** | Governs non-tabular files (PDFs, JSONL, ML artifacts) alongside tables |

---

### 1.6 Operating Azure Databricks Estates (FinOps & DABs)

**Core Platform Guardrails:**
* **Cluster Policies:** Block oversized GPU/memory SKUs, enforce auto-termination (`15–30 min` on interactive clusters), require mandatory tags (`CostCenter`, `Workload`, `Owner`).
* **Ephemeral Job Clusters > All-Purpose Clusters:** Scheduled/CI jobs spin up fresh compute, run, and immediately terminate (much cheaper DBUs than leaving all-purpose clusters running).
* **Single-Node FinOps Pattern (this repo):** `workloads/data-platform/databricks.yml` uses `Standard_DS3_v2`, `num_workers = 0`, `spark.databricks.cluster.profile = singleNode`.
* **Databricks Asset Bundles (DABs):** Package jobs, notebooks, pipelines, and target configs as code in Git (`databricks.yml`), deployed through CI/CD with zero manual clicking.
* **Spot Instances:** Use spot workers for fault-tolerant batch jobs; keep **driver node on-demand** to prevent sudden job termination.

---

## Section 2: Cloud Integrations

### 2.1 Microsoft Entra ID Native Integration

* Azure Databricks integrates **natively** with **Microsoft Entra ID** for Single Sign-On (SSO) — users sign in with their corporate Entra account (inheriting MFA and Conditional Access policies).
* **No separate Databricks username/password database** is maintained.
* **Tenant Rule:** Workspaces authenticate against the Entra ID tenant tied to the Azure subscription.

---

### 2.2 Automatic Identity Management (SCIM)

**Why it matters:** Without automatic sync, deleting a user in Entra ID or moving them between teams leaves stale access inside Databricks workspaces.

| Feature | Legacy (Manual / Workspace SCIM) | Modern (Account-Level Automatic Identity Management) |
| :--- | :--- | :--- |
| **Where configured** | Per workspace | Once at **Account Console** (propagates to all UC-enabled workspaces) |
| **What syncs** | Individual workspace users/groups | Entra ID **users, security groups, and service principals** |
| **Auth assignment** | Easy to drift across workspaces | Grant Unity Catalog & cluster permissions to **Entra groups**, not individuals |

**Golden Rule:** Assign permissions to **Entra ID groups** (`grp-data-engineers`, `grp-platform-admins`), never to individual user emails.

---

### 2.3 Service Principals, Managed Identities & API Auth

**Zero-Secret CI/CD Standard (Never Use Long-Lived PATs in Production):**

```text
GitHub Actions / ADO Pipeline
   |  1. Requests short-lived OIDC JWT (Workload Identity Federation)
   v
Entra ID  (verifies federated credential on App Registration)
   |  2. Issues short-lived Azure AD access token
   v
az login  -->  DATABRICKS_AUTH_TYPE = "azure-cli"
   |  3. Calls Databricks Workspace API with Entra token (ZERO PAT!)
   v
databricks bundle validate -t prod && databricks bundle deploy -t prod
```

| Auth Method | Use Case | Security Rating |
| :--- | :--- | :--- |
| **Personal Access Token (PAT)** | Emergency/legacy only — disable or cap lifetime | **Weak** (long-lived static secret) |
| **Service Principal + OAuth / OIDC WIF** *(this repo)* | CI/CD (`DABs`), automated jobs, headless APIs | **Recommended** (short-lived, zero secret) |
| **Managed Identity (Access Connector)** | Databricks → ADLS Gen2 / Key Vault / Event Hubs | **Recommended** (zero credentials to rotate) |

---

### 2.4 Storage (ADLS Gen2) and Key Vault Integration

**ADLS Gen2 (`sthtdatppcin01` standard in this repo):**
* Enable **Hierarchical Namespace (HNS)** (`is_hns_enabled = true`) for atomic directory renames, POSIX ACLs, and proper lakehouse performance.
* Set `shared_access_key_enabled = false` to **block storage account keys** completely — force Entra ID RBAC (`Storage Blob Data Reader` / `Contributor`).
* Apply **Lifecycle Management** (e.g., Bronze tier to Cool after 30 days, expire temp raw files after 90 days).

**Key Vault Integration (Secret Scopes):**
* **Azure Key Vault-backed secret scope** (preferred) vs. Databricks-backed secret scope.
* Secrets stay in Key Vault (`kv-ht-ss-p-cin-01`), referenced in notebooks via `dbutils.secrets.get(scope, key)`.
* Values are automatically redacted (`[REDACTED]`) in notebook output.
* **Best Practice:** Use **Managed Identity** wherever native integration exists (ADLS, ADF, SQL); use Key Vault secret scopes only for third-party API keys or legacy connectors.

---

### 2.5 Integrating Azure Services (ADF, Fabric, OneLake)

How Azure Data services fit together in this repo's Medallion pattern:

```text
External API / Source
        |
        v
[Azure Data Factory (adf-ht-datp-p-cin-01)]   <-- System MI + ls_kv_shared
        |  (Ingestion / Orchestration)
        v
[ADLS Gen2 HNS (sthtdatppcin01)]              <-- shared_access_key_enabled = false
  |-- bronze/  (raw landing, Cool @ 30d)
  |-- silver/  (cleaned, schema-enforced)
  |-- gold/    (curated analytics / ML)
        |                     |
        | (DABs / Delta)      | (Zero-copy OneLake Shortcut)
        v                     v
[Azure Databricks]      [Microsoft Fabric Lakehouse]
  (Spark / MLflow)        (T-SQL Endpoint / Power BI)
```

* **ADF → Databricks:** Use ADF's **Managed Identity** (`Databricks` linked service) rather than PATs.
* **ADLS → Microsoft Fabric:** Use **OneLake Shortcuts** for **zero-copy** reads of Gold tables (no duplicate storage cost).

---

### 2.6 Monitoring, Policy, and Cost Integrations

| Pillar | Azure Integration | This Repo Implementation |
| :--- | :--- | :--- |
| **Diagnostics & Logs** | Stream Databricks workspace diagnostic logs (Jobs, Clusters, Unity Catalog, Accounts, SQL, Notebook audit) to **Log Analytics Workspace** | Shared `law-ht-ss-p-cin-01` (ADF + ADLS diagnostics active) |
| **Cost Visibility** | **Azure Cost Management** budgets/alerts + Databricks **System Tables** (`system.billing.usage`) + mandatory tags (`CostCenter`, `Workload`, `Owner`) | `$15/mo` subscription budgets alerting email + FinOps tags |
| **Policy Governance** | **Azure Policy** (enforce tags, allowed SKUs, deny public access) + **Databricks Cluster Policies** (cap VM sizes, enforce auto-termination) | Enterprise CAF root MG Policy-as-Code + Checkov IaC gates |

> **Real-World FinOps Lesson (Incident #85):** Always inspect **Resource Group `*-dbw-managed`** in Cost Analysis! Even with **0 clusters running**, Databricks' default **NAT Gateway + Static Public IP** bills **~₹1,109/mo** 24/7 in `centralindia`.

---

## Section 3: Networking and Security Fundamentals

### 3.1 Managed VNet vs. VNet Injection

| Feature | Managed VNet (Default — *this repo*) | VNet Injection (Enterprise Prod) |
| :--- | :--- | :--- |
| **Who creates the VNet?** | Databricks auto-creates `workers-vnet` in `*-dbw-managed` | **You** create a spoke VNet in Terraform |
| **Required subnets** | Handled automatically | **2 dedicated delegated subnets:** `public-subnet` (host) + `private-subnet` (container), delegated to `Microsoft.Databricks/workspaces` |
| **Can peer to Hub VNet?** | Not intended for custom enterprise routing | **Yes** — standard Hub-Spoke peering |
| **Custom Firewall / UDRs** | **No** (uses managed `nat-gateway` ~₹1,109/mo) | **Yes** — route `0.0.0.0/0` to Hub Firewall |
| **Private Link / NSG control** | Limited | Full control |
| **Typical subnet sizing** | Automatic (`10.139.0.0/16`) | Plan carefully (e.g., `/24` or `/22` per subnet — resizing later requires recreating workspace!) |

**Exam Tip:** Remember **Secure Cluster Connectivity (SCC / No Public IP, `no_public_ip = true`)** is independent from VNet Injection — you can have NPIP with *either* Managed VNet or VNet Injection. With Managed VNet + NPIP, Azure automatically provisions a **managed NAT Gateway** (which causes idle monthly billing).

---

### 3.2 Egress Control with UDRs and Firewalls

**Why this matters:** Even with **No Public IP (`no_public_ip = true`)**, cluster VMs still need *outbound* access to the Databricks control plane relay, ADLS storage, Artifact Registry, and Hive Metastore. Without controls, a compromised notebook could exfiltrate data to any public IP.

```text
LAB / REPO TODAY (Managed VNet):
  [Databricks managed workers-vnet] ---> [nat-gateway + Public IP] ---> Internet
                                          (~INR 1,109/mo even idle)

ENTERPRISE PRODUCTION (VNet Injection + Hub Firewall):
  [Spoke VNet: host-subnet + container-subnet]
        |
        v  Route Table / UDR:  0.0.0.0/0 -> Next Hop: Virtual Appliance (Firewall Private IP)
  [Hub VNet: AzureFirewallSubnet]  <-- subnet reserved in platform/hub/main.tf!
        |
        +--> ALLOW: Databricks Control Plane Relay, Webapp, Metastore,
        |           Artifact/Container Registry, ADLS (Storage), Service Tags
        +--> DENY:  All other outbound internet destinations (stops exfiltration)
```

**Three Things to Remember for the Exam:**
1. **UDR (`Route Table`):** Associates with *both* `host` and `container` subnets (`0.0.0.0/0 → Firewall private IP`).
2. **Do not block required endpoints:** Blocking Databricks control plane relay, workspace root storage, or artifact registry breaks cluster startup.
3. **Use Service Tags / Databricks FQDNs:** Prefer `AzureDatabricks`, `Storage.<region>`, `Sql.<region>`, and official regional FQDNs over brittle hardcoded IPs.
4. **This repo's status:** `platform/hub/main.tf` reserves `AzureFirewallSubnet` at **$0 idle**, while omitting the active Azure Firewall (~$900+/mo) and VNet injection for lab FinOps.

---

### 3.3 Azure Private Link (Front-End vs. Back-End)

Azure Private Link removes public internet hops using **private endpoints** (same `privatelink.*` Private DNS pattern used for Key Vault / OpenAI / AI Search in this repo's Hub):

```text
FRONT-END PRIVATE LINK (User/Client -> Workspace UI & API):
  [Corporate User / VPN / Bastion] ---> [Private Endpoint in Transit/Spoke VNet] ---> [Databricks Webapp]
  * Disables public access to workspace UI/API (optional "No Public Access")

BACK-END PRIVATE LINK (Classic Compute VMs -> Control Plane):
  [Cluster VMs in Spoke VNet] ---> [Private Endpoint in Spoke VNet] ---> [Control Plane Relay / REST API]
  * Cluster-to-control-plane traffic stays strictly on the Microsoft backbone!
```

| Private Link Type | Traffic Protected | Common Exam Question |
| :--- | :--- | :--- |
| **Front-End** | User browser / CI/CD / REST API → Workspace | How to stop users from reaching the workspace URL from the public internet? |
| **Back-End** | Compute cluster VMs → Databricks Control Plane | How to keep SCC relay traffic off the public internet backbone? |
| **Browser Auth (Webauth)** | Special private endpoint for SSO redirect (regional) | Required in strict deployments where public webapp access is fully disabled |

---

### 3.4 Serverless Networking with NCCs

**The Problem:** Classic compute lives in your VNet (so it uses Private Endpoints / VNet peering). **Serverless compute** (Serverless SQL Warehouses, Serverless Notebooks/Jobs) runs inside **Databricks' managed Azure subscription** — so how does it privately reach your firewalled ADLS Gen2 or Azure SQL?

**The Solution: Network Connectivity Configuration (NCC):**

```text
[Serverless Compute]  (Databricks' subscription)
        |
        v  Attached to NCC (Account Console object — 1 NCC per region can serve many workspaces)
   +----+--------------------------------------------------+
   | 1. Default Egress Subnet Rules (whitelist NAT IPs     |
   |    on your ADLS/SQL firewall for serverless traffic)  |
   | 2. Private Endpoint Rules (creates managed Private    |
   |    Endpoint from Databricks -> YOUR ADLS / SQL / KV)  |
   +-------------------------------------------------------+
        |
        v  (Approved by you in Azure Portal/CLI on the target resource!)
[Your Firewalled ADLS Gen2 / Azure SQL / Key Vault]
```

**1-Line Rule:**
* **Classic Compute** → VNet Injection + Private Endpoints + UDR/Firewall
* **Serverless Compute** → **NCC** (Private Endpoint Rules + approved connections)

---

### 3.5 Customer-Managed Keys (CMK) vs. PMK vs. MI

Do **not** mix up **authentication** and **encryption** on the quiz or in interviews:

| Concept | Layer | Who Owns It | Lab (`this repo`) | Standard Prod | Regulated Prod (BFSI / Healthcare) |
| :--- | :--- | :--- | :---: | :---: | :---: |
| **Managed Identity (MI)** | **Authentication** ("who am I?") | Entra ID (zero secrets/PATs) | **Used** | **Used** | **Used** |
| **Platform-Managed Keys (PMK)** | **Encryption at rest** | Microsoft manages keys | **Used** (free) | Often OK | Insufficient if BYOK required |
| **Customer-Managed Keys (CMK)** | **Encryption at rest** | **You** manage keys in Azure Key Vault / Managed HSM | **Off** (`false`) | Optional | **Required** (rotation, revocation, crypto-shredding) |

**Exam Detail — 2 Types of CMK in Databricks:**
1. **Managed Services CMK:** Encrypts notebooks, secrets, and metadata stored in the **control plane**.
2. **Managed Disks / DBFS Root CMK:** Encrypts VM OS/shuffle disks and workspace root storage in the **compute plane** (uses Key Vault + Disk Encryption Set).

> **Interview Line:** *"We use **Managed Identity (MI)** for authentication and **Platform-Managed Keys (PMK)** for encryption at rest in our lab; for regulated BFSI/healthcare production requiring BYOK and key revocation, we enable **CMK** backed by Azure Key Vault / Managed HSM."*

---

### 3.6 Perimeter and Compliance

* **IP Access Lists:** Restrict workspace UI/API login to corporate VPN / NAT / office IP ranges (Premium tier).
* **Azure Network Security Perimeter (NSP):** Logical boundary grouping PaaS resources (ADLS Gen2, Key Vault, Event Hubs) to prevent cross-perimeter data exfiltration.
* **Compliance Controls:** HIPAA, PCI-DSS, SOC 2, ISO 27001, RBI / DPDP data residency (choose regional deployment like `centralindia`), audit log retention in Log Analytics (`law-ht-ss-p-cin-01`).
* **Enhanced Security & Compliance Add-On:** Hardened disk/OS images, automatic security updates, and compliance profile enforcement (regulated industries).

---

## Production vs. Lab Decision Matrix

| Decision Area | Personal Lab (`terraform-azure-iac`) | Enterprise BFSI / Healthcare Prod |
| :--- | :--- | :--- |
| **Workspace SKU** | `premium` (`enable_databricks = false` when idle) | `premium` (always-on, multi-workspace per env) |
| **Identity** | Entra ID + `app-prod` OIDC WIF (zero PATs) | Entra ID + Account-level SCIM groups + OIDC WIF |
| **Data Auth** | MI + ADLS Gen2 RBAC (`shared_access_key_enabled = false`) | MI via Unity Catalog Access Connectors + Entra groups |
| **Encryption** | **PMK** (free default) | **CMK** (Key Vault / Managed HSM, rotation + revocation) |
| **Networking** | Managed VNet (destroyed when idle to stop NAT GW fee) | VNet Injection + UDR → Hub Azure Firewall + Front/Back-End Private Link |
| **Serverless Access** | Public endpoint w/ RBAC | **NCC** Private Endpoint Rules (approved on ADLS/SQL) |
| **Monitoring & FinOps** | `law-ht-ss-p-cin-01` + `$15/mo` budgets + DABs | `law-*` + System Tables (`system.billing.usage`) + Cluster Policies + Chargeback tags |

---

## Top 8 Operational Failure Modes (Quick Triage)

| # | Symptom | Root Cause | Fast Fix |
| :---: | :--- | :--- | :--- |
| 1 | Surprise **~₹1,100/mo** Databricks bill with **0 clusters** | Managed RG (`*-dbw-managed`) runs **NAT Gateway + Static PIP** 24/7 under default NPIP | Set `enable_databricks = false` in `prod.tfvars` and `terraform apply` (never delete managed RG manually) |
| 2 | Cluster stuck `Pending` / fails to launch in VNet-injected workspace | Firewall/UDR blocks Databricks control plane relay, artifact registry, or metastore FQDNs | Verify `0.0.0.0/0` UDR + allowlist required regional Databricks/Storage Service Tags & FQDNs |
| 3 | `403 AuthorizationPermissionMismatch` accessing ADLS Gen2 | Missing `Storage Blob Data Contributor` on Access Connector MI (or firewall rule blocking cluster) | Grant RBAC on ADLS container + check HNS folder Execute ACLs + verify firewall/Private Endpoint |
| 4 | CI/CD DABs deploy fails after recreating workspace | Hardcoded old `adb-*.azuredatabricks.net` URL in `databricks.yml` | Omit `workspace.host` and resolve `DATABRICKS_HOST` dynamically via `az resource list/show` |
| 5 | Serverless SQL/Notebook cannot read firewalled ADLS | Serverless compute runs outside your VNet | Configure **NCC** Private Endpoint Rule and approve the connection on the ADLS account |
| 6 | Terraform `403` acquiring remote state lock (`PUT ?comp=lease`) | Remote state subscription (`bootstrap`) in **`Warned` / read-only** state *or* missing `Storage Blob Data Contributor` | Check live ARM subscription state first (`api-version=2022-12-01`), then verify RBAC |
| 7 | `InvalidSubnet` / subnet exhaustion during cluster scale-out | Host/container subnets too small or missing `Microsoft.Databricks/workspaces` delegation | Re-size subnets carefully during design (in-place resizing is not supported) |
| 8 | Stale user retains access after leaving team | Permissions assigned directly to user emails instead of Entra groups / SCIM off | Enable account-level SCIM and grant all UC/workspace access to **Entra security groups** |

---

## Quiz & Interview Cheat Sheet

Memorize these **10 one-liners** and you will ace the **Azure Databricks Platform Architect** quiz and platform interviews:

1. **Control plane** = managed by Microsoft/Databricks; **Compute/Data plane** = runs in your Azure sub (classic) or via NCC (serverless). Customer data stays in **your ADLS Gen2**.
2. **Premium tier** is required for **Unity Catalog**, SCIM, RBAC, IP Access Lists, and Private Link.
3. **Unity Catalog** uses a **3-level namespace** (`catalog.schema.object`) and connects to ADLS via **Access Connector (Managed Identity)** → Storage Credential → External Location.
4. **Never use PATs** for CI/CD — use **Entra ID OIDC WIF / Service Principal** (`DATABRICKS_AUTH_TYPE=azure-cli`) + **DABs**.
5. **Account-level SCIM** syncs Entra ID users/groups/SPs once across all workspaces — always assign permissions to **groups**, not individuals.
6. **Managed VNet** creates `workers-vnet` + billable `nat-gateway` automatically; **VNet Injection** uses **2 delegated subnets** (`host` + `container`) in your spoke VNet.
7. **Egress Control:** VNet Injection + **UDR (`0.0.0.0/0` → Firewall private IP)** + **Azure Firewall** FQDN/Service Tag allowlists.
8. **Private Link:** **Front-end** protects user/API → workspace; **Back-end** protects cluster VMs → control plane relay.
9. **Serverless compute** uses **NCC (Network Connectivity Config)** to reach Private Link / firewalled storage — *not* VNet Injection.
10. **MI** = authentication (who am I?); **PMK** = Microsoft-managed encryption at rest; **CMK** = customer-managed encryption keys in **Key Vault / Managed HSM** (used for BYOK/revocation in regulated prod).
