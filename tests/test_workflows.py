import json
import unittest
from itertools import combinations_with_replacement

from quick_bench import tasks, workflows
from quick_bench.runner import summarize


class WorkflowTests(unittest.TestCase):
    def test_examples(self):
        samples = {
            "transaction_rollback": ({"X": 1, "Y": 2, "steps": [
                "BEGIN", "X += Y", "BEGIN", "Y += X", "COMMIT", "ROLLBACK", "Y += X"
            ]}, {"X": 1, "Y": 3}),
            "late_arriving_events": ([[3, "*", 2], [1, "+", 20], [2, "-", 30],
                                      [3, "+", 10]], {"balance": 190}),
            "duplicate_event_delivery": ([["A", 5], ["B", 7], ["A", 9]],
                                         {"balance": 12, "ignored": [3]}),
            "concurrent_interleaving": ([[1, 1], [3, 0]], {"values": [2, 3, 4, 6]}),
            "insufficient_information": ({"facts": [["A", "B"], ["A", "C"]],
                                          "query": ["B", "C"]}, {"older": "Unknown"}),
            "minimal_text_patch": ("""Cat  cat "cat" cat-cat cat_2""",
                                   {"text": """Dog  dog "cat" dog-dog cat_2"""}),
            "conflicting_permissions": ({"users": {"A": ["owner", "suspended"]},
                                         "rules": [[["suspended"], "DENY", True],
                                                   [["owner"], "ALLOW", False]]}, {"A": "DENY"}),
            "optimal_errands": ({"budget": 10, "jobs": [
                ["A", 4, 7, []], ["B", 3, 5, []], ["C", 3, 6, []],
                ["D", 5, 12, ["B"]], ["E", 2, 8, ["A"]]]},
                {"jobs": ["A", "C", "E"], "reward": 21}),
            "spreadsheet_propagation": ({"cells": {"A": 1, "B": "A + A", "C": "A + B"},
                                         "edits": [["A", 3], ["B", "freeze"], ["A", 5]],
                                         "requested": ["C"]}, {"C": 11}),
            "ambiguous_reference": ({"files": [["A", "report", "Mon", "home"],
                                               ["B", "report", "Tue", "work"]],
                                     "requests": [{"day": "Mon"}, {"name": "report", "other": True}]},
                                    {"file": "B"}),
            "conditional_aggregation": ({"orders": [[1, 10], [2, 20]],
                                         "payments": [[1, "paid"], [1, "paid"],
                                                      [2, "refunded"], [2, "paid"]]},
                                        {"amount": 10, "count": 1}),
            "invariant_preservation": ([4, 1, 3, 2], {"array": [2, 2, 3, 3], "operations": 2}),
        }
        for task, (data, expected) in samples.items():
            with self.subTest(task=task):
                self.assertEqual(tasks.reference(task, {"input": data}), expected)

    def test_repair_against_exhaustive_search(self):
        for values in ([3, 0, 0], [1, 4, 0, 2], [4, 1, 3, 2]):
            total = sum(values)
            cost, array = min((sum(abs(a-b) for a, b in zip(values, out))//2, list(out))
                              for out in combinations_with_replacement(range(total+1), len(values))
                              if sum(out) == total)
            self.assertEqual(workflows._repair(values), {"array": array, "operations": cost})

    def test_levels_and_error_denominators(self):
        rows = []
        for task in workflows.TASK_NAMES:
            prompts = set()
            for i in range(12):
                case = tasks.make_case(task, i)
                prompts.add(tasks.prompt(task, case))
                json.dumps(case)
                rows.append(dict(task=task, case=case, error="timeout" if i%3 == 0 else None,
                                 verification=None if i%3 == 0 else {"passed": i%3 == 1}))
            self.assertEqual(len(prompts), 12)
        scores = summarize(rows, workflows.TASK_NAMES, 1, False)["difficulty"]
        for level in workflows.LEVELS:
            self.assertEqual(scores[level], {"passed": 12, "evaluated": 24, "errors": 12})
