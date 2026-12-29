"""Trains the first Kazakh emotion model (v0.1) from WEAK labels: the emoji written by the reviewer.

A KazSAnDRA review with emoji of exactly one group (joy, anger, sadness) gets that label; the emoji
are then REMOVED from the text, so the model has to learn from words. fear and surprise have only
about 100 noisy examples each and are not learned here (they stay rule-based until the corpus exists).

    python -m src.training.train_weak [path to KazSAnDRA/dataset]

Output: ml-service/app/resources/weak_kk_v0.1.json.gz (weights, no pickle) and ml/reports/weak-model.json
"""
import gzip
import json
import re
import sys

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix, f1_score

from src.poc.data import DEFAULT_DIR, ROOT, load
from app.normalizer import fold
from app.classifier import load_classifier
from app.weak_model import WeakKazakhModel

VERSION = "weak-kk-0.1.0"
LABELS = ["joy", "anger", "sadness"]
GROUPS = {"joy": "😍❤😘😊🤩🥰🤗😁💖☺💕😀😇😃😄", "anger": "😡😠🤬😤👿", "sadness": "😭😔😢🥺😞☹😥💔😿"}
OTHER = "😨😰😱😧😮😲😯🤯😳"          # fear / surprise: text is skipped
EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200D]")
FEATURES = 20_000


def weak_label(text: str) -> str | None:
    hits = [k for k, chars in GROUPS.items() if any(c in text for c in chars)]
    return hits[0] if len(hits) == 1 and not any(c in text for c in OTHER) else None


def strip_emoji(text: str) -> str:
    return EMOJI.sub(" ", text)


def prepare(df):
    df = df.assign(y=df["text"].map(weak_label)).dropna(subset=["y"])
    df = df.assign(x=df["text"].map(strip_emoji).map(fold))
    df = df[df["x"].str.count(r"[^\W\d_]") >= 3]
    return df.drop_duplicates("x")


def fit(x, y):
    vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), min_df=3, max_features=FEATURES, sublinear_tf=True)
    clf = LogisticRegression(C=2, class_weight="balanced", max_iter=2000)
    clf.fit(vec.fit_transform(x), y)
    order = [list(clf.classes_).index(label) for label in LABELS]
    return vec, clf, order


def export(vec, clf, order, path):
    weights = {g: [round(float(vec.idf_[i]), 4)] + [round(float(clf.coef_[k, i]), 4) for k in order]
               for g, i in vec.vocabulary_.items()}
    body = {"version": VERSION, "labels": LABELS, "intercept": [round(float(clf.intercept_[k]), 4) for k in order],
            "source": "KazSAnDRA training split, CC BY 4.0; labels derived from emoji", "weights": weights}
    with open(path, "wb") as f, gzip.GzipFile(fileobj=f, mode="wb", mtime=0) as z:
        z.write(json.dumps(body, ensure_ascii=False, separators=(",", ":")).encode())


def main(path=DEFAULT_DIR):
    train, test = map(prepare, load(path))
    test = test[~test["x"].isin(set(train["x"]))]
    vec, clf, order = fit(train["x"], train["y"])
    out = ROOT / "ml-service" / "app" / "resources" / "weak_kk_v0.1.json.gz"
    export(vec, clf, order, out)

    model = WeakKazakhModel(out)                  # evaluate the exported file, not the sklearn object
    y = test["y"].tolist()
    pred = [max(p, key=p.get) if p else "joy" for p in map(model.probabilities, test["x"])]
    sk = clf.predict(vec.transform(test["x"])).tolist()
    res = {"version": VERSION, "train": train["y"].value_counts().to_dict(), "test": test["y"].value_counts().to_dict(),
           "agreement_with_sklearn": round(float(np.mean([a == b for a, b in zip(pred, sk)])), 4),
           "macro_f1": round(f1_score(y, pred, average="macro"), 3),
           "majority_macro_f1": round(f1_score(y, ["joy"] * len(y), average="macro"), 3),
           "per_class": {k: {m: round(v[m], 3) for m in ("precision", "recall", "f1-score")}
                         for k, v in classification_report(y, pred, output_dict=True).items() if k in LABELS},
           "confusion_rows_true": confusion_matrix(y, pred, labels=LABELS).tolist(), "labels": LABELS}
    # the same real reviews through the whole service classifier; "neutral" counts as a miss here
    for name in ("stub", "hybrid"):
        p6 = [max(p, key=p.get) for p in load_classifier(name).predict(test["x"].tolist())]
        res[f"service_{name}"] = {"macro_f1_3_labels": round(f1_score(y, p6, labels=LABELS, average="macro"), 3),
                                  "accuracy": round(float(np.mean([a == b for a, b in zip(y, p6)])), 3),
                                  "answered_neutral": round(p6.count("neutral") / len(p6), 3)}
    (ROOT / "ml" / "reports" / "weak-model.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1), out.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main(*sys.argv[1:2])
