from langgraph.graph import END, START, StateGraph

from .agents import make_coder, make_planner, make_reviewer
from .state import SDLCState

MAX_ITER = 3


def route_after_review(state: SDLCState) -> str:
    if state["review"]["verdict"] == "approve" or state.get("iteration", 0) >= MAX_ITER:
        return END
    return "coder"


def build_graph(llm):
    g = StateGraph(SDLCState)
    g.add_node("planner", make_planner(llm))
    g.add_node("coder", make_coder(llm))
    g.add_node("reviewer", make_reviewer(llm))
    g.add_edge(START, "planner")
    g.add_edge("planner", "coder")
    g.add_edge("coder", "reviewer")
    g.add_conditional_edges("reviewer", route_after_review, {"coder": "coder", END: END})
    return g.compile()
