# Module 02 — Identity, Zero-Trust Networking & AI Security

> **Exam Weight:** `20%` *(Highest-weighted pillar!)* | **Reading Time:** `~55 min` | **Level:** Complete Foundation → Senior / Staff | **Format:** What Is It → Types → When to Use → How It Works → Lab → Quiz
>
> **Navigation:** [← Module 01](01-landing-zone-and-iac.md) · [Course Hub](README.md) · [Next: Module 03 →](03-foundry-and-ai-gateway.md)

### Learning Objectives
By the end of this module, you will be able to:
1. Explain **what authentication & authorization are** and compare **all 5 Azure AI auth types** (Keys, SP Secret, OIDC WIF, System MI, User MI).
2. Explain **what Private Endpoints & Private DNS are**, trace every packet hop, and distinguish **all 5 Azure network control types** (NSG, ASG, UDR, Firewall, WAF v2, APIM).
3. Explain **all 3 encryption-at-rest types** (**PMK**, **CMK**, **Double Encryption / Managed HSM**) and why **MI ≠ CMK**.
4. Identify and defend against **all OWASP Top 10 for LLMs**, including **guardrail types** and **document-level RBAC trimming**.

---

![Zero-Trust Bank RAG — Private Endpoint and Hub Private DNS Flow](../../images/ai-05-zero-trust-private-dns-flow.jpg)

## 2.1 Authentication & Identity in Azure AI

### What is it?
* **Authentication (AuthN)** answers: *"Who are you?"* (proving identity via token, certificate, or key).
* **Authorization (AuthZ)** answers: *"What are you allowed to touch?"* (Azure RBAC roles like `Storage Blob Data Contributor`, `Search Index Data Reader`).

### Types of Authentication (Least Safe → Best Practice)
| Auth Type | What It Is | Secret to Store? | When to Use |
| :--- | :--- | :---: | :--- |
| **1. Access Keys / API Keys / PATs** | Long-lived static password string (e.g., Storage key, OpenAI key, Databricks PAT) | ✅ Yes (high leak risk!) | Legacy/emergency only — **disable in prod** (`shared_access_key_enabled = false`) |
| **2. Service Principal + Client Secret** | App Registration identity using a manually rotated password | ✅ Yes (expires/leaks) | Older CI/CD tools without OIDC support |
| **3. Service Principal + OIDC WIF** *(This Repo CI/CD)* | CI/CD exchanges a short-lived signed JWT with Entra ID via a **Federated Identity Credential (FIC)** | ❌ **Zero secrets!** | **GitHub Actions & Azure DevOps pipelines** |
| **4. System-Assigned Managed Identity** | Auto-created Entra ID tied 1-to-1 to one Azure resource (deleted with it) | ❌ **Zero secrets!** | Single standalone service (e.g., ADF `adf-ht-datp-p-cin-01`) |
| **5. User-Assigned Managed Identity** | Standalone Entra ID resource shared across multiple resources / survives rebuilds | ❌ **Zero secrets!** | **AKS Workload Identity**, multi-replica apps, blue-green slots |

### How OIDC WIF Works Step-by-Step
```text
GitHub Actions Runner                       Microsoft Entra ID                    Azure Resource
  | 1. Requests short-lived OIDC JWT                |                                    |
  | ----------------------------------------------> |                                    |
  |    Matches FIC: repo + environment              |                                    |
  | 2. Issues short-lived Azure AD access token     |                                    |
  | <---------------------------------------------- |                                    |
  | 3. Calls ARM / Storage / AKS / Databricks       |                                    |
  | -----------------------------------------------------------------------------------> |
```

### Types of Access Control Models in Azure
* **Azure RBAC (Recommended):** Modern role assignments (`Reader`, `Key Vault Secrets User`, `Cognitive Services OpenAI User`). Supports least privilege, PIM JIT, and auditing.
* **Legacy Access Policies (Key Vault only):** Old vault-level checkbox permissions — lacks granular per-secret scope and modern RBAC features.
* **POSIX ACLs (ADLS Gen2 HNS):** Folder/file-level Unix-style `rwx` permissions used *alongside* Azure RBAC when teams need per-directory isolation inside one container.

---

## 2.2 Private Networking & Zero-Trust Controls

### What Is a Private Endpoint (and Private Link)?
A **Private Endpoint** puts a **private network card (NIC)** with a `10.x.x.x` IP address from your VNet directly onto a PaaS service (OpenAI, AI Search, Key Vault, ADLS, Cosmos DB). Combined with `public_network_access_enabled = false`, **nobody on the public internet can even reach the service**.

### Types of Network Controls in Azure (Don't Confuse Them!)
| Control Type | What It Is | OSI Layer | What Problem It Solves |
| :--- | :--- | :---: | :--- |
| **NSG (Network Security Group)** | Simple stateful firewall attached to a Subnet or NIC | **L4** (IP/Port) | Allow `TCP 443` from APIM subnet to AKS subnet; deny everything else |
| **ASG (Application Security Group)** | Logical label grouping NICs (no IP hardcoding!) | **L4** | Write rule *"Allow `asg-web` → `asg-db` on `5432`"* instead of managing IP lists |
| **UDR (User-Defined Route Table)** | Custom routing rules overriding Azure defaults | **L3** (Routing) | Force outbound `0.0.0.0/0` through Hub Azure Firewall (`10.0.0.4`) |
| **Azure Firewall** | Managed stateful cloud firewall (FQDN & Service Tag rules) | **L4 / L7** | Egress allowlisting — block compromised pods/notebooks from exfiltrating data |
| **App Gateway WAF v2** | Edge web application firewall + TLS + load balancer | **L7** (HTTP) | Stop SQLi, XSS, OWASP CRS web attacks, and bots *before* hitting APIM |
| **APIM AI Gateway** | API/LLM policy proxy & routing hub | **L7** (API/LLM) | Rate/token caps, JWT validation, trace IDs, CORS, multi-backend failover |

### How Private DNS Works (Step-by-Step Packet Flow)
```text
1. Pod calls:    https://oai-prod.openai.azure.com
2. Azure DNS:    Returns CNAME -> oai-prod.privatelink.openai.azure.com
3. Hub DNS Zone: privatelink.openai.azure.com (VNet-linked to Spoke!)
4. DNS Answer:   10.42.1.15  (Private IP — NOT public IP!)
5. Traffic:      Flows over Microsoft private backbone -> OpenAI Private Endpoint NIC
```

### Must-Know Private DNS Zones
| Service | Private DNS Zone |
| :--- | :--- |
| Key Vault | `privatelink.vaultcore.azure.net` |
| OpenAI / Foundry | `privatelink.openai.azure.com` · `privatelink.cognitiveservices.azure.com` · `privatelink.services.ai.azure.com` |
| AI Search | `privatelink.search.windows.net` |
| ADLS Gen2 (DFS / Blob) | `privatelink.dfs.core.windows.net` · `privatelink.blob.core.windows.net` |
| Cosmos DB | `privatelink.documents.azure.com` |
| ACR | `privatelink.azurecr.io` |

---

## 2.3 Encryption at Rest & In Transit

### What Is Encryption (and the 2 Places It Applies)?
* **Encryption in Transit:** Protects data *moving across the wire* using **TLS 1.2 / 1.3** (always enforce `min_tls_version = "TLS1_2"`).
* **Encryption at Rest:** Protects data *sitting on disks/databases* if hardware is ever stolen or compromised.

### Types of Encryption at Rest Keys
| Type | Who Manages the Key? | Extra Cost? | When to Use |
| :--- | :--- | :---: | :--- |
| **PMK (Platform-Managed Keys)** | Microsoft (automatic rotation) | **Free** | Labs, MVPs, standard internal enterprise apps |
| **CMK (Customer-Managed Keys / BYOK)** | **You** — stored in **Azure Key Vault Premium** or **Managed HSM** (via Disk Encryption Sets for VMs/AKS) | Paid (KV/HSM ops) | **Regulated BFSI / Healthcare / RBI** requiring customer rotation & revocation (crypto-shredding) |
| **Infrastructure (Double) Encryption** | **2 layers** — PMK *plus* CMK/separate hardware key | Higher | Extreme defense/government compliance only |

> **Remember:** **MI (Managed Identity)** = *authentication* ("Who am I?"). **PMK vs. CMK** = *encryption at rest* ("Whose key locks the data?"). Never mix them up!

---

## 2.4 AI Security, Guardrails & OWASP Top 10 for LLMs

![OWASP LLM Top 5 — Attack vs. Azure Defense](../../images/ai-08-owasp-llm-defense-shield.jpg)

### What Are AI Guardrails (and the 3 Types)?
**AI Guardrails** are automated safety checks wrapping your LLM so dangerous, off-topic, or leaky text is blocked *before* causing harm:
1. **Input Guardrails** — Run *before* the LLM: **DPDP PII masking**, **Azure AI Content Safety Prompt Shields** (injection/jailbreaks), **off-topic centroid sieve** (`< 3ms`).
2. **Retrieval / Tool Guardrails** — Run *during* RAG/agents: **Document-level RBAC trimming**, chunk injection screening, scoped **MCP Bearer tokens** (`rbi:read`), `recursion_limit`.
3. **Output Guardrails** — Run *after* the LLM: toxicity/hate filters, **groundedness/citation checks**, strict JSON schema validation (Pydantic), XSS-safe React rendering.

### All 10 OWASP LLM Risks (What It Is → Real Attack → Azure Defense)
| # | Risk Type | What It Is / Example Attack | Azure Defense |
| :---: | :--- | :--- | :--- |
| **01** | **Prompt Injection** | Direct (*"ignore rules"*) or **Indirect** (hidden malicious text in PDF) | Content Safety **Prompt Shields**, chunk screening, delimiter separation |
| **02** | **Sensitive Info Disclosure** | User enters PAN/Aadhaar/phone; bot repeats or logs it raw | **DPDP PII masking** *before* LLM & DB persistence (TaxBot Incident #83!) |
| **03** | **Supply Chain** | Compromised PyPI package or tampered container image | Version pinning, **Trivy** scan, **SHA-256 attestation**, private ACR |
| **04** | **Data / Model Poisoning** | Fake policy PDF slipped into RAG ingestion bucket | RBAC-locked ingestion container, approval workflow, regression evals |
| **05** | **Improper Output Handling** | LLM outputs `<script>` tag rendered unsafely in browser | React auto-escaping, Pydantic schema check, parameterized SQL |
| **06** | **Excessive Agency** | Over-privileged agent deletes prod DB via MCP tool | Narrow scopes (`rbi:read`), rate limits, **human-in-the-loop** for writes |
| **07** | **System Prompt Leakage** | Roleplay tricks bot into dumping internal rules | Never store secrets in prompts; enforce auth in backend code |
| **08** | **Vector / Embedding Weaknesses** | Intern retrieves CEO/HR docs indexed into shared vector DB | **Document-level Entra group RBAC trimming** + tenant-scoped cache! |
| **09** | **Misinformation** | Confidently invents fake penalty or circular | Hybrid RRF + citations + Auditor agent + **Ragas Faithfulness** gate |
| **10** | **Unbounded Consumption** | Bot spam / infinite agent loop drains budget overnight | APIM rate/token caps, LangGraph `recursion_limit`, semantic cache |

### Real Code Pattern: Document-Level RBAC Trimming
```python
def search_authorized_chunks(query: str, user_entra_groups: list[str], top_k: int = 5):
    # Filter INSIDE the vector DB query — unauthorized chunks NEVER reach the LLM!
    group_filter = " or ".join(
        f"allowed_groups/any(g: g eq '{gid}')" for gid in user_entra_groups
    )
    return search_client.search(
        search_text=query,
        filter=f"({group_filter})",
        top=top_k,
    )
```

---

## 2.5 Spot the Production Bug!

> [!WARNING]
> **Scenario:** A team sets `public_network_access_enabled = false` on Azure AI Search, creates a Private Endpoint, and adds `"Never show HR salary docs to non-HR users"` to the system prompt. **Name the 2 failures waiting to happen!**
>
> <details>
> <summary><b>Reveal Answer</b></summary>
> <ol>
>   <li><b>Networking failure:</b> Without linking <code>privatelink.search.windows.net</code> Private DNS Zone to the Spoke VNet, the app resolves the public IP and gets blocked.</li>
>   <li><b>Security breach:</b> Prompts are NOT security boundaries — any user can jailbreak the bot to reveal HR data already loaded in the context window. Filter chunks using <b>verified Entra ID groups</b> inside the Search query!</li>
> </ol>
> </details>

---

## 2.6 Hands-On Lab 2 — Zero-Trust Security Audit (`$0` Cost)

1. **Inspect auth/network flags across Terraform workloads:**
   ```powershell
   Select-String -Path "workloads\**\*.tf" -Pattern "shared_access_key_enabled|public_network_access_enabled|local_authentication_enabled"
   ```
2. **Verify Azure AI Search passwordless RBAC config (`aadOrApiKey`):**
   ```powershell
   Select-String -Path "workloads\tax-advisor\*.tf","modules\search_service\*.tf" -Pattern "local_authentication_enabled|authentication_failure_mode"
   ```
3. **List Federated Identity Credentials on `app-prod`:**
   ```powershell
   az ad app federated-credential list --id "99ab7987-3989-46c3-bae9-92279be16608" --query "[].{name:name,subject:subject}" -o table
   ```

### Part B — Practical Build Deliverable (Hands-On)
* **Deliverable:** Document and test a **Zero-Trust Threat Checklist** for one workload: verify (1) zero static keys in code/env, (2) Private DNS zone names match every PaaS backend, (3) DPDP PII masking runs *before* DB/LLM calls, and (4) vector search filter accepts verified Entra group IDs.
* **Acceptance Criteria:** Unit test proves a fake PAN/Aadhaar string is masked *before* persistence; unit test proves an unauthorized group ID returns `0` chunks from the filter helper.
* **Estimated Cost & Cleanup:** `$0.00` (local tests + read-only `az` checks).

### Official Microsoft Learn References
* [Azure Private Link & Private DNS Integration](https://learn.microsoft.com/en-us/azure/private-link/private-endpoint-dns)
* [Azure AI Content Safety & Prompt Shields](https://learn.microsoft.com/en-us/azure/ai-services/content-safety/concepts/jailbreak-detection)
* [OWASP Top 10 for LLM Applications](https://genai.owasp.org/)

---

## 2.7 Knowledge Check (10 Questions)

<details><summary><b>Q1. What is the difference between Authentication and Authorization?</b></summary>
<b>Answer:</b> <b>Authentication (AuthN)</b> proves <i>who you are</i> (OIDC token, Managed Identity). <b>Authorization (AuthZ)</b> decides <i>what you can do</i> (Azure RBAC role assignments).
</details>
<details><summary><b>Q2. Compare System-Assigned vs User-Assigned Managed Identity.</b></summary>
<b>Answer:</b> System-Assigned lives and dies with 1 resource. User-Assigned is a standalone resource that survives rebuilds and can be shared across multiple replicas (ideal for AKS Workload Identity).
</details>
<details><summary><b>Q3. What is the difference between an NSG, ASG, UDR, and Azure Firewall?</b></summary>
<b>Answer:</b> <b>NSG</b> = L4 allow/deny IP/port rules. <b>ASG</b> = logical group label used inside NSG rules. <b>UDR</b> = custom L3 route table (`0.0.0.0/0 → Firewall`). <b>Firewall</b> = L4/L7 FQDN/Service Tag egress inspector.
</details>
<details><summary><b>Q4. Why is `privatelink.openai.azure.com` needed when using a Private Endpoint for Azure OpenAI?</b></summary>
<b>Answer:</b> Overrides public DNS resolution inside the linked VNet so `oai-prod.openai.azure.com` returns the Private Endpoint's `10.x.x.x` IP instead of a public IP.
</details>
<details><summary><b>Q5. What are the 3 types of encryption-at-rest key ownership in Azure?</b></summary>
<b>Answer:</b> <b>PMK</b> (Microsoft-managed, free default), <b>CMK</b> (Customer-Managed Keys in Key Vault / Managed HSM), and <b>Double / Infrastructure Encryption</b> (both layers together).
</details>
<details><summary><b>Q6. Name the 3 types of AI Guardrails by execution stage.</b></summary>
<b>Answer:</b> <b>Input</b> (PII masking, Prompt Shields, centroid sieve), <b>Retrieval/Tool</b> (RBAC trimming, chunk scan, scoped MCP auth), and <b>Output</b> (groundedness, schema check, XSS protection).
</details>
<details><summary><b>Q7. What makes Indirect Prompt Injection different from Direct Prompt Injection?</b></summary>
<b>Answer:</b> Direct comes from the user typing malicious text. <b>Indirect</b> hides attacker instructions inside retrieved documents, emails, or web pages ingested by RAG.
</details>
<details><summary><b>Q8. What happens if Azure AI Search stays on `apiKeyOnly` while your app uses `DefaultAzureCredential()`?</b></summary>
<b>Answer:</b> Search rejects Entra ID Bearer tokens with `403` even if RBAC roles exist — set `aadOrApiKey` (`authentication_failure_mode = "http403"`).
</details>
<details><summary><b>Q9. Why must your L2 semantic cache key include a tenant/group hash?</b></summary>
<b>Answer:</b> Prevents <b>cross-tenant cache leakage</b> where an authorized user caches an answer and an unauthorized user receives it on a similar query!
</details>
<details><summary><b>Q10. Which OWASP LLM risk occurs when an AI agent holds admin permissions to delete prod tables?</b></summary>
<b>Answer:</b> <b>LLM06 — Excessive Agency</b>. Defend with least-privilege scoped tokens (`rbi:read`), rate limits, and human approval for mutating actions.
</details>

---

**Navigation:** [← Module 01](01-landing-zone-and-iac.md) · [Course Hub](README.md) · [Next: Module 03 — Microsoft Foundry & AI Gateway →](03-foundry-and-ai-gateway.md)
