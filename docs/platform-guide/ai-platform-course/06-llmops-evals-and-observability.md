# Module 06 — LLMOps, Evals & 2-Layer Observability

> **Weight:** `15%` | **Reading Time:** `~40 min` | **Level:** Senior / Staff | **Lab:** KQL Queries & OTel Trace Audit
>
> **Navigation:** [← Module 05](05-governance-and-cicd.md) · [Course Hub](README.md) · [Next: Module 07 →](07-finops-load-testing-and-reliability.md)

### Learning Objectives
By the end of this module, you will be able to:
1. Build a **2-layer observability stack**: **GenAI OTel v4/v5 (`Langfuse` / App Insights)** + **Infra (`Azure Monitor` / `Container Insights` / `LAW`)**.
2. Write **8 real KQL queries** for AI latency, `429` throttling, dependency waterfalls, AKS pod restarts, and APIM diagnostics.
3. Define meaningful **AI SLOs & SLIs** (**TTFT**, **TPOT**, **cache hit ratio**, **groundedness**, **cost/query**).
4. Operationalize the **6-tier GenAI eval pyramid**: unit tests → **Golden Datasets** (`--max-cost 0.05`) → **Ragas Triad** → **PyRIT red teaming** → live feedback scores.

---

![LLMOps Observability and CI/CD Eval Pyramid — PyRIT, Ragas, Langfuse OTel and Azure Container Insights](../../images/ai-03-llmops-eval-and-observability.jpg)

## 6.1 Analogy: Flight Recorder + Crash-Test Dummies

Traditional monitoring answers *"is the plane still in the air?"* (CPU, RAM, HTTP 500s). **LLMOps tracing & evals** answer *"is the pilot hallucinating, wasting fuel, or ignoring safety manuals?"*

---

## 6.2 AI SLOs & SLIs (What to Measure Beyond "Uptime")

| Metric | Target Example | Why It Matters |
| :--- | :--- | :--- |
| **TTFT** *(Time To First Token)* | `< 1.0s` (streaming) | Shapes perceived speed far more than total generation time |
| **TPOT** *(Time Per Output Token)* | `< 40 ms/token` | Determines smooth reading pace during streaming |
| **End-to-End P95 / P99** | `< 3.5s` / `< 6.0s` | Split **retrieval time** vs **LLM generation** vs **guardrail** |
| **Cache Hit Ratio** | `20–40%` on FAQ bots | Directly cuts LLM bill & delivers `< 50ms` responses |
| **`429` / Failover Rate** | `< 2%` primary failover | Early signal you're approaching TPM/RPM quota |
| **Cost per 1,000 Queries** | Budget threshold | Spots prompt bloat or recursive agent loops instantly |
| **Ragas Faithfulness / Recall** | `>= 0.85` / `>= 0.80` | Guards against silent hallucination drift |
| **User Feedback Score (👍/👎)** | `>= 85%` positive | Real-world ground truth closing the eval loop |

---

## 6.3 OpenTelemetry `gen_ai.*` Semantic Conventions & Langfuse v4/v5

Standardize span attributes so you stay vendor-portable across **Langfuse**, **Application Insights**, **Arize**, or **Grafana Tempo**:

```python
with langfuse.start_as_current_span(name="compliance-rag-query") as span:
    span.update(
        metadata={"prompt_version": "v2.4.0", "cache_hit": False},
    )
    with langfuse.start_as_current_generation(
        name="llm-synthesize",
        model="gpt-5.4-nano",
    ) as gen:
        response = llm.invoke(messages)
        gen.update(
            output=response.content,
            usage_details={"input": response.input_tokens, "output": response.output_tokens},
            cost_details={"total": response.cost_usd},
        )
# Wire UI ThumbsUp / ThumbsDown straight to POST /compliance/feedback -> langfuse.create_score()
```

> [!TIP]
> **Two-Layer Simplicity Wins:** In BankCompliance, we retired unused duplicate `prometheus-fastapi-instrumentator` + extra App Insights resources and kept **2 clean layers**:
> 1. **Langfuse Cloud US (OTel v4/v5):** LLM waterfall traces, token cost, `prompt_version`, cache hits, user 👍/👎 scores.
> 2. **Azure Container Insights (`law-ht-ss-p-cin-01`):** AKS pod CPU/memory/logs, APIM diagnostics, ADF & ADLS audit logs.

---

## 6.4 8 Real KQL Queries (Copy-Paste Starter Pack!)

```kusto
// 1. P50 / P95 / P99 dependency latency (spot slow LLM or Search calls)
dependencies
| where timestamp > ago(24h)
| summarize p50=percentile(duration,50), p95=percentile(duration,95), p99=percentile(duration,99), calls=count() by target
| order by p95 desc

// 2. Detect silent 401/404/429 failover hops hidden behind 200 OK responses!
dependencies
| where timestamp > ago(24h) and resultCode in ("401", "404", "429", "500", "503")
| summarize count() by target, resultCode, bin(timestamp, 15m)
| order by timestamp desc

// 3. Reconstruct one full request waterfall by operation_Id
union requests, dependencies, exceptions, traces
| where operation_Id == "<PASTE_OPERATION_ID>"
| project timestamp, itemType, name, target, duration, resultCode, success
| order by timestamp asc

// 4. API endpoint error rate & latency (requests table)
requests
| where timestamp > ago(24h)
| summarize total=count(), failed=countif(success == false), p95=percentile(duration,95) by name
| extend errorRatePct = round(100.0 * failed / total, 2)
| order by failed desc

// 5. AKS pod stderr / crash investigation (ContainerLogV2)
ContainerLogV2
| where TimeGenerated > ago(2h) and LogSource == "stderr"
| project TimeGenerated, PodName, ContainerName, LogMessage
| order by TimeGenerated desc
| take 50

// 6. AKS pods stuck restarting / OOMKilled (KubePodInventory)
KubePodInventory
| where TimeGenerated > ago(6h) and PodRestartCount > 0
| summarize maxRestarts=max(PodRestartCount) by Name, Namespace, PodStatus
| order by maxRestarts desc

// 7. APIM gateway requests & HTTP status breakdown (ApiManagementGatewayLogs)
ApiManagementGatewayLogs
| where TimeGenerated > ago(24h)
| summarize calls=count(), avgMs=avg(TotalTime) by OperationId, ResponseCode
| order by calls desc

// 8. Top exceptions in Python Function App / Backend
exceptions
| where timestamp > ago(24h)
| summarize hits=count() by type, outerMessage
| order by hits desc
```

---

## 6.5 The GenAI Evaluation Triad (Ragas) + PyRIT Red Teaming

| Ragas Metric | Question It Answers | Low Score Means… |
| :--- | :--- | :--- |
| **Faithfulness** | Is every claim in the answer supported by the retrieved chunks? | **Hallucination!** (Auditor/prompt/chunk issue) |
| **Answer Relevance** | Does the answer actually address what the user asked? | Off-topic, evasive, or verbose fluff |
| **Context Recall** | Did retrieval fetch *all* the right chunks needed to answer? | **Retrieval bug!** (Chunking/Hybrid RRF/top-k issue) |

### Controlling Eval Cost in CI/CD
* **Every commit:** Free deterministic unit tests + schema checks + mock LLM calls.
* **PR / Release:** Small curated **Golden Dataset** (20–50 representative Q&As) with a **hard budget cap (`--max-cost 0.05`)**!
* **Scheduled / Pre-Major Launch:** **PyRIT** automated adversarial red teaming (jailbreaks, indirect prompt injection, PII extraction attempts).
* **Production:** Sample 5–10% online traces + **100% of 👎 user-flagged traces** → promote real failures back into the Golden Dataset! *(That's the LLMOps flywheel!)*

---

## 6.6 Spot the Production Bug!

> [!WARNING]
> **Scenario:** Your dashboard shows **100% HTTP `200 OK`** on `/chat`, yet users complain answers suddenly feel **1 second slower** than last week. **Where do you look first?**
>
> <details>
> <summary><b>Reveal Answer</b></summary>
> Run <b>KQL Query #2 &amp; #3</b> (<code>dependencies</code> by <code>operation_Id</code>) or inspect the <b>Langfuse OTel waterfall</b>! In real TaxBot Incident #84, <code>200 OK</code> masked <b>4 silent failover hops per request</b> (stale API key <code>401</code>, retired Groq model <code>404</code>, Gemini <code>400</code>) wasting ~1s before succeeding on Managed Identity <code>gpt-5.4-nano</code>!
> </details>

---

## 6.7 Hands-On Lab 6 — Inspect Eval & OTel Instrumentation (`$0` Cost)

1. **Locate the BankCompliance eval suite & golden dataset:**
   ```powershell
   Get-ChildItem "app\bank-compliance\eval" -Recurse | Select-Object FullName
   ```
2. **Verify cache-hit tracing and feedback wiring in backend:**
   ```powershell
   Select-String -Path "app\bank-compliance\backend\**\*.py" -Pattern "cache_hit|create_score|trace_id" -ErrorAction SilentlyContinue
   ```
3. **Check diagnostic settings across workloads (LAW target = `law-ht-ss-p-cin-01`):**
   ```powershell
   Select-String -Path "workloads\**\*.tf" -Pattern "azurerm_monitor_diagnostic_setting"
   ```

---

## 6.8 Knowledge Check (10 Questions)

<details><summary><b>Q1. What is the difference between TTFT and end-to-end latency?</b></summary>
<b>Answer:</b> <b>TTFT (Time To First Token)</b> is how long until the user sees the <i>first</i> streamed word (controls perceived speed). End-to-end latency is until the entire answer finishes generating.
</details>
<details><summary><b>Q2. Your RAG bot cites the right facts from retrieved chunks, yet users say it's missing the key paragraph from page 4 of the PDF. Which Ragas metric drops?</b></summary>
<b>Answer:</b> <b>Context Recall!</b> Faithfulness can still be high if the model faithfully summarizes the incomplete chunks — the bug is in <b>retrieval/chunking</b>, not generation.
</details>
<details><summary><b>Q3. What if Context Recall is 0.95 (right PDF retrieved!), yet the answer invents a fake ₹50,000 penalty? Which metric drops?</b></summary>
<b>Answer:</b> <b>Faithfulness!</b> The right data reached the model, but the LLM hallucinated beyond the context. Tighten prompt grounding, lower temperature, or add an Auditor reflection step.
</details>
<details><summary><b>Q4. Why run PyRIT red teaming on a schedule/release rather than every tiny commit?</b></summary>
<b>Answer:</b> Adversarial multi-turn red teaming makes many LLM calls (slow + higher token cost). Run free unit tests on every commit, capped Golden Dataset Ragas (`--max-cost 0.05`) on PRs, and PyRIT on major model/prompt changes or nightly.
</details>
<details><summary><b>Q5. What is the "LLMOps flywheel" with UI 👍/👎 feedback?</b></summary>
<b>Answer:</b> Real user thumbs-down traces (linked via `trace_id`) reveal edge cases your synthetic tests missed → anonymize/review them → add them permanently into the **Golden Dataset** so the same bug never regresses!
</details>
<details><summary><b>Q6. Why prefer OpenTelemetry `gen_ai.*` semantic conventions over proprietary vendor SDK calls everywhere?</b></summary>
<b>Answer:</b> Keeps your instrumentation portable — switching from Langfuse to App Insights, Arize, or Grafana Tempo requires changing exporters, not rewriting app tracing code.
</details>
<details><summary><b>Q7. In KQL, which column stitches `requests`, `dependencies`, `exceptions`, and `traces` into one waterfall?</b></summary>
<b>Answer:</b> <b><code>operation_Id</code></b> (W3C Trace Context / `traceparent`!).
</details>
<details><summary><b>Q8. What single risk happens if you alert only on HTTP `5xx` error rates for an AI gateway?</b></summary>
<b>Answer:</b> You miss silent <b>failover latency storms</b> (`200 OK` hiding 401/404/429 hops) and <b>quality/cost regressions</b> (hallucinations or runaway token usage).
</details>
<details><summary><b>Q9. Why should cache-hit responses emit a trace with `cache_hit=True` and a valid `trace_id`?</b></summary>
<b>Answer:</b> Otherwise cache hit ratio metrics are blind, latency percentiles look falsely slow, and UI feedback buttons hide or fail (real Incident #81!).
</details>
<details><summary><b>Q10. How do you distinguish an AKS pod crash from a Python code bug in Log Analytics?</b></summary>
<b>Answer:</b> Query <code>KubePodInventory</code> (restarts, `OOMKilled` vs `Error` exit codes) + <code>ContainerLogV2</code> filtered by `LogSource == "stderr"` for Python tracebacks.
</details>

---

**Navigation:** [← Module 05](05-governance-and-cicd.md) · [Course Hub](README.md) · [Next: Module 07 — FinOps, Load Testing & Reliability →](07-finops-load-testing-and-reliability.md)
