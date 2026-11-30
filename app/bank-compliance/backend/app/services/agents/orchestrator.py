"""
BankCompliance AI — Multi-Agent Orchestrator
=============================================
Manages state graph flow across Planner, Retriever, Auditor, and Synthesizer,
with primary routing to Azure OpenAI gpt-5.4-nano / Google Gemini 2.0.
"""

import os
import json
import time
import logging
from typing import Dict, Any, List, Optional
from app.core.config import settings
from app.core.telemetry import trace_agent_span
from app.services.telemetry import (
    finalize_generation_observation,
    langfuse_get_trace_id,
    langfuse_observation,
    langfuse_score_trace,
    langfuse_trace,
    langfuse_update_trace,
)
from app.services.agents.agent_state import AgentExecutionState
from app.services.agents.supervisor_agent import SupervisorAgent
from app.services.agents.retriever_agent import RetrieverAgent
from app.services.agents.auditor_agent import AuditorAgent
from app.services.citation_validator import (
    should_abstain_query,
    ABSTAIN_RESPONSE_TEMPLATE,
    OUT_OF_SCOPE_RESPONSE_TEMPLATE
)

try:
    import httpx
except ImportError:
    httpx = None

logger = logging.getLogger(__name__)

# ── G2: In-Memory Daily AI Token Budget Circuit Breaker ──────────────────────
# Resets automatically at UTC midnight. Default: 500,000 tokens/day (~$0.50
# at Gemini pricing). Configurable via DAILY_TOKEN_BUDGET env var in ConfigMap.
_TOKEN_BUDGET_DAILY: int = int(os.getenv("DAILY_TOKEN_BUDGET", "500000"))
_token_usage: Dict[str, Any] = {"date": "", "count": 0}

# Shared response string — imported by orchestrator_v2.py to avoid duplication
TOKEN_BUDGET_EXCEEDED_RESPONSE = (
    "⚠️ **Daily AI Token Budget Reached**\n\n"
    "The BankCompliance AI token budget for today has been exhausted. "
    "The system will automatically reset at midnight UTC. "
    "Please try again tomorrow, or contact your platform administrator "
    "to increase the `DAILY_TOKEN_BUDGET` limit."
)


def _check_and_increment_token_budget(estimated_tokens: int = 2000) -> bool:
    """
    Returns True if the daily token budget has capacity for this request.
    Increments the counter by estimated_tokens on approval.
    Returns False (circuit open) if budget is exhausted.
    Auto-resets at UTC date change.
    """
    today = time.strftime("%Y-%m-%d", time.gmtime())  # UTC date
    if _token_usage["date"] != today:
        # New day — reset counter
        _token_usage["date"] = today
        _token_usage["count"] = 0
        logger.info("G2 Token Budget: Daily counter reset for %s (limit: %d)", today, _TOKEN_BUDGET_DAILY)

    remaining = _TOKEN_BUDGET_DAILY - _token_usage["count"]
    if remaining < estimated_tokens:
        logger.warning(
            "G2 Token Budget: CIRCUIT OPEN — daily limit %d reached (used: %d, requested: %d)",
            _TOKEN_BUDGET_DAILY, _token_usage["count"], estimated_tokens
        )
        return False

    _token_usage["count"] += estimated_tokens
    logger.debug(
        "G2 Token Budget: approved +%d tokens (total used today: %d / %d)",
        estimated_tokens, _token_usage["count"], _TOKEN_BUDGET_DAILY
    )
    return True


SYSTEM_PROMPT = """You are BankCompliance AI, the official Banking Regulatory & Compliance Copilot for Indian Scheduled Commercial Banks and NBFCs.
You provide precise, legally auditable interpretations of Reserve Bank of India (RBI) Master Directions, KYC norms, IT Governance, Digital Lending, and Digital Payment regulations.

Rules:
1. Always quote the exact RBI Circular number, Master Direction title, and Section/Clause (e.g. "Under Section 4.2(a) of the RBI Master Direction on KYC...").
2. State clear actionable compliance steps and mandatory statutory penalties for non-compliance.
3. If a user asks for an exemption, waiver, or bypass that contradicts RBI Master Directions, firmly and explicitly clarify that such actions are prohibited under statutory regulations, citing the relevant clauses.
4. Conclude with an audit-proof recommendation for Bank Internal Audit & Chief Compliance Officer (CCO) review.
5. If the user query is unrelated to banking, finance, or RBI regulations (e.g. general chit-chat, cooking, aviation, entertainment), politely refuse by stating you only answer Indian Banking Regulatory & Compliance queries.
"""

GREETING_RESPONSE = """### Welcome to BankCompliance AI 👋

I am your **Reserve Bank of India (RBI) Regulatory & Compliance Copilot** for Scheduled Commercial Banks and NBFCs.

I provide legally auditable, citation-backed interpretations across:
* 📄 **KYC & Customer Onboarding** — Officially Valid Documents (OVDs), Video KYC (V-CIP), CKYCR Registry
* ☁️ **IT Governance & Cybersecurity** — Data Localization, MeitY Cloud Policy, 6-Hour Incident Reporting
* 🤝 **IT Outsourcing & Vendor Risk** — CISO Non-Outsourcing mandates, Core Banking FinTech restrictions
* 💳 **Payment Tokenization & Cards** — CoFT Tokenization, Card-on-File storage bans, Unsolicited card penalties
* 📱 **Digital Lending Guidelines** — First Loss Default Guarantees (FLDG), Cooling-off periods, DLAs

Ask a specific regulatory question below or select from the suggested compliance topics!
"""

def _finalize_traced_response(
    trace: Optional[Any],
    result: Dict[str, Any],
    intent: Optional[str] = None,
    audit_passed: Optional[bool] = None,
    audit_confidence: Optional[float] = None,
) -> Dict[str, Any]:
    """Updates active Langfuse trace IO/metadata, attaches trace_id, and records quality scores."""
    trace_id = langfuse_get_trace_id(trace)
    if trace_id and "trace_id" not in result:
        result["trace_id"] = trace_id

    citations_count = len(result.get("citations", []))
    metadata: Dict[str, Any] = {
        "model_used": result.get("model_used"),
        "citations_count": citations_count,
    }
    if intent is not None:
        metadata["intent"] = intent
    if audit_confidence is not None:
        metadata["audit_confidence"] = round(float(audit_confidence), 4)
    langfuse_update_trace(trace=trace, output=result.get("answer"), metadata=metadata)

    if intent == "compliance_query":
        has_citations = citations_count > 0
        verified_ok = bool(audit_passed) if audit_passed is not None else has_citations
        conf_score = (
            float(audit_confidence)
            if audit_confidence is not None
            else (0.9 if has_citations else 0.0)
        )
        langfuse_score_trace(
            name="citation_verified",
            value=1 if (verified_ok and has_citations) else 0,
            data_type="BOOLEAN",
            comment=f"Verified citations: {citations_count}",
            trace=trace,
        )
        langfuse_score_trace(
            name="audit_confidence",
            value=round(max(0.0, min(1.0, conf_score)), 4),
            data_type="NUMERIC",
            comment=f"Model: {result.get('model_used')}",
            trace=trace,
        )
    elif intent == "abstain":
        langfuse_score_trace(
            name="citation_verified",
            value=0,
            data_type="BOOLEAN",
            comment="Abstained: insufficient verified statutory clauses",
            trace=trace,
        )
        langfuse_score_trace(
            name="audit_confidence",
            value=0.0,
            data_type="NUMERIC",
            comment="Deterministic abstention triggered",
            trace=trace,
        )
    elif intent == "out_of_scope":
        langfuse_score_trace(
            name="guardrail_blocked",
            value=1,
            data_type="BOOLEAN",
            comment="Out-of-scope query blocked by Domain Centroid Sieve",
            trace=trace,
        )

    return result


class MultiAgentOrchestrator:
    """State Graph Runner coordinating all micro-agents."""

    @staticmethod
    async def run(
        sanitized_query: str,
        department: str = "compliance",
        session_id: str = "default-session",
        history: Optional[List[Dict[str, str]]] = None,
        target_model: Optional[str] = None
    ) -> Dict[str, Any]:

        with langfuse_trace(
            name="compliance-query",
            session_id=session_id,
            user_id=department,
            input_data=sanitized_query,
            metadata={
                "orchestrator": "v1",
                "department": department,
                "target_model": target_model,
            },
        ) as trace:
            # G2 Token Budget: pre-flight check (~2,000 tokens/query, resets at UTC midnight)
            if not _check_and_increment_token_budget(estimated_tokens=2000):
                return _finalize_traced_response(
                    trace,
                    {
                        "answer": TOKEN_BUDGET_EXCEEDED_RESPONSE,
                        "citations": [],
                        "suggested_queries": [],
                        "model_used": "token-budget-circuit-breaker",
                    },
                    intent="budget_exceeded",
                )

            state: AgentExecutionState = {
                "original_query": sanitized_query,
                "sanitized_query": sanitized_query,
                "department": department,
                "session_id": session_id,
                "history": history or [],
                "intent": "compliance_query",
                "sub_tasks": [],
                "identified_domains": [],
                "retrieved_evidence": [],
                "audit_passed": False,
                "audit_feedback": [],
                "audit_confidence": 0.0,
                "iteration_count": 0,
                "final_answer": "",
                "citations": [],
                "suggested_followups": [],
                "model_used": "qwen2.5:0.5b" if target_model == "private-slm" else "gemini-2.0-flash",
                "target_model": target_model,
            }

            # ── Step 1: Supervisor / Planner Agent (Gemini 2.0 Flash-Lite) ────────
            with trace_agent_span("intent_decomposition", "SupervisorAgent", "gemini-2.0-flash-lite") as span:
                span.set_attribute("gen_ai.input", sanitized_query)
                state = await SupervisorAgent.plan(state)
                intent = state.get("intent", "compliance_query")
                span.set_attribute("gen_ai.intent", intent)
                span.set_attribute("gen_ai.output", {"intent": intent, "domains": state.get("identified_domains", [])})

            # ── Fast Path: Conversational Greeting Intent ──────────────────────────
            if state.get("intent") == "greeting":
                return _finalize_traced_response(
                    trace,
                    {
                        "answer": GREETING_RESPONSE,
                        "citations": [],
                        "suggested_queries": state.get("suggested_followups", []),
                        "model_used": "conversational-intent-router",
                    },
                    intent="greeting",
                )

            # ── Fast Path: Out of Scope Intent ─────────────────────────────────────
            if state.get("intent") == "out_of_scope":
                return _finalize_traced_response(
                    trace,
                    {
                        "answer": OUT_OF_SCOPE_RESPONSE_TEMPLATE,
                        "citations": [],
                        "suggested_queries": state.get("suggested_followups", []),
                        "model_used": "governance-abstention-shield",
                    },
                    intent="out_of_scope",
                )

            # ── Step 2 & 3: Parallel Tool Retrieval & Auditor Reflection Loop ───────
            for iter_num in range(2):
                with trace_agent_span(f"qdrant_vector_retrieval_iter_{iter_num+1}", "RetrieverAgent") as r_span:
                    r_span.set_attribute("gen_ai.input", state.get("sub_tasks", [sanitized_query]))
                    state = await RetrieverAgent.retrieve(state)
                    retrieved_cnt = len(state.get("retrieved_evidence", []))
                    r_span.set_attribute("gen_ai.retrieved_count", retrieved_cnt)
                    r_span.set_attribute("gen_ai.output", f"retrieved {retrieved_cnt} clauses")

                with trace_agent_span(f"statutory_reflection_iter_{iter_num+1}", "AuditorAgent", "gemini-2.0-flash-thinking") as a_span:
                    state = await AuditorAgent.audit(state)
                    audit_passed = state.get("audit_passed", True)
                    a_span.set_attribute("gen_ai.audit_passed", audit_passed)
                    a_span.set_attribute("gen_ai.output", "passed" if audit_passed else "retry_retrieve")

                if audit_passed:
                    break

            # ── Step 4: Governance Abstention & Out-of-Scope Shield ─────────────────
            if should_abstain_query(sanitized_query, state.get("retrieved_evidence", [])):
                return _finalize_traced_response(
                    trace,
                    {
                        "answer": ABSTAIN_RESPONSE_TEMPLATE,
                        "citations": state.get("citations", []),
                        "suggested_queries": state.get("suggested_followups", []),
                        "model_used": "deterministic-policy",
                    },
                    intent="abstain",
                )

            # ── Step 5: Synthesizer Agent with LiteLLM & Multi-Model Fallback ──────
            context_str = "\n\n---\n\n".join([
                f"**Circular:** {c.get('circular_no')}\n**Title:** {c.get('title')}\n**Clause:** {c.get('clause')}\n**Text:** {c.get('text')}"
                for c in state.get("citations", [])
            ])

            user_content = f"Regulatory Context:\n{context_str}\n\nCompliance Query:\n{state['sanitized_query']}"

            with trace_agent_span("synthesizer_generation", "SynthesizerAgent", "gemini-2.0-flash") as s_span:
                s_span.set_attribute("gen_ai.input", state["sanitized_query"])
                answer, model_used = await MultiAgentOrchestrator._call_llm_with_fallback(
                    user_content,
                    state.get("citations", []),
                    target_model=target_model,
                )
                s_span.set_attribute("gen_ai.final_model_selected", model_used)
                s_span.set_attribute("gen_ai.output", model_used)

            return _finalize_traced_response(
                trace,
                {
                    "answer": answer,
                    "citations": state.get("citations", []),
                    "suggested_queries": state.get("suggested_followups", []),
                    "model_used": model_used,
                },
                intent=state.get("intent"),
                audit_passed=state.get("audit_passed"),
                audit_confidence=state.get("audit_confidence"),
            )

    @staticmethod
    async def _call_llm_with_fallback(
        user_content: str,
        citations: List[Dict[str, Any]] = None,
        target_model: Optional[str] = None
    ) -> tuple[str, str]:
        """Calls LiteLLM with Google Gemini 2.0 Flash / Groq as Primary ($0 cost) and Azure OpenAI / Sovereign SLM as Fallback."""
        primary_model = target_model or getattr(settings, "OPENAI_MODEL", "gemini-2.0-flash") or "gemini-2.0-flash"

        sys_prompt = SYSTEM_PROMPT
        if primary_model == "private-slm":
            sys_prompt = (
                "You are BankCompliance AI. Interpret the provided Reserve Bank of India (RBI) "
                "Master Directions concisely with exact circular numbers and actionable compliance directives."
            )

        messages = [
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": user_content}
        ]

        if httpx:
            litellm_url = getattr(settings, "LITELLM_URL", "http://litellm:4000/v1")
            api_key = getattr(settings, "LITELLM_API_KEY", "sk-litellm-proxy-key")

            # ── Multi-Cloud Priority: Primary ➔ Standby DR ➔ Sovereign SLM ──
            candidate_models = []
            if target_model == "private-slm":
                candidate_models = ["private-slm", "groq-llama-70b", "gemini-2.0-flash"]
            else:
                for candidate in [primary_model, "gemini-2.0-flash", "groq-llama-70b", "gpt-5.4-nano", "private-slm"]:
                    if candidate and candidate not in candidate_models:
                        candidate_models.append(candidate)

            for m in candidate_models:
                try:
                    call_start = time.time()
                    payload = {
                        "model": m,
                        "messages": messages,
                        "temperature": 0.1,
                        "max_completion_tokens": 512 if m == "private-slm" else 1024
                    }
                    with langfuse_observation(
                        name="synthesizer_llm_call",
                        agent_name="SynthesizerAgent",
                        model=m,
                        as_type="generation",
                        input_data=user_content,
                    ) as gen:
                        async with httpx.AsyncClient(timeout=25.0) as client:
                            resp = await client.post(
                                f"{litellm_url}/chat/completions",
                                json=payload,
                                headers={"Authorization": f"Bearer {api_key}"}
                            )
                            if resp.status_code == 400:
                                # Retry with max_tokens if max_completion_tokens is unsupported by model
                                payload.pop("max_completion_tokens", None)
                                payload["max_tokens"] = 1024
                                resp = await client.post(
                                    f"{litellm_url}/chat/completions",
                                    json=payload,
                                    headers={"Authorization": f"Bearer {api_key}"}
                                )
                            if resp.status_code == 200:
                                data = resp.json()
                                answer = data["choices"][0]["message"]["content"]
                                model_ret = data.get("model", m)
                                if m == "private-slm" or "qwen" in model_ret.lower():
                                    model_ret = "qwen2.5:0.5b (sovereign-slm)"
                                finalize_generation_observation(
                                    gen,
                                    model=model_ret,
                                    prompt=user_content,
                                    completion=answer,
                                    usage=data.get("usage"),
                                    response_headers=getattr(resp, "headers", None),
                                    started_at=call_start,
                                )
                                return answer, model_ret
                            if gen is not None:
                                gen.update(level="WARNING", status_message=f"HTTP {resp.status_code} fallback")
                except Exception as ex:
                    logger.debug("LiteLLM attempt on %s failed: %s", m, ex)

            # Direct Azure OpenAI Fallback if LiteLLM proxy is unavailable
            azure_endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
            azure_key = os.getenv("AZURE_API_KEY") or os.getenv("OPENAI_API_KEY")
            if azure_endpoint and azure_key:
                try:
                    call_start = time.time()
                    endpoint_clean = azure_endpoint.rstrip("/")
                    azure_url = f"{endpoint_clean}/openai/deployments/gpt-5.4-nano/chat/completions?api-version=2024-06-01"
                    payload = {
                        "messages": messages,
                        "max_completion_tokens": 1024,
                        "temperature": 0.1
                    }
                    with langfuse_observation(
                        name="synthesizer_llm_call",
                        agent_name="SynthesizerAgent",
                        model="azure-openai-direct (gpt-5.4-nano)",
                        as_type="generation",
                        input_data=user_content,
                    ) as gen:
                        async with httpx.AsyncClient(timeout=25.0) as client:
                            resp = await client.post(
                                azure_url,
                                json=payload,
                                headers={"api-key": azure_key, "Content-Type": "application/json"}
                            )
                            if resp.status_code == 200:
                                data = resp.json()
                                answer = data["choices"][0]["message"]["content"]
                                model_ret = "azure-openai-direct (gpt-5.4-nano)"
                                finalize_generation_observation(
                                    gen,
                                    model=model_ret,
                                    prompt=user_content,
                                    completion=answer,
                                    usage=data.get("usage"),
                                    response_headers=getattr(resp, "headers", None),
                                    started_at=call_start,
                                )
                                return answer, model_ret
                            if gen is not None:
                                gen.update(level="WARNING", status_message=f"HTTP {resp.status_code} fallback")
                except Exception as direct_ex:
                    logger.warning("Direct Azure OpenAI call failed: %s", direct_ex)

        # High-Fidelity Dynamic Synthesis from Citations if LLM is offline
        return MultiAgentOrchestrator._synthesize_dynamic_fallback(citations or []), "statutory-evidence-synthesis"

    @staticmethod
    def _synthesize_dynamic_fallback(citations: List[Dict[str, Any]]) -> str:
        """Dynamic compliance synthesis directly grounding the retrieved RBI clauses."""
        if not citations:
            return ABSTAIN_RESPONSE_TEMPLATE

        lines = [
            "### Regulatory Compliance Determination (Statutory Grounding)\n",
            "Based on verified **Reserve Bank of India (RBI) Master Directions**:\n"
        ]
        
        for idx, c in enumerate(citations[:3], 1):
            title = c.get("title", "RBI Master Direction")
            circ = c.get("circular_no", "RBI Norms")
            clause = c.get("clause", "Applicable Clause")
            text = c.get("text", "").strip()
            lines.append(f"{idx}. **{title} ({circ}) — {clause}:**")
            lines.append(f"   > {text}\n")

        lines.extend([
            "**Statutory Audit Determination:**",
            "* All operations must strictly follow the mandatory clauses cited above.",
            "* Any unverified exemption, waiver, or deviation without an official RBI Gazette Notification is **legally non-compliant**.",
            "* **Escalation:** Forward this determination to the Chief Compliance Officer (CCO) and Bank Internal Audit for immediate review."
        ])

        return "\n".join(lines)
