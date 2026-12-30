import unittest

from quick_bench.client import resolve_target
from quick_bench.identity import identity, metadata
from quick_bench.site import _comparison_data


class DeploymentTests(unittest.TestCase):
    def test_local_remote_and_weight_formats_stay_separate(self):
        rows = []
        for deployment, quant, passed in [
            ("local", "q4_k_m", 2), ("local", "BF16", 4), ("remote", "BF16", 3)
        ]:
            target = resolve_target(dict(model="model", base_url="http://localhost/v1",
                                         deployment=deployment, quantization=quant, api_key="test"))
            public = target.public()
            self.assertNotIn("api_key", public)
            self.assertEqual(identity(public), ("model", deployment, quant.upper()))
            rows.append(dict(target=public, summary={"tasks": {
                "task": {"passed": passed, "attempted": 4}}}))
        scores = _comparison_data(rows, ["task"])
        self.assertEqual(sorted(s["task"]["passed"] for s in scores["models"].values()), [2,3,4])

    def test_legacy_and_tagged_models(self):
        target = dict(base_url="http://[::1]:8765/v1", model="qwen3.5-4b")
        self.assertEqual(identity(target), ("qwen3.5-4b", "local", "unknown"))
        self.assertEqual(metadata(target)["display_name"], "Qwen3.5 4B")
        self.assertEqual(identity(dict(target, model="model-Q4_K_M.gguf"))[2], "Q4_K_M")
