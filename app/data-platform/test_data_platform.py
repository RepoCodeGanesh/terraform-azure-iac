"""Unit tests for the Data Platform Medallion pipeline & Classic MLOps suite (zero sqlite3)."""

from __future__ import annotations

import csv
import json
import tempfile
import unittest
from pathlib import Path

from pipeline import build_medallion, mask_pii
from train_classic_ml import compute_psi, train_and_evaluate


class TestDataPlatform(unittest.TestCase):
    def test_pii_masking_dpdp(self) -> None:
        raw = "Contact user@example.com PAN ABCDE1234F phone 9876543210 Aadhaar 1234 5678 9012"
        masked, count = mask_pii(raw)
        self.assertGreaterEqual(count, 4)
        self.assertNotIn("user@example.com", masked)
        self.assertNotIn("ABCDE1234F", masked)
        self.assertNotIn("9876543210", masked)
        self.assertNotIn("1234 5678 9012", masked)

    def test_medallion_lineage_and_gold_csv(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            summary = build_medallion(output_dir=Path(tmp), run_id="run-test123", trace_id="trace-abc")
            self.assertGreater(summary["bronze_eval_count"], 0)
            self.assertEqual(summary["silver_count"], summary["gold_count"])
            self.assertEqual(len(summary["gold_csv_sha256"]), 64)

            gold_csv = Path(summary["gold_csv_path"])
            with gold_csv.open("r", encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), summary["gold_count"])
            for r in rows:
                self.assertEqual(len(r["bronze_sha256"]), 64)
                self.assertEqual(r["transform_run_id"], "run-test123")
                self.assertEqual(r["trace_id"], "trace-abc")

    def test_classic_ml_and_psi(self) -> None:
        self.assertEqual(compute_psi([1.0, 2.0, 3.0], [1.0, 2.0, 3.0]), 0.0)
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            summary = build_medallion(output_dir=tmp_path, run_id="run-ml", trace_id="trace-ml")
            report = train_and_evaluate(
                gold_csv=Path(summary["gold_csv_path"]),
                report_path=tmp_path / "report.json",
            )
            self.assertIn("accuracy", report)
            self.assertIn("f1_score", report)
            self.assertIn(report["registry_stage"], ("champion", "challenger"))
            self.assertEqual(len(report["dataset_sha256"]), 64)
            loaded = json.loads((tmp_path / "report.json").read_text(encoding="utf-8"))
            self.assertEqual(loaded["dataset_sha256"], summary["gold_csv_sha256"])


if __name__ == "__main__":
    unittest.main()
