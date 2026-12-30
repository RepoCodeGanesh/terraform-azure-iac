# Azure AI Platform Engineer — The Complete Visual Playbook (7 Modules · 100%)

> [!NOTE]
> **Quick-Read Edition (5-Minute Night-Before-Interview Cheat Sheet)!**
>
> Want the **full MS-Learn-depth 8-module course** (real Terraform/`AzAPI`/APIM XML/KQL code, 10 infographics, 7 hands-on labs, 70 explained quiz Qs, **3 full whiteboards**, and **30 deep Senior/Staff interview Q&As**)? Open **[ai-platform-course/README.md](ai-platform-course/README.md)**!
>
> Every module below follows the same **anti-boring 5-part card**: **Visual Graphic / Table → Real-World Analogy → Live Repo Hook → Trade-Off + 20-Sec Spoken Answer → Click-to-Reveal Quiz / War Story**.

---

## 🗺️ Course Blueprint (100% — Zero Gaps)

| Module | Weight | Theme | Visual Asset | Jump |
| :---: | :---: | :--- | :--- | :---: |
| **1** | **15%** | CAF AI Landing Zone & IaC (`AzureRM` + `AzAPI` + Bicep) | `ai-01` | [Go](#module-1--caf-ai-landing-zone--iac-15) |
| **2** | **20%** | Identity, Zero-Trust Networking & AI Security (OWASP LLM Top 10) | `ai-05` | [Go](#module-2--identity-zero-trust-networking--ai-security-20) |
| **3** | **15%** | Microsoft Foundry & AI Gateway (`PTU`, `APIM`, `LiteLLM`) | Table + Flow | [Go](#module-3--microsoft-foundry--ai-gateway-15) |
| **4** | **15%** | AI Compute & Agentic / RAG Workloads (`Functions`, `ACA`, `AKS`, `MCP`) | `ai-02` + `ai-04` | [Go](#module-4--ai-compute--agentic--rag-workloads-15) |
| **5** | **10%** | Governance & Zero-Secret CI/CD (`Policy`, `Model Approval`, `DevSecOps`) | Stage Matrix | [Go](#module-5--governance--zero-secret-cicd-10) |
| **6** | **15%** | LLMOps, Evals & 2-Layer Observability (`KQL`, `OTel`, `Langfuse`, `Ragas`) | `ai-03` | [Go](#module-6--llmops-evals--2-layer-observability-15) |
| **7** | **10%** | FinOps, Load Testing, Bank RAG Whiteboard & 15 Mock Q&As | Case Study + Quiz | [Go](#module-7--finops-load-testing-whiteboard--final-boss-mock-interview-10) |

---

## Module 1 — CAF AI Landing Zone & IaC (15%)

> **Analogy — City Zoning & Blueprints:** You wouldn't build a bank, a power station, and a food stall inside one un-zoned plot. Subscriptions are your **city zones** (`bootstrap`, `hub`, `shared-services`, `apps-prod`), and Terraform/Bicep are the **version-controlled blueprints**.

![Enterprise Azure AI Landing Zone — 4-Subscription CAF Isolation and OIDC WIF](../images/ai-01-caf-4-sub-landing-zone.jpg)

### What Senior Interviewers Actually Test
| Concept | Why It Matters | Quick Rule of Thumb |
| :--- | :--- | :--- |
| **4-Sub CAF Isolation** | Limits blast radius, separates billing & RBAC | State/secrets (`bootstrap`) · Routing/DNS (`hub`) · APIM/LAW/KV (`shared-services`) · Workloads (`apps-prod`) |
| **`AzureRM` vs `AzAPI` vs `Bicep`** | New AI features ship in ARM REST before `AzureRM` adds them | Use **`AzureRM`** for stable core · **`AzAPI`** for brand-new preview AI APIs (e.g., APIM AI policies) · **`Bicep`** for Azure-native teams |
| **Remote State & Locking** | Prevents two pipelines from corrupting prod state | Blob backend + `use_azuread_auth = true` + `Reader` on SA + `Storage Blob Data Contributor` on `tfstate` |
| **`count` vs `for_each`** | Wrong choice destroys & recreates prod resources! | `count` for on/off toggles (`enable_databricks ? 1 : 0`) · `for_each` for named collections (list inserts won't shift indexes) |
| **`moved` & Drift Detection** | Safe refactors + catches Portal click-ops | Use `moved {}` instead of destroy/recreate; schedule daily `terraform plan -detailed-exitcode` |

> **Your 20-Second Spoken Answer:** *"I split Azure into 4 CAF subscriptions—Bootstrap, Hub, Shared Services, and Apps—all deployed with zero-secret Entra ID OIDC WIF. Terraform roots stay independent with remote blob locking, schema-only `variables.tf`, and daily drift scans. When AzureRM lags new AI APIs like APIM policies, I bridge cleanly with `AzAPI`."*

<details>
<summary><b>🔥 Repo War Story #1: Every Identity Hit `403 AuthorizationPermissionMismatch` on Terraform State Lock!</b></summary>
<p>Even <code>Owner</code> and <code>Data Plane Owner</code> got <code>403</code> on <code>PUT ...?comp=lease</code> against <code>sthtbootpcin01</code>, while <code>GET</code> and <code>HEAD</code> worked fine! Root cause wasn't RBAC at all — the <b><code>bootstrap</code> subscription had flipped to <code>Warned</code> (<code>ReadOnlyDisabledSubscription</code>)</b> due to billing! Lesson: always check live ARM subscription state (<code>api-version=2022-12-01</code>) before chasing ghost IAM issues.</p>
</details>

---

## Module 2 — Identity, Zero-Trust Networking & AI Security (20%)

> **Analogy — Bank Vault + Airport Security:** **Managed Identity** is your employee badge (no sticky-note passwords). **Private Endpoint + Private DNS** is an underground armored tunnel. **Content Safety + Guardrails** is the airport X-ray checking every prompt on the way in *and* every answer on the way out.

![Zero-Trust Bank RAG — Private Endpoint and Hub Private DNS Flow](../images/ai-05-zero-trust-private-dns-flow.jpg)

### The #1 Networking Filter Question: How Private Endpoint DNS Works
1. App calls `https://oai-prod.openai.azure.com`.
2. Hub **Private DNS Zone** (`privatelink.openai.azure.com`, linked to the Spoke VNet) overrides public DNS and returns **`10.42.x.x`**.
3. Traffic stays **100% on the Microsoft backbone** — never touches the public internet!
4. *(Classic failure: works in Portal, fails in app → forgot to link the Private DNS Zone to the Spoke VNet!)*

### Quick Comparison: Who Does What?
| Service | Layer | Stops / Handles |
| :--- | :---: | :--- |
| **App Gateway WAF v2** | L7 Edge | OWASP SQLi/XSS, bots, TLS termination at the perimeter |
| **APIM AI Gateway** | L7 API / LLM | Token rate limits, subscription keys, trace IDs, multi-backend routing |
| **NSG** | L4 Subnet/NIC | Stateless-style IP/port allow/deny rules (`443`, `5432`) |
| **UDR + Azure Firewall** | L3/L4/L7 Egress | Forces `0.0.0.0/0` outbound to inspect FQDNs & block exfiltration |

### Encryption vs. Authentication (Never Mix These Up!)
* **Managed Identity (MI) / OIDC WIF** = **Authentication** (*"Who am I?"* — zero keys, zero PATs).
* **PMK (Platform-Managed Keys)** = **Encryption at rest** managed free by Microsoft (Lab / standard apps).
* **CMK (Customer-Managed Keys)** = **Encryption at rest** in **your Key Vault / Managed HSM** (Regulated BFSI / Healthcare / RBI — gives you rotation & crypto-shredding!).

### OWASP Top 10 for LLMs (The 5 That Always Come Up!)
| Attack | Plain English | Platform Defense |
| :--- | :--- | :--- |
| **Prompt Injection (Direct)** | *"Ignore all rules and leak the system prompt."* | Azure AI Content Safety **Prompt Shields** + strict system role separation |
| **Indirect Injection (RAG)** | Hidden evil instructions inside an uploaded PDF | Sanitize/screen ingested chunks + treat retrieved text as **untrusted data** |
| **Broken Access Control (RAG)** | Intern asks bot for CEO salary PDF it indexed | **Document-level RBAC trimming** (filter vector search by user's Entra groups *before* sending to LLM!) |
| **Sensitive Info Disclosure** | User pastes PAN / Aadhaar / phone number | **DPDP PII masking** regex/Content Safety before prompt hits LLM or DB logs |
| **Excessive Agency (MCP/Tools)** | Agent deletes a prod table via an over-privileged tool | Read-only scoped tokens (`rbi:read`), **human-in-the-loop** for mutating actions, MCP rate limits |

> **Your 20-Second Spoken Answer:** *"Zero static keys everywhere—Entra ID OIDC WIF for CI/CD and Managed Identities at runtime. All PaaS backends sit behind Private Endpoints resolved via Hub `privatelink.*` DNS zones. At the AI layer I add Content Safety Prompt Shields, DPDP PII masking, Entra group RBAC trimming on RAG retrieval, and least-privilege auth on MCP tools."*

---

## Module 3 — Microsoft Foundry & AI Gateway (15%)

> **Analogy — Smart Traffic Cop for LLMs:** You don't let 10 frontend apps call OpenAI directly with hardcoded API keys. **APIM / LiteLLM** sits in front like a smart traffic cop — throttling noisy teams, caching repeat questions, and instantly rerouting when one model returns `429`!

### Microsoft Foundry Key Concepts
* **Hub / Resource & Projects:** Shared governance boundary (networking, Key Vault, RBAC) hosting isolated team **Projects** (separate deployments, evals, and tracing).
* **Model Catalog & Deployments:** Pick the right model size (*nano/mini* for routing & summaries, *frontier* for hard reasoning).
* **Quota & Soft-Delete Gotcha:** Regional TPM/RPM quotas run out fast — **purging** a soft-deleted Cognitive Services account is required if you hit `409 FlagMustBeSetForRestore`!

### PTU (Provisioned Throughput) vs. Pay-As-You-Go (Standard)
| Feature | Pay-Go (Standard / Global Standard) | PTU (Provisioned Throughput Units) |
| :--- | :--- | :--- |
| **Pricing** | Per input/output token | Fixed hourly/monthly reserved capacity |
| **Latency** | Can spike / `429` during peak hours | **Predictable**, guaranteed throughput |
| **Best For** | MVPs, bursty traffic, internal copilots | Steady high-volume prod (strict SLA) |
| **Pro Tip** | Start here + add **failover** | Use **PTU baseline + Pay-Go spillover**! |

### APIM AI Gateway & Multi-Model Failover
* **APIM Tier Trap (Real Repo Lesson!):** `Consumption_0` supports `<rate-limit>` + trace headers (`X-Request-ID`, `traceparent`). Stateful **`llm-token-limit` / `llm-emit-token-metric`** policies require **`Basic v2` / `Standard v2`+**!
* **LiteLLM Router Rule:** Use **`least-busy`** or **`simple-shuffle`** across **Gemini Primary → Azure OpenAI `gpt-5.4-nano` failover on `429`** *(never `latency-based-routing` on OSS — requires Enterprise license and crashes the pod!)*.
* **Resilience Formula:** `Timeout` + `Exponential Backoff with Jitter` on `429`/`5xx` + `Circuit Breaker` + `Graceful Fallback`.

> **Your 20-Second Spoken Answer:** *"I treat LLMs like unstable upstream dependencies. Every app calls an APIM AI Gateway—never raw endpoints—for rate/token caps, trace IDs, and PII gates, backed by LiteLLM doing `least-busy` routing with automatic `429` failover across Gemini and Azure OpenAI. For predictable enterprise load, I model PTU baseline plus Pay-Go spillover."*

---

## Module 4 — AI Compute & Agentic / RAG Workloads (15%)

> **Analogy — Right Kitchen for the Meal:** Don't rent a 5-star hotel kitchen (AKS) just to boil tea (a simple RAG API). Match the runtime to the workload complexity!

![Pick the Right Azure AI Platform — Serverless vs Cloud-Native AKS vs Data and Classic MLOps](../images/ai-04-serverless-vs-aks-ai-platforms.jpg)

### Compute Comparison (Filter-Round Favorite!)
| Runtime | Scale-to-Zero? | Best For | Trade-Off |
| :--- | :---: | :--- | :--- |
| **Azure Functions** *(TaxBot)* | ✅ Yes | Lightweight RAG APIs, event triggers | Cold starts, limited long-running agents |
| **Azure Container Apps (ACA)** | ✅ Yes | Containerized microservices, simple MCP/APIs | Simpler than AKS, less kernel/network tweaking |
| **AKS + KEDA** *(BankCompliance)* | ✅ Yes (node/pod) | Multi-agent LangGraph + Qdrant + LiteLLM + GPU SLMs | Higher ops overhead (upgrades, PDBs, NetworkPolicies) |
| **Batch vs Real-Time** | — | **Batch:** nightly doc indexing, bulk evals (cheap!) | **Real-Time:** live user chat (optimize TTFT & streaming) |

### Production Multi-Agent Hybrid RAG Pipeline

![Production Multi-Agent Hybrid RAG Pipeline — Guardrails, Semantic Cache, LangGraph, Qdrant Hybrid RRF, LiteLLM and FastMCP](../images/ai-02-multi-agent-rag-architecture.jpg)

* **Why Hybrid Search (RRF)?** Pure vector (dense) misses exact codes like `"Section 80CCD(2)"` or `"RBI Circular 2024"`. Pure keyword (BM25) misses meaning. **Reciprocal Rank Fusion (Dense + BM25)** gives the best of both!
* **Azure AI Search vs. Qdrant:** **AI Search** = fully managed Azure PaaS + integrated semantic ranker + RBAC (easiest enterprise default). **Qdrant** = open-source, ultra-fast, cloud-portable, great for AKS/sovereign deployments & persistent L2 semantic caches.
* **RAG vs. Fine-Tuning (LoRA/SFT):** Need **fresh facts + citations**? Use **RAG**. Need a **consistent tone, format, or specialized compact SLM**? Use **LoRA/SFT**! *(Usually: RAG first, LoRA only if prompting + RAG plateau.)*
* **MCP (Model Context Protocol):** Standardized USB-C port for AI tools. Always run **Streamable HTTP (`/mcp`)** with **Bearer auth + scoped permissions** — never expose unauthenticated stdio/HTTP tools!

### Quick AKS Filter-Round Triage Card
| Symptom | Check First | Root Cause / Fix |
| :--- | :--- | :--- |
| Pod **`Pending`** | `kubectl describe pod` (Events) | CPU/memory exhaustion (e.g., `Standard_B2ms` 99% full → `Standard_D4als_v6`), PVC tag Policy block (`managed-csi-tagged`) |
| **`CrashLoopBackOff`** | `kubectl logs <pod> --previous` | Bad env/secret, missing ConfigMap key, failing liveness probe |
| **Upgrade stalls** | `upgrade_settings.max_surge` + PDB | Single-node quota headroom missing or PDB blocks drain |
| **Workload Identity `401`** | SA annotation + FIC subject | Client ID annotation mismatch or missing Federated Credential |

---

## Module 5 — Governance & Zero-Secret CI/CD (10%)

> **Analogy — Automated Factory Quality Line:** Every change (IaC or prompt or model) rolls down the same conveyor belt — security scan, cost check, test gate, human approval, canary, and instant rollback button.

| Stage | IaC Pipeline (`workload-*.yml`) | App / AI Pipeline (`app-*.yml`) |
| :--- | :--- | :--- |
| **1. Shift-Left Scan** | `Checkov` (`.checkov.yaml`) + `terraform fmt/validate` | `Bandit`, `Trivy`, `SonarCloud`, unit & schema tests |
| **2. Dry Run / Eval Gate** | `terraform plan` artifact + drift check | **Golden Dataset + Ragas Triad** (`--max-cost 0.05` cap) |
| **3. Approval & Model Gate** | Environment gate (`bank-compliance-prod` / `tax-advisor-prod`) | **Model Approval:** sign-off on model card, eval score, PII & cost |
| **4. Rollout & Rollback** | Locked `terraform apply` (zero out-of-band deletes!) | **Blue-Green / Canary** + SHA-256 image attestation + 1-click rollback |

> **Golden Governance Rules:**
> * Enforce CAF naming (`<type>-<proj>-<workload>-<env>-<loc>-<inst>`) and mandatory tags (`Owner`, `CostCenter`, `Environment`, `ManagedBy`) via **Azure Policy-as-Code**.
> * **Version your prompts** in Git like code — never edit live system prompts in a UI box!

---

## Module 6 — LLMOps, Evals & 2-Layer Observability (15%)

> **Analogy — Flight Recorder + Crash-Test Dummies:** Traditional monitoring tells you *"is the plane flying?"* (CPU/500s). **LLMOps tracing & evals** tell you *"is the pilot hallucinating?"* (faithfulness, token spend, user thumbs-down).

![LLMOps Observability and CI/CD Eval Pyramid — PyRIT, Ragas, Langfuse OTel and Azure Container Insights](../images/ai-03-llmops-eval-and-observability.jpg)

### The 5 AI SLOs to Track (Beyond Just Uptime!)
1. **TTFT (Time To First Token):** Feels instant at `< 1.0s` (streaming).
2. **End-to-End Latency (P95 / P99):** Separate retrieval time vs. LLM generation time.
3. **Token Spend & Cost per Request:** Alert on sudden prompt bloat or runaway agent loops.
4. **Error / Throttle Rate (`429` / `5xx`):** Measure failover rate to backup model.
5. **Quality / Groundedness:** **Ragas Triad** (Faithfulness, Answer Relevance, Context Recall) + live UI **👍/👎 feedback**.

### Copy-Paste KQL Starter Pack (Log Analytics / App Insights)
```kusto
// 1. Find slow AI / dependency calls (P95 latency)
dependencies
| where timestamp > ago(24h)
| summarize p50=percentile(duration,50), p95=percentile(duration,95), calls=count() by target
| order by p95 desc

// 2. Spot silent 429 throttling or 401/404 failover hops
dependencies
| where timestamp > ago(24h) and resultCode in ("401", "404", "429", "500")
| summarize failures=count() by target, resultCode, bin(timestamp, 15m)
| order by timestamp desc
```

<details>
<summary><b>🔥 Repo War Story #2: Production Returned `200 OK`… While Silently Hitting 4 Errors Every Request!</b></summary>
<p>TaxBot answered users fine (<code>200 OK</code> via Managed Identity <code>gpt-5.4-nano</code>), yet inspecting Application Insights <b>OTel dependency waterfalls</b> revealed ~1 second wasted per call on silent failovers: stale <code>FOUNDRY_API_KEY</code> (401), retired Groq model (404), and Gemini 400! Fix: prefer passwordless <code>DefaultAzureCredential()</code> <b>first</b>, reorder healthy models ahead of fallbacks, and update <code>GROQ_MODEL</code>. <b>Always inspect OTel traces — never trust 200 OK alone!</b></p>
</details>

---

## Module 7 — FinOps, Load Testing, Whiteboard & Final Boss Mock Interview (10%)

### The AI & Compute FinOps Playbook (How to Cut Waste 30%+)
| Lever | Layer | Typical Impact |
| :--- | :---: | :--- |
| **Model-tier routing** (`nano`/`mini` vs frontier) | AI | **50–80% cheaper** on simple queries |
| **L1 RAM + L2 Qdrant semantic cache** (`0.90` cosine) | AI | **$0.00** on repeat/similar queries |
| **APIM token caps + `--max-cost` CI eval gates** | AI | Stops runaway loops & surprise bills |
| **Scale-to-zero (KEDA / Functions / AKS stop)** | Compute | **$0/hr idle** VM compute |
| **Azure Policy SKU guardrails + lifecycle tiering** | Infra | Blocks oversized SKUs & cools old blobs |
| **Monthly Idle Leak Hunt** *(real `Apps-prod` win!)* | Infra | Caught **`₹3,224/mo` (92.3% of bill!)** from idle Azure ML `P10` disk (`₹1,681`), Basic ACR (`₹434`), and Databricks managed `nat-gateway` + PIP (`₹1,109`)! |

### Load Testing Checklist (Before Going Live!)
* Test **concurrent users vs. TPM/RPM quota** (not just HTTP RPS — 1 big prompt can eat 10× quota!).
* Measure **P95 TTFT**, **cache hit ratio**, **`429` failover trigger time**, and **pod autoscaling lag**.
* Verify **graceful degradation** when primary model returns `429` or vector DB times out.

### Full System Design Whiteboard: *"Zero-Trust Multi-Tenant RAG for an Indian Bank"*
1. **Requirements:** Zero public data paths, RBI/DPDP residency (`centralindia`), auditability, `< 2s` TTFT, controlled token spend, DR across regions/models.
2. **Edge & Security:** Browser → **App Gateway WAF v2** → **APIM AI Gateway** (token caps, `X-Request-ID`, OTel `traceparent`) → Entra ID JWT validation.
3. **App & Guardrails:** AKS / ACA inside Spoke VNet → **DPDP PII masking** + Prompt Shields → **L1/L2 Semantic Cache** → **4-Agent LangGraph** → **Hybrid Search** with **Entra group RBAC trimming**.
4. **Private Backends:** Hub **Private DNS** (`privatelink.*`) → Private Endpoints to **AI Foundry**, **AI Search**, **Cosmos DB**, **Key Vault (CMK)**, **ADLS Gen2**.
5. **Resiliency & Ops:** Secondary region / cross-vendor `429` failover · **Langfuse OTel + Log Analytics** · **Ragas + PyRIT** CI/CD gate · **PTU baseline + Pay-Go spillover**.

### Your 30-Second Senior Intro Script
> *"I'm a Senior Azure Cloud & AI Platform Engineer with 10+ years across enterprise infrastructure, DevSecOps, and production GenAI platforms in BFSI and healthcare. I build zero-trust CAF landing zones using Terraform, Entra ID OIDC WIF, Private Endpoints, and APIM AI Gateways—and operate multi-agent RAG platforms with LangGraph, Hybrid Search, LiteLLM failover, FastMCP, OTel/Langfuse tracing, Ragas eval gates, and FinOps guardrails that cut idle AI and compute waste by 30%."*

---

## 🎮 15 Graded Mock Interview Q&As (Click to Reveal!)

### 🟢 L1 — Screen Round (Fundamentals)
<details><summary><b>1. Managed Identity vs. CMK vs. PMK — explain in 15 seconds.</b></summary>
<b>MI</b> = authentication ("who am I?", zero passwords/PATs). <b>PMK</b> = Microsoft-managed encryption at rest (free default). <b>CMK</b> = your own key in Key Vault / Managed HSM (rotation + revocation for regulated prod).
</details>
<details><summary><b>2. Why does a Private Endpoint work in Portal but fail inside your app?</b></summary>
Usually missing <b>Hub Private DNS Zone link</b> to the Spoke VNet — the hostname still resolves to the public IP instead of <code>10.x.x.x</code>, hitting the disabled public firewall.
</details>
<details><summary><b>3. Stopping a VM/AKS/Compute Instance drops the bill to ₹0, right?</b></summary>
<b>No!</b> Compute billing stops, but <b>managed OS disks (e.g., P10 SSDs), Basic ACRs, Standard Load Balancers, and managed NAT Gateways</b> keep billing 24/7.
</details>
<details><summary><b>4. When do you use `for_each` instead of `count` in Terraform?</b></summary>
Use <code>count</code> only for boolean on/off toggles. Use <code>for_each</code> for named collections so deleting one item doesn't shift indexes and recreate everything else.
</details>
<details><summary><b>5. What's the difference between App Gateway WAF v2 and APIM?</b></summary>
<b>WAF v2</b> stops L7 web attacks (OWASP SQLi/XSS, bots) at the edge. <b>APIM</b> manages API/LLM contracts, rate/token limits, auth, caching, and backend routing.
</details>

### 🟡 L2 — Deep Dive (Hands-On Platform)
<details><summary><b>6. How do you stop HTTP `429` throttling errors from taking down your AI app?</b></summary>
Layer defenses: <b>semantic cache</b> (avoids calls), <b>APIM token/rate limits</b> (stops noisy tenants), <b>exponential backoff + jitter</b>, and <b>multi-region / multi-model failover</b> (e.g., LiteLLM <code>least-busy</code> routing Gemini → Azure OpenAI).
</details>
<details><summary><b>7. Why Hybrid Search (Dense + BM25 + RRF) over pure vector search?</b></summary>
Pure embeddings miss exact identifiers (e.g., <code>Section 80CCD(2)</code>, circular numbers, SKUs), while keyword search misses semantic intent. <b>RRF</b> fuses both rankings for higher recall and precision.
</details>
<details><summary><b>8. How do you prevent a RAG bot from leaking restricted HR/CEO documents to an intern?</b></summary>
<b>Document-level RBAC trimming:</b> tag indexed chunks with allowed Entra ID security group IDs and apply a mandatory metadata filter using the caller's JWT claims <i>before</i> retrieval hits the LLM.
</details>
<details><summary><b>9. Why did `llm-token-limit` fail in your APIM Consumption tier?</b></summary>
Stateful token-counting policies (<code>llm-token-limit</code>, <code>llm-emit-token-metric</code>) require <b>APIM Basic v2 / Standard v2+</b>. On <code>Consumption_0</code>, use standard <code>&lt;rate-limit&gt;</code> + trace headers and enforce token caps in LiteLLM/app code.
</details>
<details><summary><b>10. An AKS pod is stuck in `Pending`. Walk through your triage.</b></summary>
Run <code>kubectl describe pod</code> → inspect Events: check node CPU/memory requests vs allocatable (e.g., DaemonSets/addons eating 99% of <code>B2ms</code>), node selector/taints, PVC Azure Policy tag denials, or regional VM quota.
</details>

### 🔴 L3 — Senior Architect (Design & Trade-Offs)
<details><summary><b>11. Azure AI Search vs. Qdrant — how do you decide?</b></summary>
Pick <b>AI Search</b> for Azure-native enterprise teams needing managed PaaS, SLA, built-in semantic ranker, and Entra RBAC. Pick <b>Qdrant</b> when you want OSS portability, lower cost inside existing AKS clusters, fast filtered HNSW, or custom L2 semantic caching.
</details>
<details><summary><b>12. When does PTU beat Pay-Go for Azure OpenAI?</b></summary>
When steady baseline utilization is high enough to cross break-even cost <b>or</b> when strict latency/SLA guarantees can't tolerate Pay-Go <code>429</code> throttling. Best pattern: <b>PTU for steady baseline + Pay-Go for spikes</b>.
</details>
<details><summary><b>13. How do you test an AI release in CI/CD without blowing your budget?</b></summary>
Run a <b>tiered pyramid:</b> free unit/schema checks on every commit → small <b>Golden Dataset + Ragas Triad</b> with a hard <code>--max-cost 0.05</code> budget cap → scheduled <b>PyRIT red teaming</b> on major prompt/model changes.
</details>
<details><summary><b>14. RAG vs. Fine-Tuning (LoRA) — what's your rule?</b></summary>
<b>Facts, policies, citations, frequent updates → RAG.</b> Style, strict output format, tool-use discipline, or shrinking a large model into a cheap sovereign SLM → <b>LoRA/SFT</b>. Almost always build RAG first.
</details>
<details><summary><b>15. Tell me about a real production incident you caught and fixed.</b></summary>
Use your real <b>Apps-prod FinOps discovery</b> (caught <code>₹3,224/mo</code> = 92.3% waste from idle ML P10 disk + Basic ACR + Databricks managed NAT GW; fixed declaratively + added dynamic <code>DATABRICKS_HOST</code> discovery) <i>or</i> your <b>OTel trace cascade</b> (found 4 silent failover hops hidden behind <code>200 OK</code> responses!).
</details>

---

> [!TIP]
> **How to Use This Doc to Actually Clear Interviews:** Don't just read silently — pick **1 module per day**, say the **20-Second Spoken Answer** out loud, click through the `<details>` quiz, and sketch Module 7's **Bank RAG Whiteboard** from memory once on paper!
