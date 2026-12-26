import json
from pathlib import Path
import unittest

from check_actions import audit
from probe_example import observe, example


class ProbeTests(unittest.TestCase):
    def setUp(self):
        self.rows = [{"role": "system", "content": "keep"}]
        self.rules = ["keep"]

    def test_replay(self):
        data = json.loads(Path(__file__).with_name("actions.json").read_bytes())
        self.assertEqual(example(False), audit(data, 2))
        self.assertEqual(example(False)["unexpected_calls_at"], [1])
        self.assertTrue(example(True)["ok"])

    def test_in_place(self):
        seen = []
        def probe(rows):
            seen.append(len(rows))
            rows.clear()
            return []
        def trim(rows, budget):
            self.assertEqual(len(rows), 1)
            rows[0]["content"] = budget
            return rows
        r = observe(self.rows, ["lost", "keep"], trim, probe, self.rules, [])
        self.assertEqual(seen, [1, 1, 1])
        self.assertEqual(self.rows[0]["content"], "keep")
        self.assertFalse(r["ok"])
        self.assertEqual([e["state"] for e in r["text"]["events"]], ["lost", "restored"])

    def test_baseline_and_aliases(self):
        expected = [{"name":"private", "arguments":{"n":True}}]
        plan = [1, 2]
        def probe(rows):
            plan.clear()
            self.rules.clear()
            expected[0]["arguments"]["n"] = 1
            return expected
        r = observe(self.rows, plan, lambda rows, n: rows, probe, self.rules, expected)
        self.assertEqual(r["unexpected_calls_at"], [0, 1, 2])
        for value in ("private", "keep", "arguments"):
            self.assertNotIn(value, json.dumps(r))

    def test_bad_snapshot_never_reaches_probe(self):
        seen = []
        def probe(rows):
            seen.append(rows)
            return []
        with self.assertRaises(ValueError):
            observe(self.rows, [1], lambda rows, n: [None], probe, self.rules, [])
        self.assertEqual(seen, [self.rows])

    def test_failed_probe(self):
        def broken(rows):
            raise RuntimeError
        with self.assertRaises(RuntimeError):
            observe(self.rows, [1], lambda rows, n: rows, broken, self.rules, [])

    def test_bad_inputs(self):
        for plan, calls in [([], []), ([1], None), ([1], [{}])]:
            with self.assertRaises(ValueError):
                observe(self.rows, plan, lambda rows, n: rows, lambda rows: calls, self.rules, [])
