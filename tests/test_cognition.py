import json
import unittest
from pathlib import Path
from unittest.mock import patch

from quick_bench import cognition
from quick_bench.__main__ import run_matrix, selected_tasks
from quick_bench.client import resolve_target
from quick_bench.metrics import NOISE
from quick_bench.tasks import make_case, prompt, reference, verify
from quick_bench.workflows import LEVELS


class CognitionTests(unittest.TestCase):
    def test_catalog(self):
        docs = (Path(__file__).resolve().parents[1] / "TASKS.md").read_text()
        self.assertEqual(len(selected_tasks("cognition")), 24)
        for t in cognition.TASK_NAMES:
            c = make_case(t, 0)
            self.assertIn(prompt(t, c), docs)
            self.assertIn(json.dumps(reference(t, c)), docs)
            for i in range(12):
                c = make_case(t, i, 42)
                self.assertEqual(c["difficulty"], LEVELS[i // 3])
                self.assertEqual(c, make_case(t, i, 42))
                self.assertTrue(verify(t, c, json.dumps(reference(t, c)))["passed"])
                self.assertFalse(verify(t, c, '{"answer":null}')["passed"])

    def test_hand_checked(self):
        for task, data, answer in [
            (
                "bayesian_update",
                {"boxes": [[2, 1], [1, 2]], "observations": "RR"},
                "4/5",
            ),
            (
                "sampling_without_replacement",
                {"red": 3, "blue": 2, "draws": 2, "wanted": 1},
                "3/5",
            ),
            (
                "mental_rotation",
                {"grid": ["ABC", "DEF"], "clockwise_degrees": 90},
                ["DA", "EB", "FC"],
            ),
            (
                "contradiction_detection",
                {"statements": [["A"], ["A", "B"], ["B", "C"], ["!C"], ["A", "C"]]},
                [1, 4, 5],
            ),
            ("necessary_vs_sufficient", {"worlds": [[1, 1], [0, 1]]}, "sufficient"),
            (
                "minimal_missing_information",
                {"bits": "1???", "weights": [1, 4, 3], "threshold": 8},
                2,
            ),
            (
                "false_belief_tracking",
                {"initial": "Z", "person": "A", "events": [["X", ["A"]], ["Y", ["B"]]]},
                ["X", "Y"],
            ),
        ]:
            self.assertEqual(reference(task, {"input": data}), {"answer": answer})

    def run_fake(self, task, answers, fast=True, repeat=1, noise=False, prior=None):
        target = resolve_target(
            {
                "name": "mock",
                "model": "mock",
                "base_url": "http://localhost:9999/v1",
                "api_key": "test",
                "concurrency": 1,
            }
        )
        replies = [
            {
                "error": None if a is not None else "output_truncated",
                "response": a,
                "usage": {"total_tokens": 100, "cost": 0.5},
                "latency_seconds": 2,
            }
            for a in answers
        ]
        with patch("quick_bench.runner.chat", side_effect=replies) as chat:
            result = run_matrix(
                [target],
                [task],
                fast,
                repeat,
                1,
                None,
                initial_results=prior,
                robustness=noise,
            )
            self.assertEqual(chat.call_count, len(answers))
            self.assertEqual(result["expected_calls"], result["completed_calls"])
            return result["results"][0]

    def test_scoring_and_resume(self):
        task = "expected_utility"
        good = json.dumps(reference(task, make_case(task, 0)))
        wrong = '{"answer":0}'
        run = self.run_fake(task, [good, wrong, good, good], repeat=2, noise=True)
        m = run["summary"]["metrics"]
        self.assertEqual(m["consistency"], 0.5)
        self.assertEqual(m["robustness"], 0.5)
        self.assertEqual(m["correct_per_1k_tokens"], 7.5)
        self.assertEqual(m["correct_per_usd"], 1.5)
        self.assertEqual(m["correct_per_second"], 0.375)
        self.assertTrue(run["cases"][1]["prompt"].startswith(NOISE))
        self.assertIsNone(m["complexity_tolerance"])
        again = self.run_fake(task, [], repeat=2, noise=True, prior=[run])
        self.assertEqual(again["summary"]["metrics"], m)

    def test_denominators(self):
        task = "expected_utility"
        bare = str(reference(task, make_case(task, 0))["answer"])
        run = self.run_fake(task, [bare, "unclear", None], repeat=3)
        m = run["summary"]["metrics"]
        self.assertEqual(m["strict_accuracy"], 0)
        self.assertEqual(m["semantic_accuracy"], 1)
        self.assertEqual(m["format_compliance"], 0)
        self.assertEqual(m["completion_rate"], 2 / 3)
        self.assertEqual(m["unresolved"], 1)
        self.assertIsNone(m["consistency"])
        self.assertIsNone(m["robustness"])

    def test_contiguous_levels(self):
        t = "mental_rotation"
        answers = [json.dumps(reference(t, make_case(t, i))) for i in range(12)]
        answers[6] = '{"answer":[]}'
        run = self.run_fake(t, answers, fast=False)
        self.assertEqual(run["summary"]["metrics"]["complexity_tolerance"], "moderate")
