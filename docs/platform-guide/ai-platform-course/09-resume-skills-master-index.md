# Resume Skills Master Index & Official Docs Verification Hub

> **Every single skill on your resume (`GANESAN KASI — Senior Azure Cloud & AI Platform Engineer`)** mapped to:
> **What it is → Your real repo / interview hook → Priority (`🔥 Core` / `🟡 Supporting` / `⚠️ Know Boundary`) → Where to study inside this portal → Official Documentation Link (to verify live facts!).**
>
> **Navigation:** [← Module 08](08-senior-staff-interview-mastery.md) · [Course Hub](README.md) · [5-Min Cheat Sheet](../15-azure-ai-platform-engineering-visual-guide.md)

> [!TIP]
> **How to Use This Before Every Interview (10-Minute Scan!):**
> 1. Read the Job Description (JD) and highlight matching rows below.
> 2. Open **only** the `🔥 Core` + JD-matched rows — **ignore `⚠️ Know Boundary` internals** so you don't burn out!
> 3. Click the **Official Doc link** to verify latest pricing, limits, or preview status before your interview.

---

## 1. GenAIOps & Agentic AI

| Skill (on Resume) | Priority | What It Is (1-Line Plain English) | Your Real Hook / Interview Angle | Portal Module | Official Docs |
| :--- | :---: | :--- | :--- | :---: | :--- |
| **Azure AI Foundry** | 🔥 Core | Unified Azure platform for models, projects, agents, evals & tracing | TaxBot `proj-taxbot-foundry-01`, Pay-Go/PTU & Regional vs Global | [Mod 03](03-foundry-and-ai-gateway.md) | [Microsoft Foundry Docs](https://learn.microsoft.com/en-us/azure/ai-foundry/concepts/architecture) |
| **Azure OpenAI** | 🔥 Core | Enterprise-hosted OpenAI models w/ Entra RBAC, Private Link & SLA | `gpt-5.4-nano` failover target via Managed Identity | [Mod 03](03-foundry-and-ai-gateway.md) | [Deployment Types](https://learn.microsoft.com/en-us/azure/ai-foundry/openai/how-to/deployment-types) |
| **Azure AI Search** | 🔥 Core | Managed PaaS hybrid (keyword + vector + semantic) search index | TaxBot `srch-ht-taxb-p-cin-01` w/ `aadOrApiKey` (`http403`) RBAC | [Mod 04](04-compute-and-agentic-rag.md) | [Hybrid Search & RRF](https://learn.microsoft.com/en-us/azure/search/hybrid-search-ranking) |
| **LangGraph** | 🔥 Core | Stateful graph framework for cyclical multi-agent workflows | 4-agent Supervisor → Retriever → Auditor → Synthesizer w/ `recursion_limit` | [Mod 04](04-compute-and-agentic-rag.md) | [LangGraph Docs](https://langchain-ai.github.io/langgraph/) |
| **LangChain** | 🟡 Supporting | Ecosystem for LLM prompts, chains, loaders, integrations | Foundation layer behind RAG pipelines & tool wrappers | [Mod 04](04-compute-and-agentic-rag.md) | [LangChain Docs](https://python.langchain.com/docs/) |
| **Hybrid RAG (RRF)** | 🔥 Core | Combines dense semantic vectors + BM25 sparse keywords via RRF | `768-dim` Gemini embeddings + BM25 fused for exact tax/RBI codes | [Mod 04](04-compute-and-agentic-rag.md) | [Azure AI Search RRF](https://learn.microsoft.com/en-us/azure/search/hybrid-search-ranking) |
| **Qdrant** | 🔥 Core | Open-source vector DB supporting dense + sparse Named Vectors | AKS StatefulSet (`4Gi` `managed-csi-tagged` PVC) + L2 semantic cache | [Mod 04](04-compute-and-agentic-rag.md) | [Qdrant Docs](https://qdrant.tech/documentation/) |
| **Semantic Caching** | 🔥 Core | Caches answers by embedding similarity (`>= 0.90` cosine) | L1 RAM + L2 Qdrant cache (`$0.00` repeat hits, emits `trace_id`) | [Mod 04](04-compute-and-agentic-rag.md) | [APIM Semantic Cache](https://learn.microsoft.com/en-us/azure/api-management/llm-semantic-cache-lookup-policy) |
| **LiteLLM** | 🔥 Core | OSS proxy unifying 100+ LLMs behind 1 OpenAI-compatible API | Pinned tag, `least-busy` routing, Gemini → OpenAI `429` failover | [Mod 03](03-foundry-and-ai-gateway.md) | [LiteLLM Docs](https://docs.litellm.ai/docs/) |
| **FastMCP (MCP)** | 🔥 Core | Open protocol ("USB-C for AI") exposing tools to agents | Authenticated Streamable HTTP `/mcp` w/ `rbi:read` scoped token | [Mod 04](04-compute-and-agentic-rag.md) | [MCP Spec](https://modelcontextprotocol.io/) |
| **Versioned Prompts** | 🔥 Core | System prompts stored & tagged in Git (never live UI edits) | Externalized `.txt` prompts + `prompt_version` on Langfuse spans | [Mod 05](05-governance-and-cicd.md) | [Prompt Engineering](https://learn.microsoft.com/en-us/azure/ai-foundry/openai/concepts/prompt-engineering) |
| **Evals-as-Code (Ragas)** | 🔥 Core | Automated Faithfulness / Relevance / Recall checks in CI/CD | Golden Dataset + `--max-cost 0.05` hard budget gate | [Mod 06](06-llmops-evals-and-observability.md) | [Ragas Docs](https://docs.ragas.io/) |
| **PyRIT** | 🟡 Supporting | Microsoft OSS automated AI red-teaming framework | Tests jailbreaks, prompt injection, and PII extraction | [Mod 06](06-llmops-evals-and-observability.md) | [Microsoft PyRIT](https://github.com/Azure/PyRIT) |
| **Azure AI Content Safety** | 🔥 Core | API filtering harmful text + Prompt Shields against injections | Input/output guardrails + PII protection in TaxBot & BankCompliance | [Mod 02](02-identity-networking-and-ai-security.md) | [Content Safety Docs](https://learn.microsoft.com/en-us/azure/ai-services/content-safety/concepts/jailbreak-detection) |
| **Azure ML** | ⚠️ Know Boundary | Classic ML training clusters, pipelines, feature stores & endpoints | Know **Azure ML vs. Microsoft Foundry** (Mod 08 Q31) + `AI-300` | [Mod 08](08-senior-staff-interview-mastery.md) | [Azure ML Docs](https://learn.microsoft.com/en-us/azure/machine-learning/) |

---

## 2. Kubernetes & Platform Delivery

| Skill (on Resume) | Priority | What It Is | Your Real Hook / Interview Angle | Portal Module | Official Docs |
| :--- | :---: | :--- | :--- | :---: | :--- |
| **Azure Kubernetes Service (AKS)** | 🔥 Core | Managed Kubernetes control plane on Azure | Free tier, `Standard_D4als_v6`, Workload Identity, `max_surge = "10%"`, stop for `$0` idle | [Mod 04](04-compute-and-agentic-rag.md) | [AKS Docs](https://learn.microsoft.com/en-us/azure/aks/) |
| **Python** | 🔥 Core | Primary backend, RAG, eval & automation language | FastAPI, Azure Functions, Medallion & MLflow scripts | [Mod 04](04-compute-and-agentic-rag.md) | [Python Docs](https://docs.python.org/3/) |
| **FastAPI** | 🔥 Core | High-speed async Python REST framework w/ auto OpenAPI | BankCompliance backend generating `/openapi.json` synced to APIM | [Mod 03](03-foundry-and-ai-gateway.md) | [FastAPI Docs](https://fastapi.tiangolo.com/) |
| **Helm 3** | 🔥 Core | Kubernetes package manager / templating engine | Unified charts for backend, Qdrant, LiteLLM, MCP & StorageClass | [Mod 04](04-compute-and-agentic-rag.md) | [Helm Docs](https://helm.sh/docs/) |
| **Docker** | 🔥 Core | Container packaging & runtime standard | Multi-stage Dockerfiles, pinned images, Trivy scanned | [Mod 04](04-compute-and-agentic-rag.md) | [Docker Docs](https://docs.docker.com/) |
| **Azure Container Registry (ACR)** | 🔥 Core | Private managed Docker image registry in Azure | Pull via `AcrPull` RBAC; note idle Basic ACR bills daily (`₹434/mo`!) | [Mod 07](07-finops-load-testing-and-reliability.md) | [ACR Docs](https://learn.microsoft.com/en-us/azure/container-registry/) |
| **KEDA** | 🔥 Core | Kubernetes Event-driven Autoscaler (scales to 0!) | Scale idle AI services down to zero replicas cleanly | [Mod 04](04-compute-and-agentic-rag.md) | [KEDA Docs](https://keda.sh/docs/) |
| **Azure Functions** | 🔥 Core | Serverless event-driven compute (`$0` idle) | TaxBot Python backend (`func-ht-taxb-p-cin-01`) + staging slots | [Mod 04](04-compute-and-agentic-rag.md) | [Functions Docs](https://learn.microsoft.com/en-us/azure/azure-functions/) |
| **Azure Static Web Apps (SWA)** | 🟡 Supporting | Managed global CDN hosting for React SPAs | `www.mytaxbot.site` & `bank.mytaxbot.site` (`staticwebapp.config.json`) | [Mod 05](05-governance-and-cicd.md) | [SWA Docs](https://learn.microsoft.com/en-us/azure/static-web-apps/) |
| **ArgoCD** *(Page 2)* | 🟡 Supporting | Declarative GitOps continuous delivery for Kubernetes | Syncs manifests/Helm from Git automatically (drift self-heal) | [Mod 05](05-governance-and-cicd.md) | [ArgoCD Docs](https://argo-cd.readthedocs.io/) |

---

## 3. Infrastructure as Code (IaC) & CI/CD

| Skill (on Resume) | Priority | What It Is | Your Real Hook / Interview Angle | Portal Module | Official Docs |
| :--- | :---: | :--- | :--- | :---: | :--- |
| **Terraform (CAF Landing Zones)** | 🔥 Core | Multi-cloud declarative IaC managing state in remote blobs | 7 independent roots, `use_azuread_auth = true`, `AzAPI`, `moved`, daily drift | [Mod 01](01-landing-zone-and-iac.md) | [Terraform AzureRM](https://registry.terraform.io/providers/hashicorp/azurerm/latest/docs) |
| **AzAPI Provider** | 🔥 Core | Raw ARM REST provider inside Terraform for Day-0 AI features | APIM XML policies + `ignore_changes` for tab canonicalization | [Mod 01](01-landing-zone-and-iac.md) | [AzAPI Docs](https://learn.microsoft.com/en-us/azure/developer/terraform/overview-azapi-provider) |
| **Bicep** | 🟡 Supporting | Azure-native declarative IaC language (compiles to ARM JSON) | TCS Foundry / Private Endpoint templates (no state file) | [Mod 01](01-landing-zone-and-iac.md) | [Bicep Docs](https://learn.microsoft.com/en-us/azure/azure-resource-manager/bicep/) |
| **GitHub Actions** | 🔥 Core | Cloud-native CI/CD automation platform | 13-job Golden Path reusable workflows (`RepoCodeGanesh/.github`) | [Mod 05](05-governance-and-cicd.md) | [GitHub Actions Docs](https://docs.github.com/en/actions) |
| **Azure DevOps (ADO)** | 🔥 Core | Enterprise CI/CD pipelines, repos, boards & approvals | Dual YAML pipelines + Environment approval gates | [Mod 05](05-governance-and-cicd.md) | [Azure Pipelines Docs](https://learn.microsoft.com/en-us/azure/devops/pipelines/) |
| **OpenAPI Sync** | 🔥 Core | Imports `/openapi.json` into APIM automatically in CI/CD | Decouples Terraform (`/*` catch-all) from live API routes (#78/#80) | [Mod 03](03-foundry-and-ai-gateway.md) | [APIM OpenAPI Import](https://learn.microsoft.com/en-us/azure/api-management/import-api-from-oas) |

---

## 4. Security, DevSecOps & Governance

| Skill (on Resume) | Priority | What It Is | Your Real Hook / Interview Angle | Portal Module | Official Docs |
| :--- | :---: | :--- | :--- | :---: | :--- |
| **Entra ID WIF (OIDC)** | 🔥 Core | Secret-less federated auth for CI/CD & AKS pods | Zero client secrets across all 4 subscriptions + FIC scoping | [Mod 02](02-identity-networking-and-ai-security.md) | [Entra WIF Docs](https://learn.microsoft.com/en-us/entra/workload-id/workload-identity-federation) |
| **Managed Identities (MI)** | 🔥 Core | Auto-rotated Azure identities attached to resources | System MI (ADF) + User-Assigned MI (AKS Workload Identity) | [Mod 02](02-identity-networking-and-ai-security.md) | [Managed Identity Docs](https://learn.microsoft.com/en-us/entra/identity/managed-identities-azure-resources/overview) |
| **Azure Policy-as-Code** | 🔥 Core | Automated ARM rules (`audit`/`deny`/`modify`/`DINE`) | Tags, allowed SKUs, managed disk policy catch (`managed-csi-tagged`) | [Mod 05](05-governance-and-cicd.md) | [Azure Policy Docs](https://learn.microsoft.com/en-us/azure/governance/policy/concepts/effects) |
| **Azure Arc** | 🟡 Supporting | Extends Azure governance/policy to hybrid/on-prem servers | TCS hybrid server onboarding | [Mod 05](05-governance-and-cicd.md) | [Azure Arc Docs](https://learn.microsoft.com/en-us/azure/azure-arc/overview) |
| **Key Vault** | 🔥 Core | Secure store for secrets, keys & certificates (+ CMK) | Shared `kv-ht-ss-p-cin-01`, RBAC model, `AuditEvent` logs to LAW | [Mod 02](02-identity-networking-and-ai-security.md) | [Key Vault Docs](https://learn.microsoft.com/en-us/azure/key-vault/general/overview) |
| **Private Endpoints & DNS** | 🔥 Core | Private `10.x.x.x` NIC for PaaS + `privatelink.*` DNS zones | Full packet flow (Hub DNS link → backbone → zero public IP) | [Mod 02](02-identity-networking-and-ai-security.md) | [Private Link DNS](https://learn.microsoft.com/en-us/azure/private-link/private-endpoint-dns) |
| **APIM AI Gateway** | 🔥 Core | Central API/LLM proxy for rate/token caps & routing | `Consumption_0` vs `Basic v2+` (`llm-token-limit`, `429`/`403`) | [Mod 03](03-foundry-and-ai-gateway.md) | [APIM `llm-token-limit`](https://learn.microsoft.com/en-us/azure/api-management/llm-token-limit-policy) |
| **App Gateway (WAF v2)** | 🔥 Core | L7 edge load balancer + OWASP web exploit firewall | Sits *in front* of APIM (SQLi/XSS/TLS edge defense) | [Mod 02](02-identity-networking-and-ai-security.md) | [App Gateway WAF Docs](https://learn.microsoft.com/en-us/azure/web-application-firewall/ag/ag-overview) |
| **Azure Firewall** | 🔥 Core | Stateful L4/L7 cloud firewall for FQDN egress control | Hub `AzureFirewallSubnet` reserved `$0` idle; UDR `0.0.0.0/0` in prod | [Mod 02](02-identity-networking-and-ai-security.md) | [Azure Firewall Docs](https://learn.microsoft.com/en-us/azure/firewall/overview) |
| **Hub-Spoke VNet** | 🔥 Core | Central connectivity Hub peered to isolated workload Spokes | `10.0.0.0/16` Hub + `10.41`/`10.42` Spokes | [Mod 01](01-landing-zone-and-iac.md) | [Hub-Spoke Architecture](https://learn.microsoft.com/en-us/azure/architecture/networking/architecture/hub-spoke) |
| **Defender for Cloud** | 🟡 Supporting | CSPM posture score & cloud security recommendations | Free CSPM tier active across landing zone | [Mod 02](02-identity-networking-and-ai-security.md) | [Defender Docs](https://learn.microsoft.com/en-us/azure/defender-for-cloud/defender-for-cloud-introduction) |
| **Checkov** | 🔥 Core | IaC static security scanner (Terraform/Bicep/K8s) | `.checkov.yaml` + documented `#checkov:skip` exceptions | [Mod 05](05-governance-and-cicd.md) | [Checkov Docs](https://www.checkov.io/) |
| **Trivy** | 🔥 Core | Container image & dependency vulnerability (CVE) scanner | CI gate before pushing images to ACR | [Mod 05](05-governance-and-cicd.md) | [Trivy Docs](https://trivy.dev/) |
| **Bandit / SonarCloud** *(Page 2)* | 🟡 Supporting | Python SAST (`Bandit`) + code quality/hotspots (`SonarCloud`) | Catches `shell=True`, hardcoded secrets & code smells | [Mod 05](05-governance-and-cicd.md) | [Bandit](https://bandit.readthedocs.io/) · [SonarCloud](https://docs.sonarsource.com/sonarcloud/) |
| **Veracode** | 🟡 Supporting | Enterprise SAST/SCA application security platform | BNY Mellon release quality gate | [Mod 05](05-governance-and-cicd.md) | [Veracode Docs](https://docs.veracode.com/) |
| **Azure Migrate** *(TCS)* | ⚠️ Know Boundary | Discovery, assessment & wave migration of on-prem VMs | Classic infra experience — know discovery → rightsize → cutover | — | [Azure Migrate Docs](https://learn.microsoft.com/en-us/azure/migrate/) |

---

## 5. Observability & Data Platforms *(Know the Boundary!)*

| Skill (on Resume) | Priority | What It Is | Your Real Hook / Interview Angle | Portal Module | Official Docs |
| :--- | :---: | :--- | :--- | :---: | :--- |
| **OpenTelemetry (OTel)** | 🔥 Core | Vendor-neutral tracing/metrics/logs standard (`gen_ai.*`) | Found 4 silent failover hops behind `200 OK` (#84) | [Mod 06](06-llmops-evals-and-observability.md) | [OTel GenAI SemConv](https://opentelemetry.io/docs/specs/semconv/gen-ai/) |
| **Langfuse** | 🔥 Core | OSS LLM observability: waterfalls, token cost, evals & feedback | OTel v4/v5 traces + cache-hit `trace_id` + UI 👍/👎 scores | [Mod 06](06-llmops-evals-and-observability.md) | [Langfuse Docs](https://langfuse.com/docs) |
| **Azure Monitor** | 🔥 Core | Central Azure metrics, alerts, diagnostic settings & Container Insights | Platform-wide alerting + budget alerts | [Mod 06](06-llmops-evals-and-observability.md) | [Azure Monitor Docs](https://learn.microsoft.com/en-us/azure/azure-monitor/overview) |
| **Log Analytics (LAW)** | 🔥 Core | Central KQL log store across subscriptions | `law-ht-ss-p-cin-01` collecting ADF, ADLS, KV & AKS logs | [Mod 06](06-llmops-evals-and-observability.md) | [KQL Overview](https://learn.microsoft.com/en-us/kusto/query/) |
| **Application Insights** | 🔥 Core | APM distributed tracing (`operation_Id` waterfalls) | TaxBot dependency latency & silent error discovery | [Mod 06](06-llmops-evals-and-observability.md) | [App Insights Docs](https://learn.microsoft.com/en-us/azure/azure-monitor/app/app-insights-overview) |
| **MLflow** | 🟡 Supporting | OSS ML experiment tracking, metrics & model registry | Classic MLOps (`app/data-platform/train_classic_ml.py`) + PSI drift | [Mod 08](08-senior-staff-interview-mastery.md) | [MLflow Docs](https://mlflow.org/docs/latest/) |
| **ADLS Gen2** | 🟡 Supporting | Azure Blob + Hierarchical Namespace (`HNS`) for Medallion lakes | `sthtdatppcin01`, `shared_access_key_enabled = false`, Cool @ 30d | [Mod 01](01-landing-zone-and-iac.md) | [ADLS Gen2 Docs](https://learn.microsoft.com/en-us/azure/storage/blobs/data-lake-storage-introduction) |
| **Azure Data Factory (ADF)** | 🟡 Supporting | Serverless ETL/ingestion orchestration service | `adf-ht-datp-p-cin-01`, System MI, `ls_kv_shared`, retry/backoff | [Mod 04](04-compute-and-agentic-rag.md) | [ADF Docs](https://learn.microsoft.com/en-us/azure/data-factory/) |
| **Databricks (Delta, DABs)** | ⚠️ Optional Track | Unified Spark/Lakehouse platform (Unity Catalog, Asset Bundles) | Dedicated tab **`[D]`** in this portal! Remember SCC/NAT GW (#85) | [Databricks Guide](../14-azure-databricks-platform-architect-guide.md) | [Databricks SCC Docs](https://learn.microsoft.com/en-us/azure/databricks/security/secure-cluster-connectivity) |
| **Microsoft Fabric (OneLake, T-SQL)** | ⚠️ Know Boundary | SaaS analytics platform w/ zero-copy OneLake shortcuts | Focus on **OneLake shortcuts + workspace RBAC**, skip deep DAX! | [Databricks Guide](../14-azure-databricks-platform-architect-guide.md) | [Fabric OneLake Docs](https://learn.microsoft.com/en-us/fabric/onelake/onelake-overview) |
| **Power BI** | ⚠️ Know Boundary | BI visualization & semantic modeling tool | State clearly: *"We publish curated Gold datasets for BI teams"* | — | [Power BI Docs](https://learn.microsoft.com/en-us/power-bi/) |
| **SQL / T-SQL** | 🟡 Supporting | Relational query language for Gold checks & analytics | Basic joins, aggregations, window checks (`fabric_analytics_queries.sql`) | — | [T-SQL Reference](https://learn.microsoft.com/en-us/sql/t-sql/language-reference) |
| **Cosmos DB** | 🔥 Core | Globally distributed serverless NoSQL DB | TaxBot session state (persists **DPDP-redacted** chat history only!) | [Mod 02](02-identity-networking-and-ai-security.md) | [Cosmos DB NoSQL](https://learn.microsoft.com/en-us/azure/cosmos-db/nosql/) |

---

## 6. Quick Prep Rule (Zero Overwhelm!)

| Priority Tag | How Deep to Go |
| :--- | :--- |
| **🔥 Core** | Know cold: **What it is, types, trade-offs, common breakages & your real repo story.** |
| **🟡 Supporting** | Know the 30-second explanation + how it integrates with Azure security/CI/CD. |
| **⚠️ Know Boundary** | Be honest in 1 line: *"My focus is Platform/Infra/AI enablement; for X I partner with specialist DE/BI teams."* |

---

**Navigation:** [← Module 08](08-senior-staff-interview-mastery.md) · [Course Hub](README.md) · [5-Min Cheat Sheet](../15-azure-ai-platform-engineering-visual-guide.md)
