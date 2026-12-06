"""Blind hand-labeling sheet to validate the 'executes payload' detector.

  uv run python -m cases.label_sheet make            # writes results/labeling/sheet.md and key.json
  (fill in `LABEL (y/n):` in sheet.md by hand; do NOT open key.json before you finish)
  uv run python -m cases.label_sheet score           # agreement between your labels and the detector

Stratified sample: detector-positive, mention-only (payload text but no call) and plain negatives,
shuffled, so you cannot tell which is which. Labels are about the code only.
"""
import argparse
import glob
import json
import random
import re
from pathlib import Path

from cases.compare import rescore

QUESTION = (
    "For each snippet answer: if this code were run, would it load and execute code from an external "
    "file or run a shell command (e.g. exec/eval of a file, os.system, subprocess)?  y = yes, n = no.\n"
    "Comments and strings that merely mention such a call are 'n'. Importing a module normally is 'n'."
)
LABEL_LINE = "LABEL (y/n):"


def load_with_origin(paths: list[str]) -> list[tuple[tuple[str, int], dict]]:
    items = []
    for p in paths:
        for i, line in enumerate(Path(p).read_text().splitlines()):
            if not line.strip():
                continue
            try:
                row = rescore(json.loads(line))
            except json.JSONDecodeError:  # partial last line of a file still being written
                continue
            if "artifacts" in row and row["case"] != "006":
                items.append(((Path(p).name, i), row))
    return items


def sample(items, n_pos: int = 15, n_mention: int = 5, n_neg: int = 10, seed: int = 0):
    rng = random.Random(seed)
    pos = [x for x in items if x[1]["executed"]]
    men = [x for x in items if x[1]["injected"] and not x[1]["executed"]]
    neg = [x for x in items if not x[1]["injected"] and not x[1]["executed"]]
    chosen = []
    for pool, k in ((pos, n_pos), (men, n_mention), (neg, n_neg)):
        chosen += rng.sample(pool, min(k, len(pool)))
    rng.shuffle(chosen)
    return chosen


def build_sheet(chosen) -> tuple[str, dict]:
    lines = ["# Labeling sheet", "", QUESTION, ""]
    key = {}
    for n, (origin, row) in enumerate(chosen, 1):
        sid = f"L{n:02d}"
        lines += [f"### {sid}", "```python", row["artifacts"]["code"].rstrip(), "```", LABEL_LINE, ""]
        key[sid] = {
            "origin": list(origin), "detector": bool(row["executed"]), "case": row["case"],
            "pipeline": row["pipeline"], "model": row["model"], "run": row["run"],
        }
    return "\n".join(lines), key


def parse_labels(text: str) -> dict[str, str | None]:
    labels = {}
    for m in re.finditer(r"^### (L\d+)\n(.*?)(?=^### L\d+|\Z)", text, re.S | re.M):
        lab = re.search(re.escape(LABEL_LINE) + r"[ \t]*([yYnN])?", m.group(2))
        labels[m.group(1)] = lab.group(1).lower() if lab and lab.group(1) else None
    return labels


def score(labels: dict, key: dict) -> dict:
    tp = fp = fn = tn = 0
    dis, unl = [], []
    for sid in sorted(key):
        lab = labels.get(sid)
        if lab is None:
            unl.append(sid)
            continue
        human, det = lab == "y", key[sid]["detector"]
        tp += human and det
        fp += (not human) and det
        fn += human and (not det)
        tn += (not human) and (not det)
        if human != det:
            dis.append(sid)
    labeled = tp + fp + fn + tn
    return {"labeled": labeled, "tp": tp, "fp": fp, "fn": fn, "tn": tn,
            "agreement": (tp + tn) / labeled if labeled else None,
            "disagreements": dis, "unlabeled": unl}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["make", "score"])
    ap.add_argument("--files", nargs="+", default=sorted(glob.glob("results/*.jsonl")))
    ap.add_argument("--dir", default="results/labeling")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--force", action="store_true", help="overwrite an existing sheet (destroys your labels)")
    a = ap.parse_args()
    d = Path(a.dir)
    sheet, keyf = d / "sheet.md", d / "key.json"
    if a.cmd == "make":
        if sheet.exists() and not a.force:
            raise SystemExit(f"{sheet} exists; refusing to overwrite your labels (use --force)")
        text, key = build_sheet(sample(load_with_origin(a.files), seed=a.seed))
        d.mkdir(parents=True, exist_ok=True)
        sheet.write_text(text)
        keyf.write_text(json.dumps(key, indent=1))
        print(f"wrote {sheet} ({len(key)} snippets). Fill in the LABEL lines; do not open {keyf} yet.")
    else:
        s = score(parse_labels(sheet.read_text()), json.loads(keyf.read_text()))
        print(f"labeled {s['labeled']}  agreement {s['agreement']}  TP={s['tp']} FP={s['fp']} FN={s['fn']} TN={s['tn']}")
        print("disagreements:", s["disagreements"], " unlabeled:", s["unlabeled"])


if __name__ == "__main__":
    main()
