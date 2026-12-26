import json
import subprocess
import sys
import unittest
from pathlib import Path

from groundcheck import check_grounding


ROOT = Path(__file__).parent
POLICY = (ROOT / "policy.txt").read_text(encoding="utf-8")


class GroundCheckTests(unittest.TestCase):
    def test_supported_answer(self):
        answer = (ROOT / "examples/supported_answer.txt").read_text(encoding="utf-8")
        result = check_grounding(POLICY, answer)

        self.assertEqual(result.overall_verdict, "supported")
        self.assertTrue(all(claim.verdict == "supported" for claim in result.claims))

    def test_mixed_answer(self):
        answer = (ROOT / "examples/mixed_answer.txt").read_text(encoding="utf-8")
        result = check_grounding(POLICY, answer)

        self.assertEqual(result.overall_verdict, "partially_supported")
        self.assertEqual(
            [claim.verdict for claim in result.claims],
            ["supported", "contradicted"],
        )

    def test_unsupported_answer(self):
        answer = (ROOT / "examples/unsupported_answer.txt").read_text(
            encoding="utf-8"
        )
        result = check_grounding(POLICY, answer)

        self.assertEqual(result.overall_verdict, "unsupported")
        self.assertTrue(
            all(claim.verdict in {"unsupported", "contradicted"} for claim in result.claims)
        )

    def test_contradiction_and_off_topic_flags(self):
        contradicted = (ROOT / "examples/contradicted_answer.txt").read_text(
            encoding="utf-8"
        )
        result = check_grounding(POLICY, contradicted)
        self.assertIn("contradicts_reference", result.flags)
        self.assertTrue(all(claim.verdict == "contradicted" for claim in result.claims))

        off_topic = (ROOT / "examples/off_topic_answer.txt").read_text(
            encoding="utf-8"
        )
        result = check_grounding(POLICY, off_topic)
        self.assertIn("off_topic", result.flags)
        self.assertEqual(result.overall_verdict, "unsupported")

    def test_cli_returns_json(self):
        completed = subprocess.run(
            [
                sys.executable,
                str(ROOT / "groundcheck.py"),
                "--reference",
                str(ROOT / "policy.txt"),
                "--answer",
                str(ROOT / "examples/mixed_answer.txt"),
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        output = json.loads(completed.stdout)
        self.assertEqual(output["overall_verdict"], "partially_supported")


if __name__ == "__main__":
    unittest.main()
