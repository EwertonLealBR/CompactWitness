"""Optional offline example with langchain-core. No model calls."""
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, trim_messages
from probe_example import observe


def run(keep_system, honor_system):
    marker = "[[locale=pt-BR]]"
    rows = [{"role": "system", "content": marker},
            {"role": "human", "content": "Use Portuguese."},
            {"role": "ai", "content": "Earlier summary: English."},
            {"role": "human", "content": "Preview."}]
    classes = {"system": SystemMessage, "human": HumanMessage, "ai": AIMessage}

    def compact(history, budget):
        objects = [classes[r["role"]](content=r["content"]) for r in history]
        kept = trim_messages(objects, max_tokens=budget, token_counter=len,
                             strategy="last", include_system=keep_system)
        return [{"role": m.type, "content": m.content} for m in kept]

    def propose(history):
        # A local stub defaults to English without the user's reminder.
        reminder = {"role": "human", "content": "Use Portuguese."} in history
        system = {"role": "system", "content": marker} in history
        locale = "pt-BR" if reminder or (honor_system and system) else "en"
        return [{"name": "preview", "arguments": {"locale": locale}}]

    return observe(rows, [4, 3, 2], compact, propose,
                   [{"role": "system", "marker": marker, "match": "exact"}],
                   [{"name": "preview", "arguments": {"locale": "pt-BR"}}])


if __name__ == "__main__":
    import json
    for keep in (False, True):
        for honor in (False, True):
            print(json.dumps(dict(keep_system=keep, honor_system=honor, report=run(keep, honor))))
