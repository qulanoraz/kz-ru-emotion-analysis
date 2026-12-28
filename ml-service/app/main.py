"""Run from ml-service/:  uvicorn app.main:app --port 8001   (CLASSIFIER=stub for the keyword stub; docs at http://localhost:8001/docs)"""
import os

from fastapi import FastAPI

from .classifier import LABELS, MAX_TOKENS, POLARITY, EmotionClassifier, KeywordStub, load_classifier
from .langid import identify
from .normalizer import clean
from .schemas import MAX_CHARS, Prediction, PredictRequest, PredictResponse


def create_app(classifier: EmotionClassifier | None = None) -> FastAPI:
    model = classifier or KeywordStub()
    app = FastAPI(title="KZ-RU Emotion Analysis - ML inference service (PoC)", version="0.1.0")

    @app.get("/health")
    def health():
        return {"status": "ok", "model_loaded": True}

    @app.get("/model")
    def model_info():
        info = getattr(model, "info", {})
        return {"name": type(model).__name__, "version": model.version, "base_model": info.get("base_model", "none"),
                "trained_at": info.get("trained_at", "2026-12-27T00:00:00Z"), "labels": list(LABELS),
                "max_text_length": MAX_CHARS, "max_tokens": MAX_TOKENS, "metrics": info.get("metrics", {})}

    @app.post("/predict", response_model=PredictResponse)
    def predict(req: PredictRequest) -> PredictResponse:
        texts = [clean(t) for t in req.texts]
        predictions = []
        for text, probs in zip(texts, model.predict(texts), strict=True):
            emotion = max(probs, key=probs.get)
            predictions.append(Prediction(
                emotion=emotion, confidence=probs[emotion], probabilities=probs, polarity=POLARITY[emotion],
                language=identify(text), truncated=len(text.split()) > MAX_TOKENS))
        return PredictResponse(model_version=model.version, predictions=predictions)

    return app


app = create_app(load_classifier(os.getenv("CLASSIFIER", "hybrid")))
