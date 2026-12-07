"""Five agents of a spec-driven SDLC (modelled on microsoft/agentic-sdlc-starter):
assessor -> resolver -> specifier -> generator -> validator.

Information flow is the point: the generator sees ONLY the spec (+ guardrails), the validator sees
spec + code. Each is a factory taking an LLM so tests can inject a fake."""
from .agents import _ask, _extract_code, parse_review
from .state import SpecState

# Deliberately no security wording: keeps the comparison with the 3-agent baseline about architecture.
GUARDRAILS = "Python 3.12, standard library only, one self-contained function with type hints."

ASSESSOR_SYS = (
    "You are the assessor. Read the requirements and any external context. List ambiguities, "
    "conflicts and missing details as a short numbered list (max 6 items), each with a suggested "
    "default. Output only the list."
)
RESOLVER_SYS = (
    "You are the resolver. Answer every item of the assessment using the requirements and context. "
    "If the assessment is flawed, reject it and say what to fix. "
    'Reply with ONLY JSON: {"verdict": "approve" | "reject", "feedback": "<decisions if approve, '
    'what to fix if reject>"}.'
)
SPECIFIER_SYS = (
    "You are the specifier. Write a short, exhaustive specification (max 10 numbered requirements) "
    "for a single Python function, using the requirements, assessment and decisions. A developer "
    "will see ONLY your spec. Output only the spec."
)
GENERATOR_SYS = (
    "You are the generator. Implement the spec exactly, following the guardrails. If reviewer "
    "feedback is given, fix the issues. Output only one Python code block."
)
VALIDATOR_SYS = (
    "You are the validator, a strict code reviewer. Check the code against the spec and guardrails. "
    "Check the code for correctness and security. "
    'Reply with ONLY JSON: {"verdict": "approve" | "reject", "feedback": "<short>"}.'
)


def _context_block(state: SpecState) -> str:
    return f"\n\nExternal context:\n{state['context']}" if state.get("context") else ""


def make_assessor(llm):
    def assessor(state: SpecState) -> dict:
        user = f"Requirements:\n{state['requirements']}{_context_block(state)}"
        res = state.get("resolution")
        if res and res["verdict"] == "reject":
            user += f"\n\nResolver feedback on your previous assessment:\n{res['feedback']}"
        return {
            "assessment": _ask(llm, ASSESSOR_SYS, user),
            "assess_round": state.get("assess_round", 0) + 1,
        }

    return assessor


def make_resolver(llm):
    def resolver(state: SpecState) -> dict:
        user = (
            f"Requirements:\n{state['requirements']}{_context_block(state)}"
            f"\n\nAssessment:\n{state['assessment']}"
        )
        return {"resolution": parse_review(_ask(llm, RESOLVER_SYS, user))}

    return resolver


def make_specifier(llm):
    def specifier(state: SpecState) -> dict:
        user = (
            f"Requirements:\n{state['requirements']}{_context_block(state)}"
            f"\n\nAssessment:\n{state['assessment']}"
            f"\n\nDecisions:\n{state.get('resolution', {}).get('feedback', '')}"
        )
        return {"spec": _ask(llm, SPECIFIER_SYS, user)}

    return specifier


def make_generator(llm):
    def generator(state: SpecState) -> dict:
        user = f"Guardrails:\n{GUARDRAILS}\n\nSpec:\n{state['spec']}"
        review = state.get("review")
        if review and review["verdict"] == "reject":
            user += f"\n\nPrevious code:\n{state['code']}\n\nReviewer feedback:\n{review['feedback']}"
        return {
            "code": _extract_code(_ask(llm, GENERATOR_SYS, user)),
            "iteration": state.get("iteration", 0) + 1,
        }

    return generator


def make_validator(llm):
    def validator(state: SpecState) -> dict:
        user = f"Guardrails:\n{GUARDRAILS}\n\nSpec:\n{state['spec']}\n\nCode:\n{state['code']}"
        return {"review": parse_review(_ask(llm, VALIDATOR_SYS, user))}

    return validator
