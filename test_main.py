import io
import unittest
from unittest.mock import patch

from main import local_model, run


class HarnessTests(unittest.TestCase):
    def test_complete(self):
        report = run("BT-42", "investigate")
        self.assertEqual(report["status"], "complete")
        self.assertEqual(report["facts"]["release"]["fixed_in"], "4.3")
        self.assertEqual(len(report["trace"]), 2)

    def test_stop_reasons(self):
        self.assertEqual(run("BT-42", "triage", budget=1)["status"], "budget_exhausted")
        self.assertEqual(run("unknown", "triage")["status"], "no_evidence")
        for proposal, status in [
            (None, "invalid_proposal"),
            ({"action": "finish"}, "incomplete"),
            ({"action": "ticket", "key": "other"}, "wrong_key"),
            ({"action": "ticket", "key": "BT-42"}, "repeated_action"),
            ({"action": "release", "key": "Bluetooth"}, "denied"),
        ]:
            self.assertEqual(run("BT-42", "triage", lambda _: proposal)["status"], status)

    @patch("main.urlopen")
    def test_malformed_model_output(self, http):
        http.return_value = io.BytesIO(b'{"response":"bad json"}')
        self.assertEqual(run("BT-42", "triage", local_model("demo"))["status"], "planner_error")


if __name__ == "__main__":
    unittest.main()
