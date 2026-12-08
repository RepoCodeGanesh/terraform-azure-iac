"""
BankCompliance AI — Langfuse v5 OTel LLM Observability Integration Tests
==========================================================================
Verifies:
  1. Graceful no-op fallback when credentials are missing or tracing is disabled.
  2. Base URL priority (LANGFUSE_BASE_URL / LANGFUSE_HOST / us.cloud.langfuse.com).
  3. ContextVar root trace propagation + live timed OTel child span bridge.
  4. End-to-end Langfuse v5 observation & generation emission in both
     MultiAgentOrchestrator (v1) and LangGraphOrchestrator (v2).
"""

import asyncio
import os
import sys
import types
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.telemetry import trace_agent_span
from app.services.telemetry import (
    compute_cost_details,
    extract_litellm_cost_header,
    get_current_langfuse_trace,
    langfuse_generation,
    langfuse_get_trace_id,
    langfuse_score_trace,
    langfuse_span,
    langfuse_trace,
    langfuse_update_trace,
    reset_langfuse_state,
)
from app.services.agents.orchestrator import MultiAgentOrchestrator
from app.services.agents.orchestrator_v2 import LangGraphOrchestrator


class _FakeOtelSpan:
    def __init__(self, start_time=1_700_000_000_000_000_000):
        self.start_time = start_time


class _FakeObservation:
    def __init__(self, kwargs, client=None):
        self.kwargs = kwargs
        self._client = client
        self.trace_id = "0123456789abcdef0123456789abcdef"
        self.id = "fedcba9876543210"
        self._otel_span = _FakeOtelSpan()
        self.updates = []
        self.children = []
        self.scores = []
        self.ended = False
        self.end_time = None

    def update(self, **kwargs):
        self.updates.append(kwargs)

    def start_observation(self, **kwargs):
        child = _FakeObservation(kwargs, client=self._client)
        self.children.append(child)
        return child

    def score_trace(self, **kwargs):
        self.scores.append(kwargs)
        if self._client is not None:
            self._client.scores.append({"trace_id": self.trace_id, **kwargs})

    def end(self, *, end_time=None):
        self.ended = True
        self.end_time = end_time


class _FakeLangfuseClient:
    def __init__(self, **kwargs):
        self.init_kwargs = kwargs
        self.root_observations = []
        self.all_observations = []
        self.generations = []
        self.propagated_calls = []
        self.scores = []
        self.flush_calls = 0

    @contextmanager
    def start_as_current_observation(self, **kwargs):
        obs = _FakeObservation(kwargs, client=self)
        self.all_observations.append(obs)
        if kwargs.get("as_type") == "generation":
            self.generations.append(obs)
        elif not kwargs.get("metadata", {}).get("agent") and kwargs.get("name", "").startswith("compliance-query"):
            self.root_observations.append(obs)
        try:
            yield obs
        finally:
            obs.end()

    def create_score(self, **kwargs):
        self.scores.append(kwargs)

    def flush(self):
        self.flush_calls += 1


class TestLangfuseTracing(unittest.TestCase):
    def setUp(self):
        reset_langfuse_state()
        self._fake_module = types.ModuleType("langfuse")
        self._created_clients = []
        self._propagated = []

        def _factory(**kwargs):
            client = _FakeLangfuseClient(**kwargs)
            self._created_clients.append(client)
            return client

        @contextmanager
        def _propagate_attributes(**kwargs):
            self._propagated.append(kwargs)
            yield

        self._fake_module.Langfuse = _factory
        self._fake_module.propagate_attributes = _propagate_attributes

    def tearDown(self):
        reset_langfuse_state()

    def test_noop_without_credentials(self):
        with patch.dict(os.environ, {"LANGFUSE_PUBLIC_KEY": "", "LANGFUSE_SECRET_KEY": ""}, clear=False):
            with langfuse_trace("compliance-query", session_id="s1", input_data="kyc?") as trace:
                self.assertIsNone(trace)
                self.assertIsNone(get_current_langfuse_trace())
                langfuse_span(trace, "intent", "SupervisorAgent")
                langfuse_generation(trace, "gen", "gemini", "p", "c")
                langfuse_update_trace(trace, output="done")

    def test_noop_when_disabled_flag(self):
        env = {
            "LANGFUSE_PUBLIC_KEY": "pk-test",
            "LANGFUSE_SECRET_KEY": "sk-test",
            "LANGFUSE_TRACING_ENABLED": "false",
        }
        with patch.dict(os.environ, env, clear=False), patch.dict(sys.modules, {"langfuse": self._fake_module}):
            with langfuse_trace("compliance-query", session_id="s2") as trace:
                self.assertIsNone(trace)
            self.assertEqual(len(self._created_clients), 0)

    def test_base_url_fallback_and_us_region(self):
        env = {
            "LANGFUSE_PUBLIC_KEY": "pk-test",
            "LANGFUSE_SECRET_KEY": "sk-test",
            "LANGFUSE_HOST": "",
            "LANGFUSE_BASE_URL": "https://us.cloud.langfuse.com",
            "LANGFUSE_TRACING_ENABLED": "true",
        }
        with patch.dict(os.environ, env, clear=False), patch.dict(sys.modules, {"langfuse": self._fake_module}):
            with langfuse_trace("compliance-query", session_id="s-us") as trace:
                self.assertIsNotNone(trace)
            self.assertEqual(self._created_clients[0].init_kwargs["base_url"], "https://us.cloud.langfuse.com")

    def test_contextvar_and_otel_bridge_emission(self):
        env = {
            "LANGFUSE_PUBLIC_KEY": "pk-test",
            "LANGFUSE_SECRET_KEY": "sk-test",
            "LANGFUSE_BASE_URL": "https://us.cloud.langfuse.com",
            "LANGFUSE_TRACING_ENABLED": "true",
        }
        with patch.dict(os.environ, env, clear=False), patch.dict(sys.modules, {"langfuse": self._fake_module}):
            with langfuse_trace(
                "compliance-query",
                session_id="s3",
                user_id="compliance",
                metadata={"orchestrator": "v1"},
                input_data="What is V-CIP?",
            ) as trace:
                self.assertIsNotNone(trace)
                self.assertIs(get_current_langfuse_trace(), trace)
                with trace_agent_span("intent_decomposition", "SupervisorAgent", "gemini-2.0-flash-lite") as span:
                    span.set_attribute("gen_ai.intent", "compliance_query")
                    span.set_attribute("gen_ai.output", "kyc")
                langfuse_generation(
                    None,
                    "synthesizer_llm_call",
                    "gemini-2.0-flash",
                    "prompt",
                    "answer",
                    prompt_tokens=12,
                    completion_tokens=24,
                    latency_ms=55.5,
                )
                langfuse_update_trace(None, output="final answer", metadata={"model_used": "gemini-2.0-flash"})

            self.assertIsNone(get_current_langfuse_trace())
            client = self._created_clients[0]
            self.assertEqual(client.flush_calls, 1)
            self.assertTrue(trace.ended)
            self.assertEqual(self._propagated[0]["session_id"], "s3")
            self.assertEqual(self._propagated[0]["user_id"], "compliance")
            # Root + child timed span created via start_as_current_observation
            self.assertEqual(len(client.all_observations), 2)
            child_span = client.all_observations[1]
            self.assertEqual(child_span.kwargs["name"], "intent_decomposition")
            self.assertTrue(child_span.ended)
            self.assertEqual(child_span.updates[0]["metadata"]["agent"], "SupervisorAgent")
            # Generation recorded via start_observation(as_type="generation", ...) with latency & cost
            self.assertEqual(len(trace.children), 1)
            gen = trace.children[0]
            self.assertEqual(gen.kwargs["as_type"], "generation")
            self.assertEqual(gen.kwargs["usage_details"], {"input": 12, "output": 24, "total": 36})
            self.assertTrue(gen.ended)
            self.assertEqual(gen.end_time, 1_700_000_000_000_000_000 + int(55.5 * 1_000_000))
            # Root output updated cleanly
            self.assertEqual(trace.updates[0]["output"], "final answer")

    def test_cost_calculation_and_explicit_feedback_scores(self):
        self.assertEqual(extract_litellm_cost_header({"X-LiteLLM-Response-Cost": "1.395e-05"}), 1.395e-05)
        self.assertIsNone(extract_litellm_cost_header({"x-litellm-response-cost": "None"}))

        groq_cost = compute_cost_details("groq/openai/gpt-oss-120b", prompt_tokens=73, completion_tokens=5, total_cost_override=1.395e-05)
        self.assertEqual(groq_cost["total"], 1.395e-05)
        self.assertAlmostEqual(groq_cost["input"] + groq_cost["output"], groq_cost["total"], places=9)

        azure_cost = compute_cost_details("azure-openai-direct (gpt-5.4-nano)", prompt_tokens=1000, completion_tokens=500)
        self.assertAlmostEqual(azure_cost["input"], 0.0002, places=8)
        self.assertAlmostEqual(azure_cost["output"], 0.000625, places=8)
        self.assertAlmostEqual(azure_cost["total"], 0.000825, places=8)

        slm_cost = compute_cost_details("qwen2.5:0.5b (sovereign-slm)", prompt_tokens=100, completion_tokens=50)
        self.assertEqual(slm_cost, {"input": 0.0, "output": 0.0, "total": 0.0})

        env = {
            "LANGFUSE_PUBLIC_KEY": "pk-test",
            "LANGFUSE_SECRET_KEY": "sk-test",
            "LANGFUSE_TRACING_ENABLED": "true",
        }
        with patch.dict(os.environ, env, clear=False), patch.dict(sys.modules, {"langfuse": self._fake_module}):
            ok = langfuse_score_trace(
                name="user_feedback",
                value=1.0,
                data_type="NUMERIC",
                comment="Helpful citation",
                trace_id="trace-xyz-123",
            )
            self.assertTrue(ok)
            self.assertEqual(len(self._created_clients[0].scores), 1)
            self.assertEqual(self._created_clients[0].scores[0]["trace_id"], "trace-xyz-123")
            self.assertEqual(self._created_clients[0].scores[0]["value"], 1.0)

    def test_orchestrators_v1_and_v2_emit_traces(self):
        env = {
            "LANGFUSE_PUBLIC_KEY": "pk-test",
            "LANGFUSE_SECRET_KEY": "sk-test",
            "LANGFUSE_TRACING_ENABLED": "true",
        }
        with patch.dict(os.environ, env, clear=False), patch.dict(sys.modules, {"langfuse": self._fake_module}):
            res_v1 = asyncio.run(
                MultiAgentOrchestrator.run(
                    sanitized_query="What are the NRI KYC video verification rules?",
                    department="compliance",
                    session_id="sess-v1",
                )
            )
            self.assertTrue(res_v1.get("answer"))

            res_v2 = asyncio.run(
                LangGraphOrchestrator.run(
                    sanitized_query="hello",
                    department="compliance",
                    session_id="sess-v2",
                )
            )
            self.assertEqual(res_v2.get("model_used"), "conversational-intent-router")

            client = self._created_clients[0]
            self.assertEqual(len(client.root_observations), 2)
            # Root + at least 4 agent spans for v1 + root + supervisor span for greeting
            self.assertGreaterEqual(len(client.all_observations), 7)

    def test_langgraph_and_litellm_generation_usage_and_fallback(self):
        import app.services.agents.orchestrator as orch_mod
        import app.services.agents.orchestrator_v2 as orch_v2_mod
        import app.services.agents.supervisor_agent as sup_mod
        import app.services.agents.auditor_agent as aud_mod

        class _FakeResp:
            status_code = 200
            headers = {"x-litellm-response-cost": "0.00014985"}

            def __init__(self, payload_data):
                self._payload = payload_data

            def json(self):
                return self._payload

        class _FakeAsyncClient:
            def __init__(self, *args, **kwargs):
                pass

            async def __aenter__(self):
                return self

            async def __aexit__(self, exc_type, exc, tb):
                return False

            async def post(self, *args, **kwargs):
                model = (kwargs.get("json") or {}).get("model", "")
                if model == "gemini-2.0-flash-lite":
                    return _FakeResp({
                        "model": "gemini/gemini-2.0-flash-lite",
                        "choices": [{"message": {"content": '{"intent":"compliance_query","domains":["kyc"],"sub_tasks":["NRI KYC V-CIP rules"]}'}}],
                        "usage": {"prompt_tokens": 25, "completion_tokens": 15},
                    })
                if model in ("auditor-critic", "gemini-2.0-flash-thinking"):
                    return _FakeResp({
                        "model": "azure/gpt-5.4-nano",
                        "choices": [{"message": {"content": '{"audit_passed": true, "confidence_score": 0.94, "feedback": "Verified"}'}}],
                        "usage": {"prompt_tokens": 30, "completion_tokens": 10},
                    })
                return _FakeResp({
                    "model": "groq/openai/gpt-oss-120b",
                    "choices": [{"message": {"content": "RBI KYC master direction answer."}}],
                    "usage": {"prompt_tokens": 111, "completion_tokens": 222},
                })

        class _FakeHttpx:
            AsyncClient = _FakeAsyncClient

        class _FakeGraph:
            async def ainvoke(self, state):
                s = await orch_v2_mod.supervisor_node(state)
                s = await orch_v2_mod.retriever_node(s)
                s = await orch_v2_mod.auditor_node(s)
                s = await orch_v2_mod.synthesizer_node(s)
                return s

        class _FailingGraph:
            async def ainvoke(self, state):
                raise RuntimeError("simulated graph error")

        env = {
            "LANGFUSE_PUBLIC_KEY": "pk-test",
            "LANGFUSE_SECRET_KEY": "sk-test",
            "LANGFUSE_TRACING_ENABLED": "true",
        }
        with (
            patch.dict(os.environ, env, clear=False),
            patch.dict(sys.modules, {"langfuse": self._fake_module}),
            patch.object(orch_mod, "httpx", _FakeHttpx),
            patch.object(sup_mod, "httpx", _FakeHttpx),
            patch.object(aud_mod, "httpx", _FakeHttpx),
        ):
            with patch.object(orch_v2_mod, "_get_or_compile_graph", return_value=_FakeGraph()):
                res = asyncio.run(
                    LangGraphOrchestrator.run(
                        sanitized_query="What are the NRI KYC video verification rules?",
                        department="compliance",
                        session_id="sess-lg",
                    )
                )
            self.assertEqual(res["model_used"], "groq/openai/gpt-oss-120b:langgraph-v2")
            self.assertEqual(res["trace_id"], "0123456789abcdef0123456789abcdef")
            client = self._created_clients[0]
            lg_trace = client.root_observations[0]
            self.assertEqual(lg_trace.kwargs["name"], "compliance-query-v2")
            # Live timed generation observations for Supervisor, Auditor, and Synthesizer
            gen_names = [g.kwargs["name"] for g in client.generations]
            self.assertIn("supervisor_planner_llm", gen_names)
            self.assertIn("auditor_llm_call", gen_names)
            self.assertIn("synthesizer_llm_call", gen_names)
            synth_gen = [g for g in client.generations if g.kwargs["name"] == "synthesizer_llm_call"][0]
            self.assertTrue(synth_gen.ended)
            self.assertEqual(synth_gen.updates[0]["usage_details"], {"input": 111, "output": 222, "total": 333})
            self.assertEqual(synth_gen.updates[0]["cost_details"]["total"], 0.00014985)
            self.assertEqual(len(lg_trace.updates), 1)
            # Automated quality scores emitted on trace
            score_map = {s["name"]: s["value"] for s in client.scores}
            self.assertEqual(score_map.get("citation_verified"), 1)
            self.assertEqual(score_map.get("audit_confidence"), 0.94)

            # Fallback cleanly resets LangGraph ContextVar and lets v1 emit a clean trace
            with patch.object(orch_v2_mod, "_get_or_compile_graph", return_value=_FailingGraph()):
                res_fb = asyncio.run(
                    LangGraphOrchestrator.run(
                        sanitized_query="hello",
                        department="compliance",
                        session_id="sess-fb",
                    )
                )
            self.assertEqual(res_fb["model_used"], "conversational-intent-router")
            self.assertIsNone(get_current_langfuse_trace())
            self.assertEqual(len(client.root_observations), 3)  # failed v2 trace + recovered v1 trace

    def test_semantic_cache_hit_preserves_suggestions_and_emits_trace_id(self):
        from app.services.semantic_cache import (
            _SEMANTIC_CACHE_STORE,
            lookup_semantic_cache,
            store_semantic_cache,
        )
        from app.services.telemetry import langfuse_record_cache_hit

        _SEMANTIC_CACHE_STORE.clear()
        env = {
            "LANGFUSE_PUBLIC_KEY": "pk-test",
            "LANGFUSE_SECRET_KEY": "sk-test",
            "LANGFUSE_TRACING_ENABLED": "true",
        }
        with patch.dict(os.environ, env, clear=False), patch.dict(sys.modules, {"langfuse": self._fake_module}):
            store_semantic_cache(
                query="Can a bank store transaction data in a public overseas cloud?",
                answer="No, payment system data must be stored in India.",
                citations=[{"circular_no": "RBI/2023-24/108", "title": "Localization", "clause": "8.1", "text": "..."}],
                pii_redacted=[],
                model_used="gemini-2.0-flash",
                trace_id="orig-trace-1234",
                suggested_queries=["Follow-up Q1", "Follow-up Q2"],
            )
            hit = lookup_semantic_cache("Can a bank store transaction data in a public overseas cloud?")
            self.assertIsNotNone(hit)
            self.assertEqual(hit["trace_id"], "orig-trace-1234")
            self.assertEqual(hit["suggested_queries"], ["Follow-up Q1", "Follow-up Q2"])

            cache_trace_id = langfuse_record_cache_hit(
                query="Can a bank store transaction data in a public overseas cloud?",
                cached_result=hit,
                endpoint_name="compliance-query",
                session_id="sess-cache",
                latency_ms=1.25,
            )
            self.assertEqual(cache_trace_id, "0123456789abcdef0123456789abcdef")
            self.assertEqual(self._created_clients[0].scores[-1]["name"], "cache_hit")


if __name__ == "__main__":
    unittest.main(verbosity=2)
