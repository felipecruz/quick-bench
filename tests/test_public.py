import json
import unittest

from quick_bench.public import public_data


class PublicExportTests(unittest.TestCase):
    def test_only_approved_labels_and_counts_survive(self):
        score = dict(attempted=12, passed=5, errors=1, comment="PRIVATE")
        row = dict(target=dict(model="pascal-mini-base", display_name="PRIVATE",
                               base_url="https://PRIVATE.example", api_key="PRIVATE"),
                   source_run="PRIVATE", cases=[dict(response="PRIVATE")],
                   summary=dict(tasks={"ledger_updates": score, "PRIVATE": score,
                                       "multilingual_cycle": score}))
        data = public_data([row])
        self.assertNotIn("PRIVATE", json.dumps(data))
        self.assertEqual(data["tasks"], ["ledger_updates"])
        self.assertEqual(data["models"][0]["scores"], [[5, 12, 1]])
        for key in ("model", "deployment", "quantization"):
            target = {**row["target"], key: "PRIVATE"}
            self.assertFalse(public_data([{**row, "target": target}])["models"])

    def test_coverage_beats_accuracy_and_invalid_counts_are_excluded(self):
        def run(total, passed):
            return dict(target=dict(model="s5-nano", deployment="local"),
                        summary=dict(tasks=dict(ledger_updates=dict(
                            attempted=total, passed=passed, errors=0))))
        data = public_data([run(12, 2), run(1, 1), run(20, "PRIVATE"), run(14, 15)])
        self.assertEqual(data["models"][0]["scores"], [[2, 12, 0]])
