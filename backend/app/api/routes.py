"""Public API /api/v1, midterm part of docs/api/openapi.yaml.

Not here yet: API keys (DIP-35), export (DIP-38), list, delete, /model, the broker field of /health. Until DIP-35 the service must run
on the own computer only (127.0.0.1).
"""
import time
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, File, Form, Query, Request, Response, UploadFile
from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from ..core.config import settings
from ..core.errors import ApiError
from ..db.models import Batch, BatchItem, BatchStats, Prediction
from ..db.session import get_db
from ..services import batches, ml_client

router = APIRouter(prefix="/api/v1")
Db = Annotated[Session, Depends(get_db)]
Emotion = Literal["joy", "sadness", "anger", "fear", "surprise", "neutral"]
UNAVAILABLE = (503, "MODEL_UNAVAILABLE", "Emotion model is temporarily unavailable")


class AnalyzeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str


@router.post("/analyze")
def analyze(body: AnalyzeRequest, request: Request):
    if not body.text.strip():
        raise ApiError(422, "TEXT_EMPTY", "Text must not be empty", {"field": "text"})
    if len(body.text) > settings.max_chars:
        raise ApiError(422, "TEXT_TOO_LONG", f"Text exceeds {settings.max_chars} characters",
                       {"field": "text", "max_length": settings.max_chars, "actual_length": len(body.text)})
    start = time.perf_counter()
    try:
        result = ml_client.predict([body.text])
    except ml_client.ModelUnavailable as e:
        raise ApiError(*UNAVAILABLE) from e
    return {"request_id": request.state.request_id, "text_length": len(body.text), **result["predictions"][0],
            "model_version": result["model_version"], "processing_ms": round((time.perf_counter() - start) * 1000)}


@router.get("/health")
def health(db: Db):
    db.execute(text("SELECT 1"))
    ml = "ok" if ml_client.healthy() else "down"
    return {"status": "ok" if ml == "ok" else "degraded", "database": "ok", "ml_service": ml, "version": "0.1.0"}


def view(b: Batch) -> dict:
    base = f"/api/v1/batches/{b.id}"
    return {"id": b.id, "name": b.name, "original_filename": b.original_filename, "file_format": b.file_format,
            "status": b.status, "progress": round(100 * b.processed_count / b.total_count, 1) if b.total_count else 0,
            "total_count": b.total_count, "processed_count": b.processed_count, "skipped_count": b.skipped_count,
            "truncated_count": b.truncated_count, "invalid_date_count": 0,
            "column_map": {"text_column": b.text_column, "date_column": None, "channel_column": None},
            "model_version": b.model_version, "error_message": b.error_message, "created_at": b.created_at,
            "started_at": b.started_at, "finished_at": b.finished_at, "expires_at": b.expires_at,
            "links": {"self": base, "items": base + "/items", "stats": base + "/stats"}}


def find_batch(batch_id: str, db: Db) -> Batch:
    batch = db.get(Batch, batch_id)
    if batch is None:
        raise ApiError(404, "NOT_FOUND", "Batch not found")
    return batch


Found = Annotated[Batch, Depends(find_batch)]


@router.post("/batches", status_code=202)
def upload(db: Db, response: Response, file: Annotated[UploadFile, File()],
           name: Annotated[str | None, Form(max_length=200)] = None, text_column: Annotated[str | None, Form()] = None):
    limit = settings.max_file_mb * 1024 * 1024
    data = file.file.read(limit + 1)
    if len(data) > limit:
        raise ApiError(413, "BATCH_TOO_LARGE", f"File exceeds {settings.max_file_mb} MB", {"max_bytes": limit})
    batch = batches.create_batch(db, file.filename or "", data, name, text_column)
    result = view(batch)
    batches.start(batch.id)
    response.headers["Location"] = result["links"]["self"]
    return result


@router.get("/batches/{batch_id}")
def get_batch(batch: Found):
    return view(batch)


@router.get("/batches/{batch_id}/items")
def items(batch: Found, db: Db, emotion: Emotion | None = None, language: Literal["kk", "ru", "mixed"] | None = None,
          page: Annotated[int, Query(ge=1)] = 1, page_size: Annotated[int, Query(ge=1, le=200)] = 50):
    q = select(BatchItem, Prediction).join(Prediction, Prediction.item_id == BatchItem.id).where(BatchItem.batch_id == batch.id)
    if emotion:
        q = q.where(Prediction.emotion == emotion)
    if language:
        q = q.where(Prediction.language == language)
    total = db.scalar(select(func.count()).select_from(q.with_only_columns(BatchItem.id).subquery()))
    rows = db.execute(q.order_by(BatchItem.row_number).offset((page - 1) * page_size).limit(page_size))
    return {"page": page, "page_size": page_size, "total": total, "items": [
        {"id": i.id, "row_number": i.row_number, "text": i.text, "item_date": None, "channel": None, "language": p.language,
         "emotion": p.emotion, "polarity": p.polarity, "confidence": p.confidence, "probabilities": p.probabilities,
         "truncated": i.truncated, "corrected_emotion": None} for i, p in rows]}


@router.get("/batches/{batch_id}/stats")
def get_stats(batch: Found, db: Db):
    if batch.status != "completed":
        raise ApiError(409, "BATCH_NOT_COMPLETED", "Batch is not completed", {"status": batch.status})
    row = db.get(BatchStats, batch.id)
    return {"batch_id": batch.id, **row.data, "computed_at": row.computed_at}
