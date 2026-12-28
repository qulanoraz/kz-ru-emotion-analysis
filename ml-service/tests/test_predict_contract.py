"""TC-UNIT-01…03 and the internal contract of DOC-07 §7.5.1."""
import random

import pytest
from app.classifier import LABELS, POLARITY, KeywordStub, softmax
from app.main import create_app
from fastapi.testclient import TestClient

client = TestClient(create_app())


def predict(*texts):
    return client.post("/predict", json={"texts": list(texts)})


def test_health_and_model():
    assert client.get("/health").json() == {"status": "ok", "model_loaded": True}
    assert client.get("/model").json()["labels"] == list(LABELS)


def test_response_shape_order_and_version():                       # AC-01.1, AC-01.2, AC-03.1, AC-03.2
    r = predict("Рахмет, қызмет керемет!", "Ужасный сервис, верните деньги!", "Как поменять номер?")
    assert r.status_code == 200
    body = r.json()
    assert body["model_version"] == client.get("/model").json()["version"]
    assert [p["emotion"] for p in body["predictions"]] == ["joy", "anger", "neutral"]
    for p in body["predictions"]:
        assert set(p["probabilities"]) == set(LABELS)
        assert sum(p["probabilities"].values()) == pytest.approx(1, abs=1e-3)
        assert p["confidence"] == max(p["probabilities"].values()) == p["probabilities"][p["emotion"]]


def test_deterministic():                                          # AC-01.3
    assert predict("Картамнан ақша кетті, қорқып отырмын").json() == predict("Картамнан ақша кетті, қорқып отырмын").json()


def test_same_prediction_for_both_spellings():                     # FR-23
    a, b = predict("Қорқып отырмын", "Коркып отырмын").json()["predictions"]
    assert a["emotion"] == b["emotion"] == "fear"


@pytest.mark.parametrize("texts", [[], [""], ["   "], ["a" * 2001], ["ok"] * 65])
def test_invalid_input_is_rejected(texts):                         # AC-04.1, AC-04.2
    assert client.post("/predict", json={"texts": texts}).status_code == 422


def test_limits_are_accepted():
    assert predict(*["а" * 2000] * 64).status_code == 200


def test_truncated_flag():                                         # AC-01.4
    long, short = predict("а " * 600, "қысқа мәтін").json()["predictions"]
    assert long["truncated"] is True and short["truncated"] is False


@pytest.mark.parametrize("label,polarity", [("joy", "positive"), ("sadness", "negative"), ("anger", "negative"),
                                            ("fear", "negative"), ("surprise", "neutral"), ("neutral", "neutral")])
def test_polarity_mapping(label, polarity):                        # AC-03.3
    assert POLARITY[label] == polarity


def test_softmax_random_logits():                                  # TC-UNIT-02, 1,000 cases
    rng = random.Random(42)
    for _ in range(1000):
        logits = [rng.uniform(-50, 50) for _ in LABELS]
        p = softmax(logits)
        assert sum(p) == pytest.approx(1, abs=1e-3) and all(0 <= x <= 1 for x in p)
        assert p.index(max(p)) == logits.index(max(logits))


def test_real_model_can_replace_the_stub():                        # ADR-01
    class Fake(KeywordStub):
        version = "fake-1.0.0"

        def predict(self, texts):
            return [{label: float(label == "fear") for label in LABELS} for _ in texts]

    body = TestClient(create_app(Fake())).post("/predict", json={"texts": ["мәтін"]}).json()
    assert body["model_version"] == "fake-1.0.0" and body["predictions"][0]["emotion"] == "fear"
