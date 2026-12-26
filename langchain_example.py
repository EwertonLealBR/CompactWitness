"""Optional offline example. Tested with langchain-core 1.9.6."""
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, trim_messages
from carrycheck import check_steps


def project(history):
    for messages in history:
        texts = []
        for message in messages:
            if not isinstance(message.content, str):
                raise ValueError("This example only accepts text messages")
            if message.content.strip():
                texts.append({"role": message.type, "content": message.content})
        yield texts


def audit(history, rules, role=None):
    if role is not None:
        rules = [{"role": role, "marker": rule} for rule in rules]
    return check_steps(rules, project(history))


def replay(marker, keep_system):
    messages = [
        SystemMessage(marker), HumanMessage("Review"),
        AIMessage("Obsolete: " + marker), HumanMessage("Next"),
    ]
    history = [messages]
    for budget in (4, 3, 2):
        messages = trim_messages(messages, max_tokens=budget, token_counter=len,
                                 strategy="last", include_system=keep_system)
        history.append(messages)
    return history


if __name__ == "__main__":
    marker = "[[locale=pt-BR]]"
    for keep in (True, False):
        history = replay(marker, keep)
        print("include_system =", keep)
        for role in (None, "system"):
            print(role or "all", audit(history, [marker], role))
