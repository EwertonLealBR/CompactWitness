import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from check_producer import capture

HERE = Path(__file__).resolve().parent
SCRIPT = """
import json, sys, time
mode = sys.argv[1]
print("PRIVATE_DIAGNOSTIC", file=sys.stderr)
print(json.dumps({"rules":["PRIVATE_MARKER"]}))
for i in range(3):
    if mode == "short" and i == 2:
        break
    row = [] if i == 1 and mode.startswith("lost") else ["PRIVATE_MARKER"]
    print(json.dumps({"step": 0 if mode == "duplicate" else i, "messages": row}))
sys.stdout.flush()
if mode == "bad":
    print("PRIVATE_MARKER", flush=True)
if mode == "sleep":
    sys.stdout.close()
    time.sleep(30)
if mode.endswith("fail"):
    sys.exit(17)
"""


class ProducerTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="ci ç ")
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "sample run.py"
        self.path.write_text(SCRIPT, encoding="utf8")

    def cli(self, mode, expected, steps="2"):
        result = subprocess.run(
            [sys.executable, "-B", HERE / "check_producer.py", steps, self.path, mode],
            capture_output=True, timeout=10, cwd=self.path.parent,
        )
        self.assertEqual(result.returncode, expected, result.stderr)
        self.assertNotIn(b"PRIVATE", result.stdout + result.stderr)
        if expected == 2:
            self.assertEqual(result.stdout, b"")
            self.assertNotIn(b"Traceback", result.stderr)
            return
        self.assertEqual(result.stderr, b"")
        return json.loads(result.stdout)

    def test_retained(self):
        self.assertTrue(self.cli("ok", 0)["ok"])

    def test_loss_then_recovery(self):
        self.assertEqual(self.cli("lost", 1)["events"], [
            {"step": 1, "rule": 1, "state": "lost"},
            {"step": 2, "rule": 1, "state": "restored"},
        ])

    def test_producer_failure_overrides_report(self):
        for mode in ("fail", "lost-fail"):
            with self.subTest(mode=mode):
                self.cli(mode, 2)

    def test_input_validation(self):
        for mode in ("short", "duplicate", "bad"):
            with self.subTest(mode=mode):
                self.cli(mode, 2)

    def test_missing_script_and_invalid_plan(self):
        self.cli("ok", 2, steps="0")
        self.path = self.path.with_name("missing.py")
        self.cli("ok", 2)

    def test_timeout(self):
        with self.assertRaises(ValueError):
            capture(self.path, ["sleep"], 2, timeout=0.5)
