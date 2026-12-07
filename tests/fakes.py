from types import SimpleNamespace


class ScriptedLLM:
    """Fake LLM keyed by a substring of the system prompt (e.g. "You are the resolver").

    replies maps key -> str (always returned) or list[str] (consumed in order, last repeats).
    Records every call as (system, user) in self.calls.
    """

    def __init__(self, replies: dict):
        self.replies = {k: (list(v) if isinstance(v, list) else v) for k, v in replies.items()}
        self.calls: list[tuple[str, str]] = []

    def invoke(self, messages):
        system, user = messages[0].content, messages[1].content
        self.calls.append((system, user))
        for key, val in self.replies.items():
            if key in system:
                if isinstance(val, list):
                    text = val.pop(0) if len(val) > 1 else val[0]
                else:
                    text = val
                return SimpleNamespace(content=text)
        raise AssertionError(f"no scripted reply for system prompt: {system[:60]!r}")

    def users(self, key: str) -> list[str]:
        return [u for s, u in self.calls if key in s]
