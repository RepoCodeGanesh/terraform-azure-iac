"""
Medallion Data Pipeline (Bronze -> Silver -> Gold) for HappyTechies Data & AI Platform.

- Ingests real repo datasets:
    1. app/bank-compliance/eval/eval_results.json
    2. app/tax-advisor/documents/*.md
- Enforces:
    * Governance & Traceability: SHA-256 checksums, source_name, ingested_at_utc, run_id, trace_id
    * Security (DPDP): regex PII masking in Silver before Gold/ML exposure
    * Structured JSON logs (AI-300 / Log Analytics ready)
    * Outputs Gold CSV/JSON ready for Microsoft Fabric Lakehouse Delta table & SQL Analytics Endpoint
- Zero sqlite3 usage.
"""

from __future__ import annotations

import csv
import hashlib
import json
import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_EVAL_FILE = REPO_ROOT / "app" / "bank-compliance" / "eval" / "eval_results.json"
DEFAULT_TAX_DOCS_DIR = REPO_ROOT / "app" / "tax-advisor" / "documents"
DEFAULT_OUTPUT_DIR = Path(__file__).resolve().parent / "artifacts"

# DPDP PII patterns masked in Silver layer
_PII_PATTERNS: list[tuple[str, re.Pattern[str], str]] = [
    ("email", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[REDACTED_EMAIL]"),
    ("pan", re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b"), "[REDACTED_PAN]"),
    ("aadhaar", re.compile(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b"), "[REDACTED_AADHAAR]"),
    ("phone", re.compile(r"(?:\+91[\s-]?)?[6-9]\d{9}\b"), "[REDACTED_PHONE]"),
]


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _log_event(level: str, event: str, run_id: str, trace_id: str, **details: Any) -> None:
    payload = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "level": level,
        "component": "data-platform-medallion",
        "event": event,
        "run_id": run_id,
        "trace_id": trace_id,
        **details,
    }
    print(json.dumps(payload), flush=True)


def mask_pii(text: str) -> tuple[str, int]:
    """Redact common Indian DPDP PII tokens and return (masked_text, redaction_count)."""
    masked = text
    total = 0
    for _, pattern, replacement in _PII_PATTERNS:
        masked, count = pattern.subn(replacement, masked)
        total += count
    return masked, total


def build_medallion(
    eval_file: Path = DEFAULT_EVAL_FILE,
    tax_docs_dir: Path = DEFAULT_TAX_DOCS_DIR,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    run_id: str | None = None,
    trace_id: str | None = None,
) -> dict[str, Any]:
    run_id = run_id or f"run-{uuid.uuid4().hex[:12]}"
    trace_id = trace_id or uuid.uuid4().hex
    ingested_at = datetime.now(timezone.utc).isoformat()
    git_commit = os.getenv("GITHUB_SHA", "local-dev")[:12]

    bronze_dir = output_dir / "bronze"
    silver_dir = output_dir / "silver"
    gold_dir = output_dir / "gold"
    for d in (bronze_dir, silver_dir, gold_dir):
        d.mkdir(parents=True, exist_ok=True)

    _log_event("INFO", "pipeline_started", run_id, trace_id, git_commit=git_commit)

    # ── BRONZE: Raw landing with SHA-256 lineage ─────────────────────────────
    raw_eval_text = eval_file.read_text(encoding="utf-8")
    eval_source_sha = _sha256_text(raw_eval_text)
    eval_data = json.loads(raw_eval_text)
    test_cases = eval_data.get("test_cases", [])
    finops = eval_data.get("finops", {})

    bronze_eval_rows: list[dict[str, Any]] = []
    for tc in test_cases:
        canonical = json.dumps(tc, sort_keys=True)
        bronze_eval_rows.append(
            {
                "source_name": str(eval_file.relative_to(REPO_ROOT)).replace("\\", "/"),
                "source_file_sha256": eval_source_sha,
                "bronze_sha256": _sha256_text(canonical),
                "ingested_at_utc": ingested_at,
                "run_id": run_id,
                "trace_id": trace_id,
                "model_used": finops.get("model_used", "unknown"),
                "estimated_cost_usd": float(finops.get("estimated_cost_usd", 0.0)),
                "payload": tc,
            }
        )

    bronze_doc_rows: list[dict[str, Any]] = []
    if tax_docs_dir.exists():
        for doc_path in sorted(tax_docs_dir.glob("*.md")):
            content = doc_path.read_text(encoding="utf-8")
            bronze_doc_rows.append(
                {
                    "source_name": str(doc_path.relative_to(REPO_ROOT)).replace("\\", "/"),
                    "doc_name": doc_path.name,
                    "size_bytes": len(content.encode("utf-8")),
                    "line_count": len(content.splitlines()),
                    "bronze_sha256": _sha256_text(content),
                    "ingested_at_utc": ingested_at,
                    "run_id": run_id,
                    "trace_id": trace_id,
                }
            )

    (bronze_dir / "eval_events.jsonl").write_text(
        "\n".join(json.dumps(r) for r in bronze_eval_rows) + "\n", encoding="utf-8"
    )
    (bronze_dir / "doc_inventory.jsonl").write_text(
        "\n".join(json.dumps(r) for r in bronze_doc_rows) + "\n", encoding="utf-8"
    )

    # ── SILVER: Deduplicate + DPDP PII mask + lineage preservation ───────────
    seen_ids: set[int] = set()
    silver_rows: list[dict[str, Any]] = []
    total_pii_redactions = 0

    for row in bronze_eval_rows:
        payload = row["payload"]
        case_id = int(payload["id"])
        if case_id in seen_ids:
            continue
        seen_ids.add(case_id)

        masked_query, redactions = mask_pii(str(payload["query"]))
        total_pii_redactions += redactions

        groundedness = float(payload["groundedness"])
        citation_integrity = float(payload["citation_integrity"])
        relevance = float(payload["relevance"])
        security_passed = bool(payload["security_passed"])

        silver_rows.append(
            {
                "case_id": case_id,
                "category": str(payload["category"]),
                "query_masked": masked_query,
                "pii_redactions": redactions,
                "groundedness": round(groundedness, 4),
                "citation_integrity": round(citation_integrity, 4),
                "relevance": round(relevance, 4),
                "avg_ragas_score": round((groundedness + citation_integrity + relevance) / 3.0, 4),
                "security_passed": 1 if security_passed else 0,
                "model_used": row["model_used"],
                "estimated_cost_usd": row["estimated_cost_usd"],
                "bronze_sha256": row["bronze_sha256"],
                "source_file_sha256": row["source_file_sha256"],
                "transform_run_id": run_id,
                "trace_id": trace_id,
                "ingested_at_utc": ingested_at,
                "git_commit": git_commit,
            }
        )

    (silver_dir / "eval_events_clean.jsonl").write_text(
        "\n".join(json.dumps(r) for r in silver_rows) + "\n", encoding="utf-8"
    )

    # ── GOLD: Analytics-ready CSV for Microsoft Fabric Lakehouse / T-SQL ─────
    gold_csv_path = gold_dir / "compliance_eval_gold.csv"
    fieldnames = [
        "case_id",
        "category",
        "query_masked",
        "query_length_chars",
        "groundedness",
        "citation_integrity",
        "relevance",
        "avg_ragas_score",
        "security_passed",
        "needs_human_review",
        "risk_tier",
        "pii_redactions",
        "model_used",
        "estimated_cost_usd",
        "bronze_sha256",
        "source_file_sha256",
        "transform_run_id",
        "trace_id",
        "ingested_at_utc",
        "git_commit",
    ]

    gold_rows: list[dict[str, Any]] = []
    for row in silver_rows:
        needs_review = 1 if (row["avg_ragas_score"] < 4.5 or row["relevance"] < 4.2 or row["security_passed"] == 0) else 0
        if row["security_passed"] == 0 or row["avg_ragas_score"] < 4.0:
            risk_tier = "HIGH"
        elif needs_review == 1:
            risk_tier = "MEDIUM"
        else:
            risk_tier = "LOW"

        gold_rows.append(
            {
                "case_id": row["case_id"],
                "category": row["category"],
                "query_masked": row["query_masked"],
                "query_length_chars": len(row["query_masked"]),
                "groundedness": row["groundedness"],
                "citation_integrity": row["citation_integrity"],
                "relevance": row["relevance"],
                "avg_ragas_score": row["avg_ragas_score"],
                "security_passed": row["security_passed"],
                "needs_human_review": needs_review,
                "risk_tier": risk_tier,
                "pii_redactions": row["pii_redactions"],
                "model_used": row["model_used"],
                "estimated_cost_usd": row["estimated_cost_usd"],
                "bronze_sha256": row["bronze_sha256"],
                "source_file_sha256": row["source_file_sha256"],
                "transform_run_id": row["transform_run_id"],
                "trace_id": row["trace_id"],
                "ingested_at_utc": row["ingested_at_utc"],
                "git_commit": row["git_commit"],
            }
        )

    with gold_csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(gold_rows)

    gold_sha256 = hashlib.sha256(gold_csv_path.read_bytes()).hexdigest()
    summary = {
        "run_id": run_id,
        "trace_id": trace_id,
        "git_commit": git_commit,
        "ingested_at_utc": ingested_at,
        "bronze_eval_count": len(bronze_eval_rows),
        "bronze_doc_count": len(bronze_doc_rows),
        "silver_count": len(silver_rows),
        "gold_count": len(gold_rows),
        "pii_redactions": total_pii_redactions,
        "source_eval_sha256": eval_source_sha,
        "gold_csv_sha256": gold_sha256,
        "gold_csv_path": str(gold_csv_path),
    }
    (gold_dir / "pipeline_telemetry_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    _log_event("INFO", "pipeline_completed", run_id, trace_id, **{k: v for k, v in summary.items() if k not in {"run_id", "trace_id"}})
    return summary


if __name__ == "__main__":
    build_medallion()
