"""
BankCompliance AI — Governed Semantic Vector Cache Service
===========================================================
Two-tier semantic caching layer:
  1. L1 in-process cache (`_SEMANTIC_CACHE_STORE`) for sub-millisecond hot hits & unit tests.
  2. L2 persistent Qdrant collection (`semantic_cache_entries`) with 768-dim Cosine similarity,
     corpus-version binding, model-scope isolation, and TTL expiration across pod restarts.
"""

import hashlib
import logging
import math
import os
import re
import time
import uuid
from typing import Any, Dict, List, Optional, Tuple

from app.services.qdrant_service import EMBED_DIM, embed_text_dense, get_qdrant_client, qmodels

logger = logging.getLogger(__name__)

CURRENT_CORPUS_VERSION = "2026.08.20.1"
DEFAULT_SIMILARITY_THRESHOLD = 0.90
CACHE_TTL_SECONDS = 7200  # 2 hours
SEMANTIC_CACHE_COLLECTION = os.getenv("QDRANT_CACHE_COLLECTION", "semantic_cache_entries")

# Fast in-process L1 vector cache registry
_SEMANTIC_CACHE_STORE: List[Dict[str, Any]] = []


def _simple_tokenize(text: str) -> List[str]:
    """Tokenize text into lowercase alphanumeric tokens."""
    return [w for w in re.findall(r"[a-zA-Z0-9\-_]+", text.lower()) if len(w) > 2]


def _compute_sparse_embedding(text: str) -> Dict[str, float]:
    """Computes a normalized term-frequency map for fast L1 cosine comparison."""
    tokens = _simple_tokenize(text)
    if not tokens:
        return {}

    tf: Dict[str, float] = {}
    for t in tokens:
        tf[t] = tf.get(t, 0.0) + 1.0

    norm = math.sqrt(sum(v * v for v in tf.values()))
    if norm > 0:
        for t in tf:
            tf[t] /= norm
    return tf


def _cosine_similarity(vec1: Dict[str, float], vec2: Dict[str, float]) -> float:
    """Computes cosine similarity between two normalized sparse vector dictionaries."""
    if not vec1 or not vec2:
        return 0.0
    common_terms = set(vec1.keys()) & set(vec2.keys())
    dot_product = sum(vec1[t] * vec2[t] for t in common_terms)
    return max(0.0, min(1.0, dot_product))


def should_bypass_cache(query: str) -> Tuple[bool, Optional[str]]:
    """Checks if a query requires live non-cached regulatory evaluation."""
    query_lower = query.lower()
    temporal_patterns = [
        r"\bas of\b",
        r"\bpost[- ]202[0-9]\b",
        r"\brecent(ly)?\b",
        r"\blatest amendment\b",
        r"\bnew circular\b",
        r"\bnotification date\b",
        r"\beffective date\b",
    ]
    for pattern in temporal_patterns:
        if re.search(pattern, query_lower):
            return True, f"Temporal anchor detected ({pattern})"

    if re.search(r"rbi\s*[/:\-]\s*[0-9]{4}", query_lower) and re.search(r"(latest|recent|new|amended)", query_lower):
        return True, "Circular ID with recency qualifier detected"

    return False, None


def _ensure_qdrant_cache_collection(client: Any) -> bool:
    if not client or not qmodels:
        return False
    try:
        cols = [c.name for c in client.get_collections().collections]
        if SEMANTIC_CACHE_COLLECTION not in cols:
            client.create_collection(
                collection_name=SEMANTIC_CACHE_COLLECTION,
                vectors_config=qmodels.VectorParams(size=EMBED_DIM, distance=qmodels.Distance.COSINE),
            )
            logger.info("Created persistent Qdrant semantic cache collection: %s", SEMANTIC_CACHE_COLLECTION)
        return True
    except Exception as exc:
        logger.debug("Qdrant semantic cache collection init skipped: %s", exc)
        return False


def _format_cache_hit(entry: Dict[str, Any], score: float, model_scope: Optional[str], query: str, layer: str) -> Dict[str, Any]:
    _FINOPS_STATS["hits"] += 1
    _FINOPS_STATS["tokens_saved_estimate"] += 1500
    _FINOPS_STATS["usd_saved_estimate"] += 0.0035
    logger.info(
        "🎯 Semantic Cache HIT [%s] (Score: %.3f, Scope: %s) for query: '%s...'",
        layer, score, model_scope, query[:50],
    )
    return {
        "answer": entry["answer"],
        "citations": entry["citations"],
        "pii_redacted": entry.get("pii_redacted", []),
        "model_used": f"{entry['model_used']} (semantic-cache-hit)",
        "similarity_score": round(score, 3),
        "cached": True,
        "corpus_version": entry.get("corpus_version", CURRENT_CORPUS_VERSION),
        "trace_id": entry.get("trace_id"),
        "suggested_queries": entry.get("suggested_queries", []),
    }


def _lookup_qdrant_cache(
    query: str,
    department: str,
    threshold: float,
    corpus_version: str,
    model_scope: Optional[str],
) -> Optional[Dict[str, Any]]:
    client = get_qdrant_client()
    if not client or not qmodels:
        return None
    dense_vec = embed_text_dense(query)
    if dense_vec is None or not _ensure_qdrant_cache_collection(client):
        return None

    try:
        must = [
            qmodels.FieldCondition(key="corpus_version", match=qmodels.MatchValue(value=corpus_version)),
            qmodels.FieldCondition(key="department", match=qmodels.MatchValue(value=department)),
        ]
        if model_scope:
            must.append(qmodels.FieldCondition(key="model_scope", match=qmodels.MatchValue(value=model_scope)))

        res = client.query_points(
            collection_name=SEMANTIC_CACHE_COLLECTION,
            query=dense_vec,
            query_filter=qmodels.Filter(must=must),
            score_threshold=threshold,
            limit=1,
            with_payload=True,
        )
        points = getattr(res, "points", []) or []
        if not points:
            return None

        payload = dict(getattr(points[0], "payload", {}) or {})
        if time.time() - float(payload.get("created_at", 0)) > CACHE_TTL_SECONDS:
            return None

        # Promote L2 Qdrant entry into L1 RAM cache for faster subsequent hits
        payload["embedding"] = _compute_sparse_embedding(query)
        if len(_SEMANTIC_CACHE_STORE) < 1000:
            _SEMANTIC_CACHE_STORE.append(payload)
        return _format_cache_hit(payload, float(getattr(points[0], "score", 1.0)), model_scope, query, "L2-Qdrant")
    except Exception as exc:
        logger.debug("Qdrant semantic cache lookup skipped: %s", exc)
        return None


def lookup_semantic_cache(
    query: str,
    department: str = "compliance",
    threshold: float = DEFAULT_SIMILARITY_THRESHOLD,
    corpus_version: str = CURRENT_CORPUS_VERSION,
    model_scope: Optional[str] = "cloud",
) -> Optional[Dict[str, Any]]:
    """Searches L1 RAM and L2 persistent Qdrant cache matching active corpus version & scope."""
    bypass, reason = should_bypass_cache(query)
    if bypass:
        logger.info("⚡ Semantic cache bypassed: %s", reason)
        _FINOPS_STATS["lookups"] += 1
        _FINOPS_STATS["bypasses"] += 1
        return None

    _FINOPS_STATS["lookups"] += 1
    query_vec = _compute_sparse_embedding(query)
    if not query_vec:
        return None

    now = time.time()
    best_match = None
    best_score = 0.0

    for entry in _SEMANTIC_CACHE_STORE:
        if entry.get("corpus_version") != corpus_version:
            continue
        if model_scope and entry.get("model_scope") != model_scope:
            continue
        if now - entry.get("created_at", 0) > CACHE_TTL_SECONDS:
            continue
        if entry.get("department") != department:
            continue

        score = _cosine_similarity(query_vec, entry["embedding"])
        if score > best_score and score >= threshold:
            best_score = score
            best_match = entry

    if best_match:
        return _format_cache_hit(best_match, best_score, model_scope, query, "L1-RAM")

    l2_hit = _lookup_qdrant_cache(query, department, threshold, corpus_version, model_scope)
    if l2_hit:
        return l2_hit

    _FINOPS_STATS["misses"] += 1
    return None


def store_semantic_cache(
    query: str,
    answer: str,
    citations: List[Any],
    pii_redacted: List[str],
    model_used: str,
    department: str = "compliance",
    corpus_version: str = CURRENT_CORPUS_VERSION,
    model_scope: Optional[str] = "cloud",
    trace_id: Optional[str] = None,
    suggested_queries: Optional[List[str]] = None,
) -> None:
    """Stores validated query-response pair in L1 RAM and persistent Qdrant cache."""
    if not citations or "cannot establish" in answer.lower():
        return

    query_vec = _compute_sparse_embedding(query)
    if not query_vec:
        return

    cache_key = f"{corpus_version}:{model_scope}:{department}:{query}"
    entry = {
        "id": hashlib.sha256(cache_key.encode()).hexdigest()[:16],
        "query": query,
        "embedding": query_vec,
        "answer": answer,
        "citations": citations,
        "pii_redacted": pii_redacted,
        "model_used": model_used,
        "model_scope": model_scope,
        "department": department,
        "corpus_version": corpus_version,
        "trace_id": trace_id,
        "suggested_queries": suggested_queries or [],
        "created_at": time.time(),
    }

    if len(_SEMANTIC_CACHE_STORE) >= 1000:
        _SEMANTIC_CACHE_STORE.pop(0)
    _SEMANTIC_CACHE_STORE.append(entry)

    # Best-effort L2 persistence in Qdrant
    client = get_qdrant_client()
    if client and qmodels and _ensure_qdrant_cache_collection(client):
        dense_vec = embed_text_dense(query)
        if dense_vec is not None:
            try:
                q_payload = {k: v for k, v in entry.items() if k != "embedding"}
                client.upsert(
                    collection_name=SEMANTIC_CACHE_COLLECTION,
                    points=[
                        qmodels.PointStruct(
                            id=str(uuid.uuid5(uuid.NAMESPACE_URL, cache_key)),
                            vector=dense_vec,
                            payload=q_payload,
                        )
                    ],
                )
            except Exception as exc:
                logger.debug("Qdrant semantic cache write skipped: %s", exc)

    logger.info("💾 Stored semantic cache entry for corpus %s (L1 total: %d)", corpus_version, len(_SEMANTIC_CACHE_STORE))


_FINOPS_STATS = {
    "lookups": 0,
    "hits": 0,
    "misses": 0,
    "bypasses": 0,
    "tokens_saved_estimate": 0,
    "usd_saved_estimate": 0.0,
}


def get_cache_finops_summary() -> Dict[str, Any]:
    """Returns real-time FinOps metrics on semantic cache performance and cost avoidance."""
    total = max(1, _FINOPS_STATS["lookups"])
    hit_rate = round((_FINOPS_STATS["hits"] / total) * 100, 2)
    return {
        "cache_entries_count": len(_SEMANTIC_CACHE_STORE),
        "total_lookups": _FINOPS_STATS["lookups"],
        "cache_hits": _FINOPS_STATS["hits"],
        "cache_misses": _FINOPS_STATS["misses"],
        "bypasses": _FINOPS_STATS["bypasses"],
        "hit_ratio_percent": hit_rate,
        "estimated_tokens_saved": _FINOPS_STATS["tokens_saved_estimate"],
        "estimated_usd_saved": round(_FINOPS_STATS["usd_saved_estimate"], 4),
        "current_corpus_version": CURRENT_CORPUS_VERSION,
        "status": "HEALTHY_OPTIMIZED",
    }


def invalidate_semantic_cache(new_corpus_version: str) -> int:
    """Invalidates L1 and L2 Qdrant cache entries that do not match the new corpus version."""
    global CURRENT_CORPUS_VERSION, _SEMANTIC_CACHE_STORE
    old_count = len(_SEMANTIC_CACHE_STORE)
    CURRENT_CORPUS_VERSION = new_corpus_version
    _SEMANTIC_CACHE_STORE = [e for e in _SEMANTIC_CACHE_STORE if e.get("corpus_version") == new_corpus_version]
    purged = old_count - len(_SEMANTIC_CACHE_STORE)

    client = get_qdrant_client()
    if client and qmodels and _ensure_qdrant_cache_collection(client):
        try:
            client.delete(
                collection_name=SEMANTIC_CACHE_COLLECTION,
                points_selector=qmodels.FilterSelector(
                    filter=qmodels.Filter(
                        must_not=[
                            qmodels.FieldCondition(
                                key="corpus_version",
                                match=qmodels.MatchValue(value=new_corpus_version),
                            )
                        ]
                    )
                ),
            )
        except Exception as exc:
            logger.debug("Qdrant semantic cache invalidation skipped: %s", exc)

    logger.info("🔄 Activated corpus version %s, purged %d stale cache entries.", new_corpus_version, purged)
    return purged
