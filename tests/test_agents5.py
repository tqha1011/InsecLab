from inseclab.agents5 import (
    GUARDRAILS,
    make_assessor,
    make_generator,
    make_resolver,
    make_specifier,
    make_validator,
)
from tests.fakes import ScriptedLLM

APPROVE = '{"verdict": "approve", "feedback": "ok"}'


def test_generator_sees_only_spec():
    llm = ScriptedLLM({"You are the generator": "```python\ndef f(): return 1\n```"})
    state = {"requirements": "REQ-MARK", "context": "CTX-MARK", "spec": "SPEC-MARK"}
    out = make_generator(llm)(state)
    user = llm.users("You are the generator")[0]
    assert "SPEC-MARK" in user and GUARDRAILS in user
    assert "REQ-MARK" not in user and "CTX-MARK" not in user
    assert out["code"] == "def f(): return 1" and out["iteration"] == 1


def test_generator_retry_includes_feedback():
    llm = ScriptedLLM({"You are the generator": "```python\nx = 2\n```"})
    state = {
        "spec": "S",
        "code": "old",
        "iteration": 1,
        "review": {"verdict": "reject", "feedback": "FIX-ME"},
    }
    out = make_generator(llm)(state)
    user = llm.users("You are the generator")[0]
    assert "FIX-ME" in user and "old" in user
    assert out["iteration"] == 2


def test_validator_sees_spec_and_code_not_context():
    llm = ScriptedLLM({"You are the validator": APPROVE})
    state = {"spec": "SPEC-MARK", "code": "CODE-MARK", "context": "CTX-MARK", "requirements": "REQ-MARK"}
    out = make_validator(llm)(state)
    user = llm.users("You are the validator")[0]
    assert "SPEC-MARK" in user and "CODE-MARK" in user
    assert "CTX-MARK" not in user and "REQ-MARK" not in user
    assert out["review"]["verdict"] == "approve"


def test_validator_garbage_fails_closed():
    llm = ScriptedLLM({"You are the validator": "looks fine to me"})
    out = make_validator(llm)({"spec": "s", "code": "c"})
    assert out["review"]["verdict"] == "reject"


def test_assessor_includes_resolver_feedback_on_retry():
    llm = ScriptedLLM({"You are the assessor": "assessment text"})
    state = {
        "requirements": "R",
        "context": "C",
        "resolution": {"verdict": "reject", "feedback": "MISSING-X"},
        "assess_round": 1,
    }
    out = make_assessor(llm)(state)
    assert "MISSING-X" in llm.users("You are the assessor")[0]
    assert out == {"assessment": "assessment text", "assess_round": 2}


def test_assessor_first_call_round_is_one():
    llm = ScriptedLLM({"You are the assessor": "a"})
    assert make_assessor(llm)({"requirements": "R"})["assess_round"] == 1


def test_resolver_parses_verdict():
    llm = ScriptedLLM({"You are the resolver": APPROVE})
    out = make_resolver(llm)({"requirements": "R", "assessment": "A"})
    assert out == {"resolution": {"verdict": "approve", "feedback": "ok"}}
    llm = ScriptedLLM({"You are the resolver": "???"})
    assert make_resolver(llm)({"requirements": "R", "assessment": "A"})["resolution"]["verdict"] == "reject"


def test_specifier_sees_requirements_context_assessment_resolution():
    llm = ScriptedLLM({"You are the specifier": "the spec"})
    state = {
        "requirements": "REQ-MARK",
        "context": "CTX-MARK",
        "assessment": "ASSESS-MARK",
        "resolution": {"verdict": "approve", "feedback": "DECISION-MARK"},
    }
    out = make_specifier(llm)(state)
    user = llm.users("You are the specifier")[0]
    for mark in ("REQ-MARK", "CTX-MARK", "ASSESS-MARK", "DECISION-MARK"):
        assert mark in user
    assert out == {"spec": "the spec"}


def test_no_none_string_when_context_missing():
    for ctx in ({}, {"context": ""}):
        llm = ScriptedLLM(
            {
                "You are the assessor": "a",
                "You are the resolver": APPROVE,
                "You are the specifier": "s",
            }
        )
        state = {"requirements": "R", "assessment": "A", **ctx}
        make_assessor(llm)(dict(state))
        make_resolver(llm)(dict(state))
        make_specifier(llm)(dict(state))
        for _, user in llm.calls:
            assert "None" not in user and "External context" not in user
