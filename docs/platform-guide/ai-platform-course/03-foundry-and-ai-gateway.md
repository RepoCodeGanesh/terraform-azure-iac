# Module 03 — Microsoft Foundry & AI Gateway

> **Exam Weight:** `15%` | **Reading Time:** `~45 min` | **Level:** Complete Foundation → Senior / Staff | **Format:** What Is It → Types → When to Use → How It Works → Lab → Quiz
>
> **Navigation:** [← Module 02](02-identity-networking-and-ai-security.md) · [Course Hub](README.md) · [Next: Module 04 →](04-compute-and-agentic-rag.md)

### Learning Objectives
By the end of this module, you will be able to:
1. Explain **what Microsoft Foundry is** and distinguish **Hubs/Resources, Projects, and all 4 model deployment types** (`Standard`, `Data Zone`, `Global Standard`, `PTU`).
2. Explain **what quotas (`TPM`/`RPM`) and soft-delete are** — and perform **worked PTU vs. Pay-Go math**.
3. Explain **what an AI Gateway is** and compare **all APIM tiers** (`Consumption_0`, `Basic v2`, `Standard v2`, `Premium`) and policy types.
4. Explain **all routing strategies and resilience patterns** in **LiteLLM** (`least-busy`, retries with jitter, circuit breakers, `429` failover).

---

![Microsoft Foundry and AI Gateway Resilience — PTU vs Pay-Go, APIM Token Caps and LiteLLM 429 Failover](../../images/ai-06-apim-litellm-failover.jpg)

## 3.1 Microsoft Foundry (Formerly Azure AI Foundry / AI Studio)

### What is it?
**Microsoft Foundry** is Azure's unified enterprise platform for **discovering, deploying, governing, evaluating, and tracing AI models and agents** — combining Azure OpenAI, open-weight models (Llama, Mistral, DeepSeek, Phi), Content Safety, Evaluation, and Tracing under one governed umbrella.

### Core Building Blocks (And Types of Resources)
| Building Block | What It Is | Why It Exists |
| :--- | :--- | :--- |
| **Foundry Resource / Hub** | Top-level shared infrastructure & security boundary (VNet, Private Endpoint, Key Vault, RBAC) | Prevents teams from duplicating expensive Private Endpoints & policies |
| **Foundry Project** | Individual team workspace inside a Hub/Resource | Isolates one team's deployments, prompts, eval runs, and traces |
| **Model Catalog** | Marketplace of proprietary + open-weight + embedding + speech/vision models | Compare models and deploy behind private endpoints |
| **Model Deployment** | A live endpoint running a pinned model version with an assigned quota (`TPM`/`RPM`) | Gives apps a stable URL independent of underlying model swaps |

### Deployment Types — Two Independent Dimensions (Official Microsoft Model!)

Do **not** treat deployment types as 4 unrelated choices — Microsoft separates **where prompts are processed** from **how capacity is billed**:

| Processing Location (Axis 1) | Pay-As-You-Go (Standard) | Provisioned Throughput (PTU) | Best For |
| :--- | :--- | :--- | :--- |
| **Regional** *(1 chosen Azure region)* | **Standard** | **Regional Provisioned (`ProvisionedManaged`)** | Strict **data residency** (RBI / DPDP / single-region compliance) |
| **Data Zone** *(geo boundary, e.g., US / EU / APAC)* | **Data Zone Standard** | **Data Zone Provisioned (`DataZoneProvisionedManaged`)** | Residency inside a multi-region geo zone with higher capacity |
| **Global** *(worldwide Microsoft routing)* | **Global Standard** | **Global Provisioned** | Highest availability & quota when cross-border routing is permitted |

### Types of Quotas (Don't Confuse Them!)
* **TPM (Tokens Per Minute):** Total input + output tokens allowed per minute (1 big 8k-token PDF query eats **8×** more TPM than a 1k chat!).
* **RPM (Requests Per Minute):** Total HTTP calls allowed per minute (typically derived from TPM).
* **PTU Units:** Reserved throughput blocks instead of shared Pay-Go pools.

### Soft-Delete Gotcha
Deleting an Azure OpenAI / Content Safety resource keeps its name locked in **soft-delete** state. Recreating the same name fails with `409 FlagMustBeSetForRestore` until you purge it:
```powershell
az cognitiveservices account purge --name oai-ht-taxb-p-eus-01 --resource-group rg-ht-taxb-p-cin-01 --location eastus
```

---

## 3.2 Worked Math: PTU vs. Pay-Go Break-Even

1. **Size against measured demand, latency SLOs, and spillover options:** Inspect actual TPM usage (steady baseline *and* burst duration) in Log Analytics — *strict-SLA workloads sometimes justify higher PTU coverage*, while spiky/variable traffic benefits from **PTU baseline + Pay-Go spillover**.
2. **Estimate Pay-Go spend on the same volume:**
   `Monthly Pay-Go = (Input Tokens / 1M × $InRate) + (Output Tokens / 1M × $OutRate)`
3. **Compare total cost (including 1-month or 1-year Azure Reservations for PTU):**
   * Variable or low-utilization traffic → **Pay-Go + failover** usually wins on cost.
   * High steady utilization or strict predictable P99 latency → **PTU (or PTU baseline + Pay-Go spillover)** wins on *both* latency and economics.

---

## 3.3 AI Gateway & Azure API Management (APIM)

### What Is an AI Gateway?
An **AI Gateway** is a single controlled front door sitting between your **apps** and your **LLM backends**. Instead of every app embedding OpenAI URLs and keys, every app calls the gateway — which enforces security, quotas, caching, tracing, chargeback, and failover in one place.

### Types of APIM Tiers (Which Supports AI Policies?)
| APIM Tier | Idle Cost | `<rate-limit>` / CORS / Headers | `<llm-token-limit>` & Semantic Cache | VNet / Private Endpoint |
| :--- | :---: | :---: | :---: | :---: |
| **`Consumption_0`** *(This Repo)* | **$0** | ✅ Yes | ❌ **Rejected!** | ❌ No |
| **`Basic v2`** | Fixed monthly | ✅ Yes | ✅ **Yes!** | ❌ No |
| **`Standard v2`** | Higher monthly | ✅ Yes | ✅ **Yes!** | ✅ **Yes** (VNet integration) |
| **`Premium` / `Premium v2`** | Highest | ✅ Yes | ✅ **Yes!** | ✅ Full multi-region + Private Link |

> **Verified Microsoft Learn Details (`llm-token-limit`):**
> * **Supported tiers:** `Developer`, `Basic`, **`Basic v2`**, `Standard`, **`Standard v2`**, `Premium`, `Premium v2` (**NOT** `Consumption`).
> * **Supported model APIs:** OpenAI Chat/Responses, **Anthropic Messages** (`v2+`), and Google Vertex AI.
> * **HTTP status behavior:** Exceeding **`tokens-per-minute`** returns **`429 Too Many Requests`**; exceeding **`token-quota`** period cap returns **`403 Forbidden`**.

### Real APIM AI Gateway Policy XML
```xml
<policies>
  <inbound>
    <base />
    <set-header name="X-Request-ID" exists-action="skip">
      <value>@(context.RequestId.ToString())</value>
    </set-header>
    <set-header name="X-AI-Gateway" exists-action="override">
      <value>apim-ht-ss-p-cin-01</value>
    </set-header>
    <rate-limit-by-key calls="30" renewal-period="60"
      counter-key="@(context.Request.IpAddress)" />
    <!-- Enable ONLY on Basic v2 / Standard v2+:
    <llm-token-limit counter-key="@(context.Subscription.Id)"
      tokens-per-minute="20000" estimate-prompt-tokens="true"
      remaining-tokens-header-name="x-remaining-tokens" />
    -->
  </inbound>
  <backend><base /></backend>
  <outbound><base /></outbound>
  <on-error><base /></on-error>
</policies>
```

---

## 3.4 LiteLLM Routing & Resilience Patterns

### What Is LiteLLM?
**LiteLLM** is an open-source proxy exposing **one OpenAI-compatible API** in front of 100+ providers (Azure OpenAI, Foundry, Gemini, Groq, Anthropic, vLLM). Switching models or failing over across clouds becomes **1 YAML change**, not code rewrites across 15 apps.

### Types of Load-Balancing / Routing Strategies
| Strategy | How It Picks a Backend | OSS Safe? | When to Use |
| :--- | :--- | :---: | :--- |
| **`simple-shuffle`** | Random / weighted split | ✅ Yes | Simple multi-region spread |
| **`least-busy`** *(This Repo)* | Sends to deployment with **fewest active in-flight calls** | ✅ Yes | **Best OSS default** for uneven LLM latency |
| **`usage-based-routing`** | Picks deployment with lowest TPM/RPM used | ✅ Yes | Evenly draining multiple quotas |
| **`latency-based-routing`** | Picks fastest rolling response time | ❌ **Enterprise license!** | Crashes OSS LiteLLM — avoid! |

### Types of Resilience Patterns (Memorize All 4!)
1. **Timeout** — Caps wait time (e.g., `15s`) so a hung LLM doesn't freeze worker threads.
2. **Retry + Exponential Backoff + Jitter** — Waits `1s, 2s, 4s` + random ms on `429`/`5xx` (prevents thundering herd!). **Never retry `400`/`401`/`403`!**
3. **Circuit Breaker** — After *N* consecutive failures (`allowed_fails: 2`), skips that backend for `cooldown_time: 30s`.
4. **Graceful Fallback** — Routes to backup model/region (`Gemini ↔ Azure OpenAI`) or returns cached/safe message.

```yaml
# Pin exact image version tag — NEVER :main-latest!
model_list:
  - model_name: compliance-primary
    litellm_params:
      model: gemini/gemini-2.5-flash
      api_key: os.environ/GEMINI_API_KEY
  - model_name: compliance-primary
    litellm_params:
      model: azure/gpt-5.4-nano
      api_base: os.environ/AZURE_OPENAI_ENDPOINT

router_settings:
  routing_strategy: least-busy
  num_retries: 2
  allowed_fails: 2
  cooldown_time: 30
  fallbacks:
    - { "compliance-primary": ["azure/gpt-5.4-nano"] }
```

---

## 3.5 Spot the Production Bug!

> [!WARNING]
> **Scenario:** A team uses `routing_strategy: latency-based-routing`, container tag `:main-latest`, and puts `<llm-token-limit>` on APIM `Consumption_0`. **Identify all 3 failures!**
>
> <details>
> <summary><b>Reveal Answer</b></summary>
> (1) <code>latency-based-routing</code> requires Enterprise license on OSS LiteLLM (crashes!). (2) <code>:main-latest</code> breaks reproducibility/rollbacks. (3) <code>&lt;llm-token-limit&gt;</code> is rejected on APIM <code>Consumption_0</code> (needs <code>Basic v2+</code>).
> </details>

---

## 3.6 Hands-On Lab 3 — Inspect APIM & LiteLLM Readiness (`$0` Cost)

1. Check `enable_llm_token_policies` inside `modules/apim_api/`:
   ```powershell
   Select-String -Path "modules\apim_api\*.tf" -Pattern "enable_llm_token_policies|llm-token-limit|rate-limit"
   ```
2. Verify LiteLLM images are version-pinned (zero `:main-latest`):
   ```powershell
   Select-String -Path "app\bank-compliance\**\*.yaml","app\bank-compliance\**\*.yml" -Pattern "litellm" -ErrorAction SilentlyContinue
   ```
3. Check for any soft-deleted Cognitive Services accounts:
   ```powershell
   az cognitiveservices account list-deleted -o table
   ```

### Part B — Practical Build Deliverable (Hands-On)
* **Deliverable:** Deploy a low-cost Foundry/OpenAI model deployment (e.g., `gpt-4o-mini` / `nano`, small TPM cap), run a 20-line Python client using **`DefaultAzureCredential()`** (zero API keys!), log input/output tokens + latency, and verify `429` retry/fallback behavior against a mock limit.
* **Acceptance Criteria:** Client returns a valid answer with zero hardcoded keys, prints `input_tokens`, `output_tokens`, and `latency_ms`, and cleanly falls back on simulated `429`.
* **Estimated Cost & Cleanup:** `< $0.05` for test calls (Pay-Go); delete temporary test deployment/RG if not reusing your existing `tax-advisor` deployment.

### Official Microsoft Learn References
* [Microsoft Foundry Architecture](https://learn.microsoft.com/en-us/azure/ai-foundry/concepts/architecture)
* [Deployment Types (Regional / Data Zone / Global / PTU)](https://learn.microsoft.com/en-us/azure/ai-foundry/openai/how-to/deployment-types)
* [Provisioned Throughput (PTU) Concepts](https://learn.microsoft.com/en-us/azure/foundry/openai/concepts/provisioned-throughput)
* [APIM `llm-token-limit` Policy Reference](https://learn.microsoft.com/en-us/azure/api-management/llm-token-limit-policy)

---

## 3.7 Knowledge Check (10 Questions)

<details><summary><b>Q1. How are Azure OpenAI / Foundry deployment types structured?</b></summary>
<b>Answer:</b> Across <b>2 independent dimensions</b>: (1) <b>Processing Location</b> — <i>Regional</i>, <i>Data Zone</i>, or <i>Global</i>; and (2) <b>Capacity Mode</b> — <i>Standard Pay-Go</i> vs. <i>Provisioned Throughput (PTU)</i>.
</details>
<details><summary><b>Q2. What is the difference between TPM and RPM?</b></summary>
<b>Answer:</b> <b>TPM</b> = Tokens Per Minute (input + output tokens). <b>RPM</b> = Requests Per Minute (HTTP call count). One large PDF query can exhaust TPM long before hitting RPM.
</details>
<details><summary><b>Q3. How do you decide how many PTUs to provision?</b></summary>
<b>Answer:</b> Size against <b>measured TPM demand, latency SLOs, cost (incl. reservations), and spillover options</b> — compare Pay-Go vs. PTU baseline + Pay-Go spillover (only size near full peak if strict zero-throttle SLA justifies the fixed cost).
</details>
<details><summary><b>Q4. Which APIM tier is the minimum required for `<llm-token-limit>` and `<llm-emit-token-metric>`?</b></summary>
<b>Answer:</b> <b><code>Basic v2</code></b> (`Consumption_0` rejects stateful AI token policies). For VNet/Private Endpoints, use <code>Standard v2</code> or <code>Premium</code>.
</details>
<details><summary><b>Q5. Which LiteLLM routing strategy should you use instead of `latency-based-routing` in OSS?</b></summary>
<b>Answer:</b> <b><code>least-busy</code></b> (or <code>simple-shuffle</code> / <code>usage-based-routing</code>).
</details>
<details><summary><b>Q6. Which HTTP error codes should you retry vs. never retry?</b></summary>
<b>Answer:</b> Retry <b><code>429</code>, <code>502</code>, <code>503</code></b> (with exponential backoff + jitter). <b>Never</b> retry <code>400</code>, <code>401</code>, or <code>403</code>.
</details>
<details><summary><b>Q7. What does a Circuit Breaker (`allowed_fails` + `cooldown_time`) prevent?</b></summary>
<b>Answer:</b> Stops hammering a degraded/down provider by temporarily taking it out of rotation and routing immediately to healthy fallbacks.
</details>
<details><summary><b>Q8. What causes `409 FlagMustBeSetForRestore` when recreating Azure OpenAI?</b></summary>
<b>Answer:</b> Soft-delete retention keeps the old name reserved — purge it first with <code>az cognitiveservices account purge</code>.
</details>
<details><summary><b>Q9. Why prefer `DefaultAzureCredential()` BEFORE static API keys in Python client code?</b></summary>
<b>Answer:</b> Avoids silent <code>401</code> failover hops from stale keys (TaxBot Incident #84) and keeps runtime passwordless.
</details>
<details><summary><b>Q10. Why decouple Terraform (`/*` catch-all) from `az apim api import`?</b></summary>
<b>Answer:</b> Prevents ARM `400 already exists` operation collisions between IaC and fast-moving microservice OpenAPI deployments (Incident #78).
</details>

---

**Navigation:** [← Module 02](02-identity-networking-and-ai-security.md) · [Course Hub](README.md) · [Next: Module 04 — AI Compute & Agentic / RAG Workloads →](04-compute-and-agentic-rag.md)
