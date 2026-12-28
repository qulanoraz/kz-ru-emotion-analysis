"""CSV and TXT reading (FR-05). XLSX follows in DIP-32."""
import csv
import io
import pathlib

from ..core.config import settings
from ..core.errors import ApiError

FORMATS = {".csv": "csv", ".txt": "txt"}
TEXT_HEADERS = {"text", "review", "comment", "отзыв", "текст", "пікір", "мәтін"}


def _unsupported(**details):
    return ApiError(415, "UNSUPPORTED_FILE", "Supported formats: .csv, .txt (UTF-8)", details)


def _pick_column(header: list[str], wanted: str | None) -> int:
    names = [h.strip() for h in header]
    if wanted and wanted in names:
        return names.index(wanted)
    if not wanted:
        for i, h in enumerate(names):
            if h.lower() in TEXT_HEADERS:
                return i
    raise ApiError(422, "TEXT_COLUMN_NOT_FOUND", "Specify text_column", {"available_columns": names})


def read_texts(data: bytes, filename: str, text_column: str | None = None) -> tuple[str, list[str], str | None]:
    """Returns (format, texts including empty ones, name of the text column)."""
    ext = pathlib.Path(filename).suffix.lower()
    if ext not in FORMATS:
        raise _unsupported(extension=ext)
    try:
        content = data.decode("utf-8-sig")
    except UnicodeDecodeError as e:
        raise _unsupported(encoding="not UTF-8") from e
    column = None
    if ext == ".txt":
        texts = content.splitlines()
    else:
        first = content.split("\n", 1)[0]
        rows = list(csv.reader(io.StringIO(content), delimiter=";" if first.count(";") > first.count(",") else ","))
        if not rows:
            raise ApiError(422, "TEXT_COLUMN_NOT_FOUND", "File is empty", {"available_columns": []})
        i = _pick_column(rows[0], text_column)
        column = rows[0][i].strip()
        texts = [r[i] if i < len(r) else "" for r in rows[1:]]
    if len(texts) > settings.max_items:
        raise ApiError(413, "BATCH_TOO_LARGE", f"More than {settings.max_items} items",
                       {"max_items": settings.max_items, "actual_items": len(texts)})
    return FORMATS[ext], texts, column
