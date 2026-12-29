"""Builds demo/reviews_demo.csv: 400 real Kazakh reviews from the KazSAnDRA TEST split (CC BY 4.0) and the
54 constructed examples of the annotation guidelines (column "source" tells which is which).

    python scripts/build_demo_file.py [path to KazSAnDRA/dataset]
"""
import csv
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ml"))
from src.poc.data import DEFAULT_DIR, load  # noqa: E402
from src.training.eval_guidelines import examples  # noqa: E402
from app.normalizer import clean  # noqa: E402


# rude words are left out of the demo file only, not out of training or evaluation data
RUDE = re.compile(r"сук|бля|хуй|хуе|пизд|ебан|еба|тупо|мал |харам|боқ|бок |қотақ|котак|сік|сиге|амы|ешак|есек|жындысың|дерьм|говн|😾|💩|🖕", re.I)


def main(path=DEFAULT_DIR):
    _, test = load(path)
    test = test[~test["text"].str.contains(RUDE)]
    neg, pos = test[test["label"] == 0], test[test["label"] == 1]
    real = [clean(t) for part in (neg, pos) for t in part[part["text"].str.len().between(15, 200)].sample(200, random_state=7)["text"]]
    rows = [(t, "KazSAnDRA") for t in real] + [(t, "constructed example") for _, _, t in examples()]
    rows = [rows[(i * 89) % len(rows)] for i in range(len(rows))]          # fixed shuffle (89 and 454 are coprime)
    out = ROOT / "demo" / "reviews_demo.csv"
    out.parent.mkdir(exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["id", "отзыв", "source"])
        w.writerows((i, t, s) for i, (t, s) in enumerate(rows, 1))
    print(len(rows), "rows")


if __name__ == "__main__":
    main(*sys.argv[1:2])
