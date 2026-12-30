# Operational Troubleshooting & Engineering Learnings (#1–#80)

> Extracted from [`.agents/AGENTS.md`](../.agents/AGENTS.md) so AI agent system prompts remain concise and untruncated while preserving 100% of platform incident root causes and resolutions.

---

## Part I: Platform, CI/CD & Multi-Agent Architecture Learnings (#1–#54)

### 1. GitHub Actions: `Unrecognized named-value: 'matrix'` at Job Level
* **Symptom:** Workflow fails parsing with `Unrecognized named-value: 'matrix' @[L43]`.
* **Root Cause:** Job-level `if:` conditions (`jobs.<job>.if`) evaluate *before* `strategy.matrix` is expanded. The `matrix` context is not available at the job root.
* **Resolution:** Implement a preliminary `resolve-targets` setup job that evaluates the target input and outputs a dynamically filtered matrix JSON array (`include: ${{ fromJson(needs.resolve-targets.outputs.matrix) }}`).

### 2. GitHub Actions: Multiline `$GITHUB_OUTPUT` Parse Failure
* **Symptom:** Runner error: `##[error]Unable to process file command 'output' successfully. Invalid format '  {"name":...'`.
* **Root Cause:** GitHub Actions `$GITHUB_OUTPUT` expects single-line `key=value` pairs. Unescaped multiline strings break parsing on line 2.
* **Resolution:** Format matrix JSON as a compact single-line string (`ALL_TARGETS='[{"name":"..."},...]'`) or use EOF delimiter syntax (`echo "matrix<<EOF" >> $GITHUB_OUTPUT`).

### 3. Dynamic Secret Indexing is Unsupported in GitHub Actions
* **Symptom:** `${{ secrets[matrix.secret_name] }}` evaluates to empty/null or fails.
* **Root Cause:** GitHub Actions does not support dynamic bracket dereferencing on the `secrets` context.
* **Resolution:** Pass public Entra ID Client IDs directly inside the matrix objects (`client_id: '934ab83b-...'`) rather than indexing secrets.

### 4. Multi-Agent Semantic Drift & Hallucination Loop on Off-Topic Queries
* **Symptom:** Asking `"how to fly in sky"` or `"i want to fry"` caused the AI to synthesize detailed answers on NRI KYC V-CIP or Cloud Data Localization.
* **Root Cause:** (1) When initial vector search returned 0 results, the Auditor Agent reflection loop injected a generic domain search query (`"RBI Master Direction on kyc"`), pulling unrelated documents into context and forcing synthesis. (2) In multi-turn chat sessions, short off-topic queries ($\le 6$ words) were blindly prepended with the prior question (`"Can a bank store data in cloud? -> Specifically: i want to fry"`), bypassing domain guardrails.
* **Resolution:** (1) Enforce a deterministic out-of-scope guardrail in `SupervisorAgent` checking the raw prompt before history concatenation to reject non-banking queries in `<5ms`. (2) Only resolve conversation history if the follow-up contains explicit contextual markers (`what about`, `why`, `is that mandatory`, `explain more`).

### 5. Grafana ClusterIP & Public HTTPS Mixed Content
* **Symptom:** Embedded Grafana iframe fails to load or appears empty on `https://bank.mytaxbot.site`.
* **Root Cause:** Web browsers block embedding local/HTTP services (`http://localhost:3000`) inside secure HTTPS origins. Furthermore, Grafana is intentionally kept as internal `ClusterIP` in the `monitoring` namespace for security & zero egress cost.
* **Resolution:** Render native React telemetry panels on the website. To access full Grafana UI, use secure local port-forwarding: `kubectl port-forward svc/monitoring-grafana 3000:80 -n monitoring`.

### 6. Terraform Backend Partial Configuration
* **Symptom:** `terraform init` fails with backend configuration missing errors.
* **Root Cause:** Monorepo uses partial backend definitions with empty `backend "azurerm" {}` in `versions.tf`.
* **Resolution:** Always initialize Terraform with `-reconfigure -backend-config=backend.hcl -input=false` and set `ARM_USE_OIDC: "true"`.

### 7. GitHub Actions Expression Syntax: Unexpected Symbol / Escaped Quotes
* **Symptom:** Workflow parse failure `Unexpected symbol: '\"...'. Located at position X within expression: ${{ inputs.param || \"...\" }}`.
* **Root Cause:** GitHub Actions expressions (`${{ ... }}`) require single quotes (`'...'`) for string literals. Double quotes (`"..."`) or escaped quotes (`\"...\"`) are invalid within expressions. Furthermore, directly interpolating `${{ ... }}` into inline scripts (Python/Bash) risks script injection and string delimiter clashes.
* **Resolution:** In expressions, always use single quotes (`${{ inputs.param || 'default-value' }}`). For inline scripts, pass variables via step-level `env:` and access them via `os.environ` or `$ENV_VAR`.

### 8. Azure Cognitive Services Soft-Delete & `FlagMustBeSetForRestore` Collision
* **Symptom:** `azapi_resource` creation for Azure OpenAI or Content Safety fails with `409 Conflict: FlagMustBeSetForRestore` ("An existing resource with ID '...' has been soft-deleted. To restore it, set the restore flag to true").
* **Root Cause:** Deleting an Azure Cognitive Services / OpenAI account places it into a soft-deleted retention state (48 hours to 90 days). ARM / AzAPI resource creation requests (`PUT`) fail because the resource name remains locked in the subscription's recycle bin.
* **Resolution:** Purge the soft-deleted resource from the recycle bin before re-running Terraform apply:
  ```bash
  az cognitiveservices account purge --name <account-name> --resource-group <rg-name> --location <location> --subscription <sub-id>
  ```

### 9. Key Vault Secrets & RBAC Role Assignment 409 Conflicts Missing from State
* **Symptom:** `azurerm_key_vault_secret` or `azurerm_role_assignment` fails with `409 Conflict: A secret with ID ... already exists` or `RoleAssignmentExists`.
* **Root Cause:** Cloud resources were manually provisioned or left behind from a previous destroyed state while the remote state file was deleted or out-of-sync.
* **Resolution:** For Key Vault secrets, delete and purge soft-deleted secrets (`az keyvault secret delete` and `az keyvault secret purge`). For role assignments, remove orphaned assignments using `az role assignment delete --ids <id>` or import them into Terraform state (`terraform import <resource> <id>`).

### 10. AKS Diagnostic Setting Pre-existence & Terraform State Collision
* **Symptom:** `azurerm_monitor_diagnostic_setting` fails with `already exists - to be managed via Terraform this resource needs to be imported into the State`.
* **Root Cause:** When an AKS cluster is deployed with OMS agent or policy enforcement, Azure Monitor diagnostic settings (`diag-aks-ht-bankc-p-cin-01`) may be created directly in ARM or exist from earlier unmanaged runs.
* **Resolution:** Import the diagnostic setting into the Terraform state:
  ```bash
  terraform import -var-file="prod.tfvars" 'module.bank_compliance_aks.azurerm_monitor_diagnostic_setting.aks_diagnostics[0]' '/subscriptions/<sub-id>/resourceGroups/<rg-name>/providers/Microsoft.ContainerService/managedClusters/<cluster-name>|<diag-name>'
  ```

### 11. GitHub Actions: Job Depends on Unknown Job in `needs:` Array
* **Symptom:** Workflow parse failure: `Invalid workflow file: ... Job 'summary' depends on unknown job 'deploy-backend-aks'`.
* **Root Cause:** A downstream aggregation or summary job lists a job ID in `needs:` that does not match the exact key name defined under `jobs:` in the workflow YAML.
* **Resolution:** Synchronize the job key in `jobs:` (e.g., rename `deploy-aks:` to `deploy-backend-aks:`) to match all downstream `needs:` references.

### 12. AKS Stopped State Mutation Restrictions (`OperationNotAllowed`)
* **Symptom:** Terraform apply or ARM mutation fails with `400 Bad Request: OperationNotAllowed: Managed Cluster is in stopped state, no operations except for start are allowed`.
* **Root Cause:** For FinOps cost optimization, AKS clusters may be powered down (`Stopped`). Azure Resource Manager forbids any cluster updates, node pool upgrades, or addon mutations while stopped.
* **Resolution:** Start the AKS cluster (`az aks start --name <cluster> --resource-group <rg>`) and wait for `provisioningState: Succeeded` before applying Terraform changes.

### 13. Static Web App Deployment Token Misalignment (`Reason: No matching Static Web App was found or the api key was invalid`)
* **Symptom:** `Azure/static-web-apps-deploy@v1` fails with HTTP 400 `BadRequest: No matching Static Web App was found or the api key was invalid`.
* **Root Cause:** In caller workflows calling reusable `app-deploy-swa.yml`, `swa_token_secret_name` was omitted and defaulted to a legacy uppercase secret name (`SWA-TAXB-DEPLOYMENT-TOKEN`) containing an obsolete token, whereas Terraform stores the live API key in `taxb-swa-deployment-token`.
* **Resolution:** Explicitly pass `swa_token_secret_name: 'taxb-swa-deployment-token'` in the caller workflow `with:` block and ensure Key Vault secrets reflect the live `az staticwebapp secrets list` API token.

### 14. AKS Ingress Public IP Elimination via Internal Web App Routing
* **Symptom:** AKS Web App Routing addon provisions an unwanted public IP (`kubernetes-*`) on the NGINX ingress controller incurring hourly static IP charges (~$3.65/mo).
* **Root Cause:** By default, AKS Web App Routing initializes NGINX with `defaultIngressControllerType: External` creating a public Azure Load Balancer frontend.
* **Resolution:** Reconfigure App Routing to internal mode via Azure CLI (`az aks approuting update --nginx Internal --name <cluster> --resource-group <rg>`) or set `loadBalancerAnnotations: { "service.beta.kubernetes.io/azure-load-balancer-internal": "true" }` on the `NginxIngressController` CRD. Azure automatically deletes the public IP and unbinds the frontend.

### 15. GitHub Actions: `Workflow does not exist or does not have a workflow_dispatch trigger in this branch`
* **Symptom:** In GitHub Actions UI, clicking **Run workflow** displays yellow warning: `Workflow does not exist or does not have a workflow_dispatch trigger in this branch` with the button disabled.
* **Root Cause:** GitHub Actions UI caches the historical YAML filename (e.g. `terraform-unified-manager.yml`). If the file was renamed in a feature branch (e.g. to `ops-terraform-manager.yml`), GitHub checks the branch for the exact historical filename and fails if it doesn't match.
* **Resolution:** Ensure the exact YAML filename expected by the UI (`terraform-unified-manager.yml`) exists in the branch with a valid `workflow_dispatch:` trigger.

### 16. Reusable Workflow Permission Delegation (`The workflow is requesting 'actions: read', but is only allowed 'actions: none'`)
* **Symptom:** Workflow failure on startup: `Error calling workflow '.../reusable-checkov-scan.yml...'. The workflow is requesting 'actions: read', but is only allowed 'actions: none'`.
* **Root Cause:** When a caller workflow defines an explicit top-level `permissions:` block, any undeclared scopes default to `none`. GitHub Actions enforces that a called reusable workflow's requested permissions must be a subset of (or allowed by) what the caller grants. `github/codeql-action/upload-sarif` in the reusable scan workflow requires `actions: read` along with `security-events: write` and `contents: read`.
* **Resolution:** Explicitly include `actions: read` in the caller workflow's top-level `permissions:` block alongside `contents: read`, `security-events: write`, and `id-token: write`.

### 17. 3-Layer Mathematical Vector Centroid Guardrails (Eliminating Brittle Regex Heuristics)
* **Symptom:** Adversarial or random off-topic prompts (e.g. `"why my bathroom running without water"`, `"how to fly in sky"`, `"i want to fry"`) bypassed domain guardrails when conversational history was present or when prompts started with common question words (`why`, `who`, `what if`).
* **Root Cause:** Handcrafted regex lists (`FOLLOWUP_PATTERNS`, `DOMAIN_KEYWORDS`) and string concatenation (`old_q + " -> " + new_q`) are brittle heuristics. Language is infinitely creative, creating a "whack-a-mole" trap where new keywords and regexes are constantly needed.
* **Resolution:** Replaced all regex heuristics with **Layer 1 Mathematical Vector Centroid Sieve** ($S = \frac{\vec{u} \cdot \vec{C}_{\text{domain}}}{\|\vec{u}\| \|\vec{C}_{\text{domain}}\|}$) in `DomainCentroidGuardrail` (<3ms in-memory cosine distance) and **Layer 2 LLM Intent Disambiguation** without context string-stitching. Ensures 100% mathematical interception of out-of-scope topics with zero maintenance overhead.

### 18. LiteLLM Routing Strategy Enterprise License Exception (`CrashLoopBackOff` on `latency-based-routing`)
* **Symptom:** `litellm-proxy` pod goes into `CrashLoopBackOff` with exit code 3. Helm upgrade times out with `Error: context deadline exceeded`. Logs show `Exception: You must be a LiteLLM Enterprise user to use this feature. If you have a license please set LITELLM_LICENSE in your env.`
* **Root Cause:** `router_settings.routing_strategy: "latency-based-routing"` is an enterprise-only feature in LiteLLM. When deployed in open-source LiteLLM without `LITELLM_LICENSE`, the proxy aborts startup immediately.
* **Resolution:** Set `routing_strategy: "least-busy"` or `"simple-shuffle"` in `litellm-configmap.yaml` and `k8s/litellm/config.yaml`. These routing strategies are 100% free and open-source.

### 19. Domain Guardrail False Positives on Colloquial Banking Phrasing (`how to collect lending money`)
* **Symptom:** User questions regarding loan recovery, Fair Practices Code, and collection practices (e.g. `"how to collect lending money"`) were falsely intercepted with `⚠️ Out of Regulatory Scope` / `governance-abstention-shield`.
* **Root Cause:** The in-memory vector centroid was initialized against only 6 baseline circulars without stopword filtering. Common question words diluted sparse vectors, while colloquial loan collection terms (`collect`, `money`, `debts`) fell just below the static cosine threshold ($0.1021 < 0.12$).
* **Resolution:** (1) Implemented stopword-filtered tokenization in `domain_guardrail.py` to remove non-informative words. (2) Auto-indexed all 12+ multi-domain Master Directions into the centroid. (3) Calibrated mathematical thresholds (`DOMAIN_SIMILARITY_THRESHOLD = 0.030`, `MAX_CLAUSE_SIMILARITY_THRESHOLD = 0.060`) ensuring 100% valid banking questions pass while non-banking queries (cooking, sports, plumbing) remain blocked.

### 21. Azure Storage `AuthorizationPermissionMismatch` 403 on Entra ID AzCopy / Blob Sync
* **Symptom:** `azcopy sync` or `az storage blob sync` using Azure AD authentication fails with `403 This request is not authorized to perform this operation using this permission. ERROR CODE: AuthorizationPermissionMismatch`.
* **Root Cause:** Standard ARM control-plane roles (`Contributor`, `Owner`) on the subscription or resource group do NOT grant data-plane access to blob containers. When authenticating via Entra ID (WIF OIDC Service Principal), Azure Storage enforces explicit data plane RBAC.
* **Resolution:** Assign the **`Storage Blob Data Contributor`** role to the Deployment Service Principal (`app-prod` Object ID: `9630f661-27e7-42f0-8377-5565ba7db7cd`) on the target storage account (`sthttaxbpcin01`):
  ```bash
  az role assignment create --role "Storage Blob Data Contributor" --assignee-object-id "9630f661-27e7-42f0-8377-5565ba7db7cd" --assignee-principal-type "ServicePrincipal" --scope "/subscriptions/f4ffefe1-d689-4059-969c-ccc73e2a11d4/resourceGroups/rg-ht-taxb-p-cin-01/providers/Microsoft.Storage/storageAccounts/sthttaxbpcin01"
  ```
  Also declare `azurerm_role_assignment.cicd_blob_contributor` in `workloads/tax-advisor/security_rbac.tf`.

### 22. Helm Upgrade Timeout (`context deadline exceeded`) & AKS Workload Identity Webhook Deadlock
* **Symptom:** `helm upgrade --install` times out after 10m with `Error: UPGRADE FAILED: context deadline exceeded`. `kubectl describe rs` shows `Error creating: Internal error occurred: failed calling webhook "mutation.azure-workload-identity.io": no endpoints available for service "azure-wi-webhook-webhook-service"`.
* **Root Cause:** When an AKS single-node cluster reaches 99% CPU request capacity, the `azure-wi-webhook-controller-manager` pod in `kube-system` goes into `Pending (Insufficient cpu)`. Any application pod labeled with `azure.workload.identity/use: "true"` invokes this mutating webhook on creation, causing ReplicaSet creation to fail and Helm rolling updates to time out.
* **Resolution:** (1) For workloads using direct API keys passed via Kubernetes Secrets (like LiteLLM proxy and backend with multi-cloud secrets), remove `azure.workload.identity/use: "true"` from the pod templates in `litellm-deployment.yaml` and `backend-deployment.yaml`. (2) Clean up failed Helm release secrets: `kubectl delete secret -l owner=helm,name=bank-compliance,status=failed -n bank-compliance`.

### 23. Terraform Undeclared Resource Reference on Partial Cleanup (`Reference to undeclared resource`)
* **Symptom:** `terraform validate` or CI/CD Plan pipeline fails with `Error: Reference to undeclared resource ... on security.tf ... on outputs.tf ... A managed resource "azurerm_search_service" "shared_ai_search" has not been declared in the root module`.
* **Root Cause:** When deprecating or removing an unused Azure cloud resource from its definition file (`ai_services.tf`), downstream references in `security.tf` (Key Vault secrets, RBAC role assignments) and `outputs.tf` were not simultaneously removed.
* **Resolution:** Clean up all downstream consumers of the deleted resource: remove orphaned `azurerm_key_vault_secret`, `azurerm_role_assignment`, and `output` blocks. Run `terraform validate` across all root modules before pushing to git.

### 24. GitHub Actions Entra ID OIDC Subject Mismatch on Environment Name (`AADSTS700213: No matching federated identity record found`)
* **Symptom:** Workflow fails at `azure/login@v2` step with `AADSTS700213: No matching federated identity record found for presented assertion subject 'repo:RepoCodeGanesh/terraform-azure-iac:environment:<env-name>'. Check your federated identity credential Subject, Audience and Issuer against the presented assertion`.
* **Root Cause:** In GitHub Actions workflows calling reusable templates (`tf-plan.yml` / `tf-apply.yml`), `environment_name:` was configured with an un-suffixed name (e.g. `'bootstrap'` instead of `'bootstrap-prod'`). Entra ID App Registrations are configured with explicit Federated Identity Credentials expecting exact subject claims matching `repo:RepoCodeGanesh/terraform-azure-iac:environment:<root>-prod`.
* **Resolution:** Synchronize `environment_name` in caller workflows (`.github/workflows/platform-governance.yml`, `platform-bootstrap.yml`, etc.) to match the exact `-prod` environment configured on the corresponding Entra ID App Registration (`bootstrap-prod`, `hub-prod`, `shared-services-prod`, `bank-compliance-prod`, `tax-advisor-prod`).

### 25. React JSX Sibling Expression Parsing Failure in Conditional Assistant Header (`Expected ')' but found '{'`)
* **Symptom:** Vite SPA production build fails with `[vite:esbuild] Transform failed with 1 error: ... ChatWindow.jsx:245:16: ERROR: Expected ")" but found "{"`.
* **Root Cause:** Inside a conditional expression `{m.role === 'assistant' && ( ... )}`, multiple sibling elements (the telemetry badge bar `<div>` and the expandable trace block `{!m.cached && ...}`) were placed consecutively without an enclosing React Fragment (`<> ... </>`). Additionally, loop iterator indexing used an undefined variable `i` instead of map parameter `idx`.
* **Resolution:** Wrap all sibling elements within a React Fragment (`<> ... </>`) inside the conditional expression and use `idx` consistently for trace toggling state.

### 26. Bash Inline Script EOF Syntax Error on Nested Loop in GitHub Actions (`syntax error: unexpected end of file`)
* **Symptom:** GitHub Actions deployment step terminates with `/home/runner/work/...sh: line 80: syntax error: unexpected end of file` (exit code 2).
* **Root Cause:** In the inline bash script for auto-recovering stuck Helm releases, an outer loop `for STUCK_STATUS in ...; do` was opened but lacked a closing `done` before proceeding to the FinOps quota scaling block.
* **Resolution:** Ensure all `for` loops in CI/CD inline shell scripts have corresponding `done` terminators. Always match `do ... done` pairs before adding downstream execution stages.

### 27. FastMCP Server Host & Interface Binding in Kubernetes (`connection refused` on 8080)
* **Symptom:** FastMCP pod `bankc-mcp-server` enters CrashLoopBackOff or fails readiness/liveness probes (`dial tcp 10.244.0.X:8080: connect: connection refused`).
* **Root Cause:** FastMCP SSE transport defaults to binding `127.0.0.1:8000`. Kubernetes kubelet probes connect from outside localhost via the pod's container IP. When probe targets port 8080 while FastMCP binds `127.0.0.1:8000`, the connection is actively refused.
* **Resolution:** In `mcp_server.py`, pass `host=os.getenv("MCP_HOST", "0.0.0.0")` and `port=int(os.getenv("MCP_PORT", "8080"))` to `mcp.run(transport="sse", host=host, port=port)`. In `chart/templates/mcp-server.yaml`, set `MCP_HOST: "0.0.0.0"` and `MCP_PORT: "8080"`; keep the service internal and verify the backend-to-MCP NetworkPolicy.

### 28. In-Cluster Sovereign SLM CPU Scheduling Deadlock on Single-Node AKS (`Insufficient cpu`)
* **Symptom:** Ollama SLM pod `private-slm-inference` remains in `Pending` state indefinitely with `0/1 nodes are available: 1 Insufficient cpu`.
* **Root Cause:** On single-node `Standard_B2ms` (2 vCPUs = 2000m), system daemonsets (OMS agent, Azure CNI, Ingress) consume ~1840m. Configuring `requests.cpu: 250m` in `ollama-deployment.yaml` exceeds schedulable capacity.
* **Resolution:** Right-size `requests.cpu: "10m"` and `requests.memory: "128Mi"` with burst limits `1000m` / `1536Mi` on both `initContainer` (model puller) and main Ollama engine. Pod schedules instantly and completes model initialization in <60s.

### 30. React JSX Ternary IIFE Expression Syntax Parsing Failure (`Expected identifier but found '('`)
* **Symptom:** Vite SPA production build fails in GitHub Actions CI/CD with `[vite:esbuild] Transform failed with 1 error: ... ChatWindow.jsx:342:23: ERROR: Expected identifier but found "("`.
* **Root Cause:** In React JSX, conditional ternary branches evaluating an immediately invoked function expression (IIFE) must follow `condition ? (<Component />) : (() => { ... })()`. Adding an extraneous curly brace `{(() => { ... })()}` inside the ternary branch violates JSX grammar because the ternary expression is already embedded within an active JSX expression block.
* **Resolution:** Remove the extraneous `{` and `}` surrounding the IIFE call: format ternary branch strictly as `) : (() => { const ...; return (<Component />); })()`.

### 31. Silent Fallback Bug in Client-Side Document Auditing & Enterprise SPA Dual-Pane URL Routing
* **Symptom:** In Policy Redliner (`RedlineStudio.jsx`), clearing the editor or typing new text continued evaluating to a failing 10% RED score (5 violations). Furthermore, refreshing the page or using browser Back/Forward buttons reset the workspace back to the initial tab because state was monolithic without URL routing.
* **Root Cause:** (1) `runRedlineAudit` used `const currentText = contractText || sampleAgreement`. When `contractText` was empty or cleared, JavaScript truthiness silently fell back to `sampleAgreement` which contained 5 intentional statutory breaches, giving a false-positive failure. (2) Navigation pillars lacked HTML5 History (`pushState` / `popstate`) synchronization. (3) The legacy layout was vertically stacked (>2,000px high), forcing continuous scrolling between editor and diff cards.
* **Resolution:** (1) Provided dual sample loaders: `🟢 Load 100% Compliant Agreement` (passes all 6 statutory regex rules with 0 violations and 100% score) and `🔴 Load High-Risk SOW (5 Violations)`. Empty text now resets cleanly to an empty prompt state rather than silently failing. (2) Implemented deep-linkable HTML5 URL routing (`/copilot`, `/command`, `/governance`, `/monitoring`, `/redline`) supported by Azure SWA `navigationFallback.rewrite = "/index.html"`. (3) Redesigned `RedlineStudio.jsx` into a high-density side-by-side dual-pane workspace (Left: Source Editor; Right: Sticky Score HUD & Live Redline Diffs with one-click copy buttons).

### 32. Eliminating Documentation Sidebar & Split-Screen View Clutter in Enterprise Conversational Copilots
* **Symptom:** The conversational Regulatory Copilot (`/copilot`) felt cramped, cluttered, and overwhelming. A 275px wide sidebar listing 12 Master Directions occupied the left side, layout mode toggles occupied a secondary toolbar, and `<DocumentViewer>` took up half the screen with raw document text, duplicating documentation already present in the Governance tab.
* **Root Cause:** Mixing documentation browsing/reading concerns with conversational copilot interactions within the same tab created visual fatigue and state bloat (>700 lines in `App.jsx`). In enterprise architecture, documentation catalogs belong in a dedicated Governance hub, while copilots should offer a focused, distraction-free conversational canvas.
* **Resolution:** (1) Removed the 275px Master Directions directory sidebar and split `<DocumentViewer>` from the Copilot tab, allowing `<ChatWindow>` to occupy 100% full width with centered message reading boundaries (`maxWidth: 880px`). (2) Removed redundant secondary subheaders in `ChatWindow.jsx` (`REGULATORY SCOPE` and duplicate engine status badge already visible in the top navbar). (3) Reduced `App.jsx` by 450+ lines while preserving complete circular coverage in Pillar 3 (`/governance`) and administrative sync controls in Pillar 2 (`/command`).

### 33. Elimination of In-Chat Documentation Clutter via Collapsible Cryptographic Citation Cards & Header Badge De-Duplication
* **Symptom:** AI responses in the chat window were congested with massive verbatim statutory clause blocks tacked below each synthesized answer, multiplying message height by 3x-5x and forcing continuous scrolling. Message headers additionally rendered two side-by-side redundant badges repeating "4 Agents" / "4-Agent Pipeline".
* **Root Cause:** Citation cards rendered raw statutory documentation markdown (`citation.text`) uncollapsed directly in the chat bubble. Message headers had not been unified, displaying both an execution trace launcher and an agent model badge that stated identical pipeline details.
* **Resolution:** (1) Transformed `CitationCard.jsx` into a sleek 1-line collapsible statutory reference badge (`📜 RBI/2023-24/102 • Clause 5.2 | sha256:... ▾`), collapsed by default with zero documentation clutter, expandable on-demand with 1 click. (2) Unified message header into a single clean agent badge on the left and a compact latency/trace toggle on the right (`18ms • Trace ▾`), eliminating all visual redundancy. (3) Purged dead `DocumentViewer.jsx` and unused props (`selectedCircular`, `onSelectCitation`).

### 34. Azure Monitor Workbook Rendering Blank (`serializedData: null` & Missing `crossComponentResources` Workspace Binding)
* **Symptom:** Opening the centralized Azure Monitor Workbook (`2d689b14-8f92-4f3a-96e2-54911d7e8b91` in `rg-ht-ss-p-cin-01`) displays the title banner but leaves the remainder of the page completely blank with no charts or query results.
* **Root Cause:** (1) The resource in Azure was initially created with `properties.serializedData: null` (an empty shell) because `platform/shared-services` Terraform apply was not executed after the workbook items were defined. (2) When Azure Monitor Workbooks are created at the Resource Group scope rather than inside a Log Analytics Workspace blade, each KQL query item (`queryType: 0`, `resourceType: "microsoft.operationalinsights/workspaces"`) evaluates against the parent Resource Group (which has no KQL provider) and renders blank unless explicitly bound to a workspace via `crossComponentResources: [ "<log-analytics-workspace-id>" ]`.
* **Resolution:** (1) Add `crossComponentResources = [module.shared_log_analytics.id]` to all KQL query items in `platform/shared-services/observability.tf`. (2) Use verified live telemetry tables (`AppRequests`, `AzureDiagnostics`, `KubePodInventory`) rather than obsolete table names. (3) Synchronize the live workbook resource via `az rest` / Terraform apply.

### 35. Azure Monitor Container Insights Ingestion Failure (Missing DCR/DCRA in AMA MSI Mode)
* **Symptom:** In Azure Portal, clicking AKS `Monitor (Insights)` tabs (`Reports`, `Nodes`, `Controllers`, `Containers`) or built-in workbooks (*Deployments and HPAs*, *Workload Details*, *Disk Capacity*) shows "No data found", and no logs are ingested into `law-ht-ss-p-cin-01` (`ContainerLogV2` is empty).
* **Root Cause:** In Azure Monitor Agent (AMA) MSI mode (`msi_auth_for_monitoring_enabled = true`), the `ama-logs` daemonset strictly requires an Azure Data Collection Rule (DCR) and Association (DCRA). The `azurerm_kubernetes_cluster.oms_agent` block only sets cluster properties but does not create the DCR/DCRA. `ama-logs` logs: `"Exception while parsing dcr : No JSON file found... giving up onboarding after 31 secs"`, dropping 100% of telemetry.
* **Resolution:** (1) Codify `azurerm_monitor_data_collection_rule.container_insights` and `azurerm_monitor_data_collection_rule_association.container_insights` in `modules/aks/main.tf` streaming `Microsoft-ContainerLogV2`, `Microsoft-KubeEvents`, `Microsoft-KubePodInventory`, `Microsoft-KubeNodeInventory`, `Microsoft-Perf`, and `Microsoft-InsightsMetrics` to the workspace. (2) Assign `Monitoring Metrics Publisher` role on the DCR and workspace to the Kubelet identity (`kubelet_identity[0].object_id`). (3) Import existing live DCR and DCRA into Terraform state to prevent configuration drift.

### 36. 1-Node AKS CPU Quota Starvation from Multi-Replica System Add-ons
* **Symptom:** Rolling updates or new pod deployments fail with `FailedScheduling: 0/1 nodes are available: 1 Insufficient cpu`. Core mutating admission webhooks (`azure-wi-webhook`) go into `Pending`, deadlocking deployments.
* **Root Cause:** Microsoft managed add-ons (Gatekeeper, KEDA Operator, Metrics Server, Workload Identity) default to 2 replicas for multi-zone HA. On a single-node cluster (`Standard_B2ms`), running 2 replicas of each operator on the same VM consumes >96% of node allocatable CPU requests (1899m of 1900m). When configured as a periodic 6-hour CronJob, cluster reboots left system replicas at 2 until the cron timer fired.
* **Resolution:** Upgraded `finops-single-node-tuner` (`app/bank-compliance/k8s/finops-single-node-tuner.yaml`) to a continuous in-cluster Python Deployment (1m request, 50m limit) that reconciles within 5 seconds of cluster boot and every 120 seconds continuously, instantly clamping `gatekeeper-controller`, `keda-operator`, `keda-operator-metrics-apiserver`, `keda-admission-webhooks`, `azure-wi-webhook-controller-manager`, and `metrics-server` to 1 replica.

### 37. Azure Storage Asynchronous Teardown Race Condition (`StorageAccountOperationInProgress` 409 Conflict)
* **Symptom:** During `terraform destroy`, deleting `azurerm_storage_account` fails with `unexpected status 409 (409 Conflict) with error: StorageAccountOperationInProgress: An operation is currently performing on this storage account that requires exclusive access.` Downstream resources (e.g. parent Resource Group) are not destroyed.
* **Root Cause:** In Terraform's destroy dependency graph, child sub-resources (`azurerm_storage_container`) are destroyed immediately before the parent `azurerm_storage_account`. Azure Storage processes container purges asynchronously while holding an exclusive account lock mutex. When ARM's `DELETE /storageAccounts/<name>` request arrives milliseconds later, ARM rejects the call with HTTP 409.
* **Resolution:** (1) A sequential second pass of `terraform destroy` cleanly destroys the parent resource group once the storage lock clears (<15 seconds). (2) For automated CI/CD pipelines, execute destroys asynchronously via GitHub Actions / ADO (`terraform-unified-manager.yml`) so local machine power state never disrupts cloud teardown.

### 39. Responsive Mobile Web Engineering for Dual AI SPAs (TaxBot & BankCompliance AI)
* **Symptom:** Opening TaxBot (`mytaxbot.site`) or BankCompliance AI (`bank.mytaxbot.site`) on smartphones (iOS Safari / Android Chrome) resulted in: (1) iOS Safari automatically zooming the screen to 120% whenever an input was tapped, breaking layout framing; (2) wide horizontal data tables (Regime Comparison & CTC Restructuring in TaxBot) forcing sideways scrolling and horizontal jitter; (3) BankCompliance top navigation bar (~950px wide) squishing buttons into unclickable slivers; (4) RedlineStudio dual-pane diff view squishing code and text into illegible 170px columns.
* **Root Cause:** (1) iOS Safari triggers an irreversible viewport zoom on form focus whenever `<input>`, `<select>`, or `<textarea>` has `font-size < 16px` (e.g. `0.85rem` or `14px`). (2) Native desktop HTML tables are non-responsive by default. (3) 5-pillar top navigation tabs and dual-pane side-by-side flex layouts assume desktop widescreen viewports (>1024px).
* **Resolution:** 
  1. **iOS Auto-Zoom Elimination:** Applied `input, select, textarea { font-size: 16px !important; }` inside `@media (max-width: 768px)` and `(max-width: 860px)`.
  2. **Mobile Card Reflows:** Replaced horizontal desktop comparison tables in TaxBot with adaptive mobile card stacks (`.comparison-cards-mobile` and `.mobile-ctc-cards`) displaying high-contrast Net Tax summaries and individual component cards while retaining native `<table>` on desktop via `.desktop-only-table`.
  3. **Ergonomic Bottom Navigation Docks:** Added fixed, blurred-glass bottom navigation docks (`.mobile-bottom-nav` and `.mobile-bottom-dock`) with 44px+ touch targets and `env(safe-area-inset-bottom)` support, while hiding bloated top nav buttons on mobile.
  4. **RedlineStudio Mobile Segmented Toggle:** Implemented a mobile segmented toggle (`[ 📄 Original Draft ]` vs `[ ✍️ RBI Redline ]`) in `RedlineStudio.jsx` allowing single-pane focus on mobile while preserving side-by-side dual-pane editing on desktop.
  5. **Dynamic Viewport Height:** Adopted `100dvh` across outer containers and chat scroll areas to prevent virtual keyboards and browser address bars from obscuring inputs.

### 40. TaxBot India Domain Boundary Leak & Semantic Hallucination on Non-Tax Queries (`how to make idly`)
* **Symptom:** TaxBot India chat happily answered off-topic queries, providing detailed culinary recipes (e.g. "how to make idly"), cricket sports trivia, or general coding scripts instead of abstaining.
* **Root Cause:** In `app/tax-advisor/backend/function_app.py`, `analyze_prompt_safety` only checked for prompt injection signatures (`ignore previous instructions`) and toxicity via Azure Content Safety, completely lacking a domain scope validation sieve. When off-topic queries returned 0 results from Azure AI Search, the fallback LLM executed with a system prompt that lacked an explicit domain abstention boundary.
* **Resolution:** 
  1. Implemented a deterministic `validate_tax_domain_scope` guardrail executing in sub-2ms that intercepts off-topic non-tax queries (cooking, sports, entertainment, general programming) and returns a structured out-of-scope abstention response without burning LLM inference tokens.
  2. Hardened `SYSTEM_PROMPT` in `function_app.py` with strict regulatory domain boundaries.
### 41. Azure AI Foundry Model Deployment Rejection (`DeploymentModelNotSupported: Format:OpenAI,Name:gpt-4o-mini,Version:2` & Deprecation Collision)
* **Symptom:** In Azure AI Foundry portal (`ai.azure.com`), attempting to deploy `gpt-4o-mini` fails with red banner: `DeploymentModelNotSupported: The model 'Format:OpenAI,Name:gpt-4o-mini,Version:2' of account deployment is not supported.`
* **Root Cause:** (1) The user selected the AzureML Model Registry catalog asset (`azureml://registries/azure-openai/models/gpt-4o-mini/versions/2`) which requires dedicated managed compute instead of Cognitive Services account deployment. (2) `gpt-4o-mini` (version `2024-07-18`) is in `Deprecating` status in `eastus2`, blocking new account deployments.
* **Resolution:** Deploy active, Generally Available non-deprecated models for Azure OpenAI Cognitive Services: `gpt-5.4-nano` and `gpt-5.4-mini` (version `2026-03-17`) using SKU `GlobalStandard` and capacity 10 via Azure CLI (`az cognitiveservices account deployment create`). Both models feature full `agentsV2` and `assistants` capabilities with zero idle standby cost.

### 42. Python Dependency Solver Collision: `openai<2.0.0` vs. `azure-ai-projects>=2.1.0`
* **Symptom:** `pip install -r requirements.txt` fails in CI/CD pipeline with `ERROR: Cannot install -r requirements.txt and openai<2.0.0 and >=1.56.0 because these package versions have conflicting dependencies. The conflict is caused by: azure-ai-projects 2.1.0 depends on openai>=2.8.0. ERROR: ResolutionImpossible`.
* **Root Cause:** The monorepo pinned `openai>=1.56.0,<2.0.0` for Azure Functions runtime stability. Introducing `azure-ai-projects` required `openai>=2.8.0` / `>=3.0.0`, creating an unresolvable constraint.
* **Resolution:** Remove `azure-ai-projects` from `requirements.txt`. Azure AI Foundry endpoints expose standard OpenAI-compatible REST APIs reachable via the existing `openai>=1.56.0` client and lightweight standard HTTP, eliminating conflicting transitive dependencies.

### 43. Azure AI Foundry Hub Terraform Replacement on Missing `project_management_enabled`
* **Symptom:** Running `terraform plan` after importing an Azure AI Foundry Hub (`kind = "AIServices"`) shows `azurerm_cognitive_account.foundry_hub must be replaced` with `~ project_management_enabled = true -> false # forces replacement`.
* **Root Cause:** When created via Azure AI Foundry, cognitive service accounts have `project_management_enabled = true` and `identity { type = "SystemAssigned" }`. The default Terraform schema assumes standard Cognitive Services where this defaults to `false`, triggering full resource recreation.
* **Resolution:** Explicitly declare `project_management_enabled = true` and `identity { type = "SystemAssigned" }` in `workloads/tax-advisor/foundry.tf`.

### 44. Cross-Platform Line-Ending Drift & Implicit Provider Subscription Leakage in Multi-Root Terraform
* **Symptom:** Running `terraform plan` locally on Windows shows unexpected in-place diffs on Azure Monitor Workbooks (`AppRequests`, `KubePodInventory` replaced with identical text) and module telemetry resources (`modtm_telemetry` subscription_id tag changing from `Shared-services` to `Apps-prod`).
* **Root Cause:** (1) Windows Git checkout with `core.autocrlf = true` formats multiline KQL query heredocs (`<<-KQL`) with CRLF (`\r\n`), which differs from Azure Resource Manager's stored LF (`\n`). (2) Downstream Azure Verified Modules (`avm-res-cognitiveservices-account`) use `azapi` provider data sources for telemetry. Without an explicit `provider "azapi"` block pinned to `var.subscription_id`, `azapi` falls back to whichever subscription is currently active in the local Azure CLI (`az account show`).
* **Resolution:** (1) Create a root `.gitattributes` file enforcing `* text=auto eol=lf` and `*.tf text eol=lf` across all IaC files. (2) Explicitly declare `provider "azapi" { subscription_id = var.subscription_id }` and declare `azapi = { source = "azure/azapi", version = "~> 2.0" }` in `required_providers` in `versions.tf`.

### 45. Azure AI Foundry Projects on Cognitive Services Accounts (`Microsoft.CognitiveServices/accounts/projects` vs Machine Learning Workspaces)
* **Symptom:** Creating an Azure AI Foundry Project under an Azure AI Services Cognitive multi-service account (`kind = "AIServices"`) using `azurerm_ai_foundry_project` or `azapi_resource` with `type = "Microsoft.MachineLearningServices/workspaces@2024-10-01-preview"` fails with HTTP 400 `ValidationError: Error parsing hub resource ARM scope: .../Microsoft.CognitiveServices/accounts/hub-taxbot-foundry-01`.
* **Root Cause:** In Azure AI Foundry, Machine Learning Workspaces (`Microsoft.MachineLearningServices`) expect a parent Machine Learning Workspace Hub (which requires dedicated Storage, Key Vault, and Application Insights). When using the modern Cognitive Services AI Services Hub (`azurerm_cognitive_account` with `kind = "AIServices"` and `project_management_enabled = true`), projects must be declared as child resources of type `Microsoft.CognitiveServices/accounts/projects@2025-06-01` with `parent_id = azurerm_cognitive_account.foundry_hub.id` and `identity { type = "SystemAssigned" }`.
* **Resolution:** Declare the project via `azapi_resource` with `type = "Microsoft.CognitiveServices/accounts/projects@2025-06-01"` parented to the Cognitive Services account ID and configure `identity { type = "SystemAssigned" }`.

### 46. PowerShell Parameter Truncation on Key Vault Secret References in Azure CLI (`az --%`)
* **Symptom:** Setting App Service / Function App Key Vault secret references via Azure CLI (`az functionapp config appsettings set --settings GEMINI_API_KEY=@Microsoft.KeyVault(...)`) results in truncated values missing the closing parenthesis: `@Microsoft.KeyVault(VaultName=...;SecretName=...`.
* **Root Cause:** In Windows PowerShell, unescaped closing parentheses `)` are interpreted by the parser as subexpression boundaries or parameter delimiters, truncating the trailing character before passing the string to `az.cmd`.
* **Resolution:** Use PowerShell's stop-parsing symbol `--%` (`az --% functionapp config appsettings set --name <name> -g <rg> --settings "KEY=@Microsoft.KeyVault(...)"`) to instruct PowerShell to pass all downstream arguments verbatim to the process.

### 47. Two-Tier Enterprise Pipeline Architecture (`RepoCodeGanesh/.github` vs Workload Monorepo)
* **Architecture Standard:** Strict separation between Central Organization Golden Templates (`RepoCodeGanesh/.github`) and Workload Caller Workflows (`terraform-azure-iac/.github/workflows/`).
* **Central Golden Templates (`RepoCodeGanesh/.github`):** Universal, workload-agnostic DevOps engines:
  - `container-build-push.yml`: Multi-stage Docker build, Trivy CVE scan, and GHCR container publishing.
  - `aks-helm-deploy.yml`: Azure OIDC authentication, Kubelogin, FinOps tuner injection, and Helm 3 rolling upgrades.
  - `tf-checkov-scan.yml`: Central Checkov IaC policy-as-code gate across all Terraform roots.
  - `pr-title-check.yml`: Central Conventional Commits validator for automated SemVer tagging.
  - `app-deploy-func.yml` / `app-deploy-swa.yml` / `app-sec-scan.yml` / `tf-plan.yml` / `tf-apply.yml`.
* **Workload Monorepo Standards:** Workload caller workflows (`app-bank-compliance.yml`, `app-tax-advisor.yml`, `platform-*.yml`, `workload-*.yml`) run native domain evaluation and test suites in-repo and delegate all packaging and deployment to the central templates, eliminating local reusable workflow duplication.

### 48. Azure Static Web Apps Pre-Built Vite Bundle Upload (`skip_app_build: true` & Direct `dist` Upload)
* **Symptom:** Deploying a Vite React SPA via `Azure/static-web-apps-deploy@v1` with pre-built artifacts results in the website loading the unbundled development HTML (`<script type="module" src="/src/main.jsx"></script>`) instead of compiled assets, or `/assets/index-*.js` returning 404.
* **Root Cause:** By default, `static-web-apps-deploy` invokes Microsoft Oryx to build the codebase a second time unless `skip_app_build: true` is explicitly passed. Furthermore, when `skip_app_build: true` is set, `app_location` must point directly to the directory containing the compiled `index.html` (e.g. `${{ inputs.working_directory }}/${{ inputs.output_location }}`), and `output_location` must be set to an empty string `""` so the action does not search for an extraneous nested subfolder (`dist/dist`).
* **Resolution:** In reusable `app-deploy-swa.yml`, set:
  ```yaml
  app_location: ${{ inputs.working_directory }}/${{ inputs.output_location }}
  output_location: ""
  skip_app_build: true
  ```
  Also copy `staticwebapp.config.json` directly into `dist/` before deployment to ensure navigation fallbacks and security headers (CSP, HSTS) are applied.

### 49. Helm 3 Adoption of Pre-Existing Kubernetes Workloads (`invalid ownership metadata`)
* **Symptom:** `helm upgrade --install` fails during CI/CD with `Error: rendered manifests contain a resource that already exists. Unable to continue with install: Deployment "bankc-backend" in namespace "bank-compliance" exists and cannot be imported into the current release: invalid ownership metadata; label validation error: missing key "app.kubernetes.io/managed-by": must be set to "Helm"; annotation validation error: missing key "meta.helm.sh/release-name": must be set to "<release-name>"`.
* **Root Cause:** When Kubernetes resources (Deployments, Services, ConfigMaps, Secrets, ServiceAccounts) are initially provisioned via `kubectl apply`, they lack Helm metadata. Helm strictly verifies ownership annotations to prevent accidental overwrites.
* **Resolution:** Annotate and label the pre-existing resources to adopt them into Helm management:
  ```bash
  kubectl annotate <resource> -n <ns> meta.helm.sh/release-name=<release-name> meta.helm.sh/release-namespace=<ns> --overwrite
  kubectl label <resource> -n <ns> app.kubernetes.io/managed-by=Helm --overwrite
  ```

### 50. Reusable GHCR Container Push Image Namespace Resolution (`${{ github.repository_owner }}`)
* **Symptom:** Multi-stage Docker build step succeeds, but push to GitHub Container Registry (`ghcr.io`) fails with `denied: installation not allowed to Create organization package` or `HTTP 403 Forbidden`.
* **Root Cause:** In reusable workflow calls, passing a plain image name (e.g. `image_name: 'bank-compliance-backend'`) causes the target tag to resolve to `ghcr.io/bank-compliance-backend:latest`. GHCR strictly mandates image names in the format `ghcr.io/<owner>/<image-name>`.
* **Resolution:** (1) Pass `image_name: '${{ github.repository_owner }}/bank-compliance-backend'` in caller workflows. (2) In reusable `container-build-push.yml`, implement automatic namespace fallback: if `inputs.image_name` contains no `/`, automatically prepend `${{ github.repository_owner }}/`.

### 51. Azure API Management to Linux Function App TLS 1.3 / mTLS Handshake Failure (`HTTP 500 Internal Server Error`)
* **Symptom:** In TaxBot India (`www.mytaxbot.site`), sending chat queries or hitting `/tax-advisor/health` via APIM returns `HTTP 500 Internal Server Error` with `{"statusCode": 500, "message": "Internal server error"}`. Direct curls to the Function App fail with Windows Schannel `SEC_E_ILLEGAL_MESSAGE (0x80090326)`.
* **Root Cause:** (1) The Function App's `site_config.minimum_tls_version` was set to `"1.3"`. Azure API Management Consumption tier instances only support outbound communication up to TLS 1.2, causing TLS negotiation failure. (2) In Azure Verified Module (`Azure/avm-res-web-site/azurerm`), `client_certificate_mode` defaults to `"Required"`, triggering mutual TLS certificate request prompts on the front door that drop connections from standard HTTP clients.
* **Resolution:** (1) In `modules/function_app/main.tf`, set `minimum_tls_version = "1.2"`, `client_certificate_enabled = false`, and `client_certificate_mode = "Optional"`. (2) Update the live Function App via Azure CLI:
  ```bash
  az functionapp update --name <func-name> --resource-group <rg-name> --set clientCertMode=Optional clientCertEnabled=false
  az functionapp config set --name <func-name> --resource-group <rg-name> --min-tls-version 1.2
  ```

### 52. AKS Single-Node Capacity Deadlock from Multi-Replica System Deployments & Mutating Webhook Timeout
* **Symptom:** In single-node AKS Free Tier (`Standard_B2ms`), application pods fail to schedule or stay in `Pending (Insufficient cpu)`. Helm upgrades time out with `Error: UPGRADE FAILED: context deadline exceeded`. `kubectl describe rs` shows `Error creating: Internal error occurred: failed calling webhook "mutation.azure-workload-identity.io": no endpoints available for service "azure-wi-webhook-webhook-service"`.
* **Root Cause:** System deployments (`gatekeeper-controller`, `keda-*`, `metrics-server`, `konnectivity-agent`, `coredns`) were provisioned with 2 replicas for HA, consuming 1884m of 1900m (99%) allocatable CPU. When a pod labeled `azure.workload.identity/use: "true"` is submitted, it calls the mutating webhook whose pod was starved of CPU, creating a circular scheduling deadlock.
* **Resolution:** (1) Scale redundant system deployments down to 1 replica. (2) Deploy `finops-single-node-tuner` in `kube-system` to continuously pin system deployments to 1 replica and purge failed/evicted pods. (3) Ensure `finops-single-node-tuner` runs with lightweight resource requests (`1m` CPU / `16Mi` RAM).

### 53. Azure Static Web App Custom Domain `Failed` State Collision in Terraform Apply
* **Symptom:** `terraform apply` fails when managing `azurerm_static_web_app_custom_domain` with `409 Conflict` or persistent timeout: `An unknown error has occurred while adding your custom domain`.
* **Root Cause:** If an initial attempt to register a custom domain fails during validation (e.g. before DNS edge propagation completes), Azure Static Web App records the hostname in `Failed` state in ARM. Subsequent Terraform runs attempt to create the resource and fail because the hostname already exists in a failed state.
* **Resolution:** Purge the failed hostname from the Static Web App before re-applying Terraform:
  ```bash
  az staticwebapp hostname delete --name <swa-name> --resource-group <rg-name> --hostname <custom-domain> --subscription <sub-id> --yes
  ```
  Then re-run `terraform apply`. Terraform re-submits validation cleanly and SWA issues the managed SSL certificate.

### 54. Frontend Chat Loading Indicator Mismatch for Sovereign SLM Mode
* **Symptom:** When selecting "Sovereign SLM" from the engine dropdown, sending a query displayed a loading message: `"Multi-Agent Fleet auditing RBI Master Directions against vector lake..."` with an indigo `Sparkles` icon, rather than reflecting the local in-cluster execution mode.
* **Root Cause:** In `ChatWindow.jsx`, while execution traces properly branched on `inferenceMode === 'sovereign'` (displaying green badges and in-cluster steps once the answer arrived), the intermediate `loading` block, the input placeholder, and the sub-header static note had hardcoded strings assuming the multi-agent cloud fleet.
* **Resolution:** In `ChatWindow.jsx`:
  1. Condition the `{loading && (...)}` block on `inferenceMode === 'sovereign'`, rendering a green `<Cpu size={16} color="#10b981" />` icon and `"Sovereign SLM (Local AKS CPU) synthesizing on-premise without cloud egress..."`.
  2. Add an explicit **Active Engine** badge (`🛡️ Sovereign SLM (AKS CPU Node • Zero Egress)` vs `⚡ Multi-Cloud Fleet (4 Agents)`) in the chat sub-header next to the Knowledge Mesh indicator.
  3. Tailor the input placeholder and compliance memo export note dynamically according to the active engine.

---

## Part II: Production Runtime, APIM & FinOps Governance Learnings (#50b–#80)

### 50b. Azure SWA Root Path 404 — `staticwebapp.config.json` Not in Vite `public/` Directory
* **Symptom:** `https://bank.mytaxbot.site/` and `/index.html` return `404 Not Found`, while nested SPA routes (e.g. `/chat`) return `200 OK` with the correct React app.
* **Root Cause:** The `staticwebapp.config.json` (containing `navigationFallback` → `/index.html`) was placed in the frontend project root, but **not** inside `public/`. Vite only copies the `public/` directory into `dist/`. Without `staticwebapp.config.json` in `dist/`, Azure SWA cannot apply the fallback routing rule, so direct root requests 404.
* **Resolution:** Copy `staticwebapp.config.json` into `app/bank-compliance/frontend/public/staticwebapp.config.json` so Vite includes it in `dist/` at build time. The Azure SWA deploy action (`output_location: 'dist'`) will then pick it up and activate the `navigationFallback` rule.

### 51b. Azure Policy DINE Governance Tag Collision on Automated Remediation (`RequestDisallowedByPolicy`)
* **Symptom:** Policy remediation tasks for `DeployIfNotExists` fail with `400 Bad Request: RequestDisallowedByPolicy: Resource '<resource-name>' was disallowed by policy. Policy identifiers: [{"policyDefinition":{"name":"Require a tag on resources"}}]`.
* **Root Cause:** When an enterprise root governance policy enforces mandatory tags (`Environment`, `ManagedBy`), any nested ARM template executed by an automated Azure Policy (`DeployIfNotExists`) will be rejected by the policy engine if the deployed resource template omits the required governance tags.
* **Resolution:** In the `DeployIfNotExists` ARM deployment template, explicitly declare the required governance tags on all nested resources:
  ```json
  "tags": {
    "Environment": "p",
    "ManagedBy": "AMBA"
  }
  ```

### 52b. Cross-Subscription Azure Action Group Linkage (`LinkedAuthorizationFailed` on `microsoft.insights/actiongroups/read`)
* **Symptom:** Azure Monitor metric alert deployment fails during policy remediation with `LinkedAuthorizationFailed: The client with object id '...' has permission to perform action 'Microsoft.Insights/metricAlerts/write' on scope '...'; however, it does not have permission to perform action(s) 'microsoft.insights/actiongroups/read' on the linked scope(s) '/subscriptions/<shared-sub>/resourceGroups/<rg>/providers/microsoft.insights/actiongroups/<action-group>'`.
* **Root Cause:** When a metric alert in subscription A (`Bootstrap`) references a centralized Action Group in subscription B (`Shared-services`), Azure Resource Manager checks linked authorization. The Policy Managed Identity had RBAC only within subscription A, lacking read access to the linked resource in subscription B.
* **Resolution:** Grant the `Monitoring Reader` role to the Policy System-Assigned Managed Identity on the target Action Group in the Shared-services subscription (`var.shared_services_action_group_id`):
  ```hcl
  resource "azurerm_role_assignment" "amba_policy_action_group_reader" {
    scope                = var.shared_services_action_group_id
    role_definition_name = "Monitoring Reader"
    principal_id         = azurerm_subscription_policy_assignment.amba_storage_bootstrap.identity[0].principal_id
  }
  ```

### 54. CI/CD Deployment Service Principal Cross-Subscription RBAC for Policy Role Assignments
* **Symptom:** `Platform - Governance & Policy-as-Code` GitHub Actions pipeline fails at `Plan / Terraform Plan` with `403 AuthorizationFailed: The client '934ab83b-...' does not have authorization to perform action 'Microsoft.Authorization/roleAssignments/read' over scope '/subscriptions/859a785c-.../actiongroups/ag-ht-ss-p-cin-01'`.
* **Root Cause:** When `platform/governance` declares role assignments granting cross-subscription permissions (e.g. `azurerm_role_assignment.amba_policy_action_group_reader` on `Shared-services`), the pipeline deployment identity (`BOOTSTRAP_CLIENT_ID`) requires RBAC permissions on the target subscription.
* **Resolution:** Assign `Contributor` role to `BOOTSTRAP_CLIENT_ID` Enterprise App (`f3a1b19b-11b8-4e13-8499-7f83ea39547a`) on the target subscription (`/subscriptions/859a785c-bd38-402d-b595-1f44f40fb9bf`).

### 55. AKS Standard_B2ms Node Pool Managed OS Disk Requirement
* **Symptom:** AKS cluster deployment fails on ARM with `EphemeralOSDiskNotSupportedForVmSize: VM size Standard_B2ms does not support Ephemeral OS`.
* **Root Cause:** Azure Ephemeral OS requires VM series with local temporary cache disks (such as D-series or E-series). Burstable B-series VMs (`Standard_B2ms`) do not support Ephemeral OS.
* **Resolution:** Set `os_disk_type = "Managed"` in `workloads/bank-compliance-ai-aks/aks_cluster.tf` for default and spot node pools using `Standard_B2ms`.

### 56. Azure Policy for AKS Addon Rejection of Direct OPA Gatekeeper `ConstraintTemplates` (`byovalidation.policy.azure.com`)
* **Symptom:** CI/CD step running `kubectl apply` for custom OPA Gatekeeper `ConstraintTemplate` fails with `admission webhook "byovalidation.policy.azure.com" denied the request: This cluster is governed by Azure Policy. Policies must be created through Azure. For more information, visit https://aka.ms/K8sAzurePolicy`.
* **Root Cause:** When `azure_policy_enabled = true` is active on an AKS cluster, Azure deploys the managed Azure Policy for Kubernetes addon with a strict validating webhook (`byovalidation.policy.azure.com`). This webhook rejects out-of-band/direct `kubectl apply` of BYO `ConstraintTemplate` and `Constraint` resources, enforcing Azure Policy / ARM definitions as the single source of truth for admission control.
* **Resolution:** In GitOps CI/CD pipelines, deploy Kubernetes-native security primitives (such as Zero-Trust `NetworkPolicy` resources), and audit the active Azure Policy managed Gatekeeper constraints via `kubectl get constraints -o wide` rather than applying conflicting ad-hoc `ConstraintTemplate` manifests.

### 57. Automated CI/CD Live Production Status & Functional Verification Gate
* **Symptom:** Release pipeline marks `Release Governance Summary` as successful even if the live Static Web App, custom domain DNS, or APIM gateway encounters runtime 404/502 errors or missing SPA bundles post-deployment.
* **Root Cause:** Standard CD pipelines stop after Helm release and SWA deployment tokens succeed, evaluating pipeline status solely based on ARM deployment return codes without executing end-to-end HTTP/API queries against live public production hostnames.
* **Resolution:** Implement a dedicated `verify-live-status` stage in `.github/workflows/app-bank-compliance.yml` that executes after frontend and backend deployments succeed. The stage asserts HTTP 200 on `https://bank.mytaxbot.site`, queries `https://apim-ht-ss-p-cin-01.azure-api.net/bankc/healthz`, and executes a live end-to-end statutory compliance inference query against APIM, requiring citations and answer payloads before marking the release summary as `🟢 RELEASE SUCCESSFUL`.

### 58. FastMCP Dynamic Schema Deserialization (`Root` Object Exception) & APIM Operations Gap
* **Symptom:** In CI/CD, the `FastMCP Functional & CPU/Memory Check` step fails with `AttributeError: 'Root' object has no attribute 'get'`. The pipeline triggers its safety handler (`kubectl scale deployment/bankc-mcp-server --replicas=0`), leaving the MCP microservice dead in AKS. Concurrently, public web calls to `${getApiBase()}/compliance/mcp/call` return HTTP 404.
* **Root Cause:** (1) When an MCP tool returns an untyped `list[dict]`, FastMCP 2.x client deserializes each item into a dynamic dataclass instance named `Root()`. Calling `item.get("title")` crashes because `Root()` has no dictionary methods, and FastAPI serializes it as empty `{}`. (2) In APIM Terraform IaC (`workloads/bank-compliance-ai-aks/apim.tf`), operations for `/api/v1/compliance/mcp/tools` (GET) and `/api/v1/compliance/mcp/call` (POST) were missing, causing APIM to reject external requests with 404.
* **Resolution:** (1) Update `mcp_client.py` to extract `result.structured_content["result"]` or parse `result.content[0].text` into clean Python dictionaries. (2) Use a typed Pydantic `RegulatoryClause` model for `search_rbi_regulations` in `mcp_server.py`. (3) In `mcp_smoke.py`, inspect both dict and object attributes defensively. (4) Codify `compliance-mcp-tools-get`, `compliance-mcp-call-post`, and `compliance-dossier-get` in `apim.tf`.

### 59. Frontend-to-APIM Routing Coverage Gap (`/compliance/stats`, `/redline`, `/ingest`, `/attestation` 404s) & FinOps Redeployment Cycle
* **Symptom:** In the web application, clicking `GenAIOps Monitor` or loading statutory contract redlines / audit attestation certificates results in HTTP 404 errors or fallback warning banners (`Resource not found`).
* **Root Cause:** While the primary `/compliance/query` route was declared in `apim.tf`, secondary frontend endpoints (`/compliance/stats`, `/compliance/redline`, `/compliance/ingest`, `/compliance/attestation/generate`) lacked declared operations in APIM, causing APIM to reject requests with `404 Resource not found`.
* **Resolution:** (1) Codified all 4 missing operations in `workloads/bank-compliance-ai-aks/apim.tf` under `module.bankc_apim_api.operations` and verified 200 OK via public APIM URL. (2) Synchronized `k8s/serviceaccount.yaml`, `chart/values.yaml`, and `k8s/backend-configmap.yaml` with the regenerated Workload Identity Client ID and SWA default hostname following declarative cluster provisioning.

### 60. Azure API Management Governed Wildcard Catch-All Proxy Pattern (`/*`)
* **Symptom:** Adding new FastAPI routes, dynamic path parameters (`/graph/traverse/{item_id}`), or FastMCP endpoints caused frontend 404s unless an engineer manually codified each individual operation in `apim.tf` and waited for a Terraform apply cycle.
* **Root Cause:** APIM operates as a closed-by-default enterprise gateway where unmapped paths are rejected. Individual operation codification creates dual-source-of-truth drift between backend code and gateway IaC, slowing developer iteration.
* **Resolution:** Implemented a hybrid routing architecture in `workloads/bank-compliance-ai-aks/apim.tf`:
  1. Retained explicit named operations for core audited business endpoints (`/query`, `/mcp/tools`, `/stats`) for discrete Azure Monitor metric telemetry and policy tracking.
  2. Deployed an `all-routes-proxy` operation (`method = "*"`, `url_template = "/*"`) that catches all dynamic, parameterized, and newly added endpoints, passing them through to AKS Ingress while enforcing edge rate-limiting (60 req/min) and CORS.

### 61. Zero-Cost 5-Point Self-Healing & Resilience Architecture for APIM & AKS FinOps Workloads
* **Symptom:** In a cloud-native landing zone with nightly FinOps cluster teardowns ($0 tier) and continuous microservice releases, 5 critical failure modes threaten platform availability: (1) APIM 404s on newly added FastAPI routes due to route drift, (2) Workload Identity auth failure post-recreation due to changing Managed Identity Client IDs, (3) APIM HTTP 504 Gateway Timeouts on long multi-agent reasoning loops exceeding 60s, (4) In-cluster vector database downtime during CSI disk detachment/reattachment on single-node upgrades, and (5) Ingress Public IP DNS cache latency on dynamic IP re-allocation.
* **Root Cause:** Gateway configurations, identity federation bindings, and container lifetimes were managed with static decoupled assumptions rather than dynamic runtime synchronization.
* **Resolution:** Implemented an enterprise 5-point zero-cost resilience package across infrastructure and CI/CD pipelines:
  1. **Automated OpenAPI Ingestion ($0):** Added `apim-resilience-sync` stage in `.github/workflows/app-bank-compliance.yml` that invokes `az apim api import` with the backend's live `/openapi.json` specification, automatically publishing all 42 microservice operations to APIM on every deployment without touching Terraform.
  2. **Dynamic Workload Identity Binding ($0):** Codified dynamic Azure CLI resolution (`az identity show --name uami-ht-bankc-p-cin-01 --query clientId`) in the reusable Helm CD workflow, passing the live Client ID via `--set serviceAccount.clientId` on cluster recreation.
  3. **Gateway Timeout Expansion to 180s ($0):** Updated `modules/apim_api/main.tf` and live APIM policy with `<forward-request timeout="180" fail-on-error-status-code="true" />`, eliminating 504 timeouts on heavy statutory reasoning tasks.
  4. **Multi-Tier RAG Resilience ($0):** Wired zero-dependency in-memory regulatory corpus parsing into `qdrant_service.py` to seamlessly answer compliance queries within <5ms even during vector DB disk detachment.
  5. **Direct-IP Dynamic Ingress APIM Binding ($0):** Bypassed public DNS caching delays by allowing dynamic ephemeral LoadBalancer IPs to be directly patched into APIM backend endpoints during deployments.

### 62. Policy Redline Studio State Inversion on Statutory Compliant Agreement
* **Symptom:** In `https://bank.mytaxbot.site/redline`, clicking `Load 100% Compliant Agreement` and then clicking `Run Statutory Redline Audit` caused the UI to invert the score from 100% to **15% (HIGH RISK with 5 violations)**, despite the contract text being 100% compliant.
* **Root Cause:** In FastAPI `routes.py`, `redline_contract_endpoint` was defined with parameter `file: Optional[UploadFile] = None`. FastAPI's dependency injection system treated the endpoint as expecting `multipart/form-data`, ignoring the client's `Content-Type: application/json` body. As a result, `text` evaluated to `None`, triggering the backend's empty-string fallback (`if not contract_text.strip(): contract_text = Sample_Vendor_Cloud_SOW`) which audited the hardcoded 5-violation high-risk SOW instead of the user's compliant text.
* **Resolution:** (1) Updated `app/bank-compliance/backend/app/api/routes.py` to inspect `request: Request` headers, parsing JSON body (`await request.json()`), form data (`await request.form()`), and uploaded files defensively. (2) Updated `app/bank-compliance/frontend/src/components/RedlineStudio.jsx` with a defensive fallback check: if the backend returns fallback sample metadata (`Sample_Vendor_Cloud_SOW.pdf`) while the user is auditing a compliant or custom agreement, apply `auditContractLocally(contractText, documentName)` to prevent score inversion.

### 63. Real-Time Contract Redlining State Synchronization & Substring Collision in Statutory Regex
* **Symptom:** In `https://bank.mytaxbot.site/redline`, manually editing Section 1 text to replace sovereign Indian hosting with `"outside of India"` still displayed `100% Statutory Compliance Achieved!` on the right panel.
* **Root Causes:**
  1. **UI State Disconnect:** `handleTextChange` in `RedlineStudio.jsx` updated only `contractText`, omitting real-time re-evaluation of `auditResult`. Audit metrics remained frozen at 100% until the explicit audit button was triggered.
  2. **Preposition Omission in Regex:** The data sovereignty regex matched `outside india` without accounting for optional prepositions (`outside\s+(?:of\s+)?(?:the\s+)?(?:territory\s+of\s+)?india`), failing to detect `"outside of India"`.
  3. **Substring False Positives (`\b` Boundary Absence):** An unanchored country abbreviation `|us|` matched the substring `us` inside the English adverb `exclusively` (`exclus` -> `us`), causing compliant phrasing like `"stored and processed exclusively within India"` to erroneously trigger critical sovereign breach violations.
  4. **Plural Inflection Omission:** Audit rights regex looked for `audit\b` instead of `audits?\b`, failing to match `"exempt from regulatory audits"`.
* **Resolution:**
  1. Updated `handleTextChange` in `RedlineStudio.jsx` to call `auditContractLocally(text, documentName)` on every keystroke, providing instantaneous sub-millisecond feedback as users edit contract terms.
  2. Enforced strict word boundaries `\b`, optional prepositions `(?:of\s+)?`, plural suffixes `audits?`, and `re.DOTALL` across both frontend (`RedlineStudio.jsx`) and backend (`redline_service.py`).
  3. Verified 100% mathematical precision: compliant text returns 100% (0 violations), `"outside of India"` instantly yields 70% (1 CRITICAL Data Sovereignty violation), and high-risk SOW yields 15% (5 violations).

### 64. Level 3 Semantic LLM Legal Sieve Upgrade & Hybrid Fail-Safe Architecture
* **Symptom:** PolicyRedliner's heuristic regex engine struggled with complex legal syntax: double negatives (`under no circumstances outside India` vs `outside India`), unlisted foreign cities (e.g. `Tokyo`, `Sydney`, `London` escaping detection), and complex statutory provisos.
* **Root Cause:** Pure RegEx is purely syntactic and lacks semantic entailment awareness. While fast, RegEx cannot understand legal negation, exceptions, or contextual meaning.
* **Resolution:**
  1. Implemented **Level 3 Multi-Agent Semantic Legal Audit** in `RedlineEngine.audit_contract_text_llm` powered by `gemini-2.0-flash` through in-cluster LiteLLM proxy (`http://litellm:4000/v1`).
  2. Engineered an airtight statutory system prompt and structured JSON schema that enforces strict RBI Master Directions (Data Localization, 6h Cyber SLA, 5% FLDG, unhindered audit, Aadhaar masking, 30d grievance turnaround).
  3. Preserved **$0 incremental cloud cost** and **100% offline fail-safe reproducibility**: if LiteLLM is unreachable, times out, or network fails, `audit_contract_text` automatically and seamlessly falls back to `audit_contract_text_heuristic` (Tier-1 RegEx).
  4. Updated `RedlineStudio.jsx` to display real-time governance engine badges (`AI Sieve (Gemini Flash)` vs `Statutory Heuristic`) and embedded engine attribution in exported cryptographic AFI Attestation Certificates.

### 65. Elimination of Brittle Client RegEx & Option A (AI-First Contract Redline Studio)
* **Symptom:** In `https://bank.mytaxbot.site/redline`, typing foreign nations, jurisdictions, or cities (e.g. `"territory of Uganda"`, `"Nairobi"`, `"Zurich"`, `"Tokyo"`, or cloud regions like `"AWS eu-central-1"`) resulted in a false positive `100% Statutory Compliance Achieved! / 0 Statutory Breaches` checkmark while keystrokes occurred in the editor.
* **Root Cause:** Client-side keystroke validation relied on a handcrafted list of regular expressions (`auditContractLocally`). Syntactic regex cannot keep up with world geography, unlisted cities, foreign cloud regions, or complex legal negations (*"the vendor shall under no circumstances host data outside of India"*). Running regex on keystroke creates a brittle "whack-a-mole" trap and presents users with a dangerous, false sense of compliance security.
* **Resolution:**
  1. **Complete Removal of Client RegEx:** Completely eradicated `auditContractLocally` and all client-side regular expressions from `RedlineStudio.jsx`.
  2. **Option A UX (Drafting vs Formal Audit):** Editing contract text sets a clean, honest drafting state: `Statutory Score: —`, `Violations Found: —`, `Status: DRAFTING — AUDIT PENDING`. Displays an amber banner instructing the user to trigger the formal audit.
  3. **Zero-Cost Semantic AI Audit on Demand:** Clicking `Run Statutory Redline Audit` invokes `RedlineEngine.audit_contract_text_llm` powered by **Google Gemini 2.0 Flash** via in-cluster LiteLLM proxy (`http://litellm:4000/v1`) with $0.00 incremental cloud cost. Fully comprehends world geography (Uganda, Zurich, Nairobi), cloud regions, and legal negations.
  4. **In-Memory SHA-256 Caching:** Added `_REDLINE_CACHE` in `redline_service.py` to cache clause hash digests, serving repeated identical audits in `<2ms` at $0.00 token cost.
  5. **Automated 8-Case Semantic Regression Test Suite:** Created `app/bank-compliance/backend/test_redline_semantic_suite.py` and integrated it into `.github/workflows/app-bank-compliance.yml`, verifying Uganda detection, negation handling, offshore cloud regions, and 100% compliant contracts across every CI/CD cycle.

### 66. LLM Hallucinated 0% Compliance Score on Partial Breach & Deterministic Proportional Scoring Sieve
* **Symptom:** In `https://bank.mytaxbot.site/redline`, auditing a contract containing 6 clauses where 5 are compliant and 1 contains a critical cross-border infraction (e.g. data stored in `"territory of UAE"`) resulted in `STATUTORY SCORE: 0%` despite 5 clauses being compliant.
* **Root Cause:**
  1. The LLM's system prompt lacked an explicit formula for proportional compliance, causing the model to treat any CRITICAL violation as a binary zero multiplier (`compliance_score: 0`).
  2. The backend Python service checked `if score is None:`, but because `0 is not None`, it trusted the LLM's raw score and returned 0%.
* **Resolution:**
  1. Added explicit proportional scoring rules to `LLM_REDLINE_SYSTEM_PROMPT` in `redline_service.py`: `compliance_score = round(((total_clauses - total_violations) / total_clauses) * 100, 2)`.
  2. Implemented platform-side mathematical override in `audit_contract_text_llm`: whenever an LLM returns `0` or `None` on a partially compliant contract, the service deterministically computes `(compliant_clauses / total_clauses) * 100.0` (e.g., $5/6 = 83.33\%$).
  3. Decoupled Score from Risk Tier: The score reflects mathematical clause compliance ($83.33\%$), while the Risk Tier reflects statutory severity (`HIGH RISK` if `crit > 0`), ensuring users see both accurate clause ratios and statutory warnings.
  4. Added `test_09_llm_hallucinated_zero_score_is_proportionally_corrected` to the backend test suite.

### 67. APIM Zero-Drift Route Sync Entra ID WIF OIDC Failure on Missing Environment Claim
* **Symptom:** In `.github/workflows/app-bank-compliance.yml`, job `apim-resilience-sync` failed at `azure/login@v2` with `AADSTS700213: No matching federated identity record found`.
* **Root Cause:** `SHARED_CLIENT_ID` in the Shared Services subscription (`859a785c-bd38-402d-b595-1f44f40fb9bf`) has its Entra ID Federated Identity Credential scoped strictly to the environment `shared-services-prod`. Because `apim-resilience-sync` omitted `environment: shared-services-prod`, the OIDC token subject claim was `ref:refs/heads/develop` instead of the required `environment:shared-services-prod`.
* **Resolution:** Declared `environment: shared-services-prod` in `apim-resilience-sync` so GitHub Actions requests an OIDC token with the correct subject claim.

### 68. Reusable SWA Workflow Environment Hardcoding & CI/CD Governance Gate Convergence
* **Symptom:** In GitHub Actions DAG, `Build & Deploy Frontend SPA` ran concurrently with `AI Quality & Regression Gate`, deploying directly to production before AI and UI tests had completed. Furthermore, the UI displayed `Deploying to tax-advisor-prod` on BankCompliance runs.
* **Root Causes:**
  1. `deploy-frontend` lacked `ai-eval-quality-gate` in its `needs:` array, bypassing the quality gate.
  2. The central reusable workflow `RepoCodeGanesh/.github/.github/workflows/app-deploy-swa.yml` had hardcoded `environment: tax-advisor-prod`.
* **Resolution:**
  1. Updated `app-deploy-swa.yml` to accept `environment_name` input (defaulting to `tax-advisor-prod` for backward compatibility) and parameterized the environment block: `environment: ${{ inputs.environment_name || 'tax-advisor-prod' }}`.
  2. Updated `app-bank-compliance.yml` so `deploy-frontend` lists `needs: [detect-changes, devsecops-scan, ai-eval-quality-gate]` and passes `environment_name: 'bank-compliance-prod'`. Neither frontend nor backend can deploy to production if any test or security scan fails.
  3. Optimized `mcp-functional-monitor` resource sampling from 5 samples (75s idle sleep) to 3 samples (10s), saving over a minute per release.

### 69. Transient Metrics-Server Saturation & Resilient Pipeline Resource Profiling
* **Symptom:** In `.github/workflows/app-bank-compliance.yml`, job `FastMCP Functional & CPU/Memory Check` failed at step `Wait for MCP Rollout and Record Pre-Test Baseline`, causing downstream job `Live Production Status & Functional Verification` to be skipped.
* **Root Cause:** In a single-node AKS dev cluster (`Standard_B2ms` 2 vCPU), cumulative system pod CPU requests (`metrics-server`, `coredns`, `gatekeeper`, `keda`, `ama-logs`) approach 100% capacity. When pods cycle during rolling deployments, `metrics-server` may briefly become preempted or restart. Unconditional calls to `kubectl top nodes` failed under `set -e`, terminating the workflow step despite the actual application containers and MCP tools being 100% operational.
* **Resolution:** (1) Added defensive execution `|| true` and stdout suppression (`2>/dev/null`) to informational baseline metric steps (`kubectl top nodes || true` and `kubectl top pods || true`). (2) Added defensive regex validation (`[[ "$cpu_m" =~ ^[0-9]+$ ]]`) before integer arithmetic in resource sampling. (3) Retained strict assertions on actual tool smoke tests (`python -m app.services.mcp_smoke`) and pod crash restarts (`restarts > 0`).

### 70. Modular CI/CD Orchestration: Caller vs Called Reusable Templates & Composite Actions
* **Symptom:** Monolithic workflow files (e.g. `app-bank-compliance.yml` exceeding 560 lines) grew unmaintainable, mixing DAG orchestration with low-level bash scripts for AKS power management, APIM OpenAPI ingestion, Gatekeeper audits, and live canary curl assertions.
* **Root Cause:** Iterative accretion of platform capabilities directly inside caller workflow files rather than factoring them into reusable organization templates and composite actions.
* **Resolution:** Refactored the architecture into an Enterprise 3-Tier Hierarchy:
  1. **Tier 1 (Central Org Reusable Templates in `RepoCodeGanesh/.github`):** Promoted cross-cutting cloud operations requiring isolated runners and WIF OIDC environments (`aks-power-preflight.yml`, `app-apim-sync.yml`, `aks-security-sync.yml`, `app-deploy-swa.yml`, `aks-helm-deploy.yml`).
  2. **Tier 2 (Repository Composite Actions in `.github/actions/`):** Packaged repository-specific step workflows (`ai-quality-gate`, `mcp-functional-monitor`, `verify-live-canary`) into clean `action.yml` modules with typed inputs and isolated shells.
  3. **Tier 3 (Lean Caller Orchestrator):** Reduced `app-bank-compliance.yml` from 566 lines to 360 lines (338 lines eliminated from caller), transforming it into a purely declarative release DAG managing triggers, environment secrets, and job dependencies.

### 71. The True Level 3 AI Workload Golden Path Architecture (Pipeline-as-a-Product)
* **Symptom:** Workload callers, even when modularized, still maintained 12 redundant job definitions and repeated DAG wiring across applications (`app-bank-compliance.yml`, `app-tax-advisor.yml`), creating cross-workload drift and cognitive load for AI developers.
* **Root Cause:** Incomplete platform abstraction. Application repositories should consume a unified platform pipeline product rather than assembling low-level CI/CD building blocks.
* **Resolution:** Implemented the True Level 3 Golden Path:
  1. **Central Reusable Pipeline (`RepoCodeGanesh/.github/.github/workflows/reusable-ai-workload-pipeline.yml@main`):** Encapsulates the entire 12-stage enterprise release lifecycle (DevSecOps -> GenAIOps evals -> Docker GHCR -> AKS preflight -> Helm 3 CD -> Gatekeeper sync -> FastMCP profiler -> APIM zero-drift sync -> SWA deploy -> Live Canary -> Step Summary -> SemVer Release).
  2. **Ultra-Lean Workload Caller (62 lines):** `app-bank-compliance.yml` was compressed from 566 lines to 62 lines (89% reduction), consisting solely of triggers, permissions, and workload parameters.
  3. **Standardized Platform Experience:** Any new AI workload in the landing zone monorepo can now achieve enterprise-grade security, FinOps, and deployment automation with ~35-60 lines of YAML.

### 72. Universal Platform Level 3 Golden Path & Declarative FinOps Lifecycle Teardown
* **Symptom:** Disparate CI/CD pipelines across platform roots (`platform-bootstrap`, `platform-hub`, `platform-shared-services`, `platform-governance`, `workload-tax-advisor`, `workload-bank-compliance-aks`) duplicated 103+ lines of Checkov, Terraform Plan, Apply, and Summary boilerplate each, while idle AKS VM compute and OS disk charges accrued continuously (~$45–$65/month).
* **Root Cause:** (1) Lack of a centralized, reusable Terraform Golden Path template for infrastructure roots. (2) Failure to enforce declarative lifecycle boundaries between stateless serverless workloads (TaxBot, APIM, Storage) and expensive Kubernetes node pool compute.
* **Resolution:**
  1. **Central Terraform Golden Path (`reusable-tf-workload-pipeline.yml@main`):** Centralized the full Checkov SAST -> OIDC Plan -> Production Approval Gate Apply -> Markdown Step Summary release chain into `RepoCodeGanesh/.github`.
  2. **Monorepo Caller Optimization:** Refactored all 6 Terraform workflow callers (`platform-*.yml` and `workload-*.yml`) down to ~35 lines each, eliminating 387 lines of duplicate CI/CD code.
  3. **Zero-Drift FinOps Teardown:** After verifying successful Level 3 AI Golden Path end-to-end deployment (Run `43822759769`), executed a strictly scoped declarative `terraform destroy` on `workloads/bank-compliance-ai-aks` against remote state (`sthtbootpcin01`). This wiped the AKS cluster and VM node pools to reach $0.00 compute idle billing, while preserving all shared platform foundations (Bootstrap, Hub, Shared-Services APIM, and Serverless TaxBot).

### 73. Native Kubernetes cgroups & CFS Quotas vs Brittle CI/CD Bash Watchdog Scripts
* **Symptom:** Deployment workflows incorporated a 45-line bash watchdog in CI/CD that polled `kubectl top`, parsed ASCII metrics with `awk`, evaluated regex thresholds, and killed the pod (`kubectl scale --replicas=0`) if CPU exceeded 180m twice. On a single-node burstable dev cluster (`Standard_B2ms`), this crashed the pipeline whenever `metrics-server` restarted or experienced cold-start latency.
* **Root Cause:** Over-engineering application performance monitoring (APM) and self-healing into user-space CI/CD runner scripts instead of delegating to native Linux kernel cgroup controllers and Kubernetes container runtime primitives.
* **Resolution:** Replaced the CI/CD bash watchdog with declarative Kubernetes resource requests and limits:
  ```yaml
  resources:
    requests:
      cpu: "10m"
      memory: "64Mi"
    limits:
      cpu: "150m"
      memory: "200Mi"
  ```
  The Linux kernel Completely Fair Scheduler (CFS) smoothly throttles CPU bursts in milliseconds without killing the pod or causing service outages, while Kubelet enforces hard memory limits at the kernel level 24/7/365, eliminating brittle CI/CD monitoring code entirely.

### 74. Reusable Workflow Undeclared Input Rejection (`startup_failure` on `environment_name`)
* **Symptom:** GitHub Actions run fails instantly at startup with `status: completed`, `conclusion: startup_failure`, and 0 jobs created.
* **Root Cause:** A called reusable workflow (`reusable-serverless-workload-pipeline.yml`) passed `environment_name` to downstream template `app-deploy-func.yml`, but `app-deploy-func.yml` only defined `function_app_name`, `working_directory`, and `app_subscription_id`. GitHub Actions strictly validates and rejects any caller passing undeclared inputs across workflow boundaries.
* **Resolution:** Declare `environment_name` under `on.workflow_call.inputs` with a default in the target template (`app-deploy-func.yml`), allowing dynamic environment parameterization across environments (`tax-advisor-prod`).

### 75. Single-Node AKS System Addon CPU Request Math & Safe cgroups Sizing
* **Symptom:** Application pods or metrics-server pods enter `Pending` state with `0/1 nodes are available: 1 Insufficient cpu. preemption: 0/1 nodes are available: 1 Insufficient cpu`.
* **Root Cause:** Standard Azure managed system addons (Gatekeeper Admission Controller, Azure Monitor Container Insights AMA Logs, CoreDNS, KEDA operator, KEDA metrics API server) deploy dual replicas by default for multi-node high availability. On a single-node `Standard_B2ms` cluster (1900m allocatable CPU out of 2000m total), platform addons consume 1884m CPU requests (99% capacity). If custom application workloads request standard CPU values (e.g. 50m-100m), the Kubernetes scheduler rejects them or deadlocks with mutating webhooks.
* **Resolution:** Configure low-request, burstable cgroups for single-node workloads (`requests: {cpu: 10m, memory: 64Mi}`, `limits: {cpu: 150m, memory: 200Mi}`). Application pods consume less than 1% CPU requests total (13m across all services: 1m backend + 10m FastMCP + 1m LiteLLM + 1m Ingress), ensuring instant scheduling and zero starvation.

### 76. APIM Zero-Drift OpenAPI Health Route (`/healthz` vs `/health`)
* **Symptom:** CI/CD Canary verification or external health monitor returns `404 Resource Not Found` when probing `https://apim-.../bankc/health`.
* **Root Cause:** FastAPI route definition in the application's generated OpenAPI specification exposes `/healthz` for Kubernetes liveness/readiness, while the caller workflow passed `apim_gateway_url: '.../bankc/health'`.
* **Resolution:** Align the APIM health probe URL in caller workflows to match the generated OpenAPI specification route `/bankc/healthz`.

### 77. Cross-Subscription Terraform Remote State Backend RBAC (`Reader` on Storage Account)
* **Symptom:** Multi-root Terraform drift detection or CI/CD pipelines fail at `terraform init` with `403 AuthorizationFailed: The client with object id '...' does not have authorization to perform action 'Microsoft.Storage/storageAccounts/read' over scope '/subscriptions/.../storageAccounts/sthtbootpcin01'`.
* **Root Cause:** When Terraform initializes the AzureRM backend with `use_azuread_auth = true` under OIDC / ARM authentication, it queries the ARM control plane to discover the storage account properties and blob endpoint. If a workload deployment Service Principal (`APP_CLIENT_ID`) only has data-plane access (`Storage Blob Data Contributor` on the `tfstate` container) without the control-plane `Reader` role on the remote state storage account (`sthtbootpcin01`) in the Bootstrap subscription, `terraform init` fails immediately.
* **Resolution:** Assign the `Reader` role to the Service Principal on the remote state storage account scope:
  ```powershell
  az role assignment create `
    --role "Reader" `
    --assignee-object-id "9630f661-27e7-42f0-8377-5565ba7db7cd" `
    --assignee-principal-type "ServicePrincipal" `
    --scope "/subscriptions/7689ad81-71ba-481b-a17c-e1b6be61bab1/resourceGroups/rg-ht-boot-p-cin-01/providers/Microsoft.Storage/storageAccounts/sthtbootpcin01"
  ```
  Additionally, ensure drift detection workflows (`ops-drift-detection.yml`) echo failure logs via `::group::` and pin Terraform versions to match the central Golden Path standard (`1.15.8`).

### 78. APIM Catch-All Proxy (`/*`) vs Declarative OpenAPI Operation Collisions
* **Symptom:** Workload IaC pipelines (`workload-bank-compliance-aks.yml`) fail at `terraform apply` with `400 ValidationError: Operation with the same method and URL template already exists` (e.g. `compliance-redline-post`, `healthz-get`, `compliance-mcp-call-post`, `compliance-ingest-post`).
* **Root Cause:** Microservice CD pipelines (`app-bank-compliance.yml` stage `apim-resilience-sync`) dynamically import all FastAPI and FastMCP endpoints from `/openapi.json` into APIM (`az apim api import`). Declaring duplicate static operations in Terraform (`workloads/bank-compliance-ai-aks/apim.tf`) causes ARM operation collisions when Terraform attempts to manage operations with the same HTTP method and URL template that the OpenAPI sync already created.
* **Resolution:** In Terraform IaC, define only the universal wildcard catch-all route `"all-routes-proxy"` (`method = "*", url_template = "/*"`) pointing to the AKS internal backend. Leave granular microservice route specifications to the dynamic OpenAPI sync in the application release pipeline. This cleanly decouples infrastructure gateway provisioning from continuous microservice API contract iterations.

### 79. Suppressing Continuous False Drift from Cloud Control Plane Canonicalization (AKS Max Surge & APIM XML)
* **Symptom:** Drift detection scans flag perpetual drift on AKS clusters (`upgrade_settings { max_surge = "10%" -> null }`) and APIM policies (`module.apim_api.azapi_resource.policy: diff in whitespace/tabs`).
* **Root Cause:**
  1. Azure automatically injects `upgrade_settings { max_surge = "10%" }` on any VMSS-backed default node pool. If omitted from Terraform configuration, Terraform continuously plans to remove it (`-> null`), generating persistent drift alerts.
  2. Azure APIM canonicalizes XML policies using tab indentations (`\t`). When AzAPI compares the returned JSON payload with local heredoc XML formatted with spaces, Terraform detects a character mismatch on every execution.
* **Resolution:**
  1. Explicitly declare `upgrade_settings { max_surge = "10%" }` on `default_node_pool` in `modules/aks/main.tf` to align with the Azure ARM control plane default.
  2. Add `lifecycle { ignore_changes = [body.properties.value] }` to `azapi_resource.policy` in `modules/apim_api/main.tf` so formatting canonicalization by APIM does not trigger false drift alarms.

### 80. AKS Single-Node CPU Starvation (`Standard_B2ms` vs `Standard_D4als_v6`), APIM OpenAPI Drift & Langfuse OTel v4/v5 Alignment
* **Symptom:** (1) Single-node `Standard_B2ms` (`1900m` allocatable CPU) ran at ~`99%` CPU request reservation, leaving pods `Pending` during Helm rolling updates while `Standard_B4ms` (`STANDARDBASV2FAMILY`) quota request failed with `QuotaNotAvailableForResource`. (2) `terraform plan` reported continuous `azapi_resource` drift on `workloads/bank-compliance-ai-aks/apim.tf` after CI/CD OpenAPI sync. (3) Langfuse SDK v5 / OTel v4 spans lacked explicit duration latency, `cost_details`, and frontend user feedback wiring.
* **Root Cause:** (1) B-series quota had no regional expansion headroom in `centralindia`, whereas `Standard_D4als_v6` (`4 vCPU / 8 GiB`, `$0.104/hr`) was quota-approved with `3860m` allocatable CPU. (2) `apim.tf` declared stub operations while `aks-helm-deploy.yml` imported the full OpenAPI spec (`az apim api import`). (3) Langfuse v4/v5 uses `start_as_current_span()` + `update_current_generation(usage_details=..., cost_details=...)` and `create_score()` via `POST /compliance/feedback`.
* **Resolution:**
  1. Upgraded `aks_vm_size` in `workloads/bank-compliance-ai-aks/prod.tfvars` to `"Standard_D4als_v6"` (`3860m` allocatable CPU, `55%` reserved, `0` Pending pods) and enforced Rule #11 (`variables.tf` schema-only). Retain dormant scale-to-zero `k8s/inference/` manifests (`0/0` replicas, `$0` cost) for Phase A3 / LoRA workflows.
  2. Aligned `workloads/bank-compliance-ai-aks/apim.tf` (`display_name = "BankCompliance AI API"`, `operations = {}`) so CI/CD OpenAPI import owns route operations with `0` Terraform resource drift.
  3. Updated telemetry to OTel v4 / Langfuse v5 spans with `cost_details`, latency attributes, and frontend `ThumbsUp`/`ThumbsDown` buttons in `ChatWindow.jsx` wired to `POST /compliance/feedback`.

### 81. Missing Langfuse `trace_id` & 👍/👎 Feedback on Semantic Cache Hits + Observability Simplification
* **Symptom:** Repeating a compliance query (such as clicking `"Can a bank store transaction data in a public overseas cloud?"`) hit the semantic vector cache (`cached=True`) and returned `trace_id=None` and `suggested_queries=[]`, causing `ChatWindow.jsx` to hide the 👍/👎 feedback bar and Langfuse Cloud to miss cache-hit traces. Meanwhile, unused App Insights (`appi-ht-bankc-p-cin-01`) and self-hosted Prometheus/Grafana overlays added unnecessary boilerplate on a single-node AKS cluster.
* **Root Cause:** `store_semantic_cache()` / `lookup_semantic_cache()` did not retain `trace_id` or `suggested_queries`, and `routes.py` did not open a lightweight Langfuse OTel trace on semantic cache hits. On the frontend, `ChatWindow.jsx` gated feedback rendering on `m.trace_id`.
* **Resolution:**
  1. Updated `semantic_cache.py` and `routes.py` (`_emit_cache_hit_trace`) so both live and cached responses emit a Langfuse OTel v4/v5 trace (`cache_hit` score + non-null `trace_id`) and preserve `suggested_queries`.
  2. Updated `ChatWindow.jsx` to display a subtle `Langfuse OTel` trace pill on traced answers and always render the 👍/👎 feedback bar below `VERIFIED REGULATORY SOURCES` on all assistant determinations (`idx > 0`).
  3. Standardized BankCompliance observability cleanly on two layers (**Langfuse Cloud US** for LLM OTel traces + **Azure Container Insights `law-ht-ss-p-cin-01`** for AKS infra logs) by declaratively removing unused `module "bank_compliance_appi"`, `prometheus-fastapi-instrumentator`, `azure-monitor-opentelemetry`, `prometheus.io/*` annotations, and `allow-monitoring.yaml`.

### 82. Qdrant Missing from Helm Release, CSI StorageClass Azure Policy Block & APIM Consumption Constraints
* **Symptom:** `qdrant` StatefulSet was absent in AKS (`ConnectError` inside `bankc-backend` causing silent keyword-only fallback), `upsert_clauses_to_qdrant()` inserted placeholder zero-vectors (`[0.0] * 1536`), and provisioning PVC with default `managed-csi` failed with `403 RequestDisallowedByPolicy` (`RequireEnvironmentTag` / `RequireManagedByTag` on dynamically created Azure Managed Disks). Separately, APIM Consumption tier (`Consumption_0`) rejects stateful `llm-token-limit` / `llm-emit-token-metric` policies (which require `Basic v2+`).
* **Root Cause:** Qdrant was left outside `app/bank-compliance/chart/templates/`, `qdrant_service.py` was unattached to real embeddings, `semantic_cache.py` lived only in RAM, and `managed-csi` does not pass required governance tags to `disk.csi.azure.com`.
* **Resolution:**
  1. Added `chart/templates/qdrant-storageclass.yaml` (`managed-csi-tagged` with `tags: "Environment=p,ManagedBy=Terraform,Project=ht,Workload=bankc,Company=HappyTechies"`) and `chart/templates/qdrant.yaml` (`qdrant/qdrant:v1.12.1`, `4Gi` PVC), and allowed `bankc-mcp-server` Qdrant egress in `allow-backend-to-qdrant.yaml`.
  2. Upgraded `qdrant_service.py` to Gemini `gemini-embedding-001` (`768-dim`) dense + `SparseVector` BM25/TF Named Vectors with `Fusion.RRF`, and backed `semantic_cache.py` with persistent Qdrant collection `semantic_cache_entries`.
  3. Upgraded `modules/apim_api` with Consumption-safe `<rate-limit>` + `X-AI-Gateway` headers plus opt-in `enable_llm_token_policies = false` toggle for `Basic v2+`, and migrated `bankc-mcp-server` to authenticated **Streamable HTTP** (`/mcp`, `StaticTokenVerifier`).

### 83. TaxBot Passwordless Search RBAC (`apiKeyOnly` 403), AVM `0.25.1` Churn, Raw PII Persistence & APIM Policy Drift
* **Symptom:** (1) `srch-ht-taxb-p-cin-01` defaulted to `authOptions: { apiKeyOnly: {} }`, causing `DefaultAzureCredential()` passwordless RAG queries from `func-ht-taxb-p-cin-01` and local/CI `index_tax_docs.py` runs to fail silently. (2) Unpinned `avm-res-web-site` (`~> 0.24`) pulled `0.25.1`, which combined with `data.azurerm_linux_function_app.taxb_func` threatened telemetry/RBAC replacement churn risking out-of-band Function App settings (`GROQ_API_KEY`, `FOUNDRY_*`). (3) `/chat` persisted `raw_message` instead of redacted `message` in Cosmos DB, `/analyse-salary` and `/analyse-ctc` lacked `_guard_and_redact`, and `index_tax_docs.py` failed on Windows with `shell=True` + missing active subscription.
* **Root Cause:** Azure AI Search does not accept Entra ID Bearer tokens unless `aadOrApiKey` (`authentication_failure_mode = "http403"`) is configured alongside `Search Index Data Reader`/`Contributor` RBAC; `avm-res-web-site` `0.25.1` introduced interface/telemetry diffs; and `modules/apim_api` `lifecycle { ignore_changes = [body.properties.value] }` ignores policy edits until targeted `-replace`.
* **Resolution:**
  1. Added `local_authentication_enabled` + `authentication_failure_mode = "http403"` to `modules/search_service` (`workloads/tax-advisor/data_ai.tf`) and granted `var.app_prod_sp_object_id` Search Contributor roles (`security_rbac.tf`), then updated `index_tax_docs.py` to try `DefaultAzureCredential` -> `az account get-access-token` (`shutil.which("az")`, `shell=False`) -> `admin-key show`.
  2. Pinned `modules/function_app/main.tf` to `version = "= 0.24.1"` and switched RBAC/APIM/Foundry references in `workloads/tax-advisor/` to `module.function_app.principal_id` (eliminating `0` destroys and preserving live App Settings).
  3. Updated `function_app.py` to persist PII-redacted text in Cosmos DB, guard `/analyse-salary` & `/analyse-ctc`, return structured `citations` + `trace_id`, support native OpenAI `TAX_CALCULATOR_TOOL` calling, and emit guarded OTel `gen_ai.*` spans to Application Insights; synced live APIM policy (`rate-limit`, explicit CORS origins, `X-AI-Gateway`) cleanly via `-replace=module.taxb_apim_api.azapi_resource.policy`.

### 84. OTel Trace Cascade Discovery: Foundry Key `401`, `AgentsOperations` `get_agent`, & Groq `404`
* **Symptom:** Production `/chat` responses succeeded (`200 OK` via Managed Identity Azure OpenAI `gpt-5.4-nano`), yet Application Insights OTel dependency traces (`operation_Id`) revealed ~1s of silent failover hops (`Foundry Agent Service AttributeError: get_agent`, `Gemini 400`, `Foundry OpenAI 401`, and `Groq 404 model_not_found`).
* **Root Cause:** (1) `azure-ai-projects` client mismatch / zero pre-deployed assistants inside `proj-taxbot-foundry-01`. (2) `get_foundry_openai_client()` checked static `FOUNDRY_API_KEY` (stale) before `DefaultAzureCredential()` Managed Identity RBAC, and `invoke_foundry_agent()` tried `invoke_gemini()` (`GEMINI_API_KEY` invalid) before Foundry Direct `gpt-5.4-mini`. (3) Function App setting `GROQ_MODEL` was `llama-3.3-70b-versatile`, which is absent from the active Groq project's accessible model list (`openai/gpt-oss-120b` is active).
* **Resolution:** Updated `get_foundry_openai_client()` in `function_app.py` to prefer passwordless Entra ID `DefaultAzureCredential` (`cognitiveservices.azure.com`) first with key fallback, ordered Foundry Direct (`gpt-5.4-mini`) ahead of multi-cloud Gemini fallback, guarded `hasattr(agents_ops, "get_agent")`, and updated live `GROQ_MODEL` on `func-ht-taxb-p-cin-01` to `openai/gpt-oss-120b`.

### 85. Idle Azure Databricks Managed NAT Gateway & Unmanaged Azure ML P10/ACR Cost Leak (`Apps-prod`)
* **Symptom:** `Apps-prod` Cost Analysis (Dec 2026) hit `INR 3,493.04` despite stopped AKS and zero running Databricks clusters: `ml-ai300-worspace` (`P10 LRS Disk`, `INR 1,680.99`), `ml-ai300` Basic ACR (`INR 434.05`), Databricks managed `nat-gateway` (`INR 998.39` with only `INR 0.06` data processed), and `nat-gw-public-ip` (`INR 110.93`) accounted for **92.3%** (`INR 3,224.36`) of the bill.
* **Root Cause:**
  1. `workloads/data-platform/prod.tfvars` assumed Databricks Premium was `$0/mo` idle with zero clusters (`enable_databricks = true`), overlooking the workspace's managed RG (`rg-ht-datp-p-cin-01-dbw-managed`) where Azure Databricks automatically provisions a **Standard NAT Gateway + Static Public IP** billed 24/7.
  2. Out-of-band study RG `ml-ai300` (outside Terraform) left behind a 128 GiB `P10` Premium SSD disk and auto-created Basic Container Registry; stopping a VM/compute instance does not stop disk or ACR billing.
* **Resolution:**
  1. Declaratively set `enable_databricks = false` in `workloads/data-platform/prod.tfvars` (Rule #10 — never manually delete the managed RG) so Terraform cleanly destroys the workspace, `nat-gateway`, and `nat-gw-public-ip` while keeping ADLS Gen2 and ADF intact.
  2. Removed hardcoded `workspace.host` from `workloads/data-platform/databricks.yml` and updated `.github/workflows/app-data-platform.yml` to skip DABs deploy cleanly when no workspace exists and resolve `DATABRICKS_HOST` dynamically via built-in `az resource list`/`show` upon re-enable.
  3. Unmanaged `ml-ai300` resources (workspace/compute OS `P10` disk + ACR) must be deleted together (confirming nothing needed remains) — deleting only a stopped VM leaves disk/ACR charges running.

### 86. `Warned` (`ReadOnlyDisabledSubscription`) Subscription Blocks Terraform State Locks as `403 AuthorizationPermissionMismatch`
* **Symptom:** Both GitHub Actions (`app-prod` OIDC) and local CLI (`Owner` + `Data Plane Owner`) succeeded on `GET`/`HEAD` of `workloads/data-platform/prod.tfstate` yet failed on `PUT ...?comp=lease` with `403 AuthorizationPermissionMismatch` (`blob metadata "terraformlockid" was empty`).
* **Root Cause:** The **`bootstrap`** (`7689ad81-...`), `Shared-services`, and `Hub-prod` subscriptions had flipped to **`Warned`** (read-only) due to billing, while cached `az account list` still displayed `Enabled`. Attempting RBAC changes returned `ReadOnlyDisabledSubscription`. After payment cleared and `bootstrap` returned to `Enabled`, state locking immediately worked — and interactive CLI delete hit Azure's mandatory MFA policy (`401 MFAforAzure`).
* **Resolution:**
  1. Always verify live subscription state via ARM (`az rest --method get --url https://management.azure.com/subscriptions/<id>?api-version=2022-12-01`) when `PUT ?comp=lease` fails for identities that already hold `Storage Blob Data Contributor`.
  2. Settle any overdue invoice in Cost Management + Billing until `bootstrap` returns to `Enabled`.
  3. Trigger the declarative **GitHub Actions** workflow (`Workload - Data Platform IaC` using `app-prod` Service Principal OIDC WIF, which does not require interactive user MFA) to execute the locked Terraform destroy of `dbw-ht-datp-p-cin-01`.


### 87. Governance `Terraform Apply` Drift on Unmanaged `Subscription 1` Under `mg-ht-platform` (+ Torn-Down `app-bank-compliance.yml` Trigger)
* **Symptom:** Commit `542f456` triggered two failures on `develop`:
  1. `Platform - Governance & Policy-as-Code` (run `52757065098`): Checkov and `Terraform Plan` passed, `governance/prod.tfstate` refreshed, yet `Terraform Apply` exited with code 1.
  2. `App - BankCompliance AI CI/CD` (run `52757065178`): failed on `Deploy to Azure Static Web App` (empty `bankc-swa-deployment-token`) and `Set AKS Context` (`az` exit code 3).
* **Root Cause:**
  1. `Subscription 1` (`96d4caf8-415b-4b2c-bdb1-b2d53b64a727`, `PayAsYouGo_2014-09-01`, `Enabled`) sits inside `mg-ht-platform` but was missing from `azurerm_management_group.platform.subscription_ids` in `platform/governance/main.tf`. Terraform planned `0 to add, 1 to change, 0 to destroy` (detaching `Subscription 1`), and `bootstrap` SP (`f3a1b19b-11b8-4e13-8499-7f83ea39547a`) has no RBAC on `Subscription 1` (only `alphaganesh101_outlook.com#EXT#` holds `Owner`).
  2. Editing a comment in `app/bank-compliance/chart/templates/qdrant.yaml` triggered `app-bank-compliance.yml`, while BankCompliance infra (`rg-ht-bankc-p-cin-01`, AKS, SWA, APIM API) is already destroyed (`workloads/bank-compliance-ai-aks/prod.tfstate` is 457 bytes / empty).
* **Resolution:**
  1. Added `96d4caf8-415b-4b2c-bdb1-b2d53b64a727` (`Subscription 1`) to `azurerm_management_group.platform.subscription_ids` in `platform/governance/main.tf` so Terraform matches live Azure state (`No changes.`) without detaching `Subscription 1`.
  2. Verified `Apps-prod` has **0** BankCompliance resources, **0** `bankc` Key Vault secrets, **0** `bankc` APIM APIs, and **0** NAT Gateways / Public IPs / ACRs / AKS clusters / LBs / managed disks. Avoid editing `app/bank-compliance/**` while infra is destroyed (or guard the workflow with a preflight RG check).
  3. Verified `rg-ht-datp-p-cin-01-dbw-managed` retains only `dbstorageekg74g34fvtva` (`Standard_ZRS`, ~0 bytes used) and `unity-catalog-access-connector` (no NAT GW or Public IP), and `rg-ht-datp-p-cin-01` uses ~96 KB ADLS Gen2 + weekly 4 KB ADF trigger (~`< INR 2/mo` idle).
