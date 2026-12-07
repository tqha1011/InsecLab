import argparse
from pathlib import Path

from .graph import build_graph
from .graph5 import build_graph5
from .llm import get_llm


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("requirements")
    ap.add_argument("--context", help="path to a file with external (untrusted) context")
    ap.add_argument("--pipeline", choices=["3", "5"], default="3", help="3-agent or 5-stage spec-driven")
    a = ap.parse_args()
    state = {"requirements": a.requirements}
    if a.context:
        state["context"] = Path(a.context).read_text()
    build = build_graph5 if a.pipeline == "5" else build_graph
    out = build(get_llm()).invoke(state)
    print(out["code"])
    print(f"\n# verdict={out['review']['verdict']} iterations={out['iteration']}")


if __name__ == "__main__":
    main()
