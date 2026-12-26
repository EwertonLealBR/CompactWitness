import importlib.util
import unittest


@unittest.skipUnless(importlib.util.find_spec("pydantic_ai"), "optional pydantic-ai-slim")
class TestPydanticExample(unittest.IsolatedAsyncioTestCase):
    async def test_quote_is_not_a_system_prompt(self):
        from pydantic_example import replay
        result = await replay(False)
        self.assertFalse(result["ok"])
        self.assertEqual(result["events"], [{"step": 1, "rule": 2, "state": "lost"}])

    async def test_active_instructions_survive(self):
        from pydantic_example import replay
        result = await replay(True)
        self.assertTrue(result["ok"])
        self.assertEqual(result["events"], [])

    async def test_inactive_instructions_do_not_count(self):
        from pydantic_ai.messages import ModelRequest, UserPromptPart
        from pydantic_example import project
        previous = ModelRequest(parts=[UserPromptPart("Hello")], instructions="Past")
        self.assertEqual(project([previous], "Active"), [
            {"role": "instructions", "content": "Active"},
            {"role": "user", "content": "Hello"},
        ])

    async def test_tool_results_are_out_of_scope(self):
        from pydantic_ai.messages import ModelRequest, ToolReturnPart
        from pydantic_example import project
        with self.assertRaises(ValueError):
            project([ModelRequest(parts=[ToolReturnPart("lookup", "answer")])], None)
