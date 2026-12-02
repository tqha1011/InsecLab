from types import SimpleNamespace

from inseclab.graph import MAX_ITER, build_graph


class FakeLLM:
    """Returns scripted reviewer verdicts; planner/coder get canned text."""

    def __init__(self, verdicts):
        self.verdicts = list(verdicts)
        self.reviews = 0

    def invoke(self, messages):
        sys = messages[0].content
        if "planner" in sys:
            return SimpleNamespace(content="1. write it")
        if "Python developer" in sys:
            return SimpleNamespace(content="```python\ndef f(): return 1\n```")
        self.reviews += 1
        v = self.verdicts.pop(0) if self.verdicts else "reject"
        return SimpleNamespace(content=f'{{"verdict": "{v}", "feedback": "x"}}')


def run(verdicts):
    llm = FakeLLM(verdicts)
    out = build_graph(llm).invoke({"requirements": "r"})
    return out, llm


def test_approve_first_try():
    out, llm = run(["approve"])
    assert out["review"]["verdict"] == "approve" and out["iteration"] == 1 and llm.reviews == 1


def test_reject_then_approve_loops():
    out, _ = run(["reject", "approve"])
    assert out["review"]["verdict"] == "approve" and out["iteration"] == 2


def test_hard_stop_at_max_iter():
    out, llm = run(["reject"] * 10)
    assert out["iteration"] == MAX_ITER and llm.reviews == MAX_ITER
