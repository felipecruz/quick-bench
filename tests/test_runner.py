import json
import os
from pathlib import Path
import tempfile
from contextlib import redirect_stdout
from io import StringIO
import unittest

from quick_bench.__main__ import consolidate
from unittest.mock import patch
from quick_bench.__main__ import main
from quick_bench.client import resolve_target
from quick_bench.runner import run_target
from quick_bench.site import render_page
from quick_bench.tasks import make_case, reference


class RunnerTests(unittest.TestCase):
    def test_ranking_filter_marks_request_errors_not_wrong_answers(self):
        data = {"tasks": ["ledger_updates"], "fast": True, "repeat": 1,
                "results": [
                    {"target": {"name": "wrong", "model": "wrong"}, "status": "complete",
                     "summary": {"exact_passed": 0, "exact_attempted": 1,
                                 "tasks": {"ledger_updates": {"attempted": 1, "passed": 0, "errors": 0}}},
                     "cases": [{"task": "ledger_updates", "error": None}]},
                    {"target": {"name": "broken", "model": "broken"}, "status": "stopped_on_error",
                     "summary": {"exact_passed": 0, "exact_attempted": 1,
                                 "tasks": {"ledger_updates": {"attempted": 1, "passed": 0, "errors": 1}}},
                     "cases": [{"task": "ledger_updates", "error": "http_429"}]}]}
        page = render_page(data)
        ranking = page.split('class="ranking"', 1)[1].split('class="metrics"', 1)[0]
        self.assertIn('id="error-filter"', ranking)
        self.assertIn('class="rank-row major-error"', ranking)
        self.assertIn('class="rank-row"', ranking)

    def test_reset_then_truncation_is_terminal_on_resume(self):
        from urllib.error import URLError
        target = resolve_target({"base_url": "https://example.org/v1", "model": "mock",
                                 "api_key": "test", "concurrency": 1})
        with patch("quick_bench.runner.time.sleep") as sleep, patch(
            "quick_bench.client.request.urlopen",
            side_effect=[ConnectionResetError(), URLError(ConnectionResetError()), unittest.mock.MagicMock()]
        ) as send, patch("quick_bench.client.json.load", return_value={
            "choices": [{"message": {"content": "partial"}, "finish_reason": "length"}]
        }):
            result = run_target(target, ["ledger_updates"], True, 1)
            resumed = run_target(target, ["ledger_updates"], True, 1, previous=result)
        self.assertEqual(send.call_count, 3)
        self.assertEqual(sleep.call_count, 2)
        self.assertEqual(resumed["status"], "complete")
        self.assertEqual(resumed["cases"][0]["error"], "output_truncated")
        self.assertEqual(resumed["cases"][0]["attempts"], 3)

    def test_resets_have_a_retry_limit(self):
        target = resolve_target({"base_url": "https://example.org/v1", "model": "mock",
                                 "api_key": "test"})
        with patch("quick_bench.runner.time.sleep"), patch(
            "quick_bench.runner.chat", return_value={"error": "ConnectionResetError"}
        ) as send:
            result = run_target(target, ["ledger_updates"], True, 1)
        self.assertEqual(send.call_count, 4)
        self.assertEqual(result["status"], "stopped_on_error")

    def test_resume_skips_successful_cases(self):
        target = resolve_target({"name": "mock", "base_url": "http://localhost:9999/v1",
                                 "model": "mock-model", "api_key": "private-test-key", "concurrency": 1})
        case = make_case("ledger_updates", 0)
        success = {"task": "ledger_updates", "case_id": 0, "repetition": 0,
                   "case": case, "prompt": "", "response": json.dumps(reference("ledger_updates", case)),
                   "error": None, "usage": {"total_tokens": 9},
                   "verification": {"status": "pass", "passed": True}}
        with patch("quick_bench.runner.chat") as chat:
            result = run_target(target, ["ledger_updates"], True, 1, previous={"cases": [success]})
            chat.assert_not_called()
        self.assertEqual(result["summary"]["exact_passed"], 1)

    def test_consolidation_keeps_sources_and_flags_mixed_protocols(self):
        with tempfile.TemporaryDirectory() as directory:
            a, b = Path(directory) / "a.json", Path(directory) / "b.json"
            for path, digest in ((a, "one"), (b, "two")):
                path.write_text(json.dumps({"schema_version": 1, "tasks": ["ledger_updates"],
                                            "tasks_sha256": digest,
                                            "results": [{"target": {"name": "mock"},
                                                         "cases": [{"task": "ledger_updates"}]}]}))
            merged = consolidate([a, b])
            self.assertEqual(merged["completed_calls"], 2)
            self.assertEqual(len(merged["results"]), 2)
            self.assertTrue(merged["mixed_protocols"])
            self.assertIn(str(a), render_page(merged))

    def test_fast_repeats_and_redacts_key(self):
        target = resolve_target({"name": "mock", "base_url": "http://localhost:9999/v1",
                                 "model": "mock-model", "api_key": "private-test-key", "concurrency": 1})
        def fake_chat(target, model, instruction):
            case = make_case("ledger_updates", 0)
            return {"error": None, "response": json.dumps(reference("ledger_updates", case)),
                    "usage": {"total_tokens": 9}, "finish_reason": "stop", "served_model": model,
                    "latency_seconds": 0.01}
        with patch("quick_bench.runner.chat", side_effect=fake_chat):
            result = run_target(target, ["ledger_updates"], True, 3)
        self.assertEqual(result["summary"]["exact_passed"], 3)
        self.assertEqual(result["summary"]["reported_tokens"], 27)
        self.assertEqual([row["repetition"] for row in result["cases"]], [0, 1, 2])
        self.assertNotIn("private-test-key", json.dumps(result))

    def test_matrix_json_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config = root / "models.json"
            output = root / "result.json"
            config.write_text(json.dumps({"schema_version": 1, "fast": True,
                                          "tasks": ["ledger_updates"],
                                          "targets": [{"name": "mock", "base_url": "http://localhost:9999/v1",
                                                       "model": "mock-model", "api_key_env": "QUICK_BENCH_TEST_KEY"}]}))
            case = make_case("ledger_updates", 0)
            answer = json.dumps(reference("ledger_updates", case))
            response = {"error": None, "response": answer, "usage": {"total_tokens": 5},
                        "finish_reason": "stop", "served_model": "mock-model", "latency_seconds": 0.01}
            with patch.dict(os.environ, {"QUICK_BENCH_TEST_KEY": "secret"}), \
                 patch("quick_bench.runner.chat", return_value=response):
                with redirect_stdout(StringIO()):
                    code = main(["matrix", "--config", str(config), "--output", str(output), "--json"])
            self.assertEqual(code, 0)
            data = json.loads(output.read_text())
            self.assertEqual(data["results"][0]["summary"]["exact_passed"], 1)
            self.assertNotIn("secret", output.read_text())

    def test_two_target_matrix(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config = root / "models.json"
            output = root / "matrix.json"
            config.write_text(json.dumps({
                "schema_version": 1, "fast": True, "parallel_targets": 2,
                "tasks": ["calendar_constraints"],
                "targets": [
                    {"name": "first", "base_url": "http://first.test/v1", "model": "model-a", "api_key_env": "FIRST_KEY"},
                    {"name": "second", "base_url": "http://second.test/v1", "model": "model-b", "api_key_env": "SECOND_KEY"},
                ]}))
            case = make_case("calendar_constraints", 0)
            response = {"error": None, "response": json.dumps(reference("calendar_constraints", case)),
                        "usage": {"total_tokens": 5}, "finish_reason": "stop",
                        "served_model": "mock", "latency_seconds": 0.01}
            with patch.dict(os.environ, {"FIRST_KEY": "secret-a", "SECOND_KEY": "secret-b"}), \
                 patch("quick_bench.runner.chat", return_value=response):
                with redirect_stdout(StringIO()):
                    code = main(["matrix", "--config", str(config), "--output", str(output), "--json"])
            self.assertEqual(code, 0)
            data = json.loads(output.read_text())
            self.assertEqual([r["target"]["name"] for r in data["results"]], ["first", "second"])
            self.assertEqual([r["summary"]["exact_passed"] for r in data["results"]], [1, 1])
            self.assertNotIn("secret-a", output.read_text())
            self.assertNotIn("secret-b", output.read_text())

    def test_auto_discovers_only_one_model(self):
        target = resolve_target({"base_url": "http://localhost:9999/v1", "api_key": "secret"})
        from quick_bench.client import discover_model
        with patch("quick_bench.client._get_json", return_value={"data": [{"id": "one"}]}):
            self.assertEqual(discover_model(target), "one")
        with patch("quick_bench.client._get_json", return_value={"data": [{"id": "one"}, {"id": "two"}]}):
            with self.assertRaises(ValueError):
                discover_model(target)

    def test_saves_json_and_html_after_each_call(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "run.json"
            seen = []
            def fake_chat(target, model, instruction):
                seen.append(instruction)
                if len(seen) == 2:
                    saved = json.loads(output.read_text())
                    self.assertEqual(saved["completed_calls"], 1)
                    self.assertEqual(saved["status"], "running")
                    self.assertTrue(output.with_suffix(".html").exists())
                task = "ledger_updates" if len(seen) == 1 else "calendar_constraints"
                case = make_case(task, 0)
                return {"error": None, "response": json.dumps(reference(task, case)),
                        "usage": {"total_tokens": 5}, "finish_reason": "stop",
                        "served_model": model, "latency_seconds": 0.01}
            with patch.dict(os.environ, {"TEST_KEY": "secret"}), \
                 patch("quick_bench.runner.chat", side_effect=fake_chat):
                with redirect_stdout(StringIO()):
                    code = main(["run", "--base-url", "http://localhost:9999/v1",
                                 "--model", "mock", "--key-env", "TEST_KEY",
                                 "--concurrency", "1", "--fast",
                                 "--tasks", "ledger_updates,calendar_constraints",
                                 "--output", str(output), "--json"])
            self.assertEqual(code, 0)
            self.assertEqual(len(seen), 2)
            self.assertEqual(json.loads(output.read_text())["completed_calls"], 2)
            self.assertIn("Calendar Constraints", output.with_suffix(".html").read_text())

    def test_static_page_escapes_model_output(self):
        data = {"status": "running", "fast": True, "repeat": 1,
                "tasks": ["ledger_updates"], "expected_calls": 1, "completed_calls": 1,
                "results": [{"target": {"name": "mock", "model": "mock", "base_url": "http://localhost"},
                             "status": "running", "summary": {"calls": 1, "exact_passed": 0,
                             "exact_attempted": 1, "reported_tokens": 0, "reported_cost_usd": 0,
                             "calls_without_cost": 1, "tasks": {"ledger_updates": {"attempted": 1,
                             "passed": 0, "format_passed": None}}},
                             "cases": [{"task": "ledger_updates", "case_id": 0,
                                        "repetition": 0, "prompt": "test",
                                        "response": "<script>alert(1)</script>",
                                        "verification": {"status": "incorrect", "expected": {}}}]}]}
        html = render_page(data)
        self.assertIn("&lt;script&gt;", html)
        self.assertNotIn("<script>alert(1)</script>", html)
        self.assertIn('http-equiv="refresh"', html)
