"""Pure-Python inference of the weakly supervised Kazakh model (joy / anger / sadness), v0.1.

Same computation as scikit-learn: char_wb 2-4-grams, sublinear TF-IDF, L2 norm, softmax regression.
Weights are plain JSON, so nothing is unpickled and no scikit-learn version is needed at run time.
"""
import collections
import gzip
import json
import math
import pathlib

from .normalizer import fold

DEFAULT = pathlib.Path(__file__).parent / "resources" / "weak_kk_v0.1.json.gz"


def ngrams(text: str, low: int = 2, high: int = 4):
    for word in text.split():
        word = f" {word} "
        for n in range(low, high + 1):
            if len(word) <= n:
                yield word
                break
            for i in range(len(word) - n + 1):
                yield word[i:i + n]


class WeakKazakhModel:
    def __init__(self, path=DEFAULT):
        with gzip.open(path, "rt", encoding="utf-8") as f:
            data = json.load(f)
        self.version, self.labels = data["version"], data["labels"]
        self.intercept, self.weights = data["intercept"], data["weights"]

    def probabilities(self, text: str) -> dict[str, float] | None:
        """None if the text has no known n-gram."""
        counts = collections.Counter(g for g in ngrams(fold(text)) if g in self.weights)
        if not counts:
            return None
        tfidf = {g: (1 + math.log(c)) * self.weights[g][0] for g, c in counts.items()}
        norm = math.sqrt(sum(v * v for v in tfidf.values()))
        logits = [b + sum(v / norm * self.weights[g][k + 1] for g, v in tfidf.items())
                  for k, b in enumerate(self.intercept)]
        top = max(logits)
        exp = [math.exp(x - top) for x in logits]
        return {label: e / sum(exp) for label, e in zip(self.labels, exp)}
