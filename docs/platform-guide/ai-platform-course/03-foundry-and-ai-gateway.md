# Module 03 — Microsoft Foundry & AI Gateway

> **Weight:** `15%` | **Reading Time:** `~35 min` | **Level:** Senior / Staff | **Lab:** APIM Policy & LiteLLM Failover Config
>
> **Navigation:** [← Module 02](02-identity-networking-and-ai-security.md) · [Course Hub](README.md) · [Next: Module 04 →](04-compute-and-agentic-rag.md)

### Learning Objectives
By the end of this module, you will be able to:
1. Architect **Microsoft Foundry (Azure AI Foundry)** resources, projects, model deployments, and regional quota strategy.
2. Perform **real PTU vs. Pay-As-You-Go break-even math** and design a **PTU baseline + Pay-Go spillover** pattern.
3. Configure **Azure API Management (APIM)** as an AI Gateway — knowing exact tier limits (`Consumption_0` vs `Basic v2+`).
4. Build **multi-model `429` failover** using **LiteLLM** (`least-busy` routing, retries, circuit breakers, zero OSS license crashes).

---

![Microsoft Foundry and AI Gateway Resilience — PTU vs Pay-Go, APIM Token Caps and LiteLLM 429 Failover](../../images/ai-06-apim-litellm-failover.jpg)

## 3.1 Analogy: The Smart Traffic Cop for LLMs

Never let 10 microservices talk directly to Azure OpenAI with scattered keys — the first noisy loop drains everyone's quota. **APIM + LiteLLM** sit in front like a **smart traffic cop**: capping noisy teams, serving instant cached answers, injecting trace IDs, and detouring traffic when a model flashes **`HTTP 429`**.

---

## 3.2 Microsoft Foundry Architecture & Model Governance

| Concept | Role in Enterprise Platform | Design Tip |
| :--- | :--- | :--- |
| **Foundry Resource / Hub** | Top-level security, networking, Key Vault, and RBAC boundary | One per environment/region (`proj-taxbot-foundry-01`) |
| **Foundry Project** | Team workspace for deployments, evals, prompt flow, and tracing | Isolate BU teams without duplicating Private Endpoints |
| **Model Catalog & Deployment** | Hosts frontier, mini/nano, embedding, and open-weight models | **Tier models!** Use `nano`/`mini` for classification & routing; reserve frontier models for hard reasoning |
| **Deployment Types** | **Standard** (regional) · **Data Zone** (geo boundary) · **Global Standard** (highest quota, cross-region) | Check DPDP / RBI residency before picking Global Standard! |
| **Regional Quota (TPM/RPM)** | Tokens-per-minute & requests-per-minute cap per model/region | Track quota per sub; don't run 10× load tests against shared dev TPM |
| **Soft-Delete Recovery** | Deleted Cognitive Services accounts stay reserved (48 hrs–days) | Hit `409 FlagMustBeSetForRestore`? Purge with `az cognitiveservices account purge` |

### Soft-Delete Purge Command (Real Recovery Playbook)
```powershell
az cognitiveservices account purge `
  --name oai-ht-taxb-p-eus-01 `
  --resource-group rg-ht-taxb-p-cin-01 `
  --location eastus
```

---

## 3.3 Worked Math: PTU (Provisioned Throughput) vs. Pay-Go

**Interviewers LOVE checking if you can actually reason about PTU cost instead of guessing!**

Suppose your enterprise copilot serves steady traffic vs. spiky traffic *(illustrative numbers — always verify current regional Azure pricing!)*:

| Metric | Pay-Go (Standard) | PTU (Provisioned) |
| :--- | :--- | :--- |
| **Pricing Model** | Variable per 1M input + output tokens | Fixed hourly commitment per PTU block |
| **Latency / SLA** | Best-effort; `429` throttling during peak | **Guaranteed capacity** & consistent TTFT |
| **Idle Hours (nights/weekends)** | **$0.00** | **Still billed 100%** unless deleted |
| **Spillover Handling** | Auto-queues or returns `429` | **Best Pattern:** PTU baseline + **Pay-Go spillover**! |

### Worked Break-Even Check (3-Step Formula)
1. **Measure baseline steady TPM:** Look at your **P50 (24×7 floor)** tokens/min in Log Analytics — *never* buy PTU for your Friday 3 PM peak!
2. **Calculate monthly Pay-Go spend on that baseline:**
   `Monthly Pay-Go = (Input Tokens / 1M × $InputRate) + (Output Tokens / 1M × $OutputRate)`
3. **Compare to PTU reservation cost:**
   * If **PTU utilization < ~60–70%**, Pay-Go wins on cost.
   * If **steady 24×7 load keeps PTU ≥ ~70% busy** (or strict P99 SLA forbids `429` spikes), **PTU baseline + Pay-Go spillover** wins on *both* cost and reliability!

---

## 3.4 APIM as an AI Gateway (Real XML + Tier Trap!)

### APIM Tier Compatibility Matrix (Critical Repo Discovery!)
| APIM Policy Feature | `Consumption_0` *(this repo)* | `Basic v2` / `Standard v2` / `Premium` |
| :--- | :---: | :---: |
| `<rate-limit>` / `<rate-limit-by-key>` | ✅ Supported | ✅ Supported |
| Custom headers (`X-Request-ID`, `X-AI-Gateway`, `traceparent`) | ✅ Supported | ✅ Supported |
| Explicit CORS origins | ✅ Supported | ✅ Supported |
| **`<llm-token-limit>`** *(stateful TPM cap)* | ❌ **Rejected!** | ✅ Supported |
| **`<llm-emit-token-metric>`** *(Azure Monitor tokens)* | ❌ **Rejected!** | ✅ Supported |
| **`<llm-semantic-cache-lookup>`** | ❌ **Rejected!** | ✅ Supported (w/ Redis) |
| **VNet Injection / Private Endpoint** | ❌ No | `Standard v2` / `Premium` |

> [!IMPORTANT]
> **Real Repo Pattern (Incident #82):** Keep `enable_llm_token_policies = false` on `Consumption_0` and enforce token caps inside **LiteLLM / backend code**. Flip to `true` only when upgrading to `Basic v2+`.

### Production APIM AI Gateway Policy XML (Example)
```xml
<policies>
  <inbound>
    <base />
    <!-- 1. Propagate correlation + OTel trace context -->
    <set-header name="X-Request-ID" exists-action="skip">
      <value>@(context.RequestId.ToString())</value>
    </set-header>
    <set-header name="X-AI-Gateway" exists-action="override">
      <value>apim-ht-ss-p-cin-01</value>
    </set-header>

    <!-- 2. Per-subscription / per-IP guard (works on Consumption_0!) -->
    <rate-limit-by-key calls="30" renewal-period="60"
      counter-key="@(context.Request.IpAddress)" />

    <!-- 3. Uncomment on Basic v2 / Standard v2+ ONLY:
    <llm-token-limit counter-key="@(context.Subscription.Id)"
      tokens-per-minute="20000" estimate-prompt-tokens="true"
      remaining-tokens-header-name="x-remaining-tokens" />
    -->

    <!-- 4. Explicit CORS allowlist (never wildcard '*' with credentials!) -->
    <cors allow-credentials="false">
      <allowed-origins>
        <origin>https://bank.mytaxbot.site</origin>
      </allowed-origins>
      <allowed-methods>
        <method>GET</method>
        <method>POST</method>
        <method>OPTIONS</method>
      </allowed-methods>
      <allowed-headers>
        <header>*</header>
      </allowed-headers>
    </cors>
  </inbound>
  <backend><base /></backend>
  <outbound><base /></outbound>
  <on-error><base /></on-error>
</policies>
```

---

## 3.5 LiteLLM Multi-Model Failover (`429` Proof Routing)

```yaml
# Pinned image tag required — NEVER use :main-latest in production!
model_list:
  - model_name: compliance-primary
    litellm_params:
      model: gemini/gemini-2.5-flash
      api_key: os.environ/GEMINI_API_KEY
      rpm: 60
  - model_name: compliance-primary
    litellm_params:
      model: azure/gpt-5.4-nano
      api_base: os.environ/AZURE_OPENAI_ENDPOINT
      # Prefer Managed Identity / Entra token in prod!

router_settings:
  routing_strategy: least-busy     # NEVER use latency-based-routing (OSS crash / Enterprise license!)
  num_retries: 2
  retry_after: 2
  allowed_fails: 2
  cooldown_time: 30                # Circuit breaker: cool down sick deployment 30s!
  fallbacks:
    - { "compliance-primary": ["azure/gpt-5.4-nano"] }
```

### The 4-Layer Resilience Stack (Every LLM Call!)
1. **Timeout** — cap wait time (e.g., `15–20s`) so hung providers don't exhaust worker threads.
2. **Retry + Exponential Backoff + Jitter** — retry `429`/`502`/`503` (never retry `400`/`401`!).
3. **Circuit Breaker (`allowed_fails` + `cooldown_time`)** — temporarily route around a failing region/provider instead of hammering it.
4. **Graceful Degradation** — return cached answer, smaller backup model, or honest *"retry shortly"* UX message.

---

## 3.6 Spot the Production Bug!

> [!WARNING]
> **Scenario:** A team sets `routing_strategy: latency-based-routing` in open-source LiteLLM, leaves `image: ghcr.io/berriai/litellm:main-latest`, and enables `<llm-token-limit>` on APIM `Consumption_0`. **Count the 3 production outages waiting to happen!**
>
> <details>
> <summary><b>Reveal Answer</b></summary>
> <ol>
>   <li><b>LiteLLM crash on startup:</b> <code>latency-based-routing</code> requires an Enterprise license on recent OSS builds — use <code>least-busy</code> or <code>simple-shuffle</code>.</li>
>   <li><b>Unpredictable breaking changes:</b> <code>:main-latest</code> silently pulls breaking releases — always pin a specific version tag.</li>
>   <li><b>APIM deploy failure (400):</b> Stateful <code>&lt;llm-token-limit&gt;</code> is unsupported on <code>Consumption_0</code> — upgrade to <code>Basic v2+</code> or enforce token limits inside LiteLLM.</li>
> </ol>
> </details>

---

## 3.7 Hands-On Lab 3 — Inspect APIM Catch-All & Soft-Delete Readiness (`$0` Cost)

1. **Inspect `workloads/bank-compliance-ai-aks/apim.tf`:** Confirm Terraform owns only the wildcard catch-all (`/*` with `operations = {}`) while CI/CD `az apim api import` owns granular OpenAPI routes (prevents Incident #78 & #80 collisions!).
2. **Check `modules/apim_api/` for the `enable_llm_token_policies` flag:**
   ```powershell
   Select-String -Path "modules\apim_api\*.tf" -Pattern "enable_llm_token_policies|llm-token-limit|rate-limit"
   ```
3. **Verify zero `:main-latest` LiteLLM tags anywhere in the repo:**
   ```powershell
   Select-String -Path "app\bank-compliance\**\*.yaml","app\bank-compliance\**\*.yml" -Pattern "litellm" -ErrorAction SilentlyContinue
   ```
4. **Check soft-deleted Cognitive Services accounts (read-only):**
   ```powershell
   az cognitiveservices account list-deleted -o table
   ```

---

## 3.8 Knowledge Check (10 Questions)

<details><summary><b>Q1. What is the difference between a Foundry Resource/Hub and a Foundry Project?</b></summary>
<b>Answer:</b> The <b>Hub/Resource</b> owns shared governance (networking, Key Vault, RBAC, billing). <b>Projects</b> isolate individual team apps, deployments, evals, and traces underneath it.
</details>
<details><summary><b>Q2. Why shouldn't you size PTUs for your peak Friday afternoon traffic?</b></summary>
<b>Answer:</b> PTUs bill 24×7 even when idle. Sizing for peak wastes huge money overnight and on weekends. Buy PTUs for your <b>steady baseline</b> and let <b>Pay-Go</b> absorb peaks (spillover).
</details>
<details><summary><b>Q3. What HTTP status code indicates LLM token/request throttling, and should you retry `400 Bad Request`?</b></summary>
<b>Answer:</b> <b><code>429 Too Many Requests</code></b> indicates throttling (retry with backoff + jitter or honor <code>Retry-After</code>). <b>Never</b> retry <code>400</code>/<code>401</code>/<code>403</code> — those are client/auth bugs that will fail every time!
</details>
<details><summary><b>Q4. Why did `terraform apply` collide with `az apim api import` in BankCompliance (Incident #78)?</b></summary>
<b>Answer:</b> Both tried to manage the same APIM operation URL/method templates. Fix: Terraform owns only the wildcard catch-all (`/*` / `operations = {}`); CI/CD OpenAPI sync owns live microservice routes.
</details>
<details><summary><b>Q5. Why must you add random *jitter* to exponential backoff retries?</b></summary>
<b>Answer:</b> Without jitter, 100 failed clients all retry at the exact same second (<code>1s, 2s, 4s</code>), creating a <b>thundering herd</b> that keeps the backend pinned in <code>429</code> throttling.
</details>
<details><summary><b>Q6. Which APIM policy feature works on `Consumption_0` — `<rate-limit>` or `<llm-token-limit>`?</b></summary>
<b>Answer:</b> <b><code>&lt;rate-limit&gt;</code></b> (and `rate-limit-by-key`). Stateful `<llm-token-limit>` requires <b>`Basic v2` / `Standard v2`+</b>.
</details>
<details><summary><b>Q7. What does `cooldown_time: 30` with `allowed_fails: 2` do in LiteLLM?</b></summary>
<b>Answer:</b> Acts as a <b>circuit breaker</b>: after 2 failures, LiteLLM takes that deployment out of rotation for 30 seconds so traffic flows cleanly to healthy fallback backends.
</details>
<details><summary><b>Q8. What happens if you delete an Azure OpenAI resource and recreate it with the same name 10 minutes later?</b></summary>
<b>Answer:</b> It fails with <code>FlagMustBeSetForRestore</code> because of Azure's <b>soft-delete</b> retention. Either recover it or purge it first with <code>az cognitiveservices account purge</code>.
</details>
<details><summary><b>Q9. Why prefer `DefaultAzureCredential()` / Managed Identity BEFORE checking static `API_KEY` in client code?</b></summary>
<b>Answer:</b> Prevents stale rotated keys from causing silent <code>401</code> failover hops (real TaxBot Incident #84!) and keeps authentication passwordless by default.
</details>
<details><summary><b>Q10. When should you pick `Global Standard` vs `Standard` (Regional) deployment for an Indian bank?</b></summary>
<b>Answer:</b> Check <b>data residency rules</b> first! <code>Global Standard</code> routes prompts across global regions for higher quota; regulated BFSI/RBI/DPDP workloads normally require <b>Regional (`Standard`)</b> or approved <b>Data Zone</b> deployments.
</details>

---

**Navigation:** [← Module 02](02-identity-networking-and-ai-security.md) · [Course Hub](README.md) · [Next: Module 04 — AI Compute & Agentic / RAG Workloads →](04-compute-and-agentic-rag.md)
