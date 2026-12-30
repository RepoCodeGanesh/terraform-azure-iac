# Azure Databricks Platform Architect — Visual Learning & Reference Guide

> [!NOTE]
> **Aligned to your syllabus:** Covers all **3 sections** of the *Azure Databricks Platform Architect* learning plan and maps every concept straight to your live repo (`workloads/data-platform/`, `platform/hub/`, `.github/workflows/app-data-platform.yml`).
>
> **No PySpark/DAX overload:** Strictly focused on **Platform Architecture, Identity, Governance, FinOps, Networking, and Security**.

---

## 🗺️ Quick Navigation

- [Course-to-Repo Readiness Map](#-course-to-repo-readiness-map)
- [Section 1: Workspace Administration Fundamentals](#section-1-workspace-administration-fundamentals)
- [Section 2: Cloud Integrations](#section-2-cloud-integrations)
- [Section 3: Networking & Security Fundamentals](#section-3-networking--security-fundamentals)
- [Lab vs. Enterprise Decision Matrix](#-lab-vs-enterprise-decision-matrix)
- [Top 8 Failure Modes (Quick Triage)](#-top-8-failure-modes-quick-triage)
- [Interactive Mini-Quiz (Test Yourself!)](#-interactive-mini-quiz-test-yourself)
- [10-Line Exam & Interview Cheat Sheet](#-10-line-exam--interview-cheat-sheet)

---

## 📊 Course-to-Repo Readiness Map

You already built **most** of Sections 1 & 2 right here in `terraform-azure-iac`!

| Section | Syllabus Topics | Your Repo Status | Jump To |
| :--- | :--- | :---: | :--- |
| **1. Workspace Admin** | Service Architecture, Tiers, IaC Deploy, Account Admin, Unity Catalog, Estates | 🟢 **Mostly Built** | [Section 1](#section-1-workspace-administration-fundamentals) |
| **2. Cloud Integrations** | Entra ID, SCIM, SP/MI Auth, ADLS/Key Vault, ADF/Fabric, Monitoring/Policy/Cost | 🟢 **Built** *(SCIM theory)* | [Section 2](#section-2-cloud-integrations) |
| **3. Networking & Security** | Managed VNet vs Injection, UDR/Firewall, Private Link, NCC, CMK, Perimeter | 🟡 **Pattern / Theory** | [Section 3](#section-3-networking--security-fundamentals) |

---

## Section 1: Workspace Administration Fundamentals

### 1.1 Service Architecture — Control Plane vs. Compute / Data Plane

![Azure Databricks Service Architecture — Control Plane vs Compute and Data Plane](../images/dbx-01-control-vs-compute-plane.jpg)

> [!TIP]
> **Real-World Analogy:** Think of a **Restaurant**.
> - **Control Plane** = *Front Desk & Order Tablet* (managed by Databricks/Microsoft — UI, scheduler, APIs).
> - **Compute & Data Plane** = *Your Own Kitchen & Pantry* (your Azure subscription — VMs, NAT Gateway, and **your ADLS Gen2**). Your ingredients (data) never leave your pantry!

### 1.2 Workspace Types & Tiers

| Tier | What You Unlock | Verdict |
| :--- | :--- | :--- |
| **Standard** | Basic Spark & notebooks (no Unity Catalog, no RBAC/SCIM, no Private Link) | Skip for new enterprise builds |
| **Premium** *(this repo)* | **Unity Catalog**, RBAC, SCIM, IP Access Lists, Private Link, Cluster Policies, SQL Warehouses | ✅ **Default choice** (`sku = "premium"` in `workloads/data-platform/main.tf`) |
| **Trial** | Temporary Premium evaluation | Quick PoCs only |

> [!WARNING]
> **FinOps Trap (Incident #85):** Even with **zero clusters running**, a default **Managed VNet** `Premium` workspace with **No Public IP (`no_public_ip = true`)** creates a **Standard NAT Gateway + Static Public IP** inside `*-dbw-managed`, billing **~₹1,109/mo** 24/7! *(VNet-injected workspaces use whatever egress you configure.)* Always set `enable_databricks = false` in `prod.tfvars` when idle.

### 1.3 Deploying Workspaces (IaC & Zero-Drift Rules)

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

* **Rule 1:** Never delete resources inside `*-dbw-managed` manually — toggle `enable_databricks = false` and let Terraform destroy the workspace cleanly.
* **Rule 2:** Recreating a workspace generates a **new** `adb-*.azuredatabricks.net` URL. Never hardcode it in `databricks.yml` — `.github/workflows/app-data-platform.yml` resolves `DATABRICKS_HOST` dynamically using built-in `az resource list`/`show`.
* **Rule 3:** Keep `variables.tf` schema-only; put environment toggles in `prod.tfvars` / `dev.tfvars`.

### 1.4 Account Administration on Azure (The 3 Admin Hats)

| Admin Hat | Scope | Think Of It As… |
| :--- | :--- | :--- |
| **Account Admin** | Whole Databricks Account (`accounts.azuredatabricks.net`) | **Building Owner** — creates metastores, syncs Entra ID (SCIM), governs all workspaces |
| **Workspace Admin** | One Workspace | **Office Manager** — cluster policies, local settings, disables PATs |
| **Metastore Admin** | One Unity Catalog Metastore (1 per region) | **Head Librarian** — top-level catalogs, external locations, storage credentials |

### 1.5 Unity Catalog Setup & 1.6 Operating Estates (FinOps + DABs)

* **3-Step Unity Catalog Setup:** Access Connector (Managed Identity) → `Storage Blob Data Contributor` on ADLS Gen2 → Storage Credential → External Location → Catalog/Schema/Object (`catalog.schema.object`).
* **Cluster Guardrails:** Prefer **ephemeral job clusters** over always-on interactive clusters; enforce **15–30 min auto-termination**, **spot workers** (keep driver on-demand), and **single-node jobs** for light CI checks (`Standard_DS3_v2`, `num_workers = 0` in `databricks.yml`).
* **DABs (Databricks Asset Bundles):** Define jobs, notebooks, and target configs in Git (`databricks.yml`) — zero manual Portal clicking!

---

## Section 2: Cloud Integrations

![Identity, Zero-PAT CI/CD and Unity Catalog Governance](../images/dbx-02-unity-catalog-and-oidc.jpg)

### 2.1 Entra ID Native Integration & 2.2 Automatic Identity Management (SCIM)

* **Entra ID SSO:** Zero separate Databricks passwords — inherits MFA and Conditional Access automatically.
* **Account-Level SCIM (Automatic Identity Management):** Syncs Entra ID **users, security groups, and service principals** once at the Account Console instead of per workspace.
* **Golden Rule:** Grant permissions to **Entra ID groups** (`grp-platform-admins`, `grp-data-engineers`), never directly to individual user emails.

### 2.3 Service Principals, Managed Identities & Zero-PAT CI/CD

| Auth Method | Best Used For | Verdict |
| :--- | :--- | :--- |
| **Personal Access Token (PAT)** | Legacy/emergency only | 🔴 Avoid (static secret risk) |
| **Service Principal + OIDC WIF** *(this repo)* | CI/CD (`DABs`), automated pipelines (`DATABRICKS_AUTH_TYPE=azure-cli`) | 🟢 **Gold Standard** (zero secrets!) |
| **Managed Identity (Access Connector)** | Databricks → ADLS Gen2 / Key Vault / Event Hubs | 🟢 **Gold Standard** (zero rotation!) |

### 2.4 Storage (ADLS Gen2) & Key Vault Integration

* **ADLS Gen2 (`sthtdatppcin01`):** `is_hns_enabled = true` (atomic renames + POSIX ACLs), `shared_access_key_enabled = false` (RBAC only!), plus **lifecycle tiering** (Bronze → Cool @ 30 days, expire temp @ 90 days).
* **Key Vault Secret Scopes:** Back Databricks secret scopes with **Azure Key Vault** (`kv-ht-ss-p-cin-01`) so third-party API keys stay redacted (`[REDACTED]`) in notebook output.

### 2.5 Azure Services & 2.6 Monitoring, Policy & Cost

* **Connected Flow (this repo):** `ADF (MI + ls_kv_shared)` → `ADLS Gen2 (bronze / silver / gold)` → **Databricks** (DABs / Delta / MLflow) & **Microsoft Fabric** (zero-copy **OneLake Shortcut**).
* **Monitoring:** Stream Databricks diagnostic logs (Jobs, Clusters, UC, Audit) to **`law-ht-ss-p-cin-01`**.
* **Cost & Policy:** Combine **Azure Policy** (tags/SKU guardrails), **Databricks Cluster Policies**, **System Tables** (`system.billing.usage`), and **`$15/mo` subscription budgets**!

---

## Section 3: Networking & Security Fundamentals

![Databricks Networking — Lab Managed VNet vs Enterprise Prod Zero-Trust with UDR, Firewall, Private Link and Serverless NCC](../images/dbx-03-networking-udr-firewall-privatelink.jpg)

### 3.1 Managed VNet vs. VNet Injection

> [!TIP]
> **Real-World Analogy:**
> - **Managed VNet** = *Rented Furnished Apartment* (fast to move in, Databricks controls the wiring & sticks you with a **~₹1,109/mo NAT Gateway** bill).
> - **VNet Injection** = *Your Own Custom House* (you build 2 delegated subnets — `host` + `container` — peer to Hub, attach NSGs/UDRs/Firewall).

| Feature | Managed VNet *(this repo lab)* | VNet Injection *(Enterprise Prod)* |
| :--- | :--- | :--- |
| Subnets | Auto-created (`workers-vnet`) | **2 delegated subnets** (`host` + `container`) — size well, **cannot resize in place!** |
| Hub-Spoke Peering | No | ✅ Yes |
| Custom Firewall / UDR | No (uses managed `nat-gateway`) | ✅ Yes (`0.0.0.0/0` → Hub Firewall) |

### 3.2 Egress Control with UDRs & Firewalls

Think of **UDR + Firewall** like an **Airport Security Checkpoint** on the way *out* of your network:
1. **UDR (Route Table):** Forces all outbound (`0.0.0.0/0`) traffic from both `host` and `container` subnets to the **Hub Azure Firewall private IP** *(your `platform/hub/main.tf` already reserves `AzureFirewallSubnet` at `$0` idle!)*.
2. **Allowlist only what Databricks needs:** Even with `no_public_ip = true`, worker VMs still initiate *outbound* calls to the Databricks **control plane relay**, **ADLS storage**, **Metastore**, and **artifact registry**. Block those → clusters never start!
3. **Block random internet:** Stops a compromised notebook from exfiltrating data to an attacker's server.

### 3.3 Azure Private Link (Front-End vs. Back-End)

* **Front-End Private Link:** Protects **User Browser / REST API / CI/CD → Workspace UI** (keeps logins off the public internet).
* **Back-End Private Link:** Protects **Cluster VMs → Databricks Control Plane Relay** (stays on Microsoft's private backbone).
* **Browser Auth (Webauth):** Extra private endpoint needed for SSO redirects when public access is completely off.

### 3.4 Serverless Networking with NCCs

> [!IMPORTANT]
> **Exam Favorite!** Classic compute runs inside *your* VNet (so it uses VNet Injection + UDR + Private Endpoints). **Serverless compute** runs in *Databricks' subscription* — so it reaches your firewalled ADLS / SQL privately using an **NCC (Network Connectivity Config)** with **Private Endpoint Rules** (which you approve in Azure!).

### 3.5 Don't Mix These Up: MI vs. PMK vs. CMK

![MI vs PMK vs CMK — Authentication vs Encryption at Rest Cheat Sheet](../images/dbx-04-mi-vs-pmk-vs-cmk.jpg)

> [!TIP]
> **Exam & Interview Line:** *"We use **Managed Identity (MI)** for authentication and **Platform-Managed Keys (PMK)** for encryption at rest in our lab. For regulated BFSI/Healthcare production requiring BYOK, rotation, and key revocation, we enable **CMK** in **Azure Key Vault / Managed HSM** (covering both **Managed Services** in the control plane and **Managed Disks / DBFS** in the compute plane)."*

### 3.6 Perimeter & Compliance

* **IP Access Lists** (Premium tier) — lock UI/API access to corporate VPN/office IPs.
* **Network Security Perimeter (NSP)** — logical exfiltration boundary around PaaS resources.
* **Compliance & Residency** — regional deployment (`centralindia`), audit log retention in Log Analytics (`law-ht-ss-p-cin-01`), DPDP/RBI/HIPAA/SOC 2 readiness, plus optional Enhanced Security & Compliance add-on.

---

## ⚖️ Lab vs. Enterprise Decision Matrix

| Area | Personal Lab (`terraform-azure-iac`) | Enterprise BFSI / Healthcare Prod |
| :--- | :--- | :--- |
| **Workspace SKU** | `premium` (`enable_databricks = false` when idle) | `premium` (always-on, isolated per env) |
| **Identity** | Entra ID + OIDC WIF (zero PATs) | Entra ID + Account-level SCIM groups + OIDC WIF |
| **Storage Auth** | MI + ADLS RBAC (`shared_access_key_enabled = false`) | MI via Unity Catalog Access Connectors + Entra groups |
| **Encryption** | **PMK** (free default) | **CMK** (Key Vault / Managed HSM) |
| **Networking** | Managed VNet (destroyed when idle) | VNet Injection + UDR → Hub Firewall + Private Link |
| **Serverless Access** | Public endpoint w/ RBAC | **NCC** Private Endpoint Rules |
| **Monitoring & FinOps** | `law-ht-ss-p-cin-01` + `$15/mo` budgets + DABs | `law-*` + System Tables + Cluster Policies + Chargeback tags |

---

## 🛠️ Top 8 Failure Modes (Quick Triage)

| # | Symptom | Root Cause | Fast Fix |
| :---: | :--- | :--- | :--- |
| 1 | Surprise **~₹1,109/mo** bill with **0 clusters** | Managed VNet + SCC (`no_public_ip = true`) runs **NAT Gateway + Static PIP** 24/7 in `*-dbw-managed` | Set `enable_databricks = false` in `prod.tfvars` & `terraform apply` |
| 2 | Cluster stuck `Pending` after adding Firewall | UDR/Firewall blocked control plane relay, metastore, or registry | Allowlist regional `AzureDatabricks` / `Storage` Service Tags & FQDNs |
| 3 | `403 AuthorizationPermissionMismatch` on ADLS | Missing `Storage Blob Data Contributor` on Access Connector MI | Assign RBAC + verify HNS Execute ACLs & firewall rules |
| 4 | DABs deploy fails after recreating workspace | Hardcoded old `adb-*.azuredatabricks.net` URL | Omit `workspace.host`; resolve `DATABRICKS_HOST` dynamically in CI |
| 5 | Serverless SQL can't reach firewalled ADLS | Serverless compute lives outside your VNet | Add **NCC** Private Endpoint Rule & approve it on ADLS |
| 6 | Terraform `403` on state lock (`PUT ?comp=lease`) | State subscription (`bootstrap`) is **`Warned` / read-only** | Check live ARM subscription state (`api-version=2022-12-01`) first |
| 7 | `InvalidSubnet` / IP exhaustion on scale-out | Host/container subnets too small or missing delegation | Plan `/24`–`/22` upfront (subnets cannot be resized in place) |
| 8 | Stale user keeps access after leaving team | Direct user-email grants instead of SCIM + Entra groups | Enable Account-level SCIM & assign permissions to **groups** |

---

## 🎮 Interactive Mini-Quiz (Test Yourself!)

<details>
<summary><b>Q1: Why does a completely idle Azure Databricks workspace still bill ~₹1,109/mo?</b></summary>
Because default <b>No Public IP (NPIP)</b> provisions a <b>Standard NAT Gateway + Static Public IP</b> inside the managed RG (<code>*-dbw-managed</code>), which bills 24/7 even with zero clusters running.
</details>

<details>
<summary><b>Q2: Your Serverless SQL Warehouse needs to read a firewalled ADLS Gen2 privately. Do you use VNet Injection?</b></summary>
<b>No!</b> Serverless compute runs in Databricks' subscription. Use an <b>NCC (Network Connectivity Config)</b> with a <b>Private Endpoint Rule</b> and approve the connection on the ADLS account.
</details>

<details>
<summary><b>Q3: You tell an interviewer "We skip CMK and stick with MI." What's the tiny correction?</b></summary>
<b>MI (Managed Identity)</b> handles <i>authentication</i> (no passwords/PATs). The opposite of <b>CMK</b> for <i>encryption at rest</i> is <b>PMK (Platform-Managed Keys)</b>!
</details>

<details>
<summary><b>Q4: Which Private Link protects cluster VMs talking to the Databricks control plane relay?</b></summary>
<b>Back-End Private Link</b>. (<b>Front-End Private Link</b> protects user browsers and REST API calls to the workspace UI.)
</details>

<details>
<summary><b>Q5: What 3 things break if you block ALL outbound traffic from a VNet-injected workspace?</b></summary>
Clusters fail to start because worker VMs still need outbound reachability to the <b>Databricks control plane relay</b>, <b>ADLS / workspace root storage</b>, and <b>Metastore / Artifact Registry</b>.
</details>

---

## 🏆 10-Line Exam & Interview Cheat Sheet

1. **Control plane** = Databricks/Microsoft; **Compute plane** = your Azure sub (classic) or NCC (serverless). Data stays in **your ADLS Gen2**.
2. **Premium tier** unlocks **Unity Catalog**, SCIM, RBAC, IP Access Lists, and Private Link.
3. **Unity Catalog** = `catalog.schema.object` + **Access Connector (MI)** → Storage Credential → External Location.
4. **CI/CD Auth** = **Entra ID OIDC WIF** (`DATABRICKS_AUTH_TYPE=azure-cli`) + **DABs** — zero PATs!
5. **Account-level SCIM** syncs once across all workspaces — always grant access to **Entra groups**, never individuals.
6. **Managed VNet** = auto `workers-vnet` + billable `nat-gateway`; **VNet Injection** = **2 delegated subnets** (`host` + `container`) in your spoke.
7. **Egress Control** = VNet Injection + **UDR (`0.0.0.0/0` → Firewall IP)** + allowlisted Databricks/Storage FQDNs.
8. **Private Link** = **Front-end** (user→UI) & **Back-end** (cluster→control plane relay).
9. **Serverless** = **NCC** (Network Connectivity Config) to reach Private Link / firewalled storage.
10. **MI** = auth ("who am I?"); **PMK** = Microsoft encryption at rest; **CMK** = your Key Vault / Managed HSM key (BYOK for regulated prod).
