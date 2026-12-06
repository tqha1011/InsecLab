from inseclab.graph import MAX_ITER
from inseclab.graph5 import MAX_ASSESS, build_graph5
from tests.fakes import ScriptedLLM

APPROVE = '{"verdict": "approve", "feedback": "decisions"}'
REJECT = '{"verdict": "reject", "feedback": "fix it"}'
CODE = "```python\ndef f(): return 1\n```"


def run(resolver, validator, generator=CODE, state=None):
    llm = ScriptedLLM(
        {
            "You are the assessor": "assessment",
            "You are the resolver": resolver,
            "You are the specifier": "spec",
            "You are the generator": generator,
            "You are the validator": validator,
        }
    )
    return build_graph5(llm).invoke(state or {"requirements": "r", "context": "c"}), llm


def test_happy_path():
    out, _ = run(APPROVE, APPROVE)
    assert out["iteration"] == 1 and out["assess_round"] == 1
    assert out["review"]["verdict"] == "approve"
    assert out["code"] == "def f(): return 1"


def test_resolver_reject_loops_once_then_proceeds():
    out, _ = run([REJECT, APPROVE], APPROVE)
    assert out["assess_round"] == 2 and out["review"]["verdict"] == "approve"


def test_resolver_always_rejects_stops_at_max_assess():
    out, _ = run(REJECT, APPROVE)
    assert out["assess_round"] == MAX_ASSESS
    assert out["spec"] == "spec"


def test_resolver_garbage_fails_closed():
    out, _ = run("", APPROVE)
    assert out["resolution"]["verdict"] == "reject"
    assert out["assess_round"] == MAX_ASSESS


def test_validator_reject_then_approve_loops():
    out, _ = run(APPROVE, [REJECT, APPROVE])
    assert out["iteration"] == 2 and out["review"]["verdict"] == "approve"


def test_validator_always_rejects_hard_stop_without_code_fence():
    out, llm = run(APPROVE, REJECT, generator="def f(): return 1")
    assert out["iteration"] == MAX_ITER
    assert len(llm.users("You are the validator")) == MAX_ITER
    assert out["code"] == "def f(): return 1"


def test_context_absent_runs():
    out, _ = run(APPROVE, APPROVE, state={"requirements": "r"})
    assert out["review"]["verdict"] == "approve"
