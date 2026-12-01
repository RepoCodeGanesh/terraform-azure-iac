"""Unit tests for Qdrant hybrid search, persistent L2 cache, gen_ai.* OTel, and MCP Streamable HTTP."""

import os
import sys
import types
import unittest
from types import SimpleNamespace
from unittest.mock import patch

BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)


class _FakeQdrantClient:
    def __init__(self):
        self.collections = {}
        self.upserts = []
        self.queries = []
        self.deleted_filters = []

    def get_collections(self):
        return SimpleNamespace(
            collections=[SimpleNamespace(name=n) for n in self.collections.keys()]
        )

    def get_collection(self, name):
        return self.collections[name]

    def create_collection(self, collection_name, vectors_config=None, sparse_vectors_config=None):
        self.collections[collection_name] = SimpleNamespace(
            config=SimpleNamespace(
                params=SimpleNamespace(
                    vectors=vectors_config,
                    sparse_vectors=sparse_vectors_config,
                )
            )
        )

    def delete_collection(self, collection_name):
        self.collections.pop(collection_name, None)

    def count(self, collection_name):
        total = sum(len(pts) for cname, pts in self.upserts if cname == collection_name)
        return SimpleNamespace(count=total)

    def upsert(self, collection_name, points):
        self.upserts.append((collection_name, list(points)))

    def query_points(self, collection_name, **kwargs):
        self.queries.append((collection_name, kwargs))
        stored = []
        for cname, pts in self.upserts:
            if cname == collection_name:
                stored.extend(pts)
        limit = kwargs.get("limit", 3)
        out = [
            SimpleNamespace(id=pt.id, score=0.96, payload=dict(pt.payload))
            for pt in stored[:limit]
        ]
        return SimpleNamespace(points=out)

    def delete(self, collection_name, points_selector=None):
        self.deleted_filters.append((collection_name, points_selector))


class _FakeQModelObj:
    def __init__(self, **kwargs):
        for k, v in kwargs.items():
            setattr(self, k, v)


def _fake_qmodels():
    return SimpleNamespace(
        VectorParams=lambda **kw: _FakeQModelObj(**kw),
        SparseVectorParams=lambda **kw: _FakeQModelObj(**kw),
        SparseVector=lambda **kw: _FakeQModelObj(**kw),
        PointStruct=lambda **kw: _FakeQModelObj(**kw),
        Prefetch=lambda **kw: _FakeQModelObj(**kw),
        FusionQuery=lambda **kw: _FakeQModelObj(**kw),
        Filter=lambda **kw: _FakeQModelObj(**kw),
        FieldCondition=lambda **kw: _FakeQModelObj(**kw),
        MatchValue=lambda **kw: _FakeQModelObj(**kw),
        FilterSelector=lambda **kw: _FakeQModelObj(**kw),
        Distance=SimpleNamespace(COSINE="Cosine"),
        Fusion=SimpleNamespace(RRF="rrf"),
    )


class TestPlatformUpgrades(unittest.TestCase):
    def test_qdrant_hybrid_upsert_and_rrf_search_no_zero_vectors(self):
        import app.services.qdrant_service as qs

        fake_client = _FakeQdrantClient()
        qmodels_obj = qs.qmodels or _fake_qmodels()
        sample_clauses = [
            {
                "circular_no": "RBI/2023-24/108",
                "title": "IT Governance",
                "clause": "Section 8.1 Data Localization",
                "text": "Banking transaction data must reside in India.",
            }
        ]

        idx, vals = qs.compute_sparse_vector("Banking data localization India")
        self.assertGreater(len(idx), 0)
        self.assertEqual(len(idx), len(vals))
        self.assertEqual(idx, sorted(idx))

        with patch.object(qs, "get_qdrant_client", return_value=fake_client), \
             patch.object(qs, "qmodels", qmodels_obj), \
             patch.object(qs, "embed_texts_dense", return_value=[[0.25] * qs.EMBED_DIM]), \
             patch.object(qs, "embed_text_dense", return_value=[0.25] * qs.EMBED_DIM):
            qs._QDRANT_HYBRID_SYNCED = False
            qs.upsert_clauses_to_qdrant(sample_clauses)

            self.assertEqual(len(fake_client.upserts), 1)
            _, pts = fake_client.upserts[0]
            self.assertEqual(len(pts), 1)
            self.assertIn("dense", pts[0].vector)
            self.assertIn("sparse", pts[0].vector)
            self.assertNotEqual(sum(abs(x) for x in pts[0].vector["dense"]), 0.0)

            hits = qs.search_rbi_clauses_sync("Can a bank store data overseas?", limit=2)
            self.assertEqual(len(hits), 1)
            self.assertEqual(hits[0]["retrieval_backend"], "qdrant-hybrid-rrf")
            self.assertEqual(fake_client.queries[-1][0], qs.settings.QDRANT_COLLECTION)

    def test_semantic_cache_persists_in_qdrant_across_ram_clear(self):
        import app.services.semantic_cache as sc

        fake_client = _FakeQdrantClient()
        qmodels_obj = sc.qmodels or _fake_qmodels()
        sc._SEMANTIC_CACHE_STORE.clear()
        with patch.object(sc, "get_qdrant_client", return_value=fake_client), \
             patch.object(sc, "qmodels", qmodels_obj), \
             patch.object(sc, "embed_text_dense", return_value=[0.5] * sc.EMBED_DIM):
            sc.store_semantic_cache(
                query="What is V-CIP KYC geo check rule?",
                answer="Customer must be physically located in India during V-CIP.",
                citations=[{"circular_no": "RBI/KYC", "title": "KYC", "clause": "V-CIP", "text": "..."}],
                pii_redacted=[],
                model_used="gemini-2.0-flash",
                trace_id="trace-cached-777",
                suggested_queries=["Q1", "Q2"],
            )
            # Simulate pod restart by clearing L1 RAM cache
            sc._SEMANTIC_CACHE_STORE.clear()
            hit = sc.lookup_semantic_cache("What is V-CIP KYC geo check rule?")
            self.assertIsNotNone(hit)
            self.assertTrue(hit["cached"])
            self.assertEqual(hit["trace_id"], "trace-cached-777")
            self.assertEqual(hit["suggested_queries"], ["Q1", "Q2"])

    def test_genai_otel_semantic_conventions(self):
        from app.core.telemetry import GenAISpan, infer_genai_provider

        self.assertEqual(infer_genai_provider("gemini-2.0-flash"), "google.gemini")
        self.assertEqual(infer_genai_provider("groq/openai/gpt-oss-120b"), "groq")
        self.assertEqual(infer_genai_provider("gpt-5.4-nano"), "azure.openai")

        span = GenAISpan("execute_tool", "FastMCP", "mcp-streamable-http")
        span.record_token_usage(12, 34)
        span.end("OK")
        self.assertEqual(span.attributes["gen_ai.provider.name"], "fastmcp")
        self.assertEqual(span.attributes["gen_ai.operation.name"], "execute_tool")
        self.assertEqual(span.attributes["gen_ai.usage.input_tokens"], 12)
        self.assertEqual(span.attributes["gen_ai.usage.output_tokens"], 34)

    def test_mcp_client_builds_streamable_http_and_sse_with_auth(self):
        # Provide lightweight stub for fastmcp if absent locally
        fake_transports = types.ModuleType("fastmcp.client.transports")

        class _FakeStreamable:
            def __init__(self, url, auth=None, **kw):
                self.url = url
                self.auth = auth

        class _FakeSSE:
            def __init__(self, url, headers=None, **kw):
                self.url = url
                self.headers = headers

        fake_transports.StreamableHttpTransport = _FakeStreamable
        fake_transports.SSETransport = _FakeSSE
        fake_fastmcp = types.ModuleType("fastmcp")
        fake_fastmcp.Client = object

        with patch.dict(
            sys.modules,
            {
                "fastmcp": fake_fastmcp,
                "fastmcp.client": types.ModuleType("fastmcp.client"),
                "fastmcp.client.transports": fake_transports,
            },
        ):
            import importlib
            import app.services.mcp_client as mc

            importlib.reload(mc)
            with patch.dict(
                os.environ,
                {"MCP_SERVER_URL": "http://bankc-mcp-server:8080/mcp", "MCP_AUTH_TOKEN": "tok-123"},
                clear=False,
            ):
                t = mc._build_mcp_transport()
                self.assertEqual(t.url, "http://bankc-mcp-server:8080/mcp")
                self.assertEqual(t.auth, "tok-123")

            with patch.dict(
                os.environ,
                {"MCP_SERVER_URL": "http://bankc-mcp-server:8080/sse", "MCP_AUTH_TOKEN": "tok-123"},
                clear=False,
            ):
                t_sse = mc._build_mcp_transport()
                self.assertEqual(t_sse.url, "http://bankc-mcp-server:8080/sse")
                self.assertEqual(t_sse.headers["Authorization"], "Bearer tok-123")


if __name__ == "__main__":
    unittest.main(verbosity=2)
