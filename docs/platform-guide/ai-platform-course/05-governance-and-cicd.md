# Module 05 — Governance & Zero-Secret CI/CD

> **Weight:** `10%` | **Reading Time:** `~30 min` | **Level:** Senior / Staff | **Lab:** Policy JSON & Golden Path Check
>
> **Navigation:** [← Module 04](04-compute-and-agentic-rag.md) · [Course Hub](README.md) · [Next: Module 06 →](06-llmops-evals-and-observability.md)

### Learning Objectives
By the end of this module, you will be able to:
1. Enforce **CAF naming standards, tagging, and SKU guardrails** automatically via **Azure Policy-as-Code**.
2. Design an **Enterprise Model Approval Workflow** for regulated AI teams.
3. Build **dual zero-secret CI/CD Golden Paths** (Terraform IaC + AI App/Prompt releases) with **Checkov / Trivy / Bandit / SonarCloud** and **SHA-256 attestation**.
4. Ship safely using **Blue-Green / Canary rollouts**, **versioned prompts in Git**, and **1-click rollback**.

---

![Zero-Secret CI/CD and Model Approval Gate — Dual IaC and AI Release Conveyor Belt](../../images/ai-07-cicd-devsecops-model-gate.jpg)

## 5.1 Analogy: Automated Factory Quality Line

You don't rely on one exhausted inspector staring at every car after it leaves the factory. You build an **automated conveyor belt**: security checks, cost checks, eval checks, human sign-off, gradual rollout, and an emergency stop button — identical for every team.

---

## 5.2 CAF Naming, Mandatory Tags & Azure Policy-as-Code

### Naming Pattern (This Repo Standard)
```text
<resource-type>-<project>-<workload>-<env>-<region>-<instance>
      |             |          |        |      |         |
     aks   -       ht    -   bankc  -   p  -  cin   -   01
     apim  -       ht    -    ss    -   p  -  cin   -   01
     st    ht      datp       p       cin     01   (no hyphens!)
```

### Real Azure Policy JSON Example (Deny Missing `CostCenter` Tag)
```json
{
  "mode": "Indexed",
  "policyRule": {
    "if": {
      "field": "tags['CostCenter']",
      "exists": "false"
    },
    "then": {
      "effect": "deny"
    }
  }
}
```
> [!TIP]
> **Rollout Best Practice:** Start new policies in **`audit`** mode for 2 weeks so teams fix gaps visibly, *then* flip to **`deny`** (or use **`modify` / DINE** to inherit tags automatically!). Remember: AKS dynamic Managed Disks require matching tags on your `StorageClass` (`managed-csi-tagged`) or `deny` policies will block PVCs!

---

## 5.3 Enterprise Model Approval Workflow (Multi-Team Governance)

When 15 product teams want to ship LLMs, **"just pick a model in the portal"** becomes a compliance nightmare. Use a 4-stage Model Approval Gate:

| Stage | Who Approves | Required Evidence |
| :--- | :--- | :--- |
| **1. Request** | Team Lead | Use case, data classification (Public / Internal / PII / Regulated), target region (`centralindia`?) |
| **2. Security & Privacy Review** | Security / Legal | Residency check (Regional vs Global Standard), PII masking verified, **PyRIT** prompt-injection test passed |
| **3. Quality & FinOps Review** | Platform Team | Golden Dataset **Ragas score ≥ threshold**, latency P95, estimated monthly TPM & cost (**PTU vs Pay-Go**) |
| **4. Production Catalog Entry** | Platform Admin | Added to approved **APIM / LiteLLM / Foundry catalog**, pinned model version, expiry/re-review date |

---

## 5.4 Dual Zero-Secret CI/CD Golden Path (IaC + App)

### Shared Org Reusable Workflows (This Repo Pattern)
Centralize pipelines inside `RepoCodeGanesh/.github` so every workload inherits identical security gates without copy-pasting YAML:

| Pipeline Gate | Tool | What It Blocks |
| :--- | :--- | :--- |
| **IaC SAST** | **Checkov** (`.checkov.yaml`) | Public storage, disabled TLS 1.2, missing logging, open NSGs *(explicit `#checkov:skip=...: "reason"` only!)* |
| **Python SAST** | **Bandit** | `shell=True`, hardcoded secrets, unsafe deserialization |
| **Container Scan** | **Trivy** | Critical/High OS & Python CVEs before ACR push |
| **Code Quality** | **SonarCloud** | Code smells, bugs, security hotspots |
| **Eval Gate** | **Ragas Triad** (`--max-cost 0.05`) | Regressions in Faithfulness / Relevance / Recall |
| **Supply Chain** | **SHA-256 Attestation** | Tampered or unverified container images |
| **Deploy Auth** | **Entra ID OIDC WIF** | Zero long-lived secrets in GitHub/ADO! |

### Golden GitHub Actions Guardrails (Real Repo Lessons!)
* Single quotes only inside `${{ '...' }}`.
* Never index dynamic `secrets[matrix.*]` — pass via step `env:`.
* Grant caller workflows `actions: read` when calling reusable Checkov/SARIF workflows.
* Separate **Plan** (automatic on PR/push) from **Apply** (protected Environment approval gate: `bank-compliance-prod` / `tax-advisor-prod`).

---

## 5.5 Prompt Versioning, Blue-Green / Canary & Instant Rollback

* **Version Prompts Like Code:** Store system prompts in `.txt` / `.yaml` files in Git (never live UI edits!). Tag releases (`prompt-v2.4.0`), diff changes in PRs, and record the `prompt_version` as an OpenTelemetry span attribute in Langfuse so you can correlate thumbs-down spikes to the *exact* prompt change!
* **Blue-Green / Canary Rollouts:**
  * **Serverless (Functions / SWA):** Deploy to **staging slot** → run smoke + eval check → **zero-downtime slot swap** → 1-click swap back if P95 or error rate spikes.
  * **AKS (Helm):** Rolling / Canary (`10%` traffic → verify `/healthz` + error rate + Langfuse scores → `100%`) → instant `helm rollback <release> <rev>`.

---

## 5.6 Spot the Production Bug!

> [!WARNING]
> **Scenario:** A team edits a production system prompt directly inside an Azure portal UI box on Friday evening. By Monday, compliance accuracy drops 25%. **What two platform controls were missing?**
>
> <details>
> <summary><b>Reveal Answer</b></summary>
> <ol>
>   <li><b>Versioned prompts in Git + CI/CD Eval Gate:</b> Prompt edits should go through PR review + Golden Dataset Ragas check (with <code>prompt_version</code> logged on OTel spans).</li>
>   <li><b>Deployment approval & rollback:</b> Without an immutable versioned artifact, nobody can diff what changed on Friday or run a 1-click rollback!</li>
> </ol>
> </details>

---

## 5.7 Hands-On Lab 5 — Audit Golden Path Workflows & Prompts (`$0` Cost)

1. **Check Checkov policy exclusions are documented with reasons:**
   ```powershell
   Select-String -Path "workloads\**\*.tf" -Pattern "checkov:skip"
   ```
2. **List all versioned prompt files and CI/CD workflows in this repo:**
   ```powershell
   Get-ChildItem ".github\workflows\*.yml" | Select-Object Name
   Get-ChildItem "app" -Recurse -Include "*prompt*.txt","*prompt*.yaml" -ErrorAction SilentlyContinue | Select-Object FullName
   ```
3. **Inspect the reusable Terraform Golden Path caller:**
   ```powershell
   Get-Content ".github\workflows\workload-data-platform.yml"
   ```

---

## 5.8 Knowledge Check (10 Questions)

<details><summary><b>Q1. Why roll out a new Azure Policy in `audit` mode before switching to `deny`?</b></summary>
<b>Answer:</b> Prevents sudden CI/CD outages across teams — `audit` exposes non-compliant resources safely so owners remediate first, then `deny` locks the standard in.
</details>
<details><summary><b>Q2. Why should you NEVER use `main-latest` or `latest` container tags in production AI deployments?</b></summary>
<b>Answer:</b> Non-reproducible builds break rollbacks and can silently pull breaking changes or un-scanned CVEs. Always pin immutable version tags / SHA-256 digests.
</details>
<details><summary><b>Q3. What is the difference between Checkov, Bandit, and Trivy?</b></summary>
<b>Answer:</b> <b>Checkov</b> scans IaC (Terraform/Bicep/K8s) misconfigurations. <b>Bandit</b> scans Python source code (SAST). <b>Trivy</b> scans container images, OS packages, and dependency CVEs.
</details>
<details><summary><b>Q4. Why log `prompt_version` as an attribute on every Langfuse / OTel trace?</b></summary>
<b>Answer:</b> Connects user thumbs-down feedback, hallucination regressions, or token spikes directly to the exact Git prompt commit — turning guesswork into root-cause data.
</details>
<details><summary><b>Q5. Why keep `terraform plan` and `terraform apply` separated by a GitHub Environment approval gate?</b></summary>
<b>Answer:</b> Prevents accidental destructive changes (like unintended DB or storage replacement) from executing before a human reviewer inspects the exact plan diff.
</details>
<details><summary><b>Q6. What's the difference between Blue-Green and Canary deployments?</b></summary>
<b>Answer:</b> <b>Blue-Green</b> swaps 100% of traffic between two identical environments (instant rollback). <b>Canary</b> shifts a small slice (e.g., 5–10%) to the new version first to validate real user behavior before ramping up.
</details>
<details><summary><b>Q7. What does a documented `#checkov:skip=CKV_AZURE_XX: "justification"` comment achieve?</b></summary>
<b>Answer:</b> Keeps security audits transparent and intentional rather than turning off the entire scanner — reviewers immediately see the accepted lab/architecture risk.
</details>
<details><summary><b>Q8. What single rule prevents `terraform apply` from losing sync when retiring an Azure resource?</b></summary>
<b>Answer:</b> <b>Strict declarative lifecycle:</b> remove it from `.tf` (or toggle off) and let Terraform destroy it — never delete managed resources out-of-band in Portal/CLI.
</details>
<details><summary><b>Q9. Why do regulated banks require a Model Approval workflow before teams deploy a new model version?</b></summary>
<b>Answer:</b> New models can alter data residency (`Global Standard`), bias/safety behavior, token pricing, or prompt compatibility — formal sign-off verifies compliance, eval scores, and cost before prod traffic hits it.
</details>
<details><summary><b>Q10. Why does a reusable GitHub Actions workflow using Checkov/SARIF require `actions: read`?</b></summary>
<b>Answer:</b> GitHub Actions enforces least-privilege `permissions:` — reusable callers must explicitly grant `actions: read` and `security-events: write` when uploading SARIF scan artifacts.
</details>

---

**Navigation:** [← Module 04](04-compute-and-agentic-rag.md) · [Course Hub](README.md) · [Next: Module 06 — LLMOps, Evals & 2-Layer Observability →](06-llmops-evals-and-observability.md)
