"""Builds ml-service/app/resources/kk_folded_freq.json from the KazSAnDRA TRAINING split only."""
import collections
import json
import re
import sys

from .data import DEFAULT_DIR, ROOT, load
from app.langid import zipf  # data.py puts ml-service on sys.path

WORD = re.compile(r"[а-яё]+")
MIN_COUNT = 3


def main(path=DEFAULT_DIR):
    train, _ = load(path)
    counts = collections.Counter(w for t in train["key"] for w in WORD.findall(t))
    total = sum(counts.values())
    freq = {w: zipf(c, total) for w, c in counts.most_common() if c >= MIN_COUNT}
    out = ROOT / "ml-service" / "app" / "resources" / "kk_folded_freq.json"
    out.write_text(json.dumps({"source": "KazSAnDRA train split, CC BY 4.0, https://github.com/IS2AI/KazSAnDRA",
                               "tokens": total, "min_count": MIN_COUNT, "zipf": freq},
                              ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{len(freq)} words, {out.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main(*sys.argv[1:2])
