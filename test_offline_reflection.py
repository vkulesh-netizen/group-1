"""Regression checks for post-answer feedback and offline prioritization."""
import json
import tempfile
import unittest
from pathlib import Path

from feedback_log import save_analyst_rating, write_json
from offline_reflection import BASE_WEIGHTS, analyze, load_weights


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

    def test_candidate_requires_a_batch_and_is_used_only_when_selected(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            for number in range(3):
                write_json(folder / f"run-{number}.json", {
                    "schema_version": "1.0",
                    "feedback": [{"gap": "low_support", "attempt": 1}],
                    "outcome": {"revision_count": 1},
                })
                report = analyze(folder)
                if number < 2:
                    self.assertIsNone(report["candidate_weights"])
            candidate = report["candidate_weights"]
            self.assertAlmostEqual(sum(candidate.values()), 1)
            self.assertEqual(report, analyze(folder))
            self.assertEqual(report["active_weights"], BASE_WEIGHTS)
            profile = folder / "candidate.json"
            write_json(profile, candidate)
            self.assertEqual(analyze(folder, load_weights(profile))["active_weights"], candidate)


class EvaluationTests(unittest.TestCase):
    def test_labelled_evaluation_runs_and_meets_baseline(self):
        from evaluate import evaluate

        report = evaluate()
        self.assertGreaterEqual(report["routing"]["route_accuracy"], 0.9)
        self.assertGreaterEqual(report["retrieval"]["recall_at_3"], 0.7)
        self.assertEqual(report["retrieval"]["empty_result_rate"], 1.0)
        self.assertGreaterEqual(report["reflection"]["unsupported_draft_detection"], 0.8)
