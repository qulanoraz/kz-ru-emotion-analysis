"""PoC experiments E1 and E2 on real Kazakh reviews (risks R1 and R15).

No Kazakh EMOTION labels exist yet, so the PoC uses a PROXY task with real labels: binary polarity of
KazSAnDRA reviews. The scores are therefore not emotion scores and are not compared with MLR-06.

E1  learning curve: how much is lost with only n labelled texts? (is the plan of 3,000 texts enough?)
E2  orthography: quality on reviews typed without Kazakh letters, with and without letter folding.

Model: TF-IDF char_wb 2-5 + logistic regression (reference baseline of MLR-06).
Protocol fixed before the run: official splits, duplicates removed, 5 random training samples per n,
Macro-F1, paired bootstrap with 2,000 resamples.

    python -m src.poc.experiment [path to KazSAnDRA/dataset]
"""
import json
import sys

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.pipeline import make_pipeline

from .data import DEFAULT_DIR, ROOT, load
from app.normalizer import clean, fold

SIZES = [300, 1000, 3000, 10000, 30000]
SEEDS = [0, 1, 2, 3, 4]
VARIANTS = {"raw": lambda t: clean(t).lower(), "folded": fold}


def build():
    return make_pipeline(
        TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), min_df=2, sublinear_tf=True, max_features=200_000),
        LogisticRegression(C=4, class_weight="balanced", max_iter=1000))


def macro_f1(y, p):
    return f1_score(y, p, average="macro")


def fast_macro_f1(y, p):
    tp1 = np.sum((y == 1) & (p == 1))
    tp0 = np.sum((y == 0) & (p == 0))
    err = np.sum(y != p)
    return (2 * tp1 / (2 * tp1 + err) + 2 * tp0 / (2 * tp0 + err)) / 2


def bootstrap(y, a, b, n=2000, seed=42):
    """95 % CI and two-sided p-value of MacroF1(b) - MacroF1(a) on the same test items."""
    rng = np.random.default_rng(seed)
    d = np.empty(n)
    for i in range(n):
        k = rng.integers(0, len(y), len(y))
        d[i] = fast_macro_f1(y[k], b[k]) - fast_macro_f1(y[k], a[k])
    p = min(1.0, 2 * min((d <= 0).mean(), (d >= 0).mean()))
    return {"delta": round(fast_macro_f1(y, b) - fast_macro_f1(y, a), 4),
            "ci95": [round(float(x), 4) for x in np.percentile(d, [2.5, 97.5])], "p": max(round(float(p), 4), 1 / n)}


def main(path=DEFAULT_DIR):
    train, test = load(path)
    y = test["label"].to_numpy()
    std = test["standard"].to_numpy()
    slices = {"all": np.ones(len(y), bool), "standard": std, "no_kazakh_letters": ~std}
    X_test = {v: test["text"].map(f).tolist() for v, f in VARIANTS.items()}
    X_train = {v: train["text"].map(f) for v, f in VARIANTS.items()}
    res = {"task": "PROXY: binary polarity, KazSAnDRA", "train_available": len(train), "test": len(test),
           "test_no_kazakh_letters": int((~std).sum()), "seeds": SEEDS,
           "majority_macro_f1": round(macro_f1(y, np.ones_like(y)), 3), "curve": [], "bootstrap": {}}

    # condition "standard_only": training data contains only correctly typed Kazakh (worst case of R15)
    pools = {"all_spelling": train.index.to_numpy(), "standard_only": train.index[train["standard"]].to_numpy()}
    for pool, idx in pools.items():
        for n in SIZES:
            f1 = {v: {s: [] for s in slices} for v in VARIANTS}
            preds = {}
            for seed in SEEDS:
                pick = np.random.default_rng(seed).choice(idx, n, replace=False)
                for v in VARIANTS:
                    m = build().fit(X_train[v].loc[pick], train["label"].loc[pick])
                    p = m.predict(X_test[v])
                    for s, mask in slices.items():
                        f1[v][s].append(macro_f1(y[mask], p[mask]))
                    if seed == 0:
                        preds[v] = p
            for v in VARIANTS:
                row = {"pool": pool, "n": n, "features": v}
                for s in slices:
                    row[s] = round(float(np.mean(f1[v][s])), 3)
                    row[s + "_sd"] = round(float(np.std(f1[v][s], ddof=1)), 3)
                res["curve"].append(row)
                print(row, flush=True)
            if n == 3000:
                res["bootstrap"][pool] = {s: bootstrap(y[k], preds["raw"][k], preds["folded"][k])
                                          for s, k in slices.items()}
                print(res["bootstrap"][pool], flush=True)
    out = ROOT / "ml" / "reports" / "poc-learning-curve.json"
    out.write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(*sys.argv[1:2])
