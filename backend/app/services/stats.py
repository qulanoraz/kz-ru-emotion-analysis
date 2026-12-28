"""Aggregator (FR-09, FR-13): calculated once per batch and stored in batch_stats (ADR-03)."""
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..db.models import BatchItem, Prediction

EMOTIONS = ["joy", "sadness", "anger", "fear", "surprise", "neutral"]
LANGUAGES = ["kk", "ru", "mixed"]
POLARITY = {"joy": "positive", "sadness": "negative", "anger": "negative", "fear": "negative",
            "surprise": "neutral", "neutral": "neutral"}


def _share(counts: dict[str, int], total: int) -> dict:
    return {k: {"count": v, "percent": round(100 * v / total, 2) if total else 0.0} for k, v in counts.items()}


def compute(db: Session, batch_id: str) -> dict:
    joined = select(Prediction).join(BatchItem, BatchItem.id == Prediction.item_id).where(BatchItem.batch_id == batch_id)
    p = joined.subquery()
    cross = {lang: dict.fromkeys(EMOTIONS, 0) for lang in LANGUAGES}
    for lang, emotion, n in db.execute(select(p.c.language, p.c.emotion, func.count()).group_by(p.c.language, p.c.emotion)):
        cross[lang][emotion] = n
    by_emotion = {e: sum(cross[lang][e] for lang in LANGUAGES) for e in EMOTIONS}
    total = sum(by_emotion.values())
    by_polarity = {k: sum(n for e, n in by_emotion.items() if POLARITY[e] == k) for k in ("positive", "negative", "neutral")}
    mean = db.scalar(select(func.avg(p.c.confidence))) or 0
    low = db.scalar(select(func.count()).select_from(p).where(p.c.confidence < 0.5))
    examples = {}
    for e in EMOTIONS:
        rows = db.execute(select(BatchItem.id, BatchItem.text, Prediction.language, Prediction.confidence)
                          .join(Prediction, Prediction.item_id == BatchItem.id)
                          .where(BatchItem.batch_id == batch_id, Prediction.emotion == e)
                          .order_by(Prediction.confidence.desc(), BatchItem.id).limit(5)).all()
        examples[e] = [{"item_id": i, "text": t, "language": lang, "confidence": round(c, 4)} for i, t, lang, c in rows]
    return {"analysed_count": total, "by_emotion": _share(by_emotion, total), "by_polarity": _share(by_polarity, total),
            "by_language": _share({lang: sum(cross[lang].values()) for lang in LANGUAGES}, total),
            "emotion_by_language": cross, "mean_confidence": round(float(mean), 4), "low_confidence_count": low,
            "top_examples": examples}
