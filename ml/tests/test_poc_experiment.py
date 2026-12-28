"""Tests of the PoC experiment code on a tiny generated data set (no download needed in CI)."""
import zipfile

import numpy as np
from src.poc.data import FILES, load
from src.poc.experiment import bootstrap, build, fast_macro_f1, macro_f1


def write_split(folder, name, rows):
    body = "custom_id,text,text_cleaned,label,domain\n" + "".join(f'{i},"{t}",x,{y},market\n' for i, (t, y) in enumerate(rows))
    with zipfile.ZipFile(folder / f"{name}.zip", "w") as z:
        z.writestr(f"{name}.csv", body)


def test_no_leakage_between_train_and_test(tmp_path):              # MLR-03
    write_split(tmp_path, FILES["train"], [("Өте жақсы", 1), ("өте жақсы", 1), ("нашар", 0)])
    write_split(tmp_path, FILES["test"], [("оте жаксы", 1), ("жұмыс істемейді", 0)])
    train, test = load(tmp_path)
    assert len(train) == 2                                         # duplicate removed
    assert test["text"].tolist() == ["жұмыс істемейді"]            # other spelling of a train text removed


def test_fast_macro_f1_equals_sklearn():
    rng = np.random.default_rng(0)
    y, p = rng.integers(0, 2, 500), rng.integers(0, 2, 500)
    assert abs(macro_f1(y, p) - fast_macro_f1(y, p)) < 1e-12


def test_bootstrap_detects_real_difference_only():
    rng = np.random.default_rng(0)
    y = rng.integers(0, 2, 1000)
    bad = np.where(rng.random(1000) < 0.4, 1 - y, y)
    assert bootstrap(y, bad, y, n=300)["p"] < 0.05
    assert bootstrap(y, bad, bad, n=300)["delta"] == 0


def test_training_is_reproducible():                               # MLR-01
    X = ["керемет жақсы", "өте жақсы", "нашар ойын", "өте нашар"] * 5
    y = [1, 1, 0, 0] * 5
    a, b = build().fit(X, y).predict_proba(X), build().fit(X, y).predict_proba(X)
    assert np.array_equal(a, b)
