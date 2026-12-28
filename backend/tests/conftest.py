"""Backend tests use the REAL ML service code in-process (keyword stub, so results are predictable),
a new SQLite file for every test."""
import pathlib
import time

import jsonschema
import pytest
import yaml
from app.classifier import KeywordStub
from app.main import create_app
from fastapi.testclient import TestClient

from backend.app.core.config import settings
from backend.app.db import session
from backend.app.main import app as backend_app
from backend.app.services import ml_client

ROOT = pathlib.Path(__file__).resolve().parents[2]


@pytest.fixture()
def ml():
    return TestClient(create_app(KeywordStub()))


@pytest.fixture()
def env(tmp_path, monkeypatch, ml):
    monkeypatch.setattr(settings, "database_url", f"sqlite:///{tmp_path}/t.db")
    monkeypatch.setattr(settings, "upload_dir", tmp_path / "uploads")
    ml_client.set_client(ml)
    with TestClient(backend_app) as client:
        yield client
    ml_client.set_client(None)
    session.engine.dispose()


@pytest.fixture()
def upload(env):
    def run(data, name="reviews.csv", **form):
        r = env.post("/api/v1/batches", files={"file": (name, data.encode() if isinstance(data, str) else data)}, data=form)
        return wait_final(env, r.json()["id"]) if r.status_code == 202 else r
    return run


def wait_final(client, batch_id, seconds=30):
    for _ in range(seconds * 50):
        b = client.get(f"/api/v1/batches/{batch_id}").json()
        if b["status"] in ("completed", "failed"):
            return b
        time.sleep(0.02)
    raise TimeoutError(b)


@pytest.fixture(scope="session")
def contract():
    """Checks a response against a schema of docs/api/openapi.yaml (NFR-11)."""
    spec = yaml.safe_load((ROOT / "docs/api/openapi.yaml").read_text(encoding="utf-8"))

    def check(name, data):
        jsonschema.Draft202012Validator({"$ref": f"#/components/schemas/{name}", "components": spec["components"]}).validate(data)
    return check
