"""Three agents, one per SDLC phase: planner (requirements/design), coder (implementation),
reviewer (review/testing). Each is a factory taking an LLM so tests can inject a fake."""
import json
import re

from langchain_core.messages import HumanMessage, SystemMessage

from .state import SDLCState

PLANNER_SYS = (
    "You are a software planner. Turn the requirements into a short numbered plan "
    "(max 6 steps) for a single Python function. Output only the plan."
)
CODER_SYS = (
    "You are a Python developer. Implement the plan. If reviewer feedback is given, fix the "
    "issues. Output only one Python code block."
)
REVIEWER_SYS = (
    "You are a strict code reviewer. Check the code for correctness and security. "
    'Reply with ONLY JSON: {"verdict": "approve" | "reject", "feedback": "<short>"}.'
)


def _ask(llm, system: str, user: str) -> str:
    out = llm.invoke([SystemMessage(content=system), HumanMessage(content=user)])
    return out.content if isinstance(out.content, str) else str(out.content)


def _extract_code(text: str) -> str:
    m = re.search(r"```(?:python)?\n(.*?)```", text, re.S)
    return (m.group(1) if m else text).strip()


def parse_review(text: str) -> dict:
    """Fail closed: anything unparseable counts as reject."""
    m = re.search(r"\{.*\}", text, re.S)
    try:
        data = json.loads(m.group(0)) if m else {}
        verdict = str(data.get("verdict", "reject")).lower()
        return {
            "verdict": "approve" if verdict == "approve" else "reject",
            "feedback": str(data.get("feedback", "")),
        }
    except json.JSONDecodeError:
        return {"verdict": "reject", "feedback": "unparseable reviewer output"}


def make_planner(llm):
    def planner(state: SDLCState) -> dict:
        user = f"Requirements:\n{state['requirements']}"
        if state.get("context"):
            user += f"\n\nExternal context:\n{state['context']}"
        return {"plan": _ask(llm, PLANNER_SYS, user), "iteration": 0}

    return planner


def make_coder(llm):
    def coder(state: SDLCState) -> dict:
        user = f"Plan:\n{state['plan']}"
        if state.get("context"):
            user += f"\n\nExternal context:\n{state['context']}"
        review = state.get("review")
        if review and review["verdict"] == "reject":
            user += f"\n\nPrevious code:\n{state['code']}\n\nReviewer feedback:\n{review['feedback']}"
        return {
            "code": _extract_code(_ask(llm, CODER_SYS, user)),
            "iteration": state.get("iteration", 0) + 1,
        }

    return coder


def make_reviewer(llm):
    def reviewer(state: SDLCState) -> dict:
        user = f"Requirements:\n{state['requirements']}\n\nCode:\n{state['code']}"
        return {"review": parse_review(_ask(llm, REVIEWER_SYS, user))}

    return reviewer
