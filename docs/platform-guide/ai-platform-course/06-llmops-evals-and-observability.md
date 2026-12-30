# Module 06 — LLMOps, Evals & 2-Layer Observability

> **Exam Weight:** `15%` | **Reading Time:** `~45 min` | **Level:** Complete Foundation → Senior / Staff | **Format:** What Is It → Types → When to Use → How It Works → Lab → Quiz
>
> **Navigation:** [← Module 05](05-governance-and-cicd.md) · [Course Hub](README.md) · [Next: Module 07 →](07-finops-load-testing-and-reliability.md)

### Learning Objectives
By the end of this module, you will be able to:
1. Explain **what observability & telemetry are** and distinguish **all 4 telemetry types** (`Logs`, `Metrics`, `Traces`, `Events`).
2. Compare **SLI vs. SLO vs. SLA vs. Error Budget** — and define AI-specific metrics (**TTFT**, **TPOT**, **groundedness**, **cost/1k queries**).
3. Build a clean **2-layer observability stack** (**OpenTelemetry `gen_ai.*` → Langfuse** + **Azure Container Insights / LAW**) and run **8 real KQL queries**.
4. Distinguish **all 6 types of AI Evaluation** (Unit, Deterministic, LLM-as-Judge, Ragas Triad, Human Feedback, PyRIT Red Teaming).

---

![LLMOps Observability and CI/CD Eval Pyramid — PyRIT, Ragas, Langfuse OTel and Azure Container Insights](../../images/ai-03-llmops-eval-and-observability.jpg)

## 6.1 Observability, Telemetry & Reliability Definitions

### What Is Observability?
**Observability** is the ability to understand *why* a live system is slow, wrong, or failing — just by inspecting the data it emits, without logging into servers or guessing. For AI apps, uptime alone is useless: a bot can return **`200 OK`** while hallucinating or wasting 1 second on silent `401` failovers!

### The 4 Types of Telemetry Data
| Telemetry Type | What It Is | Example in an Azure AI Platform |
| :--- | :--- | :--- |
| **1. Logs** | Timestamped text/JSON records of discrete events | Python traceback, APIM gateway log, `ContainerLogV2` stderr |
| **2. Metrics** | Numeric measurements aggregated over time (cheap!) | `cpu_pct`, `429_count`, `tokens_per_min`, `cache_hit_ratio` |
| **3. Traces (Spans)** | End-to-end waterfall of 1 request across services via `operation_Id` / `traceparent` | APIM → Guardrail (`3ms`) → Qdrant (`40ms`) → LLM (`900ms`) |
| **4. Events / Scores** | Business/quality signals tied to a trace | User clicked **👍 / 👎** (`cache_hit=True`, `prompt_version=v2.4`) |

### SLI vs. SLO vs. SLA vs. Error Budget (Never Mix These Up!)
| Term | What It Is | Plain-English Example |
| :--- | :--- | :--- |
| **SLI** *(Indicator)* | The **exact metric** you measure | `% of /chat calls with TTFT < 1.5s` |
| **SLO** *(Objective)* | Your **internal target** for that SLI | `99.5% of /chat calls have TTFT < 1.5s` |
| **SLA** *(Agreement)* | **External contract** with penalty if missed | `99.9% uptime or customer gets bill credit` |
| **Error Budget** | Allowed failure buffer (`100% − SLO`) | `0.5%` budget → if burned, freeze new features & fix reliability! |

### Key AI-Specific Metrics
* **TTFT (Time To First Token):** How fast the user sees the *first* streamed word (`< 1.0–1.5s` feels instant).
* **TPOT (Time Per Output Token):** Speed per token once streaming starts (`< 40ms/token`).
* **Token Cost / 1k Queries:** Spots prompt bloat or runaway loops fast.
* **Cache Hit Ratio:** `%` served at `$0.00` LLM cost from L1/L2 cache.

---

## 6.2 OpenTelemetry (`gen_ai.*`) & The 2-Layer Observability Stack

### What Is OpenTelemetry (OTel)?
**OpenTelemetry** is an open, vendor-neutral standard for emitting traces, metrics, and logs. Using **`gen_ai.*` semantic conventions** means your app emits standard spans — you can swap **Langfuse**, **Application Insights**, **Arize**, or **Grafana Tempo** without rewriting app code!

### Types of Observability Layers (This Repo's Clean 2-Layer Standard)
1. **Layer 1 — GenAI / LLMOps Layer (`Langfuse Cloud US`, OTel v4/v5):** Prompt/response waterfalls, latency, token usage, `cost_details`, `prompt_version`, `cache_hit`, and **UI 👍/👎 feedback scores**.
2. **Layer 2 — Infrastructure & Platform Layer (`Azure Container Insights` + `law-ht-ss-p-cin-01`):** AKS pod CPU/memory/logs, APIM gateway logs, ADF pipeline runs, ADLS Gen2 audit logs.

```python
with langfuse.start_as_current_span(name="compliance-rag-query") as span:
    span.update(metadata={"prompt_version": "v2.4.0", "cache_hit": False})
    with langfuse.start_as_current_generation(name="llm-synthesize", model="gpt-5.4-nano") as gen:
        response = llm.invoke(messages)
        gen.update(
            output=response.content,
            usage_details={"input": response.input_tokens, "output": response.output_tokens},
            cost_details={"total": response.cost_usd},
        )
```

---

## 6.3 8 Real KQL Queries (Copy-Paste Starter Pack)

**What is KQL?** **Kusto Query Language** — the read-only pipeline language (`table | where ... | summarize ...`) used in **Azure Log Analytics**, **Application Insights**, and **Azure Data Explorer**.

```kusto
// 1. P50 / P95 / P99 dependency latency (spot slow LLM / Search calls)
dependencies
| where timestamp > ago(24h)
| summarize p50=percentile(duration,50), p95=percentile(duration,95), p99=percentile(duration,99), calls=count() by target
| order by p95 desc

// 2. Catch silent 401/404/429 failover hops hidden behind 200 OK!
dependencies
| where timestamp > ago(24h) and resultCode in ("401", "404", "429", "500", "503")
| summarize count() by target, resultCode, bin(timestamp, 15m)
| order by timestamp desc

// 3. Reconstruct 1 full request waterfall using W3C operation_Id
union requests, dependencies, exceptions, traces
| where operation_Id == "<PASTE_OPERATION_ID>"
| project timestamp, itemType, name, target, duration, resultCode, success
| order by timestamp asc

// 4. Endpoint error rate & latency
requests
| where timestamp > ago(24h)
| summarize total=count(), failed=countif(success == false), p95=percentile(duration,95) by name
| extend errorRatePct = round(100.0 * failed / total, 2)
| order by failed desc

// 5. AKS pod stderr tracebacks (ContainerLogV2)
ContainerLogV2
| where TimeGenerated > ago(2h) and LogSource == "stderr"
| project TimeGenerated, PodName, ContainerName, LogMessage
| order by TimeGenerated desc | take 50

// 6. AKS pods restarting / OOMKilled (KubePodInventory)
KubePodInventory
| where TimeGenerated > ago(6h) and PodRestartCount > 0
| summarize maxRestarts=max(PodRestartCount) by Name, Namespace, PodStatus
| order by maxRestarts desc

// 7. APIM gateway status breakdown
ApiManagementGatewayLogs
| where TimeGenerated > ago(24h)
| summarize calls=count(), avgMs=avg(TotalTime) by OperationId, ResponseCode
| order by calls desc

// 8. Top Python exceptions
exceptions
| where timestamp > ago(24h)
| summarize hits=count() by type, outerMessage
| order by hits desc
```

---

## 6.4 All 6 Types of AI Evaluation (Evals-as-Code)

### What Is LLM Evaluation?
Traditional software tests assert exact equality (`assert 2 + 2 == 4`). LLMs produce **natural language**, so the same question can have 5 valid phrasings. **Evals** systematically measure quality, groundedness, safety, and cost *before* and *after* every change.

| Eval Type | How It Works | Cost / Speed | When to Run |
| :--- | :--- | :---: | :--- |
| **1. Unit & Schema Tests** | Deterministic asserts (Pydantic JSON, regex, PII mask, tax math) | **Free / ms** | Every single commit |
| **2. Golden Dataset Eval** | Fixed curated list of Q&As with known expected answers/sources | Low (`--max-cost 0.05`) | Every PR / release |
| **3. LLM-as-a-Judge / Ragas Triad** | Strong judge LLM grades **Faithfulness**, **Answer Relevance**, **Context Recall** | Low–Medium | PR / release gate |
| **4. Human Feedback (Online)** | Real UI **👍 / 👎** scores linked to `trace_id` | Free (live users) | Continuously in prod |
| **5. Red Teaming (`PyRIT`)** | Automated multi-turn jailbreaks, prompt injection & PII extraction | Higher | Scheduled / major release |
| **6. Offline vs. Online A/B** | Compare Prompt A vs Prompt B on Golden Set (offline) or Canary users (online) | Low–Medium | Before full rollout |

### The Ragas Triad — Quick Diagnosis Table
| Low Metric | What Actually Broke | Fix First |
| :--- | :--- | :--- |
| **Context Recall** | Right PDF chunks were **never retrieved** | Chunking, top-k, Hybrid RRF, metadata filters |
| **Faithfulness** | Right chunks retrieved, **LLM invented extra facts** | Tighter grounding prompt, lower temp, Auditor agent |
| **Answer Relevance** | Answer dodged or padded the user's question | Clearer prompt instructions, intent routing |

---

## 6.5 Spot the Production Bug!

> [!WARNING]
> **Scenario:** Your `/chat` endpoint reports **100% HTTP `200 OK`**, yet users say answers suddenly take **1 second longer**. **Where do you look first?**
>
> <details>
> <summary><b>Reveal Answer</b></summary>
> Run <b>KQL Queries #2 &amp; #3</b> (<code>dependencies</code> by <code>operation_Id</code>) or check your <b>Langfuse OTel waterfall</b>! In real TaxBot Incident #84, <code>200 OK</code> masked <b>4 silent failover hops per call</b> (stale key <code>401</code>, retired Groq model <code>404</code>, Gemini <code>400</code>) wasting ~1s before succeeding on Managed Identity <code>gpt-5.4-nano</code>!
> </details>

---

## 6.6 Hands-On Lab 6 — Inspect Evals & OTel Wiring (`$0` Cost)

```powershell
Get-ChildItem "app\bank-compliance\eval" -Recurse | Select-Object FullName
Select-String -Path "app\bank-compliance\backend\**\*.py" -Pattern "cache_hit|create_score|trace_id" -ErrorAction SilentlyContinue
Select-String -Path "workloads\**\*.tf" -Pattern "azurerm_monitor_diagnostic_setting"
```

### Part B — Practical Build Deliverable (Hands-On)
* **Deliverable:** Run the Golden Dataset evaluation script locally (capped at `--max-cost 0.05`) + run KQL Queries #1 and #2 inside your Log Analytics / App Insights workspace, recording actual P50/P95 latency, cache hit rate, and Faithfulness/Recall scores in a short Markdown report.
* **Acceptance Criteria:** Saved report shows measurable baseline scores, zero unmasked PII in traces, and verifies whether any silent `401`/`404`/`429` dependency hops occurred behind `200 OK`.
* **Estimated Cost & Cleanup:** `<= $0.05` (capped eval run). Delete any temporary test trace tags if created.

### Official Microsoft Learn References
* [AI-300 Study Guide — MLOps & GenAIOps](https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/ai-300)
* [OpenTelemetry Semantic Conventions for GenAI](https://opentelemetry.io/docs/specs/semconv/gen-ai/)

---

## 6.7 Knowledge Check (10 Questions)

<details><summary><b>Q1. What are the 4 types of telemetry data?</b></summary>
<b>Answer:</b> <b>Logs</b>, <b>Metrics</b>, <b>Traces (Spans)</b>, and <b>Events / Quality Scores</b> (like 👍/👎).
</details>
<details><summary><b>Q2. Explain SLI vs. SLO vs. SLA vs. Error Budget.</b></summary>
<b>Answer:</b> <b>SLI</b> = measured metric; <b>SLO</b> = internal target; <b>SLA</b> = external contract with penalties; <b>Error Budget</b> = allowed failure margin (`100% − SLO`).
</details>
<details><summary><b>Q3. What is the difference between TTFT and TPOT?</b></summary>
<b>Answer:</b> <b>TTFT</b> = delay until first streamed token (perceived speed). <b>TPOT</b> = time per subsequent output token (reading smoothness).
</details>
<details><summary><b>Q4. Right PDF was retrieved, yet the answer invented a fake ₹50,000 fine. Which Ragas metric drops?</b></summary>
<b>Answer:</b> <b>Faithfulness</b> (hallucination beyond retrieved context).
</details>
<details><summary><b>Q5. The answer didn't hallucinate, yet missed the crucial rule on page 4. Which Ragas metric drops?</b></summary>
<b>Answer:</b> <b>Context Recall</b> (retrieval/chunking bug — page 4 wasn't fetched!).
</details>
<details><summary><b>Q6. Which column stitches `requests`, `dependencies`, `exceptions`, and `traces` in KQL?</b></summary>
<b>Answer:</b> <b><code>operation_Id</code></b> (W3C Trace Context / `traceparent`).
</details>
<details><summary><b>Q7. What are the 6 types of AI evaluation?</b></summary>
<b>Answer:</b> Unit/Schema tests, Golden Dataset evals, LLM-as-Judge / Ragas Triad, Human Feedback (online), Red Teaming (`PyRIT`), and Offline/Online A/B tests.
</details>
<details><summary><b>Q8. Why standardize on OpenTelemetry `gen_ai.*` instead of vendor-only calls?</b></summary>
<b>Answer:</b> Keeps code vendor-portable — swap Langfuse, App Insights, or Grafana Tempo by changing exporters only.
</details>
<details><summary><b>Q9. What is the LLMOps flywheel?</b></summary>
<b>Answer:</b> Real prod 👎 feedback traces → reviewed & anonymized → promoted into the Golden Dataset so the exact same failure never regresses!
</details>
<details><summary><b>Q10. Why alert on silent dependency `401`/`404`/`429` even when endpoint HTTP status is `200 OK`?</b></summary>
<b>Answer:</b> Fallback cascades hide errors behind `200 OK` while silently adding seconds of latency and risking total outage if the backup model also fails (Incident #84).
</details>

---

**Navigation:** [← Module 05](05-governance-and-cicd.md) · [Course Hub](README.md) · [Next: Module 07 — FinOps, Load Testing & Reliability →](07-finops-load-testing-and-reliability.md)
