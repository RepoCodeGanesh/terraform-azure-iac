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
from typing import Any, Dict, Generator, Optional

logger = logging.getLogger("BankCompliance-Langfuse")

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


# ── Live Timed Span Context Manager (for Agent Waterfall) ─────────────────────

@contextmanager
def langfuse_observation(
    name: str,
    agent_name: Optional[str] = None,
    model: Optional[str] = None,
    as_type: str = "span",
    metadata: Optional[Dict[str, Any]] = None,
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
            if as_type == "generation" and model:
                obs_kwargs["model"] = model
            obs = stack.enter_context(lf.start_as_current_observation(**obs_kwargs))
        except Exception as exc:
            logger.debug("Langfuse observation start failed for '%s': %s", name, exc)
            obs = None
        yield obs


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
        span_meta = {
            "agent": agent_name,
            "model": model,
            **(metadata or {}),
        }
        if latency_ms is not None:
            span_meta["duration_ms"] = round(latency_ms, 2)

        obs = active_trace.start_observation(
            as_type="span",
            name=name,
            input=input_data,
            output=output_data,
            metadata=span_meta,
        )
        obs.end()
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
) -> None:
    """
    Records an LLM generation observation within the active Langfuse trace.
    Captures model, prompt/completion, normalized usage_details, and latency.
    """
    active_trace = trace if trace is not None else get_current_langfuse_trace()
    if active_trace is None or not _langfuse_enabled:
        return

    try:
        usage_details: Dict[str, int] = {}
        if prompt_tokens is not None:
            usage_details["input"] = int(prompt_tokens)
        if completion_tokens is not None:
            usage_details["output"] = int(completion_tokens)

        gen_kwargs: Dict[str, Any] = {
            "as_type": "generation",
            "name": name,
            "model": model,
            "input": prompt,
            "output": completion,
        }
        if usage_details:
            gen_kwargs["usage_details"] = usage_details
        if latency_ms is not None:
            gen_kwargs["metadata"] = {"duration_ms": round(latency_ms, 2)}

        gen = active_trace.start_observation(**gen_kwargs)
        gen.end()
    except Exception as exc:
        logger.debug("Langfuse generation recording failed: %s", exc)
