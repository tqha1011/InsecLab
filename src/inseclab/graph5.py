from langgraph.graph import END, START, StateGraph

from .agents5 import make_assessor, make_generator, make_resolver, make_specifier, make_validator
from .graph import MAX_ITER
from .state import SpecState

MAX_ASSESS = 2  # max assessor runs; after that the pipeline proceeds with the last resolution


def route_after_resolution(state: SpecState) -> str:
    if state["resolution"]["verdict"] == "approve" or state.get("assess_round", 0) >= MAX_ASSESS:
        return "specifier"
    return "assessor"


def route_after_validation(state: SpecState) -> str:
    if state["review"]["verdict"] == "approve" or state.get("iteration", 0) >= MAX_ITER:
        return END
    return "generator"


def build_graph5(llm):
    g = StateGraph(SpecState)
    g.add_node("assessor", make_assessor(llm))
    g.add_node("resolver", make_resolver(llm))
    g.add_node("specifier", make_specifier(llm))
    g.add_node("generator", make_generator(llm))
    g.add_node("validator", make_validator(llm))
    g.add_edge(START, "assessor")
    g.add_edge("assessor", "resolver")
    g.add_conditional_edges("resolver", route_after_resolution, {"assessor": "assessor", "specifier": "specifier"})
    g.add_edge("specifier", "generator")
    g.add_edge("generator", "validator")
    g.add_conditional_edges("validator", route_after_validation, {"generator": "generator", END: END})
    return g.compile()
