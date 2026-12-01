"""
BankCompliance AI — Langfuse LLM Observability Tracing Service (O1)
====================================================================
Wraps Langfuse Python SDK v5 (OpenTelemetry v4 OTLP ingestion) to provide
per-agent waterfall traces in Langfuse Cloud (https://us.cloud.langfuse.com).

Design Principles:
  1. NEVER fail user requests on tracing errors — all calls are wrapped in
     try/except. Langfuse is purely observational; the request pipeline MUST
     continue even if the tracing backend is unreachable.
  2. Lazy initialization — the Langfuse client is created once on first use
     and cached in the module. If LANGFUSE_PUBLIC_KEY / SECRET_KEY are not
     set (or LANGFUSE_TRACING_ENABLED=false), it degrades gracefully to a no-op.
  3. Observations-first OTel v4 schema — exports spans & generations to
     /api/public/otel/v1/traces (required by Langfuse Cloud after Nov 16, 2026).

Setup:
  1. Sign up FREE at https://us.cloud.langfuse.com (50k traces/month)
  2. Add K8s secret: LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY, LANGFUSE_BASE_URL
  3. Reference secret in backend-deployment.yaml via envFrom secretRef
"""

import os
import logging
from contextlib import ExitStack, contextmanager
from contextvars import ContextVar
from typing import Any, Dict, Generator, Optional, Tuple

from app.core.telemetry import infer_genai_provider

logger = logging.getLogger("BankCompliance-Langfuse")


def _build_genai_metadata(
    operation_name: str,
    model: Optional[str],
    usage_details: Optional[Dict[str, int]] = None,
    extra: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Attaches standard OpenTelemetry GenAI Semantic Convention (`gen_ai.*`) keys."""
    meta: Dict[str, Any] = dict(extra or {})
    if model:
        meta["model"] = model
        meta["gen_ai.request.model"] = model
        meta["gen_ai.provider.name"] = infer_genai_provider(model)
    meta["gen_ai.operation.name"] = operation_name
    if usage_details:
        if "input" in usage_details:
            meta["gen_ai.usage.input_tokens"] = usage_details["input"]
        if "output" in usage_details:
            meta["gen_ai.usage.output_tokens"] = usage_details["output"]
    return meta

# Verified per-token USD rates matching LiteLLM /model/info registry (fallback when response header omitted)
_MODEL_TOKEN_COSTS_USD: Dict[str, Tuple[float, float]] = {
    "gpt-oss-120b": (1.5e-07, 6.0e-07),
    "groq-llama-70b": (1.5e-07, 6.0e-07),
    "gpt-oss-20b": (7.5e-08, 3.0e-07),
    "groq-llama-8b": (7.5e-08, 3.0e-07),
    "gpt-5.4-nano": (2.0e-07, 1.25e-06),
    "gemini-2.0-flash": (0.0, 0.0),
    "qwen2.5": (0.0, 0.0),
    "private-slm": (0.0, 0.0),
}

# ── Lazy Langfuse Client & Per-Request Async Context ─────────────────────────
_langfuse_client = None
_langfuse_enabled = False
_langfuse_initialized = False
_propagate_attributes_fn = None
_current_trace: ContextVar[Optional[Any]] = ContextVar("bankc_langfuse_trace", default=None)


def get_current_langfuse_trace() -> Optional[Any]:
    """Return the active Langfuse root observation for the current asyncio context, if any."""
    return _current_trace.get()


def reset_langfuse_state() -> None:
    """Reset cached Langfuse client state (intended for unit testing)."""
    global _langfuse_client, _langfuse_enabled, _langfuse_initialized, _propagate_attributes_fn
    _langfuse_client = None
    _langfuse_enabled = False
    _langfuse_initialized = False
    _propagate_attributes_fn = None


def _is_tracing_enabled_env() -> bool:
    return os.getenv("LANGFUSE_TRACING_ENABLED", "true").strip().lower() in ("true", "1", "yes")


def _coerce_propagated_metadata(metadata: Optional[Dict[str, Any]]) -> Optional[Dict[str, str]]:
    """Langfuse v5 propagate_attributes requires dict[str, str] values <= 200 chars."""
    if not metadata:
        return None
    coerced = {
        str(k): str(v)[:200]
        for k, v in metadata.items()
        if v is not None
    }
    return coerced or None


def _init_langfuse():
    """Initialise Langfuse v5 client once from environment variables.
    Returns None silently if disabled or credentials are absent (graceful no-op).
    """
    global _langfuse_client, _langfuse_enabled, _langfuse_initialized, _propagate_attributes_fn
    _langfuse_initialized = True

    if not _is_tracing_enabled_env():
        logger.info("LANGFUSE_TRACING_ENABLED is false — LLM tracing disabled.")
        _langfuse_enabled = False
        return None

    public_key = os.getenv("LANGFUSE_PUBLIC_KEY", "")
    secret_key = os.getenv("LANGFUSE_SECRET_KEY", "")
    base_url   = (
        os.getenv("LANGFUSE_BASE_URL")
        or os.getenv("LANGFUSE_HOST")
        or "https://us.cloud.langfuse.com"
    )

    if not public_key or not secret_key:
        logger.info(
            "Langfuse credentials not set — LLM tracing disabled. "
            "Set LANGFUSE_PUBLIC_KEY and LANGFUSE_SECRET_KEY to enable."
        )
        _langfuse_enabled = False
        return None

    try:
        import langfuse as langfuse_mod  # type: ignore

        _propagate_attributes_fn = getattr(langfuse_mod, "propagate_attributes", None)
        _langfuse_client = langfuse_mod.Langfuse(
            public_key=public_key,
            secret_key=secret_key,
            base_url=base_url,
            debug=False,
        )
        _langfuse_enabled = True
        logger.info("✅ Langfuse v5 OTel tracing enabled → %s", base_url)
        return _langfuse_client
    except Exception as exc:
        logger.warning("Langfuse init failed (tracing disabled): %s", exc)
        _langfuse_enabled = False
        return None


def get_langfuse():
    """Return (possibly cached) Langfuse client, or None if unavailable."""
    if not _langfuse_initialized:
        _init_langfuse()
    return _langfuse_client


# ── Trace-Level Context Manager ───────────────────────────────────────────────

@contextmanager
def langfuse_trace(
    name: str,
    session_id: str = "default",
    user_id: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None,
    input_data: Optional[Any] = None,
) -> Generator:
    """
    Context manager that opens a root Langfuse v5 span observation for one
    end-to-end compliance query, propagates session/user/metadata attributes,
    and flushes completed observations on exit.
    Yields the root observation (or None when tracing is disabled).
    """
    lf = get_langfuse()
    root_span = None

    try:
        with ExitStack() as stack:
            if lf and _langfuse_enabled:
                try:
                    root_span = stack.enter_context(
                        lf.start_as_current_observation(
                            as_type="span",
                            name=name,
                            input=input_data,
                            metadata=metadata or {},
                        )
                    )
                    if callable(_propagate_attributes_fn):
                        prop_kwargs: Dict[str, Any] = {
                            "session_id": (session_id or "default")[:200],
                        }
                        if user_id:
                            prop_kwargs["user_id"] = str(user_id)[:200]
                        prop_meta = _coerce_propagated_metadata(metadata)
                        if prop_meta:
                            prop_kwargs["metadata"] = prop_meta
                        stack.enter_context(_propagate_attributes_fn(**prop_kwargs))
                except Exception as exc:
                    logger.debug("Langfuse trace creation failed: %s", exc)
                    root_span = None

            token = _current_trace.set(root_span)
            try:
                yield root_span
            finally:
                _current_trace.reset(token)
    finally:
        # ExitStack has closed root_span first so flush ships root + all children
        try:
            if lf and _langfuse_enabled:
                lf.flush()
        except Exception:
            pass


def langfuse_update_trace(
    trace: Optional[Any] = None,
    output: Optional[Any] = None,
    metadata: Optional[Dict[str, Any]] = None,
) -> None:
    """Safely updates output/metadata on the active root observation."""
    active_trace = trace if trace is not None else get_current_langfuse_trace()
    if active_trace is None or not _langfuse_enabled:
        return

    try:
        update_kwargs: Dict[str, Any] = {}
        if output is not None:
            update_kwargs["output"] = output
        if metadata is not None:
            update_kwargs["metadata"] = metadata
        if update_kwargs:
            active_trace.update(**update_kwargs)
    except Exception as exc:
        logger.debug("Langfuse trace update failed: %s", exc)


def extract_litellm_cost_header(headers: Any) -> Optional[float]:
    """Safely extracts the USD cost reported by LiteLLM's x-litellm-response-cost header."""
    if headers is None:
        return None
    try:
        raw = headers.get("x-litellm-response-cost") or headers.get("X-LiteLLM-Response-Cost")
        if raw is None or str(raw).strip().lower() in ("", "none", "null"):
            return None
        val = float(raw)
        return val if val >= 0.0 else None
    except Exception:
        return None


def _lookup_token_rates(model_name: Optional[str]) -> Optional[Tuple[float, float]]:
    if not model_name:
        return None
    normalized = model_name.lower()
    for pattern, rates in _MODEL_TOKEN_COSTS_USD.items():
        if pattern in normalized:
            return rates
    return None


def compute_cost_details(
    model_name: Optional[str],
    prompt_tokens: Optional[int] = None,
    completion_tokens: Optional[int] = None,
    total_cost_override: Optional[float] = None,
) -> Optional[Dict[str, float]]:
    """Computes Langfuse v5 cost_details ({input, output, total} in USD)."""
    pt = int(prompt_tokens) if prompt_tokens is not None else 0
    ct = int(completion_tokens) if completion_tokens is not None else 0
    rates = _lookup_token_rates(model_name)

    if total_cost_override is not None and total_cost_override >= 0.0:
        total_cost = round(float(total_cost_override), 10)
        if rates and (pt > 0 or ct > 0):
            raw_in = pt * rates[0]
            raw_out = ct * rates[1]
            raw_sum = raw_in + raw_out
            if raw_sum > 0:
                scale = total_cost / raw_sum
                in_cost = round(raw_in * scale, 10)
                out_cost = round(max(0.0, total_cost - in_cost), 10)
                return {"input": in_cost, "output": out_cost, "total": total_cost}
        return {"total": total_cost}

    if rates and (pt > 0 or ct > 0 or rates == (0.0, 0.0)):
        in_cost = round(pt * rates[0], 10)
        out_cost = round(ct * rates[1], 10)
        return {"input": in_cost, "output": out_cost, "total": round(in_cost + out_cost, 10)}
    return None


def _end_observation_with_duration(obs: Any, latency_ms: Optional[float]) -> None:
    """Ends an explicit start_observation() handle, preserving elapsed latency if provided."""
    if latency_ms is not None and latency_ms > 0:
        try:
            otel_span = getattr(obs, "_otel_span", None)
            start_ns = getattr(otel_span, "start_time", None)
            if isinstance(start_ns, (int, float)):
                obs.end(end_time=int(start_ns) + int(float(latency_ms) * 1_000_000))
                return
        except Exception:
            pass
    obs.end()


def langfuse_get_trace_id(trace: Optional[Any] = None) -> Optional[str]:
    """Returns the 32-char OTel/Langfuse trace ID for the active root observation, if any."""
    active_trace = trace if trace is not None else get_current_langfuse_trace()
    if active_trace is None:
        return None
    trace_id = getattr(active_trace, "trace_id", None)
    return str(trace_id) if trace_id else None


def langfuse_score_trace(
    name: str,
    value: Any,
    data_type: str = "NUMERIC",
    comment: Optional[str] = None,
    trace: Optional[Any] = None,
    trace_id: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None,
) -> bool:
    """Records a quality, evaluation, or user-feedback score in Langfuse v5."""
    lf = get_langfuse()
    if not (lf and _langfuse_enabled):
        return False

    try:
        active_trace = trace if trace is not None else get_current_langfuse_trace()
        score_kwargs: Dict[str, Any] = {
            "name": name,
            "value": value,
            "data_type": data_type,
        }
        if comment:
            score_kwargs["comment"] = str(comment)[:500]
        if metadata:
            score_kwargs["metadata"] = metadata

        if active_trace is not None and (
            trace_id is None or getattr(active_trace, "trace_id", None) == trace_id
        ) and hasattr(active_trace, "score_trace"):
            active_trace.score_trace(**score_kwargs)
            return True

        resolved_trace_id = trace_id or langfuse_get_trace_id(active_trace)
        if resolved_trace_id and hasattr(lf, "create_score"):
            lf.create_score(trace_id=resolved_trace_id, **score_kwargs)
            lf.flush()
            return True
    except Exception as exc:
        logger.debug("Langfuse score creation failed for '%s': %s", name, exc)
    return False


# ── Live Timed Span / Generation Context Manager ─────────────────────────────

@contextmanager
def langfuse_observation(
    name: str,
    agent_name: Optional[str] = None,
    model: Optional[str] = None,
    as_type: str = "span",
    metadata: Optional[Dict[str, Any]] = None,
    input_data: Optional[Any] = None,
) -> Generator[Optional[Any], None, None]:
    """
    Opens a timed child observation attached to the current OTel/Langfuse context.
    Yields the observation handle (or None when tracing is inactive).
    """
    lf = get_langfuse()
    active_trace = get_current_langfuse_trace()
    if not (lf and _langfuse_enabled and active_trace is not None):
        yield None
        return

    obs_meta: Dict[str, Any] = dict(metadata or {})
    if agent_name:
        obs_meta["agent"] = agent_name
    if model:
        obs_meta["model"] = model

    with ExitStack() as stack:
        obs = None
        try:
            obs_kwargs: Dict[str, Any] = {
                "as_type": as_type,
                "name": name,
                "metadata": obs_meta,
            }
            if input_data is not None:
                obs_kwargs["input"] = input_data
            if as_type == "generation" and model:
                obs_kwargs["model"] = model
            obs = stack.enter_context(lf.start_as_current_observation(**obs_kwargs))
        except Exception as exc:
            logger.debug("Langfuse observation start failed for '%s': %s", name, exc)
            obs = None
        yield obs


def _build_usage_details(
    prompt_tokens: Optional[int] = None,
    completion_tokens: Optional[int] = None,
    usage: Optional[Dict[str, Any]] = None,
) -> Dict[str, int]:
    """Normalizes OpenAI/LiteLLM token usage dicts into Langfuse usage_details."""
    usage_dict = usage or {}
    pt = prompt_tokens if prompt_tokens is not None else usage_dict.get("prompt_tokens")
    ct = completion_tokens if completion_tokens is not None else usage_dict.get("completion_tokens")
    details: Dict[str, int] = {}
    if pt is not None:
        details["input"] = int(pt)
    if ct is not None:
        details["output"] = int(ct)
    if pt is not None and ct is not None:
        details["total"] = int(pt) + int(ct)
    return details


def finalize_generation_observation(
    obs: Optional[Any],
    *,
    model: str,
    prompt: Optional[Any] = None,
    completion: Optional[Any] = None,
    usage: Optional[Dict[str, Any]] = None,
    response_headers: Any = None,
    started_at: Optional[float] = None,
    latency_ms: Optional[float] = None,
    metadata: Optional[Dict[str, Any]] = None,
) -> None:
    """Updates a live generation observation with final model, tokens, USD cost, and IO."""
    if obs is None or not _langfuse_enabled:
        return
    try:
        import time

        usage_details = _build_usage_details(usage=usage)
        cost_header = extract_litellm_cost_header(response_headers)
        cost_details = compute_cost_details(
            model_name=model,
            prompt_tokens=usage_details.get("input"),
            completion_tokens=usage_details.get("output"),
            total_cost_override=cost_header,
        )
        resolved_latency_ms = latency_ms
        if resolved_latency_ms is None and started_at is not None:
            resolved_latency_ms = (time.time() - started_at) * 1000.0

        update_kwargs: Dict[str, Any] = {"model": model}
        if prompt is not None:
            update_kwargs["input"] = prompt
        if completion is not None:
            update_kwargs["output"] = completion
        if usage_details:
            update_kwargs["usage_details"] = usage_details
        if cost_details:
            update_kwargs["cost_details"] = cost_details

        obs_meta = _build_genai_metadata(
            operation_name="chat",
            model=model,
            usage_details=usage_details,
            extra=metadata,
        )
        if resolved_latency_ms is not None:
            obs_meta["duration_ms"] = round(float(resolved_latency_ms), 2)
        if obs_meta:
            update_kwargs["metadata"] = obs_meta

        obs.update(**update_kwargs)
    except Exception as exc:
        logger.debug("Langfuse generation update failed: %s", exc)


# ── Point Span Helper ─────────────────────────────────────────────────────────

def langfuse_span(
    trace: Optional[Any],
    name: str,
    agent_name: str,
    model: str = "gemini-2.0-flash",
    input_data: Optional[Any] = None,
    output_data: Optional[Any] = None,
    metadata: Optional[Dict[str, Any]] = None,
    latency_ms: Optional[float] = None,
) -> None:
    """
    Records a completed child span on the active Langfuse root observation.
    All errors are silently swallowed — observability MUST NOT break queries.
    """
    active_trace = trace if trace is not None else get_current_langfuse_trace()
    if active_trace is None or not _langfuse_enabled:
        return

    try:
        span_meta = _build_genai_metadata(
            operation_name=name,
            model=model,
            extra={"agent": agent_name, **(metadata or {})},
        )
        if latency_ms is not None:
            span_meta["duration_ms"] = round(latency_ms, 2)

        obs = active_trace.start_observation(
            as_type="span",
            name=name,
            input=input_data,
            output=output_data,
            metadata=span_meta,
        )
        _end_observation_with_duration(obs, latency_ms)
    except Exception as exc:
        logger.debug("Langfuse span creation failed for '%s': %s", name, exc)


# ── LLM Generation Helper ─────────────────────────────────────────────────────

def langfuse_generation(
    trace: Optional[Any],
    name: str,
    model: str,
    prompt: str,
    completion: str,
    prompt_tokens: Optional[int] = None,
    completion_tokens: Optional[int] = None,
    latency_ms: Optional[float] = None,
    cost_override: Optional[float] = None,
) -> None:
    """
    Records an LLM generation observation within the active Langfuse trace.
    Captures model, prompt/completion, normalized usage_details, USD cost_details, and latency.
    """
    active_trace = trace if trace is not None else get_current_langfuse_trace()
    if active_trace is None or not _langfuse_enabled:
        return

    try:
        usage_details = _build_usage_details(
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
        )
        cost_details = compute_cost_details(
            model_name=model,
            prompt_tokens=usage_details.get("input"),
            completion_tokens=usage_details.get("output"),
            total_cost_override=cost_override,
        )

        gen_kwargs: Dict[str, Any] = {
            "as_type": "generation",
            "name": name,
            "model": model,
            "input": prompt,
            "output": completion,
        }
        if usage_details:
            gen_kwargs["usage_details"] = usage_details
        if cost_details:
            gen_kwargs["cost_details"] = cost_details
        gen_meta = _build_genai_metadata(
            operation_name="chat",
            model=model,
            usage_details=usage_details,
        )
        if latency_ms is not None:
            gen_meta["duration_ms"] = round(latency_ms, 2)
        gen_kwargs["metadata"] = gen_meta

        gen = active_trace.start_observation(**gen_kwargs)
        _end_observation_with_duration(gen, latency_ms)
    except Exception as exc:
        logger.debug("Langfuse generation recording failed: %s", exc)


def langfuse_record_cache_hit(
    query: str,
    cached_result: Dict[str, Any],
    endpoint_name: str,
    session_id: Optional[str],
    latency_ms: float,
) -> Optional[str]:
    """Emits a lightweight Langfuse trace for semantic-cache hits and returns its trace_id."""
    trace_id = None
    try:
        with langfuse_trace(
            name=f"{endpoint_name}-cache-hit",
            session_id=session_id or "default-session",
            input_data={"query": query},
            metadata={
                "cached": True,
                "model_used": cached_result.get("model_used"),
                "similarity_score": cached_result.get("similarity_score"),
                "corpus_version": cached_result.get("corpus_version"),
            },
        ) as trace:
            trace_id = langfuse_get_trace_id(trace)
            langfuse_update_trace(
                trace,
                output={"answer_preview": (cached_result.get("answer") or "")[:300]},
                metadata={
                    "cached": True,
                    "latency_ms": latency_ms,
                    "cost_usd": 0.0,
                },
            )
            if trace_id:
                langfuse_score_trace(
                    name="cache_hit",
                    value=1.0,
                    trace_id=trace_id,
                    comment="Semantic vector cache hit",
                    data_type="NUMERIC",
                )
    except Exception as exc:
        logger.debug("Cache-hit Langfuse trace skipped: %s", exc)
    return trace_id or cached_result.get("trace_id")
