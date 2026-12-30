# Module 05 — Governance & Zero-Secret CI/CD

> **Exam Weight:** `10%` | **Reading Time:** `~40 min` | **Level:** Complete Foundation → Senior / Staff | **Format:** What Is It → Types → When to Use → How It Works → Lab → Quiz
>
> **Navigation:** [← Module 04](04-compute-and-agentic-rag.md) · [Course Hub](README.md) · [Next: Module 06 →](06-llmops-evals-and-observability.md)

### Learning Objectives
By the end of this module, you will be able to:
1. Explain **what Azure Policy is** and distinguish **all 6 Azure Policy effect types** (`audit`, `deny`, `modify`, `append`, `deployIfNotExists`, `disabled`).
2. Explain **what DevSecOps security scanning is** and compare **all 5 scan types** (`SAST`, `SCA`, `IaC`, `Secret`, `DAST` + AI Red Teaming).
3. Design an **Enterprise Model Approval Workflow** and **CAF naming/tagging standards**.
4. Compare **all 4 deployment strategy types** (`Recreate`, `Rolling`, `Blue-Green`, `Canary`) and explain **versioned prompts & immutable artifacts**.

---

![Zero-Secret CI/CD and Model Approval Gate — Dual IaC and AI Release Conveyor Belt](../../images/ai-07-cicd-devsecops-model-gate.jpg)

## 5.1 Azure Governance & Policy-as-Code

### What Is Azure Policy?
**Azure Policy** is an automated rule engine built into Azure Resource Manager that checks every resource **at creation time and continuously afterward** — regardless of whether someone uses Terraform, Bicep, CLI, or the Portal. It enforces company rules (*"must have `CostCenter` tag"*, *"no public storage keys"*, *"only allowed SKUs"*) without manual review tickets.

### The 6 Types of Azure Policy Effects
| Effect Type | What It Does | When to Use |
| :--- | :--- | :--- |
| **`audit`** | Logs non-compliance **without blocking** creation | **Always start here for 2 weeks** when rolling out a new rule! |
| **`deny`** | **Blocks** creation/update completely (`403 RequestDisallowedByPolicy`) | Hard security/FinOps rules (e.g., missing mandatory tags, disallowed expensive GPU SKUs) |
| **`append`** | Adds missing fields to a request automatically | Simple missing properties (e.g., default firewall rule) |
| **`modify`** | Adds, updates, or deletes tags/properties on create/update | Auto-inherit `CostCenter` or `Environment` tag from parent Resource Group |
| **`deployIfNotExists` (DINE)** | Deploys a companion resource automatically if missing | Auto-attach diagnostic logs to `law-ht-ss-p-cin-01` or Hub Private DNS links! |
| **`disabled`** | Turns the policy off temporarily without deleting assignment | Short maintenance exception |

### Real Azure Policy JSON (Deny Missing `CostCenter` Tag)
```json
{
  "mode": "Indexed",
  "policyRule": {
    "if": { "field": "tags['CostCenter']", "exists": "false" },
    "then": { "effect": "deny" }
  }
}
```

### CAF Naming & Tagging Standard
```text
<resource-type>-<project>-<workload>-<env>-<region>-<instance>
   aks         -   ht    -   bankc  -  p  -  cin   -   01
   st              ht        datp      p     cin       01   (no hyphens allowed!)
```
* **Mandatory Tags:** `Owner`, `CostCenter`, `Environment`, `Workload`, `ManagedBy`, `Company`.
* **Note on AKS Dynamic Disks:** If a `deny` policy requires tags on disks, default `managed-csi` will fail PVCs — pass `tags:` on a custom `StorageClass` (`managed-csi-tagged`, Incident #82!).

---

## 5.2 Model Approval Workflow

### What Is a Model Approval Process?
A formal **governance gate** verifying a new LLM or version is safe, compliant, accurate, and budgeted *before* any production team can route customer traffic to it.

| Stage | Owner | Evidence Required |
| :--- | :--- | :--- |
| **1. Request** | Product / Team Lead | Business case, data classification (Public / Internal / PII / Regulated), target region |
| **2. Security & Privacy** | Security / Legal | Residency check (Regional vs Global Standard), PII masking, **PyRIT** safety scan |
| **3. Quality & FinOps** | AI Platform Team | Golden Dataset **Ragas score**, P95 latency, estimated TPM & PTU vs Pay-Go cost |
| **4. Catalog Approval** | Platform Admin | Added to approved APIM / LiteLLM / Foundry alias with **pinned snapshot version** |

---

## 5.3 DevSecOps Security Scanning Types (What Runs in CI/CD?)

### What Is DevSecOps?
**DevSecOps** ("shift-left security") embeds automated security checks *inside* your GitHub Actions / Azure DevOps pipeline so bugs, leaked keys, and vulnerable packages are caught on every PR — never discovered after a breach.

### The 6 Types of Automated Scans
| Scan Type | What It Inspects | Tool in This Repo / Azure |
| :--- | :--- | :--- |
| **IaC Scan** | Terraform / Bicep / K8s misconfigurations (public blobs, missing TLS 1.2) | **Checkov** (`.checkov.yaml`) |
| **SAST** *(Static App Security Testing)* | Source code bugs (`shell=True`, injection, weak crypto) | **Bandit** (Python), **SonarCloud** |
| **SCA** *(Software Composition Analysis)* | Known CVEs in third-party packages & container OS layers | **Trivy**, Dependabot |
| **Secret Scanning** | Accidentally committed API keys, tokens, passwords | GitHub Secret Scanning / Gitleaks |
| **DAST / Live Probe** | Running app HTTP vulnerabilities, headers, CORS | OWASP ZAP / smoke checks |
| **AI Red Teaming** | Prompt injection, jailbreaks, PII extraction on LLMs | **PyRIT** (see Module 06) |

### Supply Chain Security: Artifacts & Prompt Versioning
* **Pin immutable versions** — never deploy `:latest` or `:main-latest`!
* **SHA-256 Image Attestation** — verifies the running container is bit-for-bit identical to the scanned CI build.
* **Versioned Prompts in Git** — store system prompts in `.txt`/`.yaml` files (never edit inside a live portal UI!). Tag versions (`prompt-v2.4.0`) and log `prompt_version` on every OTel trace!

---

## 5.4 Deployment Strategies (All 4 Types)

### What Is a Deployment Strategy?
The rollout pattern controlling **how traffic shifts** from your old app/model version to your new one — balancing speed, cost, and blast radius.

| Strategy | How It Works | Downtime? | Rollback Speed | When to Use |
| :--- | :--- | :---: | :---: | :--- |
| **1. Recreate** | Stops old version → starts new version | ❌ **Yes** | Slow | Dev/lab only |
| **2. Rolling Update** | Replaces pods gradually (`max_surge` / `max_unavailable`) | ✅ Zero | Medium | Default stateless Kubernetes deploys |
| **3. Blue-Green** | Runs 2 full copies (Blue=old, Green=new) → flips traffic 100% | ✅ Zero | **Instant (1-click swap!)** | Azure Functions **staging slots**, SWA, regulated cutovers |
| **4. Canary** | Sends `5–10%` real traffic to new version first → watches SLOs/Ragas/👍👎 → ramps to `100%` | ✅ Zero | **Instant** | **Best for AI prompt & model upgrades!** |

---

## 5.5 Spot the Production Bug!

> [!WARNING]
> **Scenario:** A team flips a brand-new `deny` policy requiring tag `CostCenter` across all subscriptions on Monday morning — **without testing in `audit` mode first** — and leaves a live system prompt editable in a UI box. **What breaks immediately?**
>
> <details>
> <summary><b>Reveal Answer</b></summary>
> Every existing pipeline or AKS PVC missing <code>CostCenter</code> immediately breaks with <code>403 RequestDisallowedByPolicy</code>. Meanwhile, unversioned UI prompt edits can tank accuracy with zero PR diff or rollback! <b>Fix:</b> Always start Azure Policy in <code>audit</code> mode (2 weeks) → remediate → switch to <code>deny</code>; store all prompts in Git with CI eval gates.
> </details>

---

## 5.6 Hands-On Lab 5 — Audit Governance & CI/CD Gates (`$0` Cost)

```powershell
Select-String -Path "workloads\**\*.tf" -Pattern "checkov:skip"
Get-ChildItem ".github\workflows\*.yml" | Select-Object Name
Get-Content ".github\workflows\workload-data-platform.yml"
```

### Part B — Practical Build Deliverable (Hands-On)
* **Deliverable:** Open a tiny test branch/PR modifying 1 harmless tag description (or prompt `.txt` comment) and watch the full automated **Checkov → Plan → Environment Approval Gate** run end-to-end without applying.
* **Acceptance Criteria:** Zero static secrets in workflow YAML, `id-token: write` OIDC auth succeeds, Checkov uploads SARIF cleanly, and Apply waits at the protected Environment gate (cancel or close PR cleanly afterward!).
* **Estimated Cost & Cleanup:** `$0.00` (close test PR & delete test branch).

### Official Microsoft Learn References
* [Azure Policy Effects Reference](https://learn.microsoft.com/en-us/azure/governance/policy/concepts/effects)
* [Design & Implement Platform Engineering Learning Path](https://learn.microsoft.com/en-us/training/paths/designing-implementing-platform-engineering/)

---

## 5.7 Knowledge Check (10 Questions)

<details><summary><b>Q1. Name the 6 Azure Policy effects and which one you should always start with.</b></summary>
<b>Answer:</b> <code>audit</code>, <code>deny</code>, <code>append</code>, <code>modify</code>, <code>deployIfNotExists</code> (DINE), <code>disabled</code>. Always start with <b><code>audit</code></b> before flipping to <code>deny</code>!
</details>
<details><summary><b>Q2. Which Azure Policy effect automatically deploys missing diagnostic settings onto new resources?</b></summary>
<b>Answer:</b> <b><code>deployIfNotExists</code> (DINE)</b>.
</details>
<details><summary><b>Q3. What is the difference between Checkov, Bandit, and Trivy?</b></summary>
<b>Answer:</b> <b>Checkov</b> = IaC scan (Terraform/Bicep/K8s). <b>Bandit</b> = Python SAST. <b>Trivy</b> = SCA / container image CVEs.
</details>
<details><summary><b>Q4. Why pin container tags and verify SHA-256 digests instead of using `:latest`?</b></summary>
<b>Answer:</b> Ensures the deployed image matches the exact scanned artifact and guarantees deterministic, repeatable rollbacks.
</details>
<details><summary><b>Q5. Compare Blue-Green vs. Canary deployments for AI releases.</b></summary>
<b>Answer:</b> <b>Blue-Green</b> swaps 100% traffic between two identical environments (instant swap back). <b>Canary</b> tests `5–10%` of real users first — ideal for verifying new prompts/models safely!
</details>
<details><summary><b>Q6. Why keep `terraform plan` and `terraform apply` separated by an Environment Approval Gate?</b></summary>
<b>Answer:</b> Ensures a human reviews the exact resource add/change/destroy diff before production changes execute.
</details>
<details><summary><b>Q7. Why must prompts be stored in Git with a `prompt_version` logged in OTel traces?</b></summary>
<b>Answer:</b> Enables PR review, eval gating, diffing regressions, correlating user thumbs-down spikes to a specific version, and instant rollback.
</details>
<details><summary><b>Q8. What is the purpose of `#checkov:skip=CKV_AZURE_XX: "justification"`?</b></summary>
<b>Answer:</b> Records an intentional, audited exception for one specific rule instead of disabling the entire IaC security scanner.
</details>
<details><summary><b>Q9. What should a Model Approval workflow check before allowing a new model in prod?</b></summary>
<b>Answer:</b> Data residency (`Regional` vs `Global`), PII/safety tests (PyRIT), Golden Dataset Ragas accuracy, latency, and estimated monthly TPM/PTU cost.
</details>
<details><summary><b>Q10. Which GitHub Actions permissions are needed when calling reusable Checkov/SARIF workflows?</b></summary>
<b>Answer:</b> <code>actions: read</code> and <code>security-events: write</code> (plus <code>id-token: write</code> for OIDC WIF).
</details>

---

**Navigation:** [← Module 04](04-compute-and-agentic-rag.md) · [Course Hub](README.md) · [Next: Module 06 — LLMOps, Evals & 2-Layer Observability →](06-llmops-evals-and-observability.md)
