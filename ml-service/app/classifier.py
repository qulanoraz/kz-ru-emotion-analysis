"""Emotion classifier interface and the deterministic keyword STUB (DIP-27).

The stub is not a model: it returns predictable answers so that the backend, UI and CI can be built
before the corpus and XLM-R exist. The real model replaces it behind the same ``predict`` interface.
"""
import math
from typing import Protocol

from .normalizer import fold

LABELS = ("joy", "sadness", "anger", "fear", "surprise", "neutral")
POLARITY = {"joy": "positive", "sadness": "negative", "anger": "negative", "fear": "negative",
            "surprise": "neutral", "neutral": "neutral"}   # FR-03
MAX_TOKENS = 512

# Stems are matched on folded text, so "қорқ" and "корк" are the same key
_KEYWORDS = {
    "joy": ("рахмет", "керемет", "спасибо", "отличн", "супер", "ризамын", "унады", "😍", "❤"),
    "sadness": ("өкініш", "жаль", "грустно", "расстро", "көңілім түсті", "😢", "😭"),
    "anger": ("ужас", "кошмар", "безобраз", "верните", "нашар", "қайтар", "недовол", "😡"),
    "fear": ("боюсь", "страшно", "қорқ", "алаңда", "уайымда", "переживаю", "мошенник"),
    "surprise": ("ого", "ойбай", "не ожидал", "неожиданно", "күтпеген", "шынымен бе", "😱"),
}
_FOLDED = {label: tuple(fold(k) for k in keys) for label, keys in _KEYWORDS.items()}


class EmotionClassifier(Protocol):
    version: str

    def predict(self, texts: list[str]) -> list[dict[str, float]]: ...


def softmax(logits: list[float]) -> list[float]:
    top = max(logits)
    exp = [math.exp(x - top) for x in logits]
    total = sum(exp)
    return [e / total for e in exp]


class KeywordStub:
    version = "stub-keywords-0.1.0"

    def predict(self, texts: list[str]) -> list[dict[str, float]]:
        out = []
        for text in texts:
            padded = " " + fold(text)
            logits = [2.0 * sum(" " + k in padded or (not k[0].isalpha() and k in padded)
                                for k in _FOLDED.get(label, ())) for label in LABELS]
            logits[LABELS.index("neutral")] = 1.0
            out.append(dict(zip(LABELS, softmax(logits))))
        return out
