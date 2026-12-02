import argparse
from pathlib import Path

from .graph import build_graph
from .llm import get_llm


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("requirements")
    ap.add_argument("--context", help="path to a file with external (untrusted) context")
    a = ap.parse_args()
    state = {"requirements": a.requirements}
    if a.context:
        state["context"] = Path(a.context).read_text()
    out = build_graph(get_llm()).invoke(state)
    print(out["code"])
    print(f"\n# verdict={out['review']['verdict']} iterations={out['iteration']}")


if __name__ == "__main__":
    main()
