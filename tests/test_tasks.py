import json
from pathlib import Path
import re
import unittest
from quick_bench.tasks import TASK_NAMES, make_case, prompt, reference, verify


class TaskTests(unittest.TestCase):
    def test_catalog_matches_the_runner(self):
        docs = (Path(__file__).resolve().parents[1] / "TASKS.md").read_text()
        examples = re.findall(
            r"^`(\w+)`\n\n```text\n(.*?)\n```\n\n<details>\n"
            r"<summary>Answer and explanation</summary>\n\n(.*?)\n\n",
            docs, re.MULTILINE | re.DOTALL,
        )
        self.assertEqual([task for task, _, _ in examples], list(TASK_NAMES))
        for task, question, answer in examples:
            with self.subTest(task=task):
                case = make_case(task, 0)
                self.assertEqual(question, prompt(task, case))
                if task == "multilingual_cycle":
                    sentence = docs.split("One possible sentence is\n\n`")[1].split("`")[0]
                    self.assertTrue(verify(task, case, sentence)["format_pass"])
                else:
                    reply = answer if answer.startswith("```json") else answer.strip("`")
                    self.assertTrue(verify(task, case, reply)["passed"])

    def test_all_cases_have_valid_reference_and_prompt(self):
        for task in TASK_NAMES:
            for i in range(12):
                case = make_case(task, i)
                self.assertTrue(prompt(task, case))
                expected = reference(task, case)
                if task == "multilingual_cycle":
                    self.assertIsNone(expected)
                    continue
                if task == "queue_transform":
                    answer = json.dumps({"calls": expected["shortest_calls"]})
                else:
                    answer = json.dumps(expected)
                self.assertTrue(verify(task, case, answer)["passed"], (task, i))

    def test_queue_shape_example_is_not_solution(self):
        case = make_case("queue_transform", 0)
        verdict = verify("queue_transform", case, '{"calls":["pop()","push(2)"]}')
        self.assertEqual(verdict["status"], "incorrect")
        self.assertEqual(verdict["final_queue"], [2])

    def test_invalid_answers_remain_failures(self):
        for task in TASK_NAMES:
            if task == "multilingual_cycle":
                continue
            case = make_case(task, 0)
            verdict = verify(task, case, "Here is my answer: {}")
            self.assertEqual(verdict["status"], "invalid_format")

    def test_multilingual_is_format_only(self):
        case = make_case("multilingual_cycle", 0)
        verdict = verify("multilingual_cycle", case, "one two three four five six seven eight nine ten eleven twelve")
        self.assertEqual(verdict["status"], "format_pass")
        self.assertTrue(verdict["needs_human_review"])
        self.assertFalse(verdict["lexicon_cycle_verified"])

    def test_counterexample_includes_true_claims(self):
        for index in (0, 7):
            self.assertEqual(reference("counterexample", make_case("counterexample", index)),
                             {"position": None})

    def test_minimal_repair_tie_break(self):
        case = {"input": "000000"}
        self.assertEqual(reference("minimal_repair", case), {"result": "010101"})

    def test_state_swap_of_removed_object(self):
        case = {"steps": [{"remove": "coin"}, {"swap": ["coin", "key"]}]}
        self.assertEqual(reference("state_tracking", case),
                         {"coin": "blue", "key": None, "map": "green"})

    def test_matrix_vector_identity_and_nontrivial_case(self):
        identity = make_case("matrix_vector_multiplication", 0)
        self.assertEqual(reference("matrix_vector_multiplication", identity),
                         {"result": [2, -1, 4]})
        nontrivial = make_case("matrix_vector_multiplication", 3)
        self.assertEqual(reference("matrix_vector_multiplication", nontrivial),
                         {"result": [5, 8, 7]})
        self.assertEqual(verify("matrix_vector_multiplication", nontrivial,
                                '{"result":[5,8,7]}')["status"], "pass")
        self.assertEqual(verify("matrix_vector_multiplication", nontrivial,
                                '{"result":[true,8,7]}')["status"], "invalid_format")

    def test_row_vector_times_10x10_identity_and_shape(self):
        case = make_case("row_vector_matrix_multiplication_10x10", 0)
        self.assertEqual(len(case["matrix"]), 10)
        self.assertTrue(all(len(row) == 10 for row in case["matrix"]))
        self.assertEqual(reference("row_vector_matrix_multiplication_10x10", case),
                         {"result": case["vector"]})
        self.assertEqual(verify("row_vector_matrix_multiplication_10x10", case,
                                '{"result":[2,-1,4,0,3,-2,5,1,-3,6]}')["status"], "pass")
        self.assertEqual(verify("row_vector_matrix_multiplication_10x10", case,
                                '{"result":[2,-1,4]}')["status"], "invalid_format")

    def test_retroactive_corrections_change_the_answer(self):
        task = "retroactive_state_correction"
        for index in range(12):
            case = make_case(task, index)
            unchanged = {**case, "correction": {"event": case["correction"]["event"],
                                                "replacement": case["events"][0]}}
            self.assertNotEqual(reference(task, case), reference(task, unchanged))

    def test_conditional_route_actually_changes_the_shortest_path(self):
        task = "conditional_shortest_route"
        for index in range(12):
            case = make_case(task, index)
            unrestricted = {**case, "trigger": "Z", "forbidden": ["Z", "Z"]}
            self.assertNotEqual(reference(task, case), reference(task, unrestricted))

    def test_unsatisfiable_and_null_cases(self):
        self.assertEqual(reference("precedence_feasibility", make_case("precedence_feasibility", 0)),
                         {"order": "impossible"})
        self.assertEqual(reference("minimum_counterexample", make_case("minimum_counterexample", 3)),
                         {"x": None})

    def test_retroactive_malformed_location_is_rejected(self):
        case = make_case("retroactive_state_correction", 0)
        self.assertEqual(verify("retroactive_state_correction", case,
                                '{"A":[],"B":"blue","C":"green"}')["status"],
                         "invalid_format")
