import importlib.util
import unittest


@unittest.skipUnless(importlib.util.find_spec("langchain_core"), "optional langchain-core")
class TestLangChain(unittest.TestCase):
    def test_original_role_matters(self):
        from langchain_example import audit, replay
        marker = "[[locale=pt-BR]]"
        kept = replay(marker, True)
        dropped = replay(marker, False)
        self.assertTrue(audit(kept, [marker], "system")["ok"])
        self.assertTrue(audit(dropped, [marker])["ok"])
        self.assertEqual(audit(dropped, [marker], "system")["events"],
                         [{"step": 2, "rule": 1, "state": "lost"}])

    def test_unsupported_block(self):
        from langchain_example import audit, SystemMessage
        with self.assertRaises(ValueError):
            audit([[SystemMessage("x")], [SystemMessage([{"type": "text", "text": "x"}])]],
                  ["x"], "system")
