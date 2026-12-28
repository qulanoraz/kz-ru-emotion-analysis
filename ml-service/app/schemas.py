"""Internal contract Backend <-> ML service (DOC-07 §7.5.1)."""
from typing import Annotated, Literal

from pydantic import BaseModel, Field

Emotion = Literal["joy", "sadness", "anger", "fear", "surprise", "neutral"]
Language = Literal["kk", "ru", "mixed"]
Polarity = Literal["positive", "negative", "neutral"]
MAX_BATCH = 64
MAX_CHARS = 2000


class PredictRequest(BaseModel):
    texts: list[Annotated[str, Field(min_length=1, max_length=MAX_CHARS, pattern=r"\S")]] = Field(
        min_length=1, max_length=MAX_BATCH)


class Prediction(BaseModel):
    emotion: Emotion
    confidence: float
    probabilities: dict[Emotion, float]
    polarity: Polarity
    language: Language
    truncated: bool


class PredictResponse(BaseModel):
    model_version: str
    predictions: list[Prediction]
