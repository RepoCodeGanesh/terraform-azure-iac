# Module 07 — FinOps, Load Testing & Reliability

> **Exam Weight:** `10%` | **Reading Time:** `~40 min` | **Level:** Complete Foundation → Senior / Staff | **Format:** What Is It → Types → When to Use → How It Works → Lab → Quiz
>
> **Navigation:** [← Module 06](06-llmops-evals-and-observability.md) · [Course Hub](README.md) · [Next: Module 08 — Senior & Staff Interview Mastery →](08-senior-staff-interview-mastery.md)

### Learning Objectives
By the end of this module, you will be able to:
1. Explain **what Cloud/AI FinOps is** and distinguish **all 3 cost types** (Fixed/Idle, Variable/Token, Reserved/PTU) + **all 5 cost levers**.
2. Execute a systematic **idle-leak hunt** (using our real `Apps-prod` **92.3% waste reduction** case study!).
3. Distinguish **all 6 types of load testing** (`Smoke`, `Load`, `Stress`, `Spike`, `Soak`, `Cold vs. Warm Cache`).
4. Distinguish **all 4 Disaster Recovery (DR) strategy types** (`Backup & Restore`, `Pilot Light`, `Warm Standby`, `Active-Active`) and **RTO vs. RPO**.

---

![AI and Cloud FinOps — 5 Cost Levers and Real Apps-prod Idle Leak Discovery](../../images/ai-09-finops-cost-levers.svg)

## 7.1 Cloud & AI FinOps

### What Is FinOps?
**FinOps** is the practice of bringing **engineering, finance, and product teams** together to control cloud and AI spend **without slowing delivery** — optimizing unit economics (*cost per 1,000 queries*), not just cutting servers blindly.

### The 3 Types of Azure AI Platform Costs
| Cost Type | How It Bills | Examples | Biggest Trap |
| :--- | :--- | :--- | :--- |
| **1. Fixed / Idle Infra Cost** | Bills 24×7 **even at 0 traffic!** | **NAT Gateway**, **P10 SSD Disk**, **Basic ACR**, **Standard LB**, **Azure Firewall** | Thinking "stopped VM = ₹0 bill"! |
| **2. Variable / Token Cost** | Bills strictly per usage | Pay-Go LLM input/output tokens, Functions invocations, Cosmos RUs, egress GB | Runaway agent loops or sending 10 noisy RAG chunks |
| **3. Reserved / Committed Cost** | Discounted fixed commitment | **PTU**, AKS Reserved Instances, Savings Plans | Over-buying for peak traffic instead of steady baseline |

### Worked Token Cost Math (Relative Savings Waterfall)
```text
Monthly LLM Cost = Requests/mo × (1 - CacheHitRate)
                   × [ (AvgInputTok / 1M × $InRate) + (AvgOutputTok / 1M × $OutRate) ]
```
| Step | Configuration | Relative Bill |
| :--- | :--- | :---: |
| Baseline | 100% Frontier model, 0% cache, 2,000 in / 400 out | **`100%`** |
| + Model-Tier Routing | 70% `nano`/`mini` · 30% Frontier | **`~38%`** |
| + L1/L2 Semantic Cache | 30% cache hit (`$0.00` repeats) | **`~27%`** |
| + Better Hybrid RRF Top-K | `2,000 → 1,200` input tokens | **`~18%`** |

### Real Case Study: `Apps-prod` Idle Leak Hunt (Dec 2026)
| Sneaky Resource | Why It Billed Idle | Real Cost | Fix |
| :--- | :--- | :---: | :--- |
| `ml-ai300-worspace` (`P10 LRS Disk`) | 128 GiB Premium SSD bills even when compute stopped | **₹1,680.99** | Delete compute **with OS disk** / delete unused RG |
| Databricks `nat-gateway` + `nat-gw-public-ip` | On **Managed VNet (default) + SCC (`no_public_ip = true`)**, Azure Databricks auto-provisions a billable NAT GW 24×7 (**data = `₹0.06`!**). *(VNet-injected workspaces use whatever egress you configure.)* | **₹1,109.32** | Declarative `enable_databricks = false` in TF |
| `ml-ai300` Basic ACR | Fixed daily registry fee auto-created by Azure ML | **₹434.05** | Delete unused ACR / RG |
| AKS `kubernetes` Standard LB | Fixed LB rule fee even while AKS is stopped | **₹115.12** | Expected if AKS retained |
| **Total Avoidable Waste Found** | — | **₹3,224.36 (92.3%!)** | **`₹3,493.04 → ~₹268/mo`!** |

---

## 7.2 Load Testing for AI Platforms

### What Is Load Testing?
Simulating real user concurrency *before launch* to discover your true **bottlenecks, `429` throttling ceiling, TTFT slowdown, and failover behavior**. For LLMs, **TPM/RPM** breaks long before CPU!

### The 6 Types of Performance / Load Tests
| Test Type | What It Simulates | What It Catches |
| :--- | :--- | :--- |
| **1. Smoke Test** | 1–5 users for 1 min | Broken endpoints, auth errors, obvious crashes |
| **2. Load Test** | Expected peak concurrency (steady) | Verifies P95 TTFT & TPM headroom |
| **3. Stress Test** | Push past expected peak until breaking | Finds exact `429` cliff & validates failover |
| **4. Spike Test** | Sudden 0 → 10× burst in seconds | Tests KEDA / ACA cold-start lag & retries |
| **5. Soak (Endurance) Test** | Moderate load for hours | Memory leaks, connection pool exhaustion, growing caches |
| **6. Cold vs. Warm Cache Test** | **Pass A:** 100% unique prompts · **Pass B:** 70/30 mix | Prevents fake `45ms` results from repeating 1 cached prompt! |

---

## 7.3 Reliability & Disaster Recovery (DR)

### What Are RTO & RPO?
* **RTO (Recovery Time Objective):** Maximum acceptable **downtime** (*"how fast must we be back up?"*).
* **RPO (Recovery Point Objective):** Maximum acceptable **data loss** in time (*"how much recent data can we afford to lose?"*).

### The 4 Types of Disaster Recovery Strategies (Lowest Cost → Fastest Recovery)
| DR Type | How It Works | Cost | RTO / RPO | Best For |
| :--- | :--- | :---: | :---: | :--- |
| **1. Backup & Restore** | Back up ADLS / DB / TF state; rebuild region on disaster | **$** | Hours | Internal tools, dev/lab |
| **2. Pilot Light** | Keep minimal data/DB synced; spin up compute on failover | **$$** | Tens of min | Important internal apps |
| **3. Warm Standby** | Scaled-down copy always running in Region 2; scale up on failover | **$$$** | Minutes | **Most enterprise BFSI AI platforms** |
| **4. Active-Active (Multi-Region)** | Both regions live simultaneously behind **Azure Front Door** | **$$$$** | **Seconds** | Mission-critical customer apps |

> **AI Pro Tip:** Always keep **ADLS Gen2 / Blob Storage** as your immutable source of truth — vector indexes (AI Search / Qdrant) are derived and can always be rebuilt deterministically!

---

## 7.4 Spot the Production Bug!

> [!WARNING]
> **Scenario:** A team runs `k6` sending `"What is our leave policy?"` 500×/sec, gets **`45ms` P95 and `$0.01` cost**, and ships to prod. It crashes in 3 minutes! **Why?**
>
> <details>
> <summary><b>Reveal Answer</b></summary>
> Every call hit the <b>semantic cache</b>! They ran a warm-cache test instead of a <b>cold-cache unique-prompt test</b> — never discovering real Azure OpenAI TPM limits or <code>429</code> failover lag.
> </details>

---

## 7.5 Hands-On Lab 7 — Live Idle-Cost Audit (`$0` Cost)

```powershell
# 1. List all Resource Groups in Apps-prod
az group list --subscription "f4ffefe1-d689-4059-969c-ccc73e2a11d4" --query "[].{name:name,location:location}" -o table

# 2. Hunt unattached Managed Disks (silent 24/7 billers!)
az disk list --subscription "f4ffefe1-d689-4059-969c-ccc73e2a11d4" --query "[?managedBy==null].{name:name,rg:resourceGroup,gb:diskSizeGb,sku:sku.name}" -o table

# 3. Hunt active NAT Gateways
az network nat gateway list --subscription "f4ffefe1-d689-4059-969c-ccc73e2a11d4" --query "[].{name:name,rg:resourceGroup}" -o table
```

### Part B — Practical Build Deliverable (Hands-On)
* **Deliverable:** Create a 1-page **`cost-model.md`** comparing your actual `Apps-prod` Cost Analysis invoice (by resource & meter!) against a projected 100k-queries/month production estimate (with and without model routing + semantic caching), plus execute 1 **cold-cache vs. warm-cache** concurrency benchmark.
* **Acceptance Criteria:** Document shows fixed/idle vs variable/token costs separately, flags every resource still billing when stopped, and documents concrete RTO/RPO targets for your workload.
* **Estimated Cost & Cleanup:** `$0.00` (read-only Azure Cost Analysis + local benchmark).

### Official Microsoft Learn References
* [Azure Databricks Secure Cluster Connectivity (SCC / NPIP)](https://learn.microsoft.com/en-us/azure/databricks/security/secure-cluster-connectivity)
* [Azure Well-Architected Framework — Cost Optimization & Reliability](https://learn.microsoft.com/en-us/azure/well-architected/)

---

## 7.6 Knowledge Check (10 Questions)

<details><summary><b>Q1. Name the 3 types of Azure AI platform costs.</b></summary>
<b>Answer:</b> <b>Fixed / Idle Infra</b> (NAT GW, P10 disks, ACR, LB), <b>Variable / Token</b> (Pay-Go LLM tokens, serverless calls), and <b>Reserved / Committed</b> (PTU, Reserved Instances).
</details>
<details><summary><b>Q2. Why did `Apps-prod` still bill ₹1,109/mo for Databricks with zero clusters running?</b></summary>
<b>Answer:</b> On a <b>Managed VNet (default)</b> workspace with Secure Cluster Connectivity (<code>no_public_ip = true</code>), Azure Databricks automatically provisions a managed <b>Standard NAT Gateway + Static Public IP</b> billed hourly 24×7 regardless of traffic (<code>₹0.06</code> data processed!). <i>(On VNet-injected workspaces, egress cost depends on the NAT GW, Azure Firewall, or NVA you attach.)</i>
</details>
<details><summary><b>Q3. What 2 AI FinOps levers cut variable LLM bills fastest without hurting quality?</b></summary>
<b>Answer:</b> <b>Model-tier routing</b> (simple Qs → `nano`/`mini`) and <b>L1/L2 semantic caching</b> (`$0.00` repeat hits).
</details>
<details><summary><b>Q4. Why does improving RAG retrieval precision also save money?</b></summary>
<b>Answer:</b> Sending the top 3 accurate chunks instead of 10 noisy chunks cuts input tokens by 40–60% and improves TTFT.
</details>
<details><summary><b>Q5. Name the 6 types of load tests and which catches memory leaks.</b></summary>
<b>Answer:</b> Smoke, Load, Stress, Spike, <b>Soak (catches memory leaks!)</b>, and Cold vs Warm Cache tests.
</details>
<details><summary><b>Q6. What metric breaks first in LLM load tests — CPU or TPM?</b></summary>
<b>Answer:</b> <b>TPM / RPM quota!</b> Five concurrent large-PDF prompts can exhaust TPM while app CPU sits at 5%.
</details>
<details><summary><b>Q7. Explain RTO vs. RPO in one sentence each.</b></summary>
<b>Answer:</b> <b>RTO</b> = maximum acceptable downtime. <b>RPO</b> = maximum acceptable data loss measured in time.
</details>
<details><summary><b>Q8. Name the 4 DR strategies from cheapest to fastest recovery.</b></summary>
<b>Answer:</b> Backup & Restore → Pilot Light → Warm Standby → Active-Active (Multi-Region).
</details>
<details><summary><b>Q9. Why treat vector indexes (Qdrant / AI Search) as derived rebuildable artifacts?</b></summary>
<b>Answer:</b> Keeping versioned source files in immutable ADLS Gen2 / Blob Storage guarantees you can rebuild any corrupted index deterministically.
</details>
<details><summary><b>Q10. Which billing condition mimics a `403 AuthorizationPermissionMismatch` on remote Terraform state?</b></summary>
<b>Answer:</b> Subscription in <b><code>Warned</code> / <code>ReadOnlyDisabledSubscription</code></b> state (Incident #86!).
</details>

---

**Navigation:** [← Module 06](06-llmops-evals-and-observability.md) · [Course Hub](README.md) · [Next: Module 08 — Senior & Staff Interview Mastery →](08-senior-staff-interview-mastery.md)
