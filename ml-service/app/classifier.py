"""Emotion classifier interface and the deterministic keyword STUB (DIP-27).

The stub is not a model: it returns predictable answers so that the backend, UI and CI can be built
before the corpus and XLM-R exist. The real model replaces it behind the same ``predict`` interface.
"""
import math
from typing import Protocol

from .langid import identify
from .normalizer import fold
from .weak_model import WeakKazakhModel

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


class HybridV01(KeywordStub):
    """First learned version: keyword rules + weakly supervised Kazakh model (joy / anger / sadness).

    The learned part is used only for texts with Kazakh and only when it is confident. Threshold and
    weight were fixed before evaluation and are not tuned. Russian, fear, surprise and neutral still
    depend on rules. To be replaced by fine-tuned XLM-R (DIP-28).
    """
    THRESHOLD = 0.6
    WEIGHT = 2.5
    info = {"base_model": "TF-IDF char n-grams + logistic regression, keyword rules", "trained_at": "2026-12-27T00:00:00Z",
            "metrics": {"note": "Weak labels (emoji), 3 emotions, Kazakh reviews only: Macro-F1 0.62 for the whole "
                                "classifier, see ml/reports/weak-model.json. Not the evaluation of MLR-06."}}

    def __init__(self):
        self.model = WeakKazakhModel()
        self.version = f"hybrid-0.1.0+{self.model.version}"

    def predict(self, texts: list[str]) -> list[dict[str, float]]:
        out = super().predict(texts)
        for i, text in enumerate(texts):
            learned = self.model.probabilities(text) if identify(text) != "ru" else None
            if not learned:
                continue
            label = max(learned, key=learned.get)
            if learned[label] >= self.THRESHOLD:
                logits = [math.log(out[i][name]) for name in LABELS]
                logits[LABELS.index(label)] += self.WEIGHT * learned[label]
                out[i] = dict(zip(LABELS, softmax(logits)))
        return out


def load_classifier(name: str) -> EmotionClassifier:
    return {"stub": KeywordStub, "hybrid": HybridV01}[name]()
