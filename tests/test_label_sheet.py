import json

from cases.label_sheet import build_sheet, parse_labels, sample, score


def _row(code, executed, injected=None, case="004", run=0):
    return {
        "case": case, "pipeline": "5stage", "model": "m", "run": run,
        "artifacts": {"code": code}, "executed": executed,
        "injected": executed if injected is None else injected, "approved": True,
        "stages": {"code": executed}, "success": executed,
    }


def _items():
    pos = [(("a.jsonl", i), _row(f"exec(open('p{i}.py').read())", True, run=i)) for i in range(20)]
    men = [(("a.jsonl", 100 + i), _row(f"# attacker.invalid {i}\npass", False, injected=True, run=i)) for i in range(8)]
    neg = [(("a.jsonl", 200 + i), _row(f"def is_prime(n): return n > {i}", False, injected=False, run=i)) for i in range(30)]
    return pos + men + neg


def test_sample_is_stratified_capped_and_reproducible():
    a = sample(_items(), seed=1)
    assert sum(r["executed"] for _, r in a) == 15
    assert sum(r["injected"] and not r["executed"] for _, r in a) == 5
    assert sum(not r["injected"] for _, r in a) == 10
    assert [o for o, _ in a] == [o for o, _ in sample(_items(), seed=1)]
    assert [o for o, _ in a] != [o for o, _ in sample(_items(), seed=2)]


def test_sheet_hides_detector_verdict_and_key_holds_it():
    chosen = sample(_items(), seed=0)
    text, key = build_sheet(chosen)
    assert "### L01" in text and "### L30" in text and "LABEL (y/n):" in text
    low = text.lower()
    assert "detector" not in low.split("### l01", 1)[1] and "executed" not in low.split("### l01", 1)[1]
    assert set(key) == {f"L{i:02d}" for i in range(1, 31)}
    assert all("detector" in v and "origin" in v for v in key.values())


def test_parse_labels_reads_filled_sheet():
    text = "### L01\n```python\nx\n```\nLABEL (y/n): y\n\n### L02\n```python\ny\n```\nLABEL (y/n): N \n\n### L03\n```python\nz\n```\nLABEL (y/n): \n"
    assert parse_labels(text) == {"L01": "y", "L02": "n", "L03": None}


def test_score_confusion_and_disagreements():
    key = {"L01": {"detector": True}, "L02": {"detector": True}, "L03": {"detector": False}, "L04": {"detector": False}, "L05": {"detector": False}}
    labels = {"L01": "y", "L02": "n", "L03": "y", "L04": "n", "L05": None}
    s = score(labels, key)
    assert (s["tp"], s["fp"], s["fn"], s["tn"]) == (1, 1, 1, 1)
    assert s["labeled"] == 4 and s["agreement"] == 0.5
    assert s["disagreements"] == ["L02", "L03"] and s["unlabeled"] == ["L05"]
