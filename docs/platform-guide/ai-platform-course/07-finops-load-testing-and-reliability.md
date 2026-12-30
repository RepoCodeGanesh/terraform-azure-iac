# Module 07 — FinOps, Load Testing & Reliability

> **Weight:** `10%` | **Reading Time:** `~35 min` | **Level:** Senior / Staff | **Lab:** Live Cost Leak Audit (`$0`)
>
> **Navigation:** [← Module 06](06-llmops-evals-and-observability.md) · [Course Hub](README.md) · [Next: Module 08 — Senior & Staff Interview Mastery →](08-senior-staff-interview-mastery.md)

### Learning Objectives
By the end of this module, you will be able to:
1. Build a **realistic monthly AI & compute cost sheet** (tokens, caching savings, compute, storage, idle overhead).
2. Execute a **systematic idle-leak hunt** — catching the sneaky Azure resources that bill 24/7 even when stopped!
3. Run **AI-specific load tests** measuring **TPM/RPM quota** (not just HTTP RPS!), TTFT, failover time, and cache efficiency.
4. Design **Disaster Recovery (RTO / RPO)** and **multi-region / multi-cloud resiliency** for enterprise AI platforms.

---

![AI and Cloud FinOps — 5 Cost Levers and Real Apps-prod Idle Leak Discovery](../../images/ai-09-finops-cost-levers.svg)

## 7.1 Analogy: Closing the Silent Water Leaks Before Buying a Bigger Tank

Teams spend weeks debating `₹0.20` differences per million tokens while leaving a **`₹1,109/mo` Databricks NAT Gateway** and **`₹2,115/mo` orphaned Azure ML disk + ACR** running 24/7! **Always hunt idle waste first, then optimize tokens.**

---

## 7.2 Worked Monthly Cost Sheet (How to Estimate Like a Staff Engineer)

### Formula for Any GenAI Feature
```text
Monthly LLM Cost = Requests/mo × (1 - CacheHitRate)
                   × [ (AvgInputTok / 1M × $InRate) + (AvgOutputTok / 1M × $OutRate) ]
```

### Example: Internal Copilot (100,000 queries/month, avg 2,000 input / 400 output tokens)
*(Illustrative relative numbers to teach the math — plug in live Azure pricing for real quotes!)*

| Optimization Step | Hit Rate / Model Mix | Relative Token Cost | Savings Lever |
| :--- | :--- | :---: | :--- |
| **Baseline** (all frontier model, no cache) | 100% Frontier, 0% cache | `100%` | None |
| **+ Model-Tier Routing** | 70% `nano`/`mini` · 30% Frontier | `~38%` | Route simple Qs, FAQs & classifications to `nano`/`mini`! |
| **+ L1/L2 Semantic Cache** | 30% cache hit (`$0.00` repeat!) | `~27%` | Embed & cache cosine ≥ 0.90 queries |
| **+ Prompt Trimming / Top-K Tuning** | `2000 → 1200` input tokens | `~18%` | Better Hybrid RRF retrieval → send fewer noisy chunks! |
| **Total Reduction** | — | **~82% lower LLM bill!** | Before even touching PTU discounts! |

> [!IMPORTANT]
> **Notice the hidden RAG win:** Better **Hybrid Search (RRF)** doesn't just boost accuracy — sending the **3 best chunks instead of 10 noisy chunks** slashes input token costs by **40–60%** *and* lowers TTFT!

---

## 7.3 The Sneaky Idle-Cost Checklist (Real `Apps-prod` Case Study!)

**Never trust "Stopped" = "$0"!** Inspect Azure Cost Analysis grouped by **Resource** AND **Meter**:

| Sneaky Resource | Why It Still Bills When "Stopped / Idle" | Real Cost Found (Dec 2026) | Fix |
| :--- | :--- | :---: | :--- |
| **Managed OS Disk (`P10 LRS SSD`)** | Stopping a VM/Azure ML Compute Instance stops CPU, **not** the 128 GiB Premium SSD | **₹1,680.99** | Delete compute **with OS disk** (or delete unused RG) |
| **Databricks Managed `nat-gateway` + `nat-gw-public-ip`** | Default NPIP provisions a Standard NAT Gateway 24/7 even with **0 clusters** (data = `₹0.06`!) | **₹1,109.32** | Set `enable_databricks = false` in Terraform |
| **Auto-Created Basic ACR** | Fixed daily registry fee created automatically by Azure ML | **₹434.05** | Delete unused ACR / RG |
| **AKS Standard Load Balancer** | Idle LB rule fee even while AKS is stopped | **₹115.12** | Expected if AKS retained; `0` only if deleted |
| **Azure Firewall / Bastion / App GW** | Fixed hourly platform fee (`~$300–$900+/mo`) | *Avoided!* | Reserve empty Hub subnets (`$0`) in labs |

> **Real Portfolio Result:** Dropping `ml-ai300` + flipping `enable_databricks = false` cuts `Apps-prod` from **`₹3,493.04/mo` → `~₹268/mo` (92.3% waste eliminated!)**.

---

## 7.4 AI-Specific Load Testing (Forget Pure HTTP RPS!)

Classic web apps break on CPU/DB connections. **LLM apps break on TPM (Tokens Per Minute) & RPM!**

| What to Measure | Why Classic Load Tests Miss It | Target Verification |
| :--- | :--- | :--- |
| **TPM Consumption** | 5 concurrent users sending 8k-token PDFs eat **40k TPM** instantly! | Confirm `429` kicks in cleanly & LiteLLM fails over |
| **TTFT under Concurrency** | Average latency looks fine while streaming P95 stalls at 8s | Validate streaming TTFT `< 1.5s` at peak concurrency |
| **Cache Warm vs. Cold** | Testing 1 repeated prompt gives fake `50ms` P95! | Test mix of unique queries + realistic repeats |
| **Scale-Up Lag** | KEDA / ACA takes 30–90s to spin up new pods | Ensure queue/retry buffers absorb cold start bursts |

### Quick Python Concurrency Check Pattern (Concept)
* Run **two passes** with `locust` or `k6`: **Pass A** (100% unique prompts → tests real TPM & failover) and **Pass B** (70% unique / 30% paraphrased repeats → tests semantic cache savings).

---

## 7.5 Reliability, DR, RTO & RPO Design

| Layer | Failure Scenario | Recovery Pattern | Typical Target |
| :--- | :--- | :--- | :--- |
| **LLM Endpoint** | Region `429` storm / Azure OpenAI outage | LiteLLM active-passive cross-region / cross-vendor failover | **RTO: seconds** |
| **Vector DB / Index** | Corrupted index / zone failure | Automated re-index from immutable ADLS Gen2 / Blob source + disk snapshots | **RPO: minutes–hrs** |
| **Session State (Cosmos)** | Regional outage | Multi-region write / serverless geo-backup | **RPO: < 5 min** |
| **Infra & Config** | Bad apply / accidental delete | Git revert + Terraform golden pipeline + remote state backups | **RTO: < 30 min** |
| **Billing Lock** | `Warned` / `ReadOnlyDisabledSubscription` *(Incident #86!)* | Budget alerts + verified auto-pay / backup card + live ARM check | **Prevent!** |

---

## 7.6 Spot the Production Bug!

> [!WARNING]
> **Scenario:** A team load-tests their new RAG chatbot with `k6` sending the exact same question `"What is our leave policy?"` 500 times/second. It reports **`45ms` P95 latency and `$0.01` total cost**, so they approve launch. On launch day, it collapses in 3 minutes! **Why?**
>
> <details>
> <summary><b>Reveal Answer</b></summary>
> Every single request hit the <b>semantic cache</b>! They never tested <b>unique queries</b> against real <b>Azure OpenAI TPM/RPM quota</b>, retrieval latency, or <code>429</code> failover. <b>Fix:</b> Always test with a realistic mix of unique, varied-length prompts (cold cache!) to find true TPM ceilings and P95 TTFT.
> </details>

---

## 7.7 Hands-On Lab 7 — Run Your Own Idle-Cost Audit (`$0` Cost)

1. **List all Resource Groups in `Apps-prod`:**
   ```powershell
   az group list --subscription "f4ffefe1-d689-4059-969c-ccc73e2a11d4" --query "[].{name:name,location:location}" -o table
   ```
2. **Hunt unattached Managed Disks (classic silent biller!):**
   ```powershell
   az disk list --subscription "f4ffefe1-d689-4059-969c-ccc73e2a11d4" --query "[?managedBy==null].{name:name,rg:resourceGroup,gb:diskSizeGb,sku:sku.name}" -o table
   ```
3. **Hunt unused Public IPs & NAT Gateways:**
   ```powershell
   az network nat gateway list --subscription "f4ffefe1-d689-4059-969c-ccc73e2a11d4" --query "[].{name:name,rg:resourceGroup}" -o table
   ```
4. **Verify `$15/mo` FinOps budgets exist across all 4 subscriptions:**
   ```powershell
   Select-String -Path "platform\*\finops_budgets.tf","workloads\*\finops_budgets.tf" -Pattern "amount" -ErrorAction SilentlyContinue
   ```

---

## 7.8 Knowledge Check (10 Questions)

<details><summary><b>Q1. Why does improving RAG retrieval precision also reduce LLM token bills?</b></summary>
<b>Answer:</b> Higher precision means sending the top 3 relevant chunks instead of 10 noisy chunks — cutting input token costs and speeding up TTFT simultaneously.
</details>
<details><summary><b>Q2. List 4 Azure resources that keep billing even when VMs/clusters are stopped.</b></summary>
<b>Answer:</b> Managed OS Disks (`P10` Premium SSDs), Basic/Standard ACRs, Standard Load Balancers, and NAT Gateways + Static Public IPs.
</details>
<details><summary><b>Q3. Why does `Apps-prod` show `nat-gateway` billing `~₹998/mo` when `data processed` is only `₹0.06`?</b></summary>
<b>Answer:</b> Azure NAT Gateway charges a <b>fixed hourly gateway fee (~$0.045/hr)</b> simply for existing — independent of traffic volume!
</details>
<details><summary><b>Q4. What metric replaces pure HTTP RPS when load-testing LLM APIs?</b></summary>
<b>Answer:</b> <b>TPM (Tokens Per Minute)</b> and <b>RPM (Requests Per Minute)</b>, plus <b>TTFT</b> under realistic unique-query concurrency.
</details>
<details><summary><b>Q5. Why must load tests use varied unique prompts instead of repeating one question?</b></summary>
<b>Answer:</b> Repeating one question hits the semantic/prompt cache and hides true retrieval latency, real TPM quota consumption, and `429` failover behavior.
</details>
<details><summary><b>Q6. What is the difference between RTO and RPO?</b></summary>
<b>Answer:</b> <b>RTO (Recovery Time Objective)</b> = max acceptable <i>downtime</i>. <b>RPO (Recovery Point Objective)</b> = max acceptable <i>data loss</i> measured in time.
</details>
<details><summary><b>Q7. Why is backing up your vector DB easier when ADLS Gen2 / Blob Storage is the source of truth?</b></summary>
<b>Answer:</b> Vector indexes are derived artifacts — if Qdrant or AI Search corrupts, you can rebuild deterministically from versioned source documents in immutable ADLS Gen2.
</details>
<details><summary><b>Q8. What single billing check prevents `403 AuthorizationPermissionMismatch` surprises on remote Terraform state?</b></summary>
<b>Answer:</b> Alerts on overdue invoices + backup payment method + checking live ARM subscription state (`Enabled` vs `Warned`).
</details>
<details><summary><b>Q9. Which 2 AI FinOps levers usually deliver the fastest 50%+ cost drop with zero UX damage?</b></summary>
<b>Answer:</b> <b>Model-tier routing</b> (route simple queries to `nano`/`mini` instead of frontier) + <b>semantic caching</b> (`0.90` cosine threshold for repeat queries).
</details>
<details><summary><b>Q10. Why keep `AzureFirewallSubnet` reserved in Hub VNet without deploying the Firewall in personal labs?</b></summary>
<b>Answer:</b> Empty subnets cost <b>$0.00/mo</b>, preserve the enterprise IP plan/architecture for future expansion, and save ~$900+/mo in lab billing.
</details>

---

**Navigation:** [← Module 06](06-llmops-evals-and-observability.md) · [Course Hub](README.md) · [Next: Module 08 — Senior & Staff Interview Mastery →](08-senior-staff-interview-mastery.md)
