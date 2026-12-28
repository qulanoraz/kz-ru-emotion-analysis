"""Loads the KazSAnDRA polarity splits (CC BY 4.0) used as a PROXY task in the PoC.

    git clone --depth 1 https://github.com/IS2AI/KazSAnDRA ml/data/raw/KazSAnDRA
"""
import pathlib
import sys
import zipfile

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "ml-service"))
from app.normalizer import fold, has_kazakh_letters  # noqa: E402

DEFAULT_DIR = ROOT / "ml" / "data" / "raw" / "KazSAnDRA" / "dataset"
FILES = {"train": "01_pc_train_ib", "test": "05_pc_test"}


def _read(path: pathlib.Path, name: str) -> pd.DataFrame:
    with zipfile.ZipFile(path / f"{name}.zip") as z:
        with z.open(f"{name}.csv") as f:
            df = pd.read_csv(f)
    df["text"] = df["text"].astype(str)
    df["key"] = df["text"].map(fold)
    df["standard"] = df["text"].map(has_kazakh_letters)   # False = typed without Kazakh letters
    return df[["text", "key", "label", "standard", "domain"]]


def load(path=DEFAULT_DIR) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Train and test without duplicates inside a split or between splits (compared after folding)."""
    path = pathlib.Path(path)
    if not path.exists():
        sys.exit(f"{path} not found.\n{__doc__}")
    train = _read(path, FILES["train"]).drop_duplicates("key")
    test = _read(path, FILES["test"]).drop_duplicates("key")
    test = test[~test["key"].isin(set(train["key"]))]
    return train.reset_index(drop=True), test.reset_index(drop=True)
