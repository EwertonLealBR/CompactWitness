"""Two synthetic requests through Pydantic AI 2.84.0. No provider needed."""
import os

if __name__ == "__main__":
    os.environ["PYDANTIC_AI_NO_VERSION_CHECK"] = "1"
    os.environ["PYDANTIC_AI_NO_BANNER"] = "1"

import argparse
import json
from pydantic_ai import Agent
from pydantic_ai.capabilities import ProcessHistory
from pydantic_ai.messages import ModelResponse, SystemPromptPart, TextPart, UserPromptPart
from pydantic_ai.models.function import FunctionModel
from carrycheck import check_steps


def project(messages, instructions):
    """Snapshot the text-only FunctionModel input, including active instructions once."""
    rows = []
    if instructions:
        rows.append({"role": "instructions", "content": instructions})
    roles = {SystemPromptPart: "system", TextPart: "assistant", UserPromptPart: "user"}
    for message in messages:
        for part in message.parts:
            role = roles.get(type(part))
            if role is None or not isinstance(part.content, str) or not part.content.strip():
                raise ValueError("Expected non-empty plain text parts")
            rows.append({"role": role, "content": part.content})
    return rows


async def replay(use_instructions):
    marker = "[[locale=pt-BR]]"
    frames = []

    async def observe(messages, info):
        frames.append(project(messages, info.instructions))
        return ModelResponse(parts=[TextPart("Previous preference: " + marker)])

    async def last_two(messages):
        # A deliberately naive application policy for this text-only example.
        return messages[-2:]

    config = {"instructions": marker} if use_instructions else {"system_prompt": marker}
    agent = Agent(FunctionModel(observe), capabilities=[ProcessHistory(last_two)], **config)
    first = await agent.run("Read the preference")
    await agent.run("Continue", message_history=first.all_messages())
    if len(frames) != 2:
        raise RuntimeError("Expected exactly two model requests")
    role = "instructions" if use_instructions else "system"
    return check_steps([marker, {"role": role, "marker": marker}], frames)


if __name__ == "__main__":
    import asyncio

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--system-prompt", action="store_true", help="Demonstrate a lost system prompt")
    result = asyncio.run(replay(not parser.parse_args().system_prompt))
    print(json.dumps(result))
    raise SystemExit(0 if result["ok"] else 1)
