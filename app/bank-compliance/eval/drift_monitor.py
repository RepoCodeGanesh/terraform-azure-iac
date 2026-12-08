"""
BankCompliance AI — Lightweight Data & Quality Drift Monitor (KISS, $0.00)
==========================================================================
Computes three classical MLOps drift checks against golden baselines without
requiring heavyweight tracking servers or GPU embeddings:
  1. Data / Topic Distribution Drift via Population Stability Index (PSI)
  2. Lexical Centroid Shift via normalized TF cosine similarity
  3. Concept / Quality Regression via eval_results.json threshold comparison

Usage:
  py app/bank-compliance/eval/drift_monitor.py
  py app/bank-compliance/eval/drift_monitor.py --fail-on-drift
"""

import argparse
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

EVAL_DIR = Path(__file__).parent
GOLDEN_DATASET_PATH = EVAL_DIR / "golden_dataset.jsonl"
RESULTS_PATH = EVAL_DIR / "eval_results.json"

PSI_MONITOR_THRESHOLD = 0.10
PSI_ALERT_THRESHOLD = 0.20
DEFAULT_MIN_COSINE_SIMILARITY = 0.55


def _load_jsonl(path: Path) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    with open(path, "r", encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def compute_psi(
    expected_counts: Dict[str, int],
    actual_counts: Dict[str, int],
    epsilon: float = 1e-4,
) -> Dict[str, Any]:
    """Computes Population Stability Index (PSI) across discrete categories."""
    categories = sorted(set(expected_counts.keys()) | set(actual_counts.keys()))
    if not categories:
        return {"psi": 0.0, "status": "STABLE", "categories": {}}

    exp_total = max(sum(expected_counts.values()), 1)
    act_total = max(sum(actual_counts.values()), 1)

    total_psi = 0.0
    breakdown: Dict[str, float] = {}
    for cat in categories:
        p = max(expected_counts.get(cat, 0) / exp_total, epsilon)
        q = max(actual_counts.get(cat, 0) / act_total, epsilon)
        contrib = (p - q) * math.log(p / q)
        breakdown[cat] = round(contrib, 6)
        total_psi += contrib

    psi_val = round(total_psi, 6)
    if psi_val >= PSI_ALERT_THRESHOLD:
        status = "DRIFT_ALERT"
    elif psi_val >= PSI_MONITOR_THRESHOLD:
        status = "MONITOR"
    else:
        status = "STABLE"
    return {"psi": psi_val, "status": status, "categories": breakdown}


def _tokenize_tf(texts: Iterable[str]) -> Counter:
    counts: Counter = Counter()
    for text in texts:
        counts.update(re.findall(r"[a-z0-9]{2,}", text.lower()))
    return counts


def compute_cosine_topic_drift(
    baseline_queries: List[str],
    live_queries: List[str],
    min_similarity: float = DEFAULT_MIN_COSINE_SIMILARITY,
) -> Dict[str, Any]:
    """Computes TF centroid cosine similarity and drift distance [0.0, 1.0]."""
    base_vec = _tokenize_tf(baseline_queries)
    live_vec = _tokenize_tf(live_queries)
    if not base_vec or not live_vec:
        return {"cosine_similarity": 0.0, "drift_distance": 1.0, "status": "DRIFT_ALERT"}

    dot = sum(base_vec[k] * live_vec[k] for k in base_vec.keys() & live_vec.keys())
    norm_b = math.sqrt(sum(v * v for v in base_vec.values()))
    norm_l = math.sqrt(sum(v * v for v in live_vec.values()))
    sim = round(dot / (norm_b * norm_l), 6) if norm_b and norm_l else 0.0
    dist = round(max(0.0, 1.0 - sim), 6)
    status = "STABLE" if sim >= min_similarity else "DRIFT_ALERT"
    return {"cosine_similarity": sim, "drift_distance": dist, "status": status}


def evaluate_quality_drift(
    baseline_summary: Dict[str, Any],
    current_summary: Dict[str, Any],
    max_drop: float = 0.35,
) -> Dict[str, Any]:
    """Detects quality or security regression compared against golden eval metrics."""
    deltas: Dict[str, float] = {}
    regressed_metrics: List[str] = []

    for metric in ("avg_groundedness", "avg_citation_integrity", "avg_relevance"):
        base_val = float(baseline_summary.get(metric, 0.0))
        curr_val = float(current_summary.get(metric, 0.0))
        delta = round(curr_val - base_val, 4)
        deltas[metric] = delta
        if base_val - curr_val > max_drop:
            regressed_metrics.append(metric)

    sec_base = float(baseline_summary.get("security_pass_rate", 1.0))
    sec_curr = float(current_summary.get("security_pass_rate", 0.0))
    deltas["security_pass_rate"] = round(sec_curr - sec_base, 4)
    if sec_curr < 1.0:
        regressed_metrics.append("security_pass_rate")

    return {
        "status": "REGRESSION_ALERT" if regressed_metrics else "STABLE",
        "regressed_metrics": regressed_metrics,
        "deltas": deltas,
    }


def run_drift_check(
    golden_path: Path = GOLDEN_DATASET_PATH,
    eval_results_path: Path = RESULTS_PATH,
    live_batch_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Runs PSI, lexical centroid drift, and quality regression checks end to end."""
    golden_rows = _load_jsonl(golden_path)
    live_rows = _load_jsonl(live_batch_path) if live_batch_path else golden_rows

    base_cats = Counter(r.get("category", "general") for r in golden_rows)
    live_cats = Counter(r.get("category", "general") for r in live_rows)
    psi_report = compute_psi(dict(base_cats), dict(live_cats))

    centroid_report = compute_cosine_topic_drift(
        [r.get("query", "") for r in golden_rows],
        [r.get("query", "") for r in live_rows],
    )

    with open(eval_results_path, "r", encoding="utf-8") as handle:
        eval_data = json.load(handle)
    summary = eval_data.get("summary", {})
    thresholds = eval_data.get("thresholds", {})
    baseline_floor = {
        "avg_groundedness": thresholds.get("groundedness", 3.5),
        "avg_citation_integrity": thresholds.get("citation_integrity", 4.0),
        "avg_relevance": thresholds.get("relevance", 3.5),
        "security_pass_rate": thresholds.get("security_pass_rate", 1.0),
    }
    quality_report = evaluate_quality_drift(baseline_floor, summary, max_drop=0.0)

    overall_alert = (
        psi_report["status"] == "DRIFT_ALERT"
        or centroid_report["status"] == "DRIFT_ALERT"
        or quality_report["status"] == "REGRESSION_ALERT"
    )
    return {
        "overall_status": "DRIFT_ALERT" if overall_alert else "STABLE",
        "psi": psi_report,
        "centroid_drift": centroid_report,
        "quality_regression": quality_report,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="BankCompliance AI Lightweight Drift Monitor")
    parser.add_argument("--live-batch", type=Path, default=None, help="Optional JSONL batch of live queries/categories")
    parser.add_argument("--fail-on-drift", action="store_true", help="Exit 1 if drift or regression alert triggers")
    args = parser.parse_args()

    report = run_drift_check(live_batch_path=args.live_batch)
    print(json.dumps(report, indent=2))
    if args.fail_on_drift and report["overall_status"] != "STABLE":
        sys.exit(1)
