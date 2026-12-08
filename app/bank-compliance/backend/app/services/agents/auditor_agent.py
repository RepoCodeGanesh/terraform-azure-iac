"""
BankCompliance AI — Legal & Hallucination Auditor Agent
======================================================
Role: Reflection, Citation Verification & Self-Correction Critic
Model: Cross-Vendor Critic (`auditor-critic` -> Azure gpt-5.4-nano / Groq failover via LiteLLM)
"""

import os
import json
import time
import logging
from typing import Dict, Any, List
from app.services.agents.agent_state import AgentExecutionState
from app.services.citation_validator import (
    validate_citations_deterministically,
    should_abstain_query
)
from app.services.qdrant_service import LOADED_CLAUSES, load_documents_corpus
from app.services.telemetry import finalize_generation_observation, langfuse_observation
from app.core.config import settings

try:
    import httpx
except ImportError:
    httpx = None

logger = logging.getLogger(__name__)

AUDITOR_SYSTEM_PROMPT = """You are the Legal & Hallucination Auditor Agent for Indian Banking Compliance.
Evaluate if the retrieved RBI Master Direction citations sufficiently answer the compliance query without legal hallucination.
Output ONLY a JSON object:
{
  "audit_passed": true/false,
  "confidence_score": 0.0 - 1.0,
  "feedback": "brief reason or required search terms"
}
"""

def _deterministic_confidence(validated_citations: List[Dict[str, Any]], is_valid: bool) -> float:
    """Computes a normalized deterministic confidence score [0.0, 1.0] from verified clauses."""
    if not validated_citations or not is_valid:
        return 0.0
    scores = [float(c.get("score", 0.0)) for c in validated_citations if c.get("score") is not None]
    best = max(scores) if scores else 0.85
    return round(max(0.0, min(1.0, best)), 4)


AUDITOR_MODEL = os.getenv("AUDITOR_MODEL", "auditor-critic")


class AuditorAgent:
    """Auditor Agent: Validates legal citations & triggers self-correction loops via cross-vendor critic."""
    
    @staticmethod
    async def audit(state: AgentExecutionState) -> AgentExecutionState:
        # If query is out of scope or greeting, skip auditing and allow fast abstention
        if state.get("intent") in ["greeting", "out_of_scope"]:
            state["audit_passed"] = True
            state["audit_confidence"] = 1.0
            state["citations"] = []
            return state

        evidence = state.get("retrieved_evidence", [])
        corpus = LOADED_CLAUSES or load_documents_corpus()
        
        # 1. Deterministic citation validation against Ground Truth Corpus
        validated_citations, is_valid = validate_citations_deterministically(evidence, corpus)
        det_conf = _deterministic_confidence(validated_citations, is_valid)
        state["audit_confidence"] = det_conf
        
        # 2. Check if the query is an abstain/out-of-scope query
        if should_abstain_query(state["sanitized_query"], evidence):
            state["audit_passed"] = True
            state["audit_confidence"] = 0.0
            state["citations"] = validated_citations
            return state

        # 3. Sovereign Air-Gapped Guard: Zero External Cloud Egress when running in-cluster SLM
        if state.get("target_model") == "private-slm":
            state["audit_passed"] = is_valid
            state["audit_confidence"] = det_conf
            state["citations"] = validated_citations
            return state

        # 4. LLM-Assisted Cross-Vendor Audit via auditor-critic (Cloud Fleet only)
        if httpx and evidence:
            try:
                litellm_url = getattr(settings, "LITELLM_URL", "http://litellm:4000/v1")
                api_key = getattr(settings, "LITELLM_API_KEY", "sk-litellm-proxy-key")
                
                context_summary = "\n".join([f"- {c.get('circular_no')}: {c.get('clause')}" for c in validated_citations[:3]])
                user_prompt = f"Query: {state['sanitized_query']}\nRetrieved Citations:\n{context_summary}"
                
                payload = {
                    "model": AUDITOR_MODEL,
                    "messages": [
                        {"role": "system", "content": AUDITOR_SYSTEM_PROMPT},
                        {"role": "user", "content": user_prompt}
                    ],
                    "max_tokens": 150,
                    "temperature": 0.0
                }
                call_start = time.time()
                with langfuse_observation(
                    name="auditor_llm_call",
                    agent_name="AuditorAgent",
                    model=AUDITOR_MODEL,
                    as_type="generation",
                    input_data=user_prompt,
                ) as gen:
                    async with httpx.AsyncClient(timeout=3.0) as client:
                        resp = await client.post(
                            f"{litellm_url}/chat/completions",
                            json=payload,
                            headers={"Authorization": f"Bearer {api_key}"}
                        )
                    if resp.status_code == 200:
                        data = resp.json()
                        content = data["choices"][0]["message"]["content"].strip()
                        finalize_generation_observation(
                            gen,
                            model=data.get("model", AUDITOR_MODEL),
                            prompt=user_prompt,
                            completion=content,
                            usage=data.get("usage"),
                            response_headers=getattr(resp, "headers", None),
                            started_at=call_start,
                        )
                        if "{" in content and "}" in content:
                            json_str = content[content.find("{"):content.rfind("}")+1]
                            parsed = json.loads(json_str)
                            if parsed.get("confidence_score") is not None:
                                try:
                                    state["audit_confidence"] = round(
                                        max(0.0, min(1.0, float(parsed["confidence_score"]))),
                                        4,
                                    )
                                except (TypeError, ValueError):
                                    pass
                            if not parsed.get("audit_passed", True) and state.get("iteration_count", 0) < 2 and state.get("identified_domains"):
                                state["audit_passed"] = False
                                state["audit_feedback"] = [parsed.get("feedback", "Additional RBI Master Direction evidence required")]
                                state["iteration_count"] = state.get("iteration_count", 0) + 1
                                logger.warning("AuditorAgent (Thinking model) rejected evidence. Triggering reflection iteration #%d", state["iteration_count"])
                                return state
                    elif gen is not None:
                        gen.update(level="WARNING", status_message=f"HTTP {resp.status_code} fallback")
            except Exception as e:
                logger.debug("AuditorAgent thinking model audit skipped/fallback: %s", e)

        # 5. Standard Reflection logic (only if identified domains exist)
        if not evidence or len(validated_citations) == 0:
            if state.get("iteration_count", 0) < 2 and state.get("identified_domains"):
                state["audit_passed"] = False
                state["audit_feedback"] = [
                    f"RBI Master Direction on {d.replace('_', ' ')}"
                    for d in state.get("identified_domains", [])
                ]
                state["iteration_count"] = state.get("iteration_count", 0) + 1
                logger.warning("AuditorAgent rejected evidence. Triggering reflection iteration #%d", state["iteration_count"])
                return state
                
        state["audit_passed"] = True
        state["citations"] = validated_citations
        return state
