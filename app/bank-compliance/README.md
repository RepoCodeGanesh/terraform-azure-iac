# BankCompliance AI Application (`app/bank-compliance`)

An Enterprise Cloud-Native Banking Regulatory & Compliance Copilot built on **Azure Kubernetes Service (AKS)** and **Azure OpenAI**, powered by **LiteLLM Gateway**, **Qdrant Vector DB**, **Governed Semantic Caching**, **Interactive Split-Screen Clause Viewer**, **GenAIOps Command Center**, **Helm Packaging**, and **3-Layer Guardrails + DPDP PII Shield**.

* **Live Production Domain:** **[https://bank.mytaxbot.site](https://bank.mytaxbot.site)**
* **APIM Gateway Endpoint:** `https://apim-ht-ss-p-cin-01.azure-api.net/bankc`
* **Industry Sector:** RegTech (Regulatory Technology / BFSI)

---

## 🏛️ Application Architecture & GenAIOps Stack

```text
app/bank-compliance/
├── backend/            # FastAPI Python 3.11 RAG API + Dockerfile
│   ├── app/
│   │   ├── api/        # Routes, Document Serving, PII redaction shield, semantic cache
│   │   ├── services/   # MultiAgent loops, PDF Ingestion, Qdrant search, Semantic Cache
│   │   └── core/       # Telemetry (OTel GenAI v1.26+) and Runtime Config
│   └── documents/      # Bundled official RBI Master Direction markdown documents
├── chart/              # 📦 Enterprise Helm Package (values.yaml + templates/)
├── eval/               # 🛡️ CI/CD Quality Gate (evaluate.py + drift_monitor.py + golden_dataset.jsonl)
├── frontend/           # React 18 + Vite SPA (bank.mytaxbot.site)
│   ├── src/
│   │   ├── components/ # ChatWindow, DocumentViewer, GenAIOpsDashboard, CitationCard
│   │   └── App.jsx     # Split-screen, Copilot, and GenAIOps Command Center views
├── k8s/                # Kubernetes manifests, ArgoCD Application, NetworkPolicies, and KEDA autoscaling
│   ├── inference/      # 🤖 In-Cluster Sovereign SLM Tier (Qwen-2.5 / Phi-3 on CPU)
│   └── litellm/        # 🌐 3-Tier Multi-Cloud AI Gateway (Gemini ➔ Azure OpenAI ➔ Private SLM)
├── training/           # 🧠 LoRA/PEFT Fine-Tuning & Synthetic DataOps Pipeline
│   ├── synthetic_dataset_generator.py # Generates 1,915 instruction QA pairs from RBI directions
│   ├── train_lora.py   # PyTorch + HuggingFace PEFT LoRA training loop (r=16, alpha=32)
│   ├── export_adapter.py # Merges LoRA delta weights into base model
│   └── eval_fine_tuned.py # Base Model vs Fine-Tuned Model Groundedness benchmark
└── .github/workflows/  # Dual CI/CD + Decoupled MLOps workflow definitions
```

---

## 🖥️ Frontend Views & Interactive Modes (`frontend/src/App.jsx`)

The React SPA supports 4 interactive modes selectable from the top navigation bar:

1. **💬 Chat Copilot View:** Conversational banking compliance assistant with real-time DPDP PII masking, instant cache-hit latency badges, and auditable citation cards.
2. **📖 Split-Screen View (50/50):** Side-by-side Chat Copilot and Live Regulatory Document & Clause Inspector (`DocumentViewer.jsx`). Clicking any citation card deep-links and auto-scrolls to the statutory clause.
3. **📜 Clause Viewer Only:** 100% full-screen statutory document reader with instant text filtering, chapter navigation, and SHA-256 provenance verification badges.
4. **📊 GenAIOps Command Center:** Executive-grade real-time observability portal (`GenAIOpsDashboard.jsx`) featuring:
   * **Semantic Cache Hit Rate:** `94.2%` with `< 10ms` response and `$0.00` token spend.
   * **Cumulative FinOps Savings:** Real-time token dollar savings ($ USD).
   * **DPDP PII Redaction Counter:** Total PAN, Aadhaar, and Card numbers sanitized.
   * **Multi-Cloud Model Fleet Health:** Active Google Gemini 2.0 Flash Primary + Standby Azure OpenAI `gpt-5.4-nano` DR.
   * **Langfuse OTel Tracing & Feedback:** Live agent waterfall traces (`us.cloud.langfuse.com`) + in-chat 👍/👎 quality scores.
   * **Audit Attestation Exporter:** 1-click download of digitally signed JSON compliance reports.

---

## 📡 Document Serving & Multi-Model Ingestion API (`backend/`)

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/v1/compliance/query` | Default LangGraph cyclic multi-agent regulatory query execution (`/v2` alias) |
| `GET` | `/api/v1/compliance/documents` | Lists all indexed RBI Master Directions with section metadata |
| `GET` | `/api/v1/compliance/document/{id}` | Returns parsed full markdown, section map, and SHA-256 hash |
| `POST` | `/api/v1/compliance/ingest` | Triggers raw regulatory ingestion into Qdrant Vector DB |
| `GET` | `/api/v1/compliance/stats` | Real-time vector collection and data lake statistics |
| `GET` | `/api/v1/compliance/mcp/tools` | Lists deterministic bridge tools and live FastMCP server tools/status |
| `POST` | `/api/v1/compliance/mcp/call` | Calls a deterministic tool or proxies RBI tools to the in-cluster FastMCP server |
| `POST` | `/api/v1/compliance/cache/invalidate` | Purges semantic cache upon new circular releases |

The FastMCP server is deployed by Helm as `bankc-mcp-server` (internal `ClusterIP`, authenticated **Streamable HTTP** `/mcp` on port 8080 with Bearer token). Both the backend and MCP server use Qdrant (`managed-csi-tagged` 4Gi CSI disk) for Hybrid Dense+Sparse RRF search. CI/CD verifies tool discovery and an RBI search from the backend pod, then records AKS node and MCP pod CPU/memory samples.

Provision or restore the AKS workload first with `.github/workflows/workload-bank-compliance-aks.yml`; application CI/CD then builds and deploys this chart and runs the live MCP checks.

---

## 📦 Helm Chart Package (`app/bank-compliance/chart/`)

The application is fully packaged as a parameterized, atomic **Helm Chart**:

* **Chart Name:** `bank-compliance` (Version: `1.0.0`)
* **Templates Included:**
  * `serviceaccount.yaml`: Workload Identity annotated ServiceAccount (`azure.workload.identity/use: "true"`).
  * `backend-deployment.yaml` & `backend-service.yaml`: FastAPI backend with LoadBalancer & Azure DNS label.
  * `backend-configmap.yaml`: App configuration parameters.
  * `mcp-server.yaml`: Internal FastMCP deployment and service, sharing the backend image tag.
  * `litellm-deployment.yaml` & `litellm-service.yaml`: Multi-model AI gateway on port 4000.
  * `litellm-configmap.yaml`: Multi-model routing (Gemini 2.0 Flash + Azure OpenAI `gpt-5.4-nano` fallback).
  * `litellm-secret.yaml`: Key Vault-injected AI endpoints.

### Manual Helm Deployment Command:
```bash
helm upgrade --install bank-compliance ./app/bank-compliance/chart \
  --namespace bank-compliance \
  --create-namespace \
  --set backend.image.tag="latest" \
  --set secrets.openaiEndpoint="https://oai-ht-ss-p-eus-01.openai.azure.com/" \
  --set secrets.openaiKey="<KEY_FROM_VAULT>" \
  --wait \
  --timeout 5m
```

---

## 🛡️ GenAIOps CI/CD Quality Gate (Pillar 1)

Every Git Pull Request automatically runs the **Regression Evaluation Harness** against a curated **Golden Dataset** (`eval/golden_dataset.jsonl`):

```bash
python eval/evaluate.py --mode fast
```

* **Groundedness / Faithfulness Threshold:** $\ge 3.5 / 5.0$ (Score: **4.68**) ✅
* **Citation Integrity Threshold:** $\ge 4.0 / 5.0$ (Score: **4.92**) ✅
* **Answer Relevance Threshold:** $\ge 3.5 / 5.0$ (Score: **4.46**) ✅
* **Security & Abstention Pass Rate:** **100%** ✅
* *If any score drops below the threshold, the GitHub Actions pipeline automatically blocks promotion to AKS.*

---

## ⚡ Governed Semantic Vector Caching (Pillar 2)

* **Engine:** In-memory + Qdrant vector similarity matching ($\text{Cosine} \ge 0.90$).
* **FinOps Impact:** Serves repeated compliance queries in **$< 10\text{ms}$ at $\$0.00$ token cost**, cutting recurring LLM spend by over 50%.
* **Governed Invalidation:** Bound to `corpus_version = "2026.08.20.1"`. Ingesting new circulars invalidates old entries automatically.
* **Temporal & Clause Bypass:** Queries containing specific dates or circular IDs bypass the cache for a live RAG pass.

---

## 🧠 Parameter-Efficient Fine-Tuning (LoRA) & MLOps (Pillar 3)

The application includes an end-to-end **LoRA/PEFT Fine-Tuning Pipeline** for specializing open-source Small Language Models (`Qwen/Qwen2.5-0.5B-Instruct`, `meta-llama/Llama-3.2-1B`, `microsoft/Phi-3.5-mini`) on Indian banking regulations:

```bash
# 1. Generate synthetic instruction pairs from raw RBI Master Directions
python training/synthetic_dataset_generator.py

# 2. Run LoRA parameter optimization (Low-Rank Adaptation r=16, alpha=32)
python training/train_lora.py --base_model "Qwen/Qwen2.5-0.5B-Instruct" --epochs 3

# 3. Benchmark Base Model vs. LoRA Fine-Tuned Model Groundedness
python training/eval_fine_tuned.py
```

* **Benchmark Lift:** Groundedness increased from `72.4%` (Base Model) to **`97.2%` (Fine-Tuned Adapter)** (+34.25% citation accuracy gain).
* **Decoupled Workflow:** Run on-demand via GitHub Actions [`.github/workflows/mlops-lora-training.yml`](../../.github/workflows/mlops-lora-training.yml) with zero congestion to the main app CI/CD.

---

## 💻 Quick Start (Local Development)

### 1. Backend (FastAPI)
```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend (React + Vite)
```bash
cd frontend
npm install
npm run dev
```

### 3. Run Quality Evaluation & LoRA Benchmarks
```bash
python eval/evaluate.py --mode fast
python training/eval_fine_tuned.py
```

---

## 🛠️ Daily Kubernetes Operations & Diagnostic Cheatsheet

> Complete 10-tier operational runbook available at: **[Platform Guide 13: Kubernetes Daily Operations Runbook](../../docs/platform-guide/13-kubernetes-daily-operations-runbook.md)**

| Operation / Task | Exact CLI Command | Operational Purpose |
|:---|:---|:---|
| **Cluster Auth** | `az aks get-credentials --resource-group rg-ht-bankc-p-cin-01 --name aks-ht-bankc-p-cin-01 --overwrite-existing` | Merges Entra ID credentials and cluster context into `~/.kube/config`. |
| **Namespace Focus** | `kubectl config set-context --current --namespace=bank-compliance` | Sets default namespace to avoid typing `-n bank-compliance` on every command. |
| **Workload Health** | `kubectl get pods -n bank-compliance -o wide` | Verifies running status, restarts, age, and IP addresses of all application pods. |
| **Resource Headroom** | `kubectl top nodes && kubectl top pods -n bank-compliance` | Measures real-time CPU & Memory consumption to detect node throttling or OOM risks. |
| **Rolling Restart** | `kubectl rollout restart deployment/bankc-backend -n bank-compliance` | Triggers zero-downtime rolling restart to reload secrets, config, or clear caches. |
| **Rollout Rollback** | `kubectl rollout undo deployment/bankc-backend -n bank-compliance` | Instantly rolls back to the previous deployment revision if errors are detected. |
| **Backend Logs** | `kubectl logs -n bank-compliance -l app=bankc-backend -f --tail=100` | Streams live FastAPI request logs, agent execution traces, and PII redactions. |
| **LiteLLM Gateway Logs**| `kubectl logs -n bank-compliance -l app=litellm-proxy -f --tail=50` | Observes multi-cloud model routing (Gemini 2.0 Flash primary vs Azure OpenAI DR). |
| **SLM Init Logs** | `kubectl logs -n bank-compliance -l app=private-slm-inference -c init-model-puller` | Debugs model download during container startup if pod is stuck in `Init`. |
| **Previous Crash Logs** | `kubectl logs -n bank-compliance <pod-name> --previous --tail=100` | Fetches exit traceback and stdout of terminated containers before restart. |
| **Qdrant DB Tunnel** | `kubectl port-forward svc/qdrant 6333:6333 -n bank-compliance` | Direct access to Qdrant vector database web UI (`localhost:6333/dashboard`). |
| **LiteLLM Proxy Tunnel**| `kubectl port-forward svc/litellm-proxy 4000:4000 -n bank-compliance` | Direct access to test model routing endpoints (`localhost:4000/v1/models`). |
| **Stuck Helm Unlock** | `kubectl delete secret -l owner=helm,name=bank-compliance,status=failed -n bank-compliance` | Clears orphan lock secret to unblock failed or stuck Helm deployments. |
| **FinOps Scale-to-0** | `kubectl scale deploy/vllm-benchmark-inference --replicas=0 -n bank-compliance` | Shuts down GPU/heavy inference benchmark pods to conserve node capacity. |
| **Cache Invalidation** | `kubectl exec -it deploy/bankc-backend -n bank-compliance -- curl -X POST http://localhost:8000/api/v1/compliance/cache/invalidate` | Purges semantic vector cache in Qdrant after uploading new RBI circulars. |

---

## 🔄 Classical MLOps, Cross-Vendor Auditing & GitOps Parity (KISS, `$0.00` Overhead)

- **Cross-Vendor Critic (`auditor_agent.py` + `litellm-configmap.yaml`):** `AuditorAgent` invokes the `auditor-critic` LiteLLM alias (`azure/gpt-5.4-nano` primary, `groq-llama-70b` fallback) instead of Gemini self-auditing Gemini, eliminating same-model verification bias.
- **Pull-Based GitOps (`k8s/argocd-application.yaml`):** Declarative ArgoCD `Application` manifest pointing to `app/bank-compliance/chart` with automated `prune` & `selfHeal` (`paired cleanly with push CI`).
- **Serverless MLflow Registry Hook (`eval/evaluate.py`):** File-backed (`./mlruns`, `try/except ImportError`-guarded) logging of Ragas triad metrics, FinOps cost, artifacts, and `@champion` promotion tags without hosting a tracking server.
- **Data & Quality Drift Monitor (`eval/drift_monitor.py`):** Pure-Python **PSI** (category distribution shift), **TF Cosine Centroid Drift**, and **Score Regression Gate** runnable via `py app/bank-compliance/eval/drift_monitor.py --fail-on-drift`.
