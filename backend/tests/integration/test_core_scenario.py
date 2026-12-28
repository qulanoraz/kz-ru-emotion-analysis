"""The midterm core scenario and its failure cases, through the public API."""
import pathlib

import httpx
import pytest
import yaml

from backend.app.core.config import settings
from backend.app.db import session
from backend.app.db.models import Batch, Prediction
from backend.app.services import ml_client

ROWS = ["Рахмет, қызмет керемет!", "Ужасный сервис, верните деньги!", "", "Картадан деньги пропали, қорқып отырмын, помогите!",
        "Как поменять номер?", "ойбай", "ә" * 2500]
CSV = "id;Пікір\n" + "\n".join(f"{i};{t}" for i, t in enumerate(ROWS)) + "\n"


def test_core_scenario_end_to_end(env, upload, contract):                     # TC-INT-05, 06, 07
    """upload -> process -> dashboard -> filter"""
    b = upload(CSV)
    contract("Batch", {**b, "links": {**b["links"], "export": "follows with DIP-38"}})
    assert (b["status"], b["progress"], b["total_count"], b["skipped_count"], b["truncated_count"]) == ("completed", 100, 6, 1, 1)
    url = b["links"]["self"]

    s = env.get(url + "/stats").json()
    contract("BatchStats", s)
    assert s["analysed_count"] == 6
    for group in ("by_emotion", "by_polarity", "by_language"):
        assert sum(v["count"] for v in s[group].values()) == 6
        assert sum(v["percent"] for v in s[group].values()) == pytest.approx(100, abs=0.1)

    items = env.get(url + "/items", params={"emotion": "fear", "language": "mixed"}).json()
    contract("ItemList", items)
    assert [i["row_number"] for i in items["items"]] == [4]
    pages = [env.get(url + "/items", params={"page": p, "page_size": 4}).json()["items"] for p in (1, 2)]
    assert [len(p) for p in pages] == [4, 2] and pages[0][0]["text"] == ROWS[0]


def test_single_text(env, contract):                                          # TC-INT-01
    r = env.post("/api/v1/analyze", json={"text": "Рахмет, керемет!"})
    contract("AnalyzeResponse", r.json())
    assert r.json()["emotion"] == "joy"


@pytest.mark.parametrize("text,code", [("", "TEXT_EMPTY"), ("  \n", "TEXT_EMPTY"), ("а" * 2001, "TEXT_TOO_LONG")])
def test_text_validation(env, contract, text, code):                          # TC-UNIT-04
    r = env.post("/api/v1/analyze", json={"text": text})
    contract("Error", r.json())
    assert (r.status_code, r.json()["error"]["code"]) == (422, code)


def test_txt_file(upload):                                                    # TC-INT-03
    b = upload("Рахмет!\nУжас\n", "r.txt")
    assert (b["status"], b["processed_count"], b["file_format"]) == ("completed", 2, "txt")


@pytest.mark.parametrize("data,name,status,code", [
    ("x", "report.docx", 415, "UNSUPPORTED_FILE"),
    ("отзыв\nплохо".encode("cp1251"), "r.csv", 415, "UNSUPPORTED_FILE"),
    ("id,score\n1,5\n", "r.csv", 422, "TEXT_COLUMN_NOT_FOUND"),
    ("text\n" + "a\n" * 21, "r.csv", 413, "BATCH_TOO_LARGE"),
])
def test_bad_files(upload, contract, monkeypatch, data, name, status, code):  # TC-INT-04
    monkeypatch.setattr(settings, "max_items", 20)
    r = upload(data, name)
    contract("Error", r.json())
    assert (r.status_code, r.json()["error"]["code"]) == (status, code)
    with session.SessionLocal() as db:
        assert db.query(Batch).count() == 0                                   # no batch row is created


def test_file_size_limit(upload, monkeypatch):
    monkeypatch.setattr(settings, "max_file_mb", 1)
    assert upload("text\n" + "a" * (1024 * 1024), "r.csv").status_code == 413


def test_unknown_batch_is_404(env):
    assert env.get("/api/v1/batches/none").status_code == 404


class DownAfter:
    """ML service that stops answering after n calls."""
    def __init__(self, real, n):
        self.real, self.left = real, n

    def request(self, method, path, **kw):
        kw.pop("timeout", None)
        if self.left == 0:
            raise httpx.ConnectError("down")
        self.left -= 1
        return self.real.request(method, path, **kw)


def test_ml_failure_marks_batch_failed(env, upload, ml):                      # AC-07.4 without retries
    ml_client.set_client(DownAfter(ml, 2))
    b = upload("text\n" + "\n".join(f"Рахмет {i}" for i in range(200)))
    assert (b["status"], b["processed_count"], b["error_message"]) == ("failed", 128, "ML service unavailable")
    assert env.get(b["links"]["stats"]).json()["error"]["code"] == "BATCH_NOT_COMPLETED"
    with session.SessionLocal() as db:
        assert db.query(Prediction).count() == 128                            # finished chunks are kept


def test_ml_down_gives_503_and_degraded_health(env, ml):                      # AC-04.5, TC-INT-16
    assert env.get("/api/v1/health").json()["status"] == "ok"
    ml_client.set_client(DownAfter(ml, 0))
    r = env.post("/api/v1/analyze", json={"text": "мәтін"})
    assert (r.status_code, r.json()["error"]["code"]) == (503, "MODEL_UNAVAILABLE")
    assert env.get("/api/v1/health").json()["status"] == "degraded"


def test_implemented_paths_are_in_contract(env):                              # NFR-11
    spec = yaml.safe_load((pathlib.Path(__file__).parents[3] / "docs/api/openapi.yaml").read_text(encoding="utf-8"))
    ours = env.get("/openapi.json").json()["paths"]
    assert not {(p, m) for p, ms in ours.items() for m in ms} - {("/api/v1" + p, m) for p, ms in spec["paths"].items() for m in ms}


def test_ui_is_served(env):
    page = env.get("/")
    assert page.status_code == 200 and "app.js" in page.text
