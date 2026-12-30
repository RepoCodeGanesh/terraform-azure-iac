# Microsoft-Style Course: Azure AI Platform Engineering (Senior / Staff Edition)

> [!TIP]
> **🚀 Open the Interactive Portal (Zero Server!):** Double-click **[portal.html](portal.html)** in Chrome / Edge for the full **Microsoft Learn × Udemy experience** — sidebar module navigation, progress bar, **1-click code copy**, **zoomable infographics**, **live quiz scoring**, **Flashcard Shuffle**, **Search (`Ctrl+K`)**, **Light/Dark mode**, and clickable **Module 08 Interview Readiness Scorecard**! *(Edit any `.md` chapter and rerun `build_portal.ps1` to rebuild.)*

> [!NOTE]
> **Why this course exists:** Microsoft Learn splits Azure AI Platform Engineering across 5+ separate certifications (`AZ-104`, `AZ-400`, `AI-102`, `AI-300`, `AI-500`) — there is **no single official end-to-end "Azure AI Platform Engineer" course**. This 8-module handbook fills that gap from first principles using the **Microsoft Learn teaching pattern** (**What Is It? → Types of It → When to Use Which? → How It Works → Real Code → Lab → Explained Quiz**) fused with **10 ByteByteGo-style visual infographics**.
>
> * Need the **5-minute night-before-interview cheat sheet** instead? Open **[15-azure-ai-platform-engineering-visual-guide.md](../15-azure-ai-platform-engineering-visual-guide.md)**.
> * Want **complete zero-to-Staff mastery**? **Start right here with [Module 01 →](01-landing-zone-and-iac.md).**

---

## 🗺️ Complete Course Map (Independent Senior Azure AI Platform Engineering Curriculum)

> *Note: Microsoft does not publish one official exam with this exact title — this independent, distilled study handbook combines Microsoft Learn's verified AI, Platform Engineering, and MLOps docs with real production architecture from this repository.*

| Module | Weight | Reading Time | Hands-On Lab & Highlights | Visuals | Start |
| :---: | :---: | :---: | :--- | :---: | :---: |
| **01** | **15%** | ~35 min | CAF 4-sub topology, Terraform `AzureRM` + `AzAPI` + Bicep, state locking, `moved`, drift · **Lab 1** · **10-Q Quiz** | `ai-01` | [Module 01 →](01-landing-zone-and-iac.md) |
| **02** | **20%** | ~45 min | OIDC WIF flow, Private Endpoint DNS packet walk, NSG/UDR/FW/WAF, MI/PMK/CMK, **all OWASP LLM Top 10**, RAG RBAC trimming · **Lab 2** · **10-Q Quiz** | `ai-05` + `ai-08` | [Module 02 →](02-identity-networking-and-ai-security.md) |
| **03** | **15%** | ~35 min | Microsoft Foundry architecture, **worked PTU vs Pay-Go math**, quota & soft-delete purge, real **APIM XML**, LiteLLM YAML · **Lab 3** · **10-Q Quiz** | `ai-06` | [Module 03 →](03-foundry-and-ai-gateway.md) |
| **04** | **15%** | ~45 min | Functions vs ACA vs AKS vs Hosted Agents, KEDA, AKS triage, Hybrid RRF math, AI Search vs Qdrant, LangGraph, FastMCP, RAG vs LoRA · **Lab 4** · **10-Q Quiz** | `ai-02` + `ai-04` | [Module 04 →](04-compute-and-agentic-rag.md) |
| **05** | **10%** | ~30 min | CAF naming/tags, **Azure Policy JSON**, Model Approval lifecycle, dual IaC/App CI/CD, Checkov/Trivy/Bandit/Sonar, Blue-Green rollback · **Lab 5** · **10-Q Quiz** | `ai-07` | [Module 05 →](05-governance-and-cicd.md) |
| **06** | **15%** | ~40 min | Monitor/App Insights/LAW, **8 copy-paste KQL queries**, AI SLOs (TTFT/TPOT), OTel `gen_ai.*` + Langfuse, Golden Sets, Ragas, PyRIT · **Lab 6** · **10-Q Quiz** | `ai-03` | [Module 06 →](06-llmops-evals-and-observability.md) |
| **07** | **10%** | ~35 min | Monthly token & compute cost model, idle-leak hunt (`₹3,224/mo` case study!), RPM/TPM load testing, DR/RTO/RPO · **Lab 7** · **10-Q Quiz** | `ai-09` | [Module 07 →](07-finops-load-testing-and-reliability.md) |
| **08** | **Boss** | ~60 min | **Senior vs. Staff Hiring Rubric**, 5-round loop, 30s/90s/3m + **5/15/30-min project pitch**, **31 deep Q&As** (incl. Azure ML vs Foundry!), **3 full Whiteboards**, **6 STAR war stories**, Reverse Qs, Scorecard | `ai-10` | [Module 08 →](08-senior-staff-interview-mastery.md) |
| **R** | **Index** | ~15 min | **Resume Skills Master Index:** every single skill on your resume mapped to **1-line meaning + repo hook + priority (`Core`/`Supporting`/`Boundary`) + Official Doc link** | Table | [Resume Hub →](09-resume-skills-master-index.md) |
| **P** | **Bonus** | ~35 min | **2026–2027 Trends + Core Platform Day-2 Ops:** **Terraform, Bicep, Helm 3, AKS** + **26 Security, Monitoring, Cost & GCC Curveball Q&As** | Tables | [Core Ops →](10-core-platform-interview-bonus.md) |

---

## 🎓 Closest Official Microsoft Certifications & Learning Paths

* **[AI-300 — Machine Learning Operations Engineer](https://learn.microsoft.com/en-us/credentials/certifications/exams/ai-300/)** ([Study Guide](https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/ai-300)) — Closest official match for MLOps & GenAIOps.
* **[AI-103 — Azure AI Apps and Agents Developer](https://learn.microsoft.com/en-us/credentials/certifications/exams/ai-103/)** — AI workload, agent, and Foundry development.
* **[Design and Implement Platform Engineering](https://learn.microsoft.com/en-us/training/paths/designing-implementing-platform-engineering/)** — Shared platform engineering, Golden Paths, and multi-team governance.

> **Track Labels:** **Modules `01`–`08`** = **Core Track** · **Databricks (`D`)** = **Optional Specialization** (you do *not* need deep Databricks to excel as an Azure AI Platform Engineer).

---

## 🎯 Who This Course Is Built For

* **Target Roles:** Senior / Staff / Lead **Azure Cloud & AI Platform Engineer**, **GenAIOps Platform Architect**, **AI Infrastructure Engineer** (India GCCs, BFSI, Healthcare, Product Companies).
* **Prerequisites:** Working knowledge of Azure subscriptions/VNets, Git, basic Docker/Kubernetes, and reading Terraform/Python/YAML. *(No deep PySpark tuning or DAX required!)*
* **Every Chapter Uses the Anti-Boring Pattern:**
  1. **Header Card** — time, weight, learning objectives
  2. **High-Res Visual Infographic** — see the system *before* reading details
  3. **Short Visual Units** — tables, callouts, analogies (zero textbook walls)
  4. **Real Production Code** — HCL, `AzAPI`, Bicep, APIM XML, K8s YAML, KQL, Python
  5. **“Spot the Production Bug!”** — build real debugging instincts
  6. **Step-by-Step Hands-On Lab** — FinOps-safe (`$0` / read-only / dry-run aware)
  7. **10-Question Knowledge Check** — click-to-reveal `<details>` **with full explanations**

---

## 📅 Recommended Study Schedules

### Fast Track (2 Weeks — Active Interview Prep)
| Day | Chapters | Daily Goal |
| :---: | :--- | :--- |
| Days 1–2 | Module 01 + Lab 1 | Master 4-sub CAF + `AzureRM`/`AzAPI` + state locks |
| Days 3–4 | Module 02 + Lab 2 | Draw Private DNS flow from memory + OWASP Top 10 |
| Day 5 | Module 03 + Lab 3 | Explain PTU break-even + APIM tier limits + LiteLLM `429` |
| Days 6–7 | Module 04 + Lab 4 | AKS `Pending`/`CrashLoop` + Hybrid RRF + MCP auth |
| Day 8 | Module 05 + Lab 5 | Policy JSON + Model Approval + Blue-Green rollback |
| Days 9–10 | Module 06 + Lab 6 | Practice 8 KQL queries + OTel + Ragas triad |
| Day 11 | Module 07 + Lab 7 | Memorize your real `₹3,224/mo` FinOps win + load test math |
| Days 12–14 | Module 08 + `15-...` | Speak all 30 Q&As + sketch all 3 whiteboards out loud! |

### Steady Track (4 Weeks — Deep Mastery)
* Read **2 modules per week**, actually run every safe CLI/Terraform lab command against your repo, and finish Week 4 doing **mock whiteboards** from Module 08.

---

## ✅ Course Progress Tracker

- [ ] **Module 01:** CAF AI Landing Zone & IaC (`15%`)
- [ ] **Module 02:** Identity, Zero-Trust Networking & AI Security (`20%`)
- [ ] **Module 03:** Microsoft Foundry & AI Gateway (`15%`)
- [ ] **Module 04:** AI Compute & Agentic / RAG Workloads (`15%`)
- [ ] **Module 05:** Governance & Zero-Secret CI/CD (`10%`)
- [ ] **Module 06:** LLMOps, Evals & 2-Layer Observability (`15%`)
- [ ] **Module 07:** FinOps, Load Testing & Reliability (`10%`)
- [ ] **Module 08:** Senior & Staff Interview Mastery (`Boss Level`)

---

**Ready?** Jump straight into **[Module 01 — CAF AI Landing Zone & IaC →](01-landing-zone-and-iac.md)**
