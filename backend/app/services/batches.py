"""Batch processing (FR-07): parse -> chunks of 64 -> save -> statistics.

Midterm version: a background thread in the API process (option B of ADR-02). The Celery worker with
retries and recovery after a crash follows in DIP-33 and will call the same ``process_batch``.
"""
import datetime as dt
import logging
import pathlib
import threading

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core.config import settings
from ..db import session as dbs
from ..db.models import Batch, BatchItem, BatchStats, Prediction, now
from . import ml_client, stats
from .parser import read_texts

log = logging.getLogger("batches")


def create_batch(db: Session, filename: str, data: bytes, name: str | None, text_column: str | None) -> Batch:
    fmt, _, column = read_texts(data, filename, text_column)       # a bad file is refused before 202
    batch = Batch(name=(name or filename)[:200], original_filename=filename[:255], file_format=fmt, file_path="",
                  text_column=column, expires_at=now() + dt.timedelta(days=settings.retention_days))
    db.add(batch)
    db.flush()
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    path = settings.upload_dir / f"{batch.id}.{fmt}"               # user file name is never used as a path
    path.write_bytes(data)
    batch.file_path = str(path)
    db.commit()
    return batch


def start(batch_id: str) -> None:
    threading.Thread(target=process_batch, args=(batch_id,), daemon=True).start()


def process_batch(batch_id: str) -> None:
    with dbs.SessionLocal() as db:
        batch = db.get(Batch, batch_id)
        batch.status, batch.started_at = "processing", now()
        db.commit()
        try:
            _store_items(db, batch)
            _predict_items(db, batch)
            db.add(BatchStats(batch_id=batch.id, data=stats.compute(db, batch.id)))
            batch.status = "completed"
        except ml_client.ModelUnavailable:
            db.rollback()
            batch.status, batch.error_message = "failed", "ML service unavailable"
        except Exception:
            log.exception("batch %s failed", batch_id)
            db.rollback()
            batch.status, batch.error_message = "failed", "Internal processing error"
        batch.finished_at = now()
        db.commit()


def _store_items(db: Session, batch: Batch) -> None:
    _, texts, _ = read_texts(pathlib.Path(batch.file_path).read_bytes(), batch.original_filename, batch.text_column)
    for i, text in enumerate(texts, 1):
        text = text.strip()
        if not text:
            batch.skipped_count += 1
            continue
        cut = len(text) > settings.max_chars
        batch.truncated_count += cut
        batch.total_count += 1
        db.add(BatchItem(batch_id=batch.id, row_number=i, text=text[:settings.max_chars], truncated=cut))
    db.commit()


def _predict_items(db: Session, batch: Batch) -> None:
    items = db.execute(select(BatchItem.id, BatchItem.text).where(BatchItem.batch_id == batch.id).order_by(BatchItem.id)).all()
    for k in range(0, len(items), settings.chunk_size):
        chunk = items[k:k + settings.chunk_size]
        result = ml_client.predict([text for _, text in chunk], settings.ml_batch_timeout_s)
        for (item_id, _), p in zip(chunk, result["predictions"], strict=True):
            db.add(Prediction(item_id=item_id, model_version=result["model_version"], emotion=p["emotion"],
                              polarity=p["polarity"], language=p["language"], confidence=p["confidence"],
                              probabilities=p["probabilities"]))
        batch.model_version = result["model_version"]
        batch.processed_count += len(chunk)
        db.commit()                                                # progress is visible after every chunk
