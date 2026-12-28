"""Compares classifier versions on the 54 CONSTRUCTED guideline examples (3 per label and language).

A sanity check only: the examples are short, clean and written by the team, so the numbers are not an
estimate of quality on real texts. The real evaluation follows DOC-09 §9.4 on the frozen test set.

    python -m src.training.eval_guidelines
"""
import json

from sklearn.metrics import f1_score

from src.poc.data import ROOT
from app.classifier import LABELS, load_classifier


def examples():
    label = None
    text = (ROOT / "ml/annotation/guidelines.md").read_text(encoding="utf-8").split("## 5.")[1].split("## 6.")[0]
    for line in text.splitlines():
        if line.startswith("### "):
            label = line[4:].strip()
        elif line.startswith("|") and "---" not in line and not line.startswith("| kk"):
            for lang, cell in zip(("kk", "ru", "mixed"), line.strip("|").split("|")):
                yield label, lang, cell.strip()


def main():
    rows = list(examples())
    res = {"n": len(rows), "note": "constructed examples, sanity check only", "majority_accuracy": round(1 / 6, 3)}
    for name in ("stub", "hybrid"):
        probs = load_classifier(name).predict([t for _, _, t in rows])
        pred = [max(p, key=p.get) for p in probs]
        gold = [r[0] for r in rows]
        res[name] = {"correct": sum(a == b for a, b in zip(gold, pred)),
                     "macro_f1": round(f1_score(gold, pred, labels=LABELS, average="macro"), 3),
                     "correct_by_language": {lg: sum(g == p for (g, r, _), p in zip(rows, pred) if r == lg)
                                             for lg in ("kk", "ru", "mixed")},
                     "correct_by_label": {lb: sum(g == p == lb for g, p in zip(gold, pred)) for lb in LABELS}}
    (ROOT / "ml/reports/guideline-check.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
