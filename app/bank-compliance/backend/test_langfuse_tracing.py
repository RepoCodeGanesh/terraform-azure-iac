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
    get_current_langfuse_trace,
    langfuse_generation,
    langfuse_span,
    langfuse_trace,
    langfuse_update_trace,
    reset_langfuse_state,
)
from app.services.agents.orchestrator import MultiAgentOrchestrator
from app.services.agents.orchestrator_v2 import LangGraphOrchestrator


class _FakeObservation:
    def __init__(self, kwargs):
        self.kwargs = kwargs
        self.updates = []
        self.children = []
        self.ended = False

    def update(self, **kwargs):
        self.updates.append(kwargs)

    def start_observation(self, **kwargs):
        child = _FakeObservation(kwargs)
        self.children.append(child)
        return child

    def end(self):
        self.ended = True


class _FakeLangfuseClient:
    def __init__(self, **kwargs):
        self.init_kwargs = kwargs
        self.root_observations = []
        self.all_observations = []
        self.propagated_calls = []
        self.flush_calls = 0

    @contextmanager
    def start_as_current_observation(self, **kwargs):
        obs = _FakeObservation(kwargs)
        self.all_observations.append(obs)
        if not kwargs.get("metadata", {}).get("agent") and kwargs.get("name", "").startswith("compliance-query"):
            self.root_observations.append(obs)
        try:
            yield obs
        finally:
            obs.end()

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
            # Generation recorded via start_observation(as_type="generation", ...)
            self.assertEqual(len(trace.children), 1)
            gen = trace.children[0]
            self.assertEqual(gen.kwargs["as_type"], "generation")
            self.assertEqual(gen.kwargs["usage_details"], {"input": 12, "output": 24})
            self.assertTrue(gen.ended)
            # Root output updated cleanly
            self.assertEqual(trace.updates[0]["output"], "final answer")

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

        class _FakeResp:
            status_code = 200

            def json(self):
                return {
                    "model": "gemini-2.0-flash",
                    "choices": [{"message": {"content": "RBI KYC master direction answer."}}],
                    "usage": {"prompt_tokens": 111, "completion_tokens": 222},
                }

        class _FakeAsyncClient:
            def __init__(self, *args, **kwargs):
                pass

            async def __aenter__(self):
                return self

            async def __aexit__(self, exc_type, exc, tb):
                return False

            async def post(self, *args, **kwargs):
                return _FakeResp()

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
        with patch.dict(os.environ, env, clear=False), patch.dict(sys.modules, {"langfuse": self._fake_module}), patch.object(orch_mod, "httpx", _FakeHttpx):
            with patch.object(orch_v2_mod, "_get_or_compile_graph", return_value=_FakeGraph()):
                res = asyncio.run(
                    LangGraphOrchestrator.run(
                        sanitized_query="What are the NRI KYC video verification rules?",
                        department="compliance",
                        session_id="sess-lg",
                    )
                )
            self.assertEqual(res["model_used"], "gemini-2.0-flash:langgraph-v2")
            client = self._created_clients[0]
            lg_trace = client.root_observations[0]
            self.assertEqual(lg_trace.kwargs["name"], "compliance-query-v2")
            self.assertEqual(len(lg_trace.children), 1)
            self.assertEqual(lg_trace.children[0].kwargs["usage_details"], {"input": 111, "output": 222})
            self.assertEqual(len(lg_trace.updates), 1)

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


if __name__ == "__main__":
    unittest.main(verbosity=2)
