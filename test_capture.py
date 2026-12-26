import io
import itertools
import json
import unittest

from carrycheck import check_lines

try:
    import langchain_core
except ModuleNotFoundError as exc:
    if exc.name != "langchain_core":
        raise
    langchain_core = None


@unittest.skipIf(langchain_core is None, "optional langchain-core")
class Capture(unittest.TestCase):
    def test_sequence(self):
        from langchain_example import project, replay
        marker = "[[locale=pt-BR]]"
        header = json.dumps({"rules": [{"role": "system", "marker": marker}]})
        for keep in (False, True):
            rows = [json.dumps({"step": i, "messages": messages})
                    for i, messages in enumerate(project(replay(marker, keep)))]
            self.assertEqual(len(rows), 4)

            def verify(order):
                data = "\n".join([header] + [rows[i] for i in order])
                return check_lines(io.BytesIO(data.encode()), expected_steps=3, indexed=True)

            result = verify(range(4))
            self.assertEqual(result["ok"], keep)
            if not keep:
                self.assertEqual(result["events"], [{"step": 2, "rule": 1, "state": "lost"}])
            for order in itertools.product(range(4), repeat=4):
                if order != (0, 1, 2, 3):
                    with self.assertRaises(ValueError, msg=order):
                        verify(order)
