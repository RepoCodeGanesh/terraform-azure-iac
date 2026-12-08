"""Unit tests for BankCompliance serverless MLflow logging hook and PSI/Cosine Drift Monitor."""

import json
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

EVAL_DIR = Path(__file__).parent
if str(EVAL_DIR) not in sys.path:
    sys.path.insert(0, str(EVAL_DIR))

import drift_monitor
import evaluate


class _FakeRunInfo:
    run_id = "run-mlflow-001"


class _FakeRunCtx:
    info = _FakeRunInfo()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class TestMLOpsEvalAndDrift(unittest.TestCase):
    def test_mlflow_hook_graceful_fallback_when_absent(self):
        with patch.dict(sys.modules, {"mlflow": None}):
            res = evaluate.log_eval_to_mlflow(
                summary={"avg_groundedness": 4.6, "avg_citation_integrity": 4.9, "avg_relevance": 4.5, "security_pass_rate": 1.0, "all_passed": True},
                finops_data={"estimated_cost_usd": 0.0, "total_tokens": 2700},
                results_path=evaluate.RESULTS_PATH,
                attestation_path=evaluate.ATTESTATION_PATH,
                mode="fast",
                judge_model="fast-heuristic",
                dataset_sha256="abcdef1234567890",
                dataset_cases=12,
            )
        self.assertFalse(res["logged"])
        self.assertEqual(res["registry_stage"], "champion")

    def test_mlflow_hook_logs_champion_metrics_and_artifacts(self):
        recorded = {"params": {}, "metrics": {}, "tags": {}, "artifacts": [], "uri": None, "exp": None}

        fake_mlflow = types.ModuleType("mlflow")
        fake_mlflow.set_tracking_uri = lambda uri: recorded.__setitem__("uri", uri)
        fake_mlflow.set_experiment = lambda exp: recorded.__setitem__("exp", exp)
        fake_mlflow.start_run = lambda run_name=None: _FakeRunCtx()
        fake_mlflow.log_params = lambda d: recorded["params"].update(d)
        fake_mlflow.log_metrics = lambda d: recorded["metrics"].update(d)
        fake_mlflow.set_tags = lambda d: recorded["tags"].update(d)
        fake_mlflow.log_artifact = lambda p: recorded["artifacts"].append(Path(p).name)

        with tempfile.TemporaryDirectory() as tmpdir:
            res_file = Path(tmpdir) / "eval_results.json"
            att_file = Path(tmpdir) / "eval_attestation.json"
            res_file.write_text("{}", encoding="utf-8")
            att_file.write_text("{}", encoding="utf-8")

            with patch.dict(sys.modules, {"mlflow": fake_mlflow}):
                out = evaluate.log_eval_to_mlflow(
                    summary={"avg_groundedness": 4.68, "avg_citation_integrity": 4.92, "avg_relevance": 4.46, "security_pass_rate": 1.0, "all_passed": True},
                    finops_data={"estimated_cost_usd": 0.0, "total_tokens": 2705},
                    results_path=res_file,
                    attestation_path=att_file,
                    mode="fast",
                    judge_model="fast-heuristic",
                    dataset_sha256="abcdef1234567890",
                    dataset_cases=12,
                )

        self.assertTrue(out["logged"])
        self.assertEqual(out["run_id"], "run-mlflow-001")
        self.assertEqual(recorded["tags"]["registry.alias"], "@champion")
        self.assertEqual(recorded["metrics"]["avg_groundedness"], 4.68)
        self.assertEqual(recorded["artifacts"], ["eval_results.json", "eval_attestation.json"])

    def test_psi_stable_and_drift_alert(self):
        base = {"kyc_aml": 4, "digital_lending": 4, "cybersecurity": 2}
        same = drift_monitor.compute_psi(base, dict(base))
        self.assertEqual(same["status"], "STABLE")
        self.assertEqual(same["psi"], 0.0)

        shifted = drift_monitor.compute_psi(base, {"kyc_aml": 1, "crypto_trading": 9})
        self.assertEqual(shifted["status"], "DRIFT_ALERT")
        self.assertGreater(shifted["psi"], 0.20)

    def test_cosine_centroid_drift_and_quality_regression(self):
        base_q = ["What are NRI KYC V-CIP rules?", "RBI digital lending cooling off period"]
        same_c = drift_monitor.compute_cosine_topic_drift(base_q, base_q)
        self.assertEqual(same_c["status"], "STABLE")
        self.assertGreaterEqual(same_c["cosine_similarity"], 0.99)

        ood_c = drift_monitor.compute_cosine_topic_drift(base_q, ["weather forecast chennai tomorrow", "cricket live score"])
        self.assertEqual(ood_c["status"], "DRIFT_ALERT")
        self.assertLess(ood_c["cosine_similarity"], 0.2)

        reg = drift_monitor.evaluate_quality_drift(
            {"avg_groundedness": 4.68, "avg_citation_integrity": 4.92, "avg_relevance": 4.46, "security_pass_rate": 1.0},
            {"avg_groundedness": 3.20, "avg_citation_integrity": 4.90, "avg_relevance": 4.40, "security_pass_rate": 0.90},
            max_drop=0.35,
        )
        self.assertEqual(reg["status"], "REGRESSION_ALERT")
        self.assertIn("avg_groundedness", reg["regressed_metrics"])
        self.assertIn("security_pass_rate", reg["regressed_metrics"])

    def test_end_to_end_drift_check_passes_baseline(self):
        report = drift_monitor.run_drift_check()
        self.assertEqual(report["overall_status"], "STABLE")


if __name__ == "__main__":
    unittest.main(verbosity=2)
