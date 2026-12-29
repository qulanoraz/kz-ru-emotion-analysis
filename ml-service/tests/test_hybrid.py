"""First learned model (weak-kk-0.1.0) inside the service."""
import gzip
import json

import pytest
from app.classifier import LABELS, load_classifier
from app.weak_model import DEFAULT, WeakKazakhModel, ngrams


def test_ngrams_equal_sklearn():
    from sklearn.feature_extraction.text import TfidfVectorizer
    analyzer = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4)).build_analyzer()
    for text in ("ойын керемет", "я ок", "өте жақсы екен рахмет", "a"):
        assert sorted(ngrams(text)) == sorted(analyzer(text))


def test_learned_model_changes_the_answer():
    """No keyword in these texts: the stub says neutral, the learned part recognises the emotion."""
    texts = ["Ойын істемейді, ашылмайды, уақыт кетті", "Өте ыңғайлы қосымша, көп көмегі тиді"]
    stub = [max(p, key=p.get) for p in load_classifier("stub").predict(texts)]
    hybrid = [max(p, key=p.get) for p in load_classifier("hybrid").predict(texts)]
    assert stub == ["neutral", "neutral"] and hybrid == ["anger", "joy"]


def test_probabilities_and_russian_text():
    hybrid, stub = load_classifier("hybrid"), load_classifier("stub")
    text = "Как поменять номер телефона в профиле?"
    assert hybrid.predict([text]) == stub.predict([text])                     # learned part is not used for Russian
    p = hybrid.predict(["Ойын істемейді"])[0]
    assert set(p) == set(LABELS) and sum(p.values()) == pytest.approx(1)


def test_unknown_text_and_file_format():
    assert WeakKazakhModel().probabilities("§§§") is None
    with gzip.open(DEFAULT, "rt", encoding="utf-8") as f:
        assert json.load(f)["labels"] == ["joy", "anger", "sadness"]
