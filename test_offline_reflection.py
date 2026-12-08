"""Regression checks for post-answer feedback and offline prioritization."""
import json
import tempfile
import unittest
from pathlib import Path

from feedback_log import save_analyst_rating, write_json
from offline_reflection import analyze


class OfflineReflectionTests(unittest.TestCase):
    def test_ratings_and_final_attempts_contribute_without_double_counting(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "run-example.json"
            qa_log = {
                "schema_version": "1.0",
                "question": "Excluded from report",
                "feedback": [
                    {"gap": "uncited_claim", "attempt": 0},
                    {"gap": "low_support", "attempt": 0},
                    {"gap": "low_support", "attempt": 1},
                    {"gap": "low_support", "attempt": 1},
                ],
                "outcome": {"revision_count": 1},
            }
            write_json(path, qa_log)
            save_analyst_rating(path, "helpful")
            save_analyst_rating(path, "needs_improvement")
            (path.parent / "run-broken.json").write_text("{", encoding="utf-8")

            report = analyze(folder)
            self.assertEqual(report["reviewed_runs"], 1)
            self.assertEqual(report["skipped_runs"], 1)
            self.assertEqual(report["analyst_ratings"], {"needs_improvement": 1})
            first = report["priorities"][0]
            self.assertEqual(first["category"], "low_support")
            self.assertEqual(first["affected_runs"], 1)
            self.assertEqual(first["unresolved_runs"], 1)
            self.assertEqual(first["priority"], 4)
            self.assertNotIn(qa_log["question"], json.dumps(report))
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), qa_log)

    def test_empty_history(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(analyze(folder)["priorities"], [])
