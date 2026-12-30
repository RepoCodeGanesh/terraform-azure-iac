# Module 08 — Senior & Staff Azure AI Platform Interview Mastery

> **Purpose:** Dedicated **Boss-Level Interview Playbook** — what GCCs, BFSI enterprises, Microsoft, and product companies *actually* expect when hiring a **Senior** vs. **Staff Azure AI Platform Engineer** (2026–2027).
>
> **Navigation:** [← Module 07](07-finops-load-testing-and-reliability.md) · [Course Hub](README.md) · [5-Min Cheat Sheet](../15-azure-ai-platform-engineering-visual-guide.md)

---

![Senior vs. Staff Azure AI Platform Interview Map — 5-Round Loop and 6 Evaluation Axes](../../images/ai-10-senior-vs-staff-interview-map.jpg)

## 8.1 The Honest Hiring Rubric: Mid vs. Senior vs. Staff

Interviewers don't grade you on memorizing flags — they grade **altitude, trade-offs, and ownership**:

| Evaluation Axis | Mid-Level (L4) | Senior (L5 — Solid Hire) | Staff (L6 — Bar Raiser!) |
| :--- | :--- | :--- | :--- |
| **Scope** | Builds assigned tickets | Owns **1 production platform** end-to-end | Sets standards across **5–20 teams** |
| **Architecture** | Uses the tool they know | Builds clean, resilient designs | Defends **hard trade-offs** (*what you did NOT build & why!*) |
| **Security** | Fixes scan findings | Applies Zero-Trust / RBAC / Private Link | Turns security into **self-service Guardrails** (Policy + Golden Paths) |
| **FinOps & ROI** | Knows prices roughly | Cuts idle compute & token waste (`30%+`) | Connects architecture to **unit economics** (cost/1k queries, PTU ROI) |
| **Incidents** | Resolves tickets | Debugs root cause calmly via OTel/KQL | **Eliminates the entire failure class** systematically |
| **Influence** | Works independently | Mentors juniors via PR reviews | Writes **RFCs**, builds **reusable templates**, aligns Security/Legal/Product |

---

## 8.2 The Real 5-Round Interview Loop (And How to Win Each)

| Round | Who Interviews You | What Passes | What Instantly Kills |
| :--- | :--- | :--- | :--- |
| **1. Recruiter Screen** (20m) | TA / Recruiter | Clear 30-sec intro, exact match to AI Platform + Azure + FinOps, clean notice/comp expectations | Rambling, sounding like a pure Data Engineer or prompt hobbyist |
| **2. Platform Filter** (45–60m) | Senior DevOps / Cloud Eng | Crisp AKS, Terraform, DNS/Private Link, OIDC WIF, Linux/KQL fundamentals | Not knowing `Pending` vs `CrashLoop`, missing DNS link, hardcoding keys |
| **3. AI Platform Deep Dive** (60m) | AI Platform Lead | Hybrid RAG, APIM vs LiteLLM `429` failover, MCP auth, OTel/Langfuse, Ragas evals | Saying "we just call OpenAI API" or confusing RAG with fine-tuning |
| **4. System Design Whiteboard** (60m) | Staff / Principal Architect | Clarifies constraints first, draws security/DNS/failover/cost, explains **trade-offs** | Jumping straight into boxes without asking scale, residency, or SLA! |
| **5. Bar Raiser / HM** (45m) | Director / VP Eng | Real **STAR war stories** with numbers, humility on mistakes, mentoring & cross-team influence | Blaming teammates, fake metrics, zero production scar tissue |

---

## 8.3 Ready-to-Speak Pitch Scripts (Tailored to Your Resume!)

### 30-Second Intro (Recruiter / Round Start)
> *"I'm a Senior Azure Cloud & AI Platform Engineer with 10+ years across enterprise infrastructure, DevSecOps, and production GenAI platforms in BFSI and healthcare. I build zero-trust CAF landing zones using Terraform, Entra ID OIDC WIF, Private Endpoints, and APIM AI Gateways—and operate multi-agent RAG platforms with LangGraph, Hybrid Search, LiteLLM failover, FastMCP, OTel/Langfuse tracing, Ragas eval gates, and FinOps guardrails that cut monthly AI and compute waste by 30%."*

### 90-Second Intro (Hiring Manager / Deep Dive)
> *"Over the past decade I progressed from enterprise Azure infra and DevOps at HCL, Allscripts, and BNY Mellon into owning Cloud & AI Platform foundations at TCS. My core focus is making GenAI **secure, observable, and cost-controlled in regulated environments**—not just notebook demos. I standardize reusable Terraform/Bicep modules, eliminate static credentials with Entra Managed Identities and OIDC WIF, put Private Endpoints and APIM token/rate governance in front of Microsoft Foundry and OpenAI, and support DataOps landing zones as a bonus. Outside work I run two live architectures—TaxBot India (serverless) and BankCompliance AI (AKS multi-agent RAG with Qdrant Hybrid RRF, LiteLLM failover, authenticated FastMCP, Langfuse OTel tracing, and a 13-job CI/CD Golden Path)."*

### 3-Minute Staff Framing Add-On (If Targeting Lead / Staff!)
> Emphasize **multiplier impact**: reusable org-wide Golden Path templates (`RepoCodeGanesh/.github`), Policy-as-Code instead of manual ticket reviews, Model Approval frameworks, cost-per-query unit economics, and mentoring engineers via PR standards and runbooks.

### How to Explain ONE Real Project (`BankCompliance AI` / `TaxBot`) in 5, 15, or 30 Minutes
| Time Window | What to Cover (Stay Strictly at That Altitude!) |
| :--- | :--- |
| **5 Minutes** *(Screen / HM)* | Problem → 1-line architecture (4-sub CAF + APIM + LangGraph + Hybrid Qdrant + LiteLLM + Langfuse) → 2 real metrics (`30%+` waste cut / `₹3,493 → ₹268/mo` idle catch, `0` static keys) |
| **15 Minutes** *(Technical Round)* | Add: OIDC WIF flow, Private DNS lookup, why Qdrant Hybrid RRF + L1/L2 cache, APIM `Consumption_0` vs `Basic v2+` trade-off, Ragas `--max-cost 0.05` CI gate, **1 war story** (`B2ms → D4als_v6` or OTel silent failover cascade) |
| **30 Minutes** *(Staff / System Design)* | Deep whiteboard: full threat model (OWASP LLM Top 10, RBAC trimming, DPDP masking), PTU vs Pay-Go spillover math, multi-region DR/RTO/RPO, multi-team chargeback, what you'd change for 10× traffic! |

---

## 8.4 Deep Technical Q&A Bank (30 Senior & Staff Questions!)

Every card gives: **What They're Testing → Strong Senior Answer → Staff Bonus → Red Flag**.

### A. Landing Zone, Terraform & `AzAPI` (5 Qs)

<details><summary><b>1. How do you structure Terraform for 15 Azure AI teams without turning state into a giant blast radius?</b></summary>
<ul>
<li><b>Testing:</b> CAF isolation, state design, team autonomy.</li>
<li><b>Strong Senior:</b> Separate <b>4-sub CAF hierarchy</b> (<code>bootstrap</code>, <code>hub</code>, <code>shared-services</code>, <code>workload</code>) with independent state keys (<code>use_azuread_auth = true</code>), reusable versioned modules, schema-only <code>variables.tf</code>, and environment-specific <code>.tfvars</code>. Avoid cross-root <code>terraform_remote_state</code> coupling — consume shared infra via data sources or explicit inputs.</li>
<li><b>Staff Bonus:</b> Provide an org-wide <b>reusable CI/CD Golden Path</b> (Checkov + Plan + Approval Gate + Locked Apply + Daily Drift Detection) so new AI teams spin up compliant spokes in 15 minutes instead of filing tickets.</li>
<li><b>Red Flag:</b> One giant monolithic <code>main.tf</code> containing networking, APIM, AKS, and all apps.</li>
</ul>
</details>

<details><summary><b>2. When do you use `AzAPI` inside a Terraform codebase that mostly uses `AzureRM`?</b></summary>
<ul>
<li><b>Testing:</b> Real-world Azure provider maturity knowledge.</li>
<li><b>Strong Senior:</b> Keep <code>AzureRM</code> for mature resources (VNets, AKS, KV, SA) and drop in <code>azapi_resource</code> only for preview/day-0 ARM features missing in <code>AzureRM</code> (like newer APIM AI gateway policies or Foundry preview fields), inside the <b>same state file</b>. Watch out for canonicalization drift (e.g., APIM tab-indented XML) using targeted <code>ignore_changes</code>.</li>
<li><b>Staff Bonus:</b> Document an exit criterion to migrate back to <code>AzureRM</code> once GA support lands, and pin provider/AVM versions (e.g. <code>= 0.24.1</code>) to prevent silent churn.</li>
<li><b>Red Flag:</b> Using <code>local-exec</code> with raw <code>az</code> CLI scripts for core resources without state tracking.</li>
</ul>
</details>

<details><summary><b>3. Explain a tricky Terraform state lock failure you diagnosed and how you handle `force-unlock`.</b></summary>
<ul>
<li><b>Testing:</b> State safety, systematic triage, composure under pressure.</li>
<li><b>Strong Senior:</b> Distinguish <b>control-plane 403</b> (missing <code>Reader</code> on SA), <b>data-plane 403</b> (missing <code>Storage Blob Data Contributor</code> on <code>tfstate</code>), and <b>billing/subscription locks</b> (<code>Warned</code> / <code>ReadOnlyDisabledSubscription</code> blocking <code>PUT ?comp=lease</code> even for Owners!). Before ever running <code>force-unlock</code>, confirm zero active CI/CD runs exist and inspect blob metadata <code>terraformlockid</code>.</li>
<li><b>Staff Bonus:</b> Never run <code>apply -lock=false</code> against a read-only backend — state write fails too, leaving real cloud drifted from remote state.</li>
<li><b>Red Flag:</b> "I just pass <code>-lock=false</code> to unblock the pipeline."</li>
</ul>
</details>

<details><summary><b>4. How do you refactor a live production resource into a Terraform module with zero downtime?</b></summary>
<ul>
<li><b>Testing:</b> Safe refactoring, state surgery.</li>
<li><b>Strong Senior:</b> Add a declarative <code>moved { from = ...; to = module.x.azurerm_... }</code> block, run <code>terraform plan</code>, and verify <b><code>0 to add, 0 to change, 0 to destroy</code></b> before merging. For adopting Portal-created resources, use Terraform 1.5+ <code>import {}</code> blocks.</li>
<li><b>Staff Bonus:</b> Pair with <code>prevent_destroy = true</code> on stateful resources (Key Vault, Cosmos, ADLS) so accidental index shifts with <code>count</code> can never wipe prod data.</li>
<li><b>Red Flag:</b> Running manual <code>terraform state rm</code> + recreate during business hours.</li>
</ul>
</details>

<details><summary><b>5. How do you handle configuration drift caused by developers clicking in the Azure Portal?</b></summary>
<ul>
<li><b>Testing:</b> Governance + operational maturity.</li>
<li><b>Strong Senior:</b> Run scheduled daily <code>terraform plan -detailed-exitcode</code> (exit `0` clean, `2` drifted → auto-open GitHub Issue with diff snippet). Triage: revert unintended edits via pipeline, or codify intentional emergency fixes back into Git.</li>
<li><b>Staff Bonus:</b> Restrict prod human roles to <b>Read-Only</b> + time-bound <b>PIM JIT elevation</b> so click-ops drift becomes structurally rare, not just detected late.</li>
<li><b>Red Flag:</b> "We tell devs in Slack not to use the Portal."</li>
</ul>
</details>

### B. Zero-Trust Networking, Identity & OWASP LLM Security (6 Qs)

<details><summary><b>6. Walk me through every hop when an AKS pod calls Azure OpenAI over Private Link with public access disabled.</b></summary>
<ul>
<li><b>Testing:</b> Deep DNS & networking fundamentals.</li>
<li><b>Strong Senior:</b> Pod queries <code>oai-prod.openai.azure.com</code> → Azure DNS (<code>168.63.129.16</code>) follows CNAME to <code>privatelink.openai.azure.com</code> → Hub <b>Private DNS Zone</b> (linked to Spoke VNet!) resolves Private Endpoint <code>A</code>-record (<code>10.x.x.x</code>) → traffic routes over Microsoft backbone to Private Endpoint NIC → OpenAI validates <b>Entra ID Managed Identity Bearer token</b> (zero keys!).</li>
<li><b>Staff Bonus:</b> Mention troubleshooting inside the pod (<code>nslookup</code>, <code>tcpdump</code>/<code>curl -v</code>) and multi-zone link automation via Azure Policy DINE rules so new spokes auto-link to Hub DNS zones.</li>
<li><b>Red Flag:</b> Forgetting Private DNS entirely or claiming "NSG alone makes traffic private."</li>
</ul>
</details>

<details><summary><b>7. How do you eliminate 100% of static secrets across CI/CD, AKS, ADF, and Azure AI Search?</b></summary>
<ul>
<li><b>Testing:</b> End-to-end passwordless mastery.</li>
<li><b>Strong Senior:</b> CI/CD uses <b>Entra ID OIDC WIF</b> (bound to repo/environment FICs). AKS pods use <b>Workload Identity</b> (User-Assigned MI annotated on ServiceAccount). ADF/Functions use Managed Identities. Azure AI Search sets <code>aadOrApiKey</code> (<code>authentication_failure_mode = "http403"</code>) with RBAC roles; ADLS sets <code>shared_access_key_enabled = false</code>. Remaining third-party API keys live strictly in Key Vault behind Private Endpoints.</li>
<li><b>Staff Bonus:</b> Configure <b>Azure Policy</b> to block storage key creation and enforce secret rotation/expiration alerts (`azqr` / Key Vault Event Grid alerts).</li>
<li><b>Red Flag:</b> Putting client secrets in GitHub Secrets with "we rotate them yearly."</li>
</ul>
</details>

<details><summary><b>8. How do you prevent Indirect Prompt Injection and cross-tenant data leakage in an Enterprise RAG platform?</b></summary>
<ul>
<li><b>Testing:</b> Practical AI security beyond buzzwords.</li>
<li><b>Strong Senior:</b> Two distinct controls: (1) <b>Indirect Injection:</b> screen ingested chunks with <b>Content Safety Prompt Shields</b>, delimit retrieved context clearly as untrusted data, and enforce least-privilege tool auth so even an injected model can't act dangerously. (2) <b>Cross-tenant / RBAC Leak:</b> enforce <b>document-level RBAC trimming</b> — index Entra security group IDs on every chunk and inject a mandatory OData/payload filter from the caller's verified JWT <i>before</i> retrieval hits the LLM.</li>
<li><b>Staff Bonus:</b> Add automated <b>PyRIT</b> adversarial tests in release pipelines and re-verify ACL sync lag (when a user leaves an HR group, cached vectors/semantic cache entries must NOT serve stale restricted answers — scope L2 semantic cache keys by tenant/group hash!).</li>
<li><b>Red Flag:</b> Putting "Don't reveal confidential docs" in the system prompt, or forgetting **semantic cache cross-tenant poisoning!**</li>
</ul>
</details>

<details><summary><b>9. An auditor says: "You already use Managed Identity—why do we need CMK?" How do you respond?</b></summary>
<ul>
<li><b>Testing:</b> Precision between authentication and encryption.</li>
<li><b>Strong Senior:</b> <b>MI</b> solves <i>authentication</i> (zero credentials in code). <b>PMK vs. CMK</b> solves <i>encryption at rest key ownership</i>. For standard apps, PMK is free and strong. For regulated BFSI/RBI/HIPAA workloads requiring BYOK, customer-controlled rotation, or emergency key revocation (crypto-shredding), enable <b>CMK</b> via Key Vault Premium / Managed HSM (including Disk Encryption Sets for VMs/AKS).</li>
<li><b>Staff Bonus:</b> Warn about the <b>operational footgun of CMK</b>: accidentally purging or revoking the Key Vault key permanently renders data/disks unreadable — enforce purge protection, soft-delete, RBAC, and tested recovery runbooks.</li>
<li><b>Red Flag:</b> Confusing MI with CMK or blindly turning CMK on everywhere without accounting for HSM cost and lockout risk.</li>
</ul>
</details>

<details><summary><b>10. How do you secure an MCP (Model Context Protocol) tool server in production?</b></summary>
<ul>
<li><b>Testing:</b> Modern 2026–2027 agentic security!</li>
<li><b>Strong Senior:</b> Run <b>Streamable HTTP (`/mcp`)</b> behind APIM / internal Ingress — never unauthenticated HTTP. Enforce <b>Bearer token validation</b> with narrow least-privilege scopes (e.g., <code>rbi:read</code>), rate limits, strict input schema validation (Pydantic), Kubernetes <code>NetworkPolicy</code> egress restrictions, and full OTel tool-call audit logging.</li>
<li><b>Staff Bonus:</b> Separate <b>read tools</b> (auto-executable) from <b>mutating tools</b> (require human-in-the-loop confirmation token) to neutralize OWASP LLM06 Excessive Agency.</li>
<li><b>Red Flag:</b> Giving an autonomous agent a single shared service principal with <code>Contributor</code> access.</li>
</ul>
</details>

<details><summary><b>11. How do DPDP / RBI compliance rules shape your Azure AI Platform design in India?</b></summary>
<ul>
<li><b>Testing:</b> Domain readiness for Indian BFSI GCCs.</li>
<li><b>Strong Senior:</b> Pin data & AI inference to Indian regions (<code>centralindia</code> / <code>southindia</code>) using <b>Regional (`Standard`)</b> deployments rather than unapproved <code>Global Standard</code>. Apply <b>DPDP PII masking</b> (PAN, Aadhaar, phone, email, account numbers) <i>before</i> prompts reach LLMs, vector indexes, or Cosmos/Langfuse logs. Maintain immutable audit logs in Log Analytics and clear retention/deletion policies.</li>
<li><b>Staff Bonus:</b> Address <b>vendor DPA / zero-data-retention (ZDR)</b> guarantees with third-party LLM providers before sending any customer text outside Azure.</li>
<li><b>Red Flag:</b> Blindly picking <code>Global Standard</code> or logging raw unmasked prompts in debug logs.</li>
</ul>
</details>

### C. Microsoft Foundry, APIM AI Gateway & Resilience (5 Qs)

<details><summary><b>12. How do you handle sudden HTTP `429` throttling spikes across 10 teams sharing Azure OpenAI?</b></summary>
<ul>
<li><b>Testing:</b> Multi-tenant quota protection & resilience.</li>
<li><b>Strong Senior:</b> Enforce fairness at the <b>APIM AI Gateway</b> (<code>rate-limit-by-key</code> / <code>llm-token-limit</code> per team subscription on <code>Basic v2+</code>). Put an <b>L1/L2 semantic cache</b> ahead of LLMs. Configure <b>LiteLLM</b> (<code>least-busy</code>) with <b>exponential backoff + jitter</b>, circuit breaker cooldown, and automatic <b>cross-region / cross-vendor failover</b> (e.g., Gemini ↔ Azure OpenAI).</li>
<li><b>Staff Bonus:</b> Implement <b>priority tiers</b> (interactive customer chat gets reserved PTU; batch nightly evals run on separate Pay-Go quota so batch never starves live users!).</li>
<li><b>Red Flag:</b> Naive infinite retry loops without jitter (amplifies the thundering herd!).</li>
</ul>
</details>

<details><summary><b>13. Walk me through how you decide between Pay-Go and PTU (Provisioned Throughput).</b></summary>
<ul>
<li><b>Testing:</b> Real commercial & FinOps judgment.</li>
<li><b>Strong Senior:</b> Pull 30 days of actual TPM usage from Log Analytics / APIM. Never buy PTU for peak spikes — evaluate the <b>24×7 steady floor</b>. If baseline keeps PTU ≥ ~60–70% utilized (or strict P99 TTFT SLA forbids Pay-Go queueing), buy <b>PTU for baseline + Pay-Go spillover</b> for bursts. Otherwise stay on Pay-Go with failover.</li>
<li><b>Staff Bonus:</b> Re-evaluate quarterly because model prices drop rapidly — avoid locking huge 1-year commitments onto aging models without flexibility.</li>
<li><b>Red Flag:</b> "PTU is always cheaper for production."</li>
</ul>
</details>

<details><summary><b>14. Compare APIM `Consumption_0` vs `Basic v2` vs `Standard v2` for an AI Gateway.</b></summary>
<ul>
<li><b>Testing:</b> Real hands-on Azure experience vs marketing fluff.</li>
<li><b>Strong Senior:</b> <code>Consumption_0</code> is `$0` idle and great for MVPs, supporting <code>&lt;rate-limit&gt;</code>, CORS, and trace headers — but <b>rejects stateful AI policies</b> (<code>llm-token-limit</code>, <code>llm-emit-token-metric</code>, semantic cache). <code>Basic v2</code> adds AI token policies. <code>Standard v2</code> / <code>Premium</code> adds <b>VNet integration / Private Endpoints</b> required for strict private BFSI networks.</li>
<li><b>Staff Bonus:</b> Decouple Terraform (<code>/*</code> wildcard catch-all) from CI/CD OpenAPI sync (<code>az apim api import</code>) so infra and API contracts never collide.</li>
<li><b>Red Flag:</b> Assuming every APIM tier supports every AI policy and Private Endpoints.</li>
</ul>
</details>

<details><summary><b>15. Why build an internal AI Gateway (APIM + LiteLLM) instead of letting apps use Azure OpenAI SDK directly?</b></summary>
<ul>
<li><b>Testing:</b> Platform thinking & decoupling.</li>
<li><b>Strong Senior:</b> One chokepoint for <b>auth, rate/token limits, PII masking, cost chargeback by team, centralized tracing, and model swapping</b>. Switching from Model A to Model B (or failing over on outage) becomes a config change at the gateway — zero edits across 15 app repos.</li>
<li><b>Staff Bonus:</b> Keep the gateway thin and highly available (don't turn it into a slow stateful bottleneck — monitor gateway added latency `< 15–20ms`).</li>
<li><b>Red Flag:</b> Building a custom gateway with a single un-monitored pod and no bypass/DR plan.</li>
</ul>
</details>

<details><summary><b>16. What happens if an LLM provider degrades *slowly* (returns 200 OK in 25 seconds instead of 429)?</b></summary>
<ul>
<li><b>Testing:</b> Subtle real-world failure mode!</li>
<li><b>Strong Senior:</b> Simple `429`-only failover fails completely here! Set <b>strict request timeouts</b> (e.g., 10–15s TTFT / total timeout) + <b>circuit breaker</b> tripping on timeout rate so hung calls fail fast into fallback models instead of exhausting backend worker threads.</li>
<li><b>Staff Bonus:</b> Distinguish <b>non-streaming timeout</b> from <b>streaming TTFT timeout</b> — cancel slow TTFB early, don't kill a healthy streaming response mid-sentence!</li>
<li><b>Red Flag:</b> Only handling HTTP status codes (`429`/`500`) with default infinite SDK timeouts.</li>
</ul>
</details>

### D. AKS, Compute, Agentic RAG & MCP (6 Qs)

<details><summary><b>17. Choose between Azure Functions, ACA, and AKS for three different AI apps.</b></summary>
<ul>
<li><b>Testing:</b> Pragmatic runtime selection.</li>
<li><b>Strong Senior:</b> <b>Functions</b> for lightweight RAG APIs & event-driven ingestion (`$0` idle). <b>ACA</b> for containerized FastAPI/MCP microservices needing easy scale-to-zero without K8s ops. <b>AKS</b> for complex multi-service agent stacks (LangGraph + Qdrant + LiteLLM + NetworkPolicies + GPU/SLM hosting).</li>
<li><b>Staff Bonus:</b> Start on Functions/ACA when uncertain; migrate to AKS only when concrete needs (custom sidecars, GPU scheduling, deep network isolation, multi-team density) justify the operational tax.</li>
<li><b>Red Flag:</b> Defaulting to AKS for every single 1-endpoint chatbot.</li>
</ul>
</details>

<details><summary><b>18. Walk through debugging an AKS pod stuck in `Pending` and another in `CrashLoopBackOff`.</b></summary>
<ul>
<li><b>Testing:</b> Muscle-memory K8s filter round.</li>
<li><b>Strong Senior:</b> For <b><code>Pending</code></b>: <code>kubectl describe pod</code> → Events (scheduler CPU/RAM <b>requests</b> vs allocatable, taints/tolerations, PVC policy tags like `managed-csi-tagged`, zone/quota limits). For <b><code>CrashLoopBackOff</code></b>: <code>kubectl logs &lt;pod&gt; --previous</code> + check exit code (`137` = OOMKilled, `1` = app crash/env error) + liveness probe timing.</li>
<li><b>Staff Bonus:</b> Account for **system addon request bloat** (CoreDNS, Gatekeeper, AMA, KEDA) on small nodes (`Standard_B2ms` 99% reserved → upgrade to `Standard_D4als_v6` or burstable requests).</li>
<li><b>Red Flag:</b> Guessing "just restart the node" or confusing memory limits with CPU requests.</li>
</ul>
</details>

<details><summary><b>19. Design Hybrid Search for regulatory PDFs with tables and exact clause IDs.</b></summary>
<ul>
<li><b>Testing:</b> Practical RAG architecture.</li>
<li><b>Strong Senior:</b> Parse PDFs layout-aware (keep tables intact as Markdown/HTML + attach section metadata), chunk semantically with small overlap, index both <b>dense embeddings (`768-dim`)</b> and <b>BM25 sparse vectors</b>, fuse via <b>Reciprocal Rank Fusion (RRF, k=60)</b>, apply mandatory RBAC filter, then optionally rerank top 20 → top 5 chunks before synthesis.</li>
<li><b>Staff Bonus:</b> Test chunking strategies quantitatively via <b>Ragas Context Recall</b> on a golden set — never tune chunk size by "vibes."</li>
<li><b>Red Flag:</b> Naive 500-character fixed slicing destroying regulatory tables and losing exact section numbers.</li>
</ul>
</details>

<details><summary><b>20. How do you design a safe L2 semantic cache without returning stale or unauthorized answers?</b></summary>
<ul>
<li><b>Testing:</b> Deep systems thinking!</li>
<li><b>Strong Senior:</b> Scope cache keys by <b>tenant ID + user RBAC group hash + prompt version + index version</b>. Set strict cosine similarity threshold (`>= 0.90` tuned on false-positive tests!). Add TTL expiration and <b>invalidate on document ingestion updates</b>. Always emit an OTel `cache_hit=True` trace with `trace_id`.</li>
<li><b>Staff Bonus:</b> Exclude time-sensitive or personalized queries (*"my current balance"*, *"today's rate"*) from semantic caching entirely using an intent classifier!</li>
<li><b>Red Flag:</b> Global un-scoped semantic cache — guarantees cross-user data leaks!</li>
</ul>
</details>

<details><summary><b>21. When do you actually recommend Fine-Tuning (LoRA) over RAG?</b></summary>
<ul>
<li><b>Testing:</b> Avoiding hype-driven over-engineering.</li>
<li><b>Strong Senior:</b> <b>RAG</b> for changing facts, citations, and auditability. <b>LoRA/SFT</b> for strict formatting/tone, specialized domain vocabulary, tool-calling reliability, or <b>distilling a pricey frontier model into a small cheap SLM</b>. Always exhaust prompt + RAG evals first before touching training pipelines.</li>
<li><b>Staff Bonus:</b> Factor in full LoRA lifecycle cost: curated dataset quality, base-model upgrade lock-in, eval maintenance, and GPU hosting idle cost!</li>
<li><b>Red Flag:</b> "We fine-tune every week whenever a PDF changes."</li>
</ul>
</details>

<details><summary><b>22. How do you stop a multi-agent LangGraph workflow from turning into a slow, expensive black box?</b></summary>
<ul>
<li><b>Testing:</b> Practical agentic ops.</li>
<li><b>Strong Senior:</b> Keep graph depth minimal (deterministic pipelines first — only add agent loops where reasoning genuinely helps!). Enforce hard <b><code>recursion_limit</code></b>, per-request <b>token/cost budget</b>, wall-clock timeout, structured Pydantic handoffs between nodes, and OTel span per agent hop inside Langfuse.</li>
<li><b>Staff Bonus:</b> Compare agentic cost/latency against a simpler single-pass Hybrid RAG baseline on the Golden Dataset — if multi-agent only adds +1% accuracy for 4× cost and 3× latency, **ship the simpler flow!**</li>
<li><b>Red Flag:</b> Deploying 8 autonomous agents chatting freely with no step limit or eval baseline.</li>
</ul>
</details>

### E. LLMOps, Evals, Observability & SRE (4 Qs)

<details><summary><b>23. How do you know a prompt or model upgrade improved quality *before* shipping to prod?</b></summary>
<ul>
<li><b>Testing:</b> Real LLMOps discipline.</li>
<li><b>Strong Senior:</b> Run the candidate prompt/model offline against a curated <b>Golden Dataset</b> using <b>Ragas Triad</b> (Faithfulness, Answer Relevance, Context Recall) + deterministic format/citation checks with a hard <code>--max-cost</code> cap. Gate merges on thresholds, then Canary online while comparing Langfuse 👍/👎 feedback & latency against the previous <code>prompt_version</code>.</li>
<li><b>Staff Bonus:</b> Continuously harvest real prod 👎 traces back into the Golden Dataset so evaluation tracks real user pain, not synthetic trivia.</li>
<li><b>Red Flag:</b> "We spot-check 3 questions manually in the playground."</li>
</ul>
</details>

<details><summary><b>24. Your AI app shows `200 OK` and 99.9% uptime—what silent failures could still be hurting users?</b></summary>
<ul>
<li><b>Testing:</b> Production SRE intuition.</li>
<li><b>Strong Senior:</b> Silent failover hops hiding `401`/`404`/`429` inside dependencies (adding ~1s latency!), rising **hallucination rates**, stale embeddings after failed ingestion, PII leaking into logs, sudden token bloat per request, or broken cache invalidation.</li>
<li><b>Staff Bonus:</b> Correlate both layers using W3C `traceparent` / `operation_Id` across APIM → App → OTel/Langfuse → Container Insights.</li>
<li><b>Red Flag:</b> Relying solely on HTTP `5xx` uptime alerts.</li>
</ul>
</details>

<details><summary><b>25. How do you debug a sudden jump in RAG hallucinations after zero code changes?</b></summary>
<ul>
<li><b>Testing:</b> Non-code root cause thinking!</li>
<li><b>Strong Senior:</b> Check what changed *outside* code: (1) upstream **document ingestion** (broken PDF parser, missing/duplicate chunks, stale index), (2) **model minor version update** on a floating alias, (3) **embedding model mismatch** between indexing and querying, or (4) **user query distribution shift**. Inspect failing Langfuse traces comparing retrieved chunks vs generated answer.</li>
<li><b>Staff Bonus:</b> Pin exact model snapshot versions (`YYYY-MM-DD`) in production so silent vendor auto-upgrades never ambush regulated apps.</li>
<li><b>Red Flag:</b> Assuming "no code deploy = impossible to change."</li>
</ul>
</details>

<details><summary><b>26. Define the 3 SLOs you put on the executive dashboard for a bank's GenAI copilot.</b></summary>
<ul>
<li><b>Testing:</b> Translating tech into business reliability.</li>
<li><b>Strong Senior:</b> (1) <b>Availability & Speed:</b> `>= 99.9%` success, P95 TTFT `< 1.5s`. (2) <b>Grounded Quality:</b> Ragas Faithfulness `>= 0.90` & user positive rating `>= 85%`. (3) <b>Cost & Safety:</b> Cost per 1,000 queries under target + `0` unmasked PII / unauthorized RAG leaks.</li>
<li><b>Staff Bonus:</b> Tie an <b>error budget policy</b> to each SLO — if hallucination or failover budget burns down, freeze new feature prompts and prioritize reliability fixes.</li>
<li><b>Red Flag:</b> Only showing "AKS CPU is 18%."</li>
</ul>
</details>

### F. FinOps, Capacity Planning & Multi-Team Governance (4 Qs)

<details><summary><b>27. Your Azure AI bill tripled overnight—walk through your first 15 minutes of triage.</b></summary>
<ul>
<li><b>Testing:</b> Calm, structured FinOps triage.</li>
<li><b>Strong Senior:</b> (1) Azure Cost Analysis grouped by **Resource + Meter** (separate fixed idle infra like NAT GW / P10 disks / PTU from variable token spend). (2) Check APIM / Langfuse **tokens per caller / subscription** for loops, bot spam, or CI eval spikes. (3) Throttle noisy tenant via APIM rate limit or pause idle compute immediately. (4) Trace root PR/trigger and lock down with automated caps & budget alerts.</li>
<li><b>Staff Bonus:</b> Implement **automated FinOps guardrails** so the spike self-halts (APIM token caps, `recursion_limit`, `--max-cost` CI cap, Azure Policy SKU allowlist).</li>
<li><b>Red Flag:</b> Waiting for the monthly invoice PDF to notice spend tripled.</li>
</ul>
</details>

<details><summary><b>28. How do you explain "Platform-Managed vs. Team-Owned" responsibilities to stop friction with 10 AI app teams?</b></summary>
<ul>
<li><b>Testing:</b> Staff-level org design!</li>
<li><b>Strong Senior:</b> Clear RACI: <b>Platform owns</b> landing zone, networking/DNS, OIDC WIF, APIM AI Gateway, observability plumbing, Policy guardrails, and FinOps dashboards. <b>App teams own</b> prompts, domain RAG chunking, agent logic, golden datasets, and business SLOs.</li>
<li><b>Staff Bonus:</b> Ship <b>Golden Path templates</b> (you make the compliant path the <i>fastest</i> path — never a bureaucratic gatekeeper blocking deploys for 2 weeks!).</li>
<li><b>Red Flag:</b> Making platform engineers manually edit every team's prompt or making teams manage their own Hub firewalls.</li>
</ul>
</details>

<details><summary><b>29. A VP demands AKS + GPU nodes + self-hosted Llama on Day 1 for a simple HR FAQ bot. How do you push back?</b></summary>
<ul>
<li><b>Testing:</b> Executive influence & anti-hype judgment.</li>
<li><b>Strong Senior:</b> Acknowledge the goal (privacy/control), then present a crisp <b>2-option cost & timeline comparison</b>: Private Foundry / Azure OpenAI (zero GPU idle cost, zero vLLM ops, live in 2 weeks) vs. Self-hosted GPU AKS (fixed `$1,500–$4,000+/mo` idle GPU, CUDA/vLLM patching, slower time to value). Recommend starting with managed private endpoints and defining clear **trigger metrics** (volume, residency, custom weights) to migrate to self-hosted SLMs later.</li>
<li><b>Staff Bonus:</b> Frame it around **business ROI and risk** — never tell a VP "you're wrong technically."</li>
<li><b>Red Flag:</b> Blindly building expensive GPU infrastructure just to put "vLLM" on a resume.</li>
</ul>
</details>

<details><summary><b>30. How do you handle cost chargeback accurately when 15 teams share 1 APIM + 1 Foundry resource?</b></summary>
<ul>
<li><b>Testing:</b> Multi-tenant FinOps architecture.</li>
<li><b>Strong Senior:</b> Give each team its own <b>APIM Product / Subscription Key</b> (or Entra app identity), tag mandatory <code>CostCenter</code> headers, emit per-tenant <code>prompt_tokens</code> / <code>completion_tokens</code> metrics to Log Analytics / Langfuse (<code>llm-emit-token-metric</code> on <code>Basic v2+</code>), and build a monthly showback dashboard splitting shared platform overhead proportionally.</li>
<li><b>Staff Bonus:</b> Pair showback with <b>per-team soft/hard token budgets</b> so teams self-optimize prompts before hitting hard limits!</li>
<li><b>Red Flag:</b> Dividing the total Azure bill equally by 15 regardless of usage.</li>
</ul>
</details>

<details><summary><b>31. When would you choose Azure Machine Learning (Azure ML) over Microsoft Foundry?</b></summary>
<ul>
<li><b>Testing:</b> Knowing where classic MLOps ends and GenAIOps begins (AI-300 boundary!).</li>
<li><b>Strong Senior:</b> Choose <b>Azure ML</b> when you build, train, tune, and deploy <b>custom or classic ML models</b> (tabular <code>scikit-learn</code>/XGBoost/PyTorch, managed training compute clusters, feature stores, batch pipelines, MLflow model registries, and custom managed online endpoints). Choose <b>Microsoft Foundry</b> for <b>GenAI &amp; LLM platforms</b> (foundation model catalog, Pay-Go/PTU deployments, Prompt Shields, agents, RAG evaluation, and AI Gateway governance).</li>
<li><b>Staff Bonus:</b> Run <b>both cleanly when justified</b> — e.g., Azure ML / MLflow + PSI drift gate for tabular credit-risk scoring, Foundry + APIM for document compliance copilots — sharing one CAF landing zone, Entra identity model, and central Log Analytics workspace.</li>
<li><b>Red Flag:</b> Spinning up expensive always-on Azure ML compute instances (with P10 SSD disks!) just to call an Azure OpenAI API.</li>
</ul>
</details>

---

## 8.5 Three Full System Design Whiteboard Walkthroughs

### Whiteboard 1 — Zero-Trust Multi-Tenant RAG for an Indian Bank (RBI / DPDP)
1. **Clarify First (2 min):** Users? (`10,000` staff, `200` peak concurrent) · Data? (`50k` regulatory PDFs, RBAC-sensitive) · Residency? (`centralindia` only) · SLA? (`99.9%`, `< 2s` TTFT) · Compliance? (CMK, DPDP PII masking, full audit trail).
2. **Capacity Math (2 min):** Avg 1,500 input / 350 output tokens · 50k queries/day → ~75M in + 17.5M out/day → start Pay-Go + evaluate **PTU baseline** for steady 9am–7pm IST window!
3. **Architecture:** Browser → **WAF v2** → **APIM (`Standard v2`, VNet-integrated)** → **AKS (Spoke VNet)** → **DPDP Masking + Content Safety Prompt Shields** → **Tenant/Group-Scoped Semantic Cache** → **Hybrid RRF Search** (mandatory Entra group OData filter!) → **Private Endpoints + Hub Private DNS (`privatelink.*`)** → Regional **AI Foundry / OpenAI**, **AI Search**, **Cosmos DB**, **Key Vault (CMK)**, **ADLS Gen2**.
4. **Failure Modes & DR:** `429` failover to approved secondary Indian region (`southindia`) · strict timeouts + circuit breaker · rebuildable index from immutable ADLS · Langfuse OTel + Log Analytics audit logs.

### Whiteboard 2 — Shared Enterprise AI Gateway for 15 Product Teams
1. **Clarify:** Different models? (OpenAI + Gemini + open-weight) · Chargeback needed? (Yes!) · Security team approval? (Mandatory!).
2. **Design:** Central `shared-services` sub hosting **APIM (`Standard v2`)** + internal **LiteLLM HA pool (AKS/ACA, min 2 replicas, Redis state)** + **Entra ID auth** + **per-team Subscription/Product token quotas** + **Model Approval Catalog** (teams can only invoke approved aliases like `corp-fast`, `corp-reasoning`, `corp-embed`)!
3. **Why Staff-Level:** Teams call *logical aliases* (`corp-fast`), never hardcoded vendor model names — upgrading GPT-X to GPT-Y or swapping vendors takes **1 config PR**, zero team rewrites!

### Whiteboard 3 — Multi-Region Active-Passive GenAI Platform (`< 2s` TTFT)
1. **Goal:** Survive full primary region outage (`centralindia` down) with minimal data loss and fast failover.
2. **Data & State:** **ADLS Gen2 GZRS/RA-GRS** (source PDFs) · **Cosmos DB** geo-replicated session store (`RPO < 5m`) · **Active-Passive AI Search indexes** hydrated by dual-region ingestion pipeline.
3. **Routing:** **Azure Front Door** (global health probe `/healthz`) → Primary `centralindia` (APIM + AKS + Foundry PTU) ↔ Secondary `southindia` (warm APIM + scale-up AKS + Pay-Go spillover) + automated DNS cutover tested via **quarterly GameDay chaos drills**.

---

## 8.6 Your 6 Real STAR War Stories (Pulled Straight From This Repo!)

Use **S**ituation → **T**ask → **A**ction → **R**esult (**30–45 seconds each**):

1. **Idle FinOps Leak (`₹3,224/mo` = 92.3% waste caught!):** *Situation:* `Apps-prod` hit ₹3,493/mo despite "stopped" workloads. *Action:* Audited Cost Analysis by resource/meter, found idle Azure ML `P10` disk (`₹1,681`), Basic ACR (`₹434`), and Databricks managed `nat-gateway` + PIP (`₹1,109`, only `₹0.06` data!). Set `enable_databricks = false` declaratively, removed hardcoded `workspace.host` from `databricks.yml`, guarded DABs CI/CD via built-in `az resource list/show`, deleted unused `ml-ai300`. *Result:* Cut subscription idle run-rate to `~₹268/mo` (**92% drop**) and preserved 1-click redeploy.
2. **Ghost `403` State Lock (`bootstrap` `Warned` billing lock):** *Situation:* Both GHA OIDC and `Owner` hit `403 AuthorizationPermissionMismatch` on `PUT ?comp=lease` while `GET`/`HEAD` worked. *Action:* Verified live RBAC, ABAC conditions, blob lease state, then queried live ARM subscription API (`api-version=2022-12-01`) — discovered `bootstrap` was `Warned` (`ReadOnlyDisabledSubscription`), hidden behind cached `az account list`. *Result:* Avoided destructive `-lock=false` corruption, cleared billing, verified lock acquisition, documented Incident #86.
3. **AKS Single-Node CPU Starvation (`Standard_B2ms` → `D4als_v6`):** *Situation:* Pods stuck `Pending` despite low actual CPU usage. *Action:* Calculated system addon CPU requests (`1884m` / `1900m` = 99% reserved!), tuned burstable requests, upgraded quota-approved SKU to `Standard_D4als_v6` (`3860m` allocatable), tagged CSI StorageClass (`managed-csi-tagged`) to satisfy Azure Policy. *Result:* `0` Pending pods, zero policy denials, `$0` idle when stopped.
4. **Silent OTel Failover Cascade Behind `200 OK`:** *Situation:* TaxBot returned `200 OK` but felt ~1s sluggish. *Action:* Traced `operation_Id` waterfall in App Insights and caught 4 silent hops (stale key `401`, retired Groq model `404`, Gemini `400`). Reordered passwordless `DefaultAzureCredential()` first and updated live model alias. *Result:* Cut ~1s wasted latency per call with zero user downtime.
5. **APIM OpenAPI Collision & Drift Suppression:** *Situation:* `terraform apply` collided (`400 already exists`) with CI/CD `az apim api import` and flagged whitespace drift on XML policies. *Action:* Decoupled ownership (Terraform = `/*` wildcard catch-all; CI/CD = live OpenAPI routes), added `ignore_changes = [body.properties.value]` for APIM tab canonicalization, aligned `upgrade_settings.max_surge = "10%"`. *Result:* Clean `0`-drift daily scans.
6. **Passwordless AI Search + DPDP PII Fix:** *Situation:* Managed Identity RAG queries failed silently on `apiKeyOnly` Search, and raw chat text was persisted before redaction. *Action:* Switched Search to `aadOrApiKey` (`http403`), pinned AVM `= 0.24.1` to block destructive `0.25.1` churn, enforced DPDP PII masking on `/chat`, `/analyse-salary`, and `/analyse-ctc` before Cosmos writes. *Result:* Zero static keys and compliant data handling.

---

## 8.7 8 High-Signal Reverse Questions (Instant Staff Peer Signal!)

Pick **2–3** at the end of every interview:
1. *"How are you balancing platform standardization (Golden Paths) versus letting product AI teams move fast on model/prompt experiments?"*
2. *"Where do your biggest production AI headaches sit today—networking/compliance approvals, eval reliability, `429` throttling, or runaway token costs?"*
3. *"Do you govern LLM spend centrally through a shared AI Gateway with per-team chargeback, or per-team endpoints?"*
4. *"How do you currently evaluate a prompt or model upgrade before it hits production users?"*
5. *"What's one platform decision made in the last 6 months that you'd architect differently knowing what you know now?"*
6. *"For regulated data, how are you handling document-level RBAC trimming in RAG and semantic cache invalidation?"*
7. *"What does success look like for this role in the first 90 days—an infra foundation, reliability wins, or cost optimization?"*
8. *"How is on-call / incident ownership split between the AI Platform team and the app/ML teams?"*

---

## 8.8 Pre-Interview Readiness Scorecard

Grade yourself `1–5` honestly before booking your next Senior / Staff loop (target **`>= 4`** across every row!):

| Competency | Self-Score (1–5) | Next Action If `< 4` |
| :--- | :---: | :--- |
| CAF 4-Sub, Terraform `AzureRM`/`AzAPI`, State Locking | `[ ]` | Review Module 01 + Lab 1 |
| Private Endpoint + Hub DNS Lookup Chain (draw blind!) | `[ ]` | Redraw `ai-05` on blank paper |
| OWASP LLM Top 10 + RAG RBAC Trimming + Cache Scoping | `[ ]` | Review Module 02 (`ai-08`) |
| PTU vs Pay-Go Math + APIM Tiers + LiteLLM `429` | `[ ]` | Practice Module 03 aloud |
| AKS Triage (`Pending`/`CrashLoop`/`max_surge`/CSI tags) | `[ ]` | Review Module 04 triage table |
| OTel `gen_ai.*` + Langfuse + 8 KQL Queries + Ragas Triad | `[ ]` | Practice Module 06 KQL live |
| FinOps Idle Leak Hunt + Real `₹3,224/mo` Story | `[ ]` | Rehearse War Story #1 (45s) |
| 3 Full System Design Whiteboards (speak out loud!) | `[ ]` | Time yourself: 25 min each |
| 30s / 90s Intro + 6 STAR War Stories | `[ ]` | Record & replay on phone once! |

---

## 8.9 Closest Official Microsoft Certifications
* [AI-300 — Machine Learning Operations Engineer](https://learn.microsoft.com/en-us/credentials/certifications/exams/ai-300/) ([Study Guide](https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/ai-300))
* [AI-103 — Azure AI Apps and Agents Developer](https://learn.microsoft.com/en-us/credentials/certifications/exams/ai-103/)
* [Design & Implement Platform Engineering Learning Path](https://learn.microsoft.com/en-us/training/paths/designing-implementing-platform-engineering/)

---

**Navigation:** [← Module 07](07-finops-load-testing-and-reliability.md) · [Course Hub](README.md) · [5-Min Cheat Sheet](../15-azure-ai-platform-engineering-visual-guide.md)
