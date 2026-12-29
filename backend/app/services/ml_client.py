"""HTTP client of the ML inference service (ADR-01, contract in DOC-07 §7.5.1)."""
import httpx

from ..core.config import settings


class ModelUnavailable(Exception):
    pass


_client: httpx.Client | None = None


def client() -> httpx.Client:
    global _client
    if _client is None:
        _client = httpx.Client(base_url=settings.ml_url)
    return _client


def set_client(c) -> None:                     # used by tests
    global _client
    _client = c


def _call(method: str, path: str, timeout: float, **kw) -> dict:
    try:
        r = client().request(method, path, timeout=timeout, **kw)
        r.raise_for_status()
        return r.json()
    except httpx.HTTPError as e:
        raise ModelUnavailable(type(e).__name__) from e


def predict(texts: list[str], timeout: float | None = None) -> dict:
    result = _call("POST", "/predict", timeout or settings.ml_timeout_s, json={"texts": texts})
    if len(result["predictions"]) != len(texts):
        raise ModelUnavailable("wrong number of predictions")
    return result


def healthy() -> bool:
    try:
        return _call("GET", "/health", 2)["status"] == "ok"
    except ModelUnavailable:
        return False
