"""One error format for the whole API (AC-04.4)."""
import uuid

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str, details: dict | None = None):
        super().__init__(message)
        self.status, self.code, self.message, self.details = status, code, message, details


def body(request: Request, code: str, message: str, details=None) -> dict:
    rid = getattr(request.state, "request_id", "req_unknown")
    return {"error": {"code": code, "message": message, "details": details, "request_id": rid}}


def install(app: FastAPI) -> None:
    @app.middleware("http")
    async def add_request_id(request: Request, call_next):
        request.state.request_id = "req_" + uuid.uuid4().hex[:14]
        response = await call_next(request)
        response.headers["X-Request-ID"] = request.state.request_id
        return response

    @app.exception_handler(ApiError)
    async def api_error(request: Request, e: ApiError):
        return JSONResponse(body(request, e.code, e.message, e.details), e.status)

    @app.exception_handler(RequestValidationError)
    async def validation(request: Request, e: RequestValidationError):
        first = e.errors()[0]
        return JSONResponse(body(request, "VALIDATION_ERROR", first["msg"], {"field": str(first["loc"][-1])}), 422)

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, e: HTTPException):
        code = "NOT_FOUND" if e.status_code == 404 else "VALIDATION_ERROR"
        return JSONResponse(body(request, code, str(e.detail)), e.status_code)

    @app.exception_handler(Exception)
    async def internal(request: Request, e: Exception):        # no stack trace for the client
        return JSONResponse(body(request, "INTERNAL_ERROR", "Internal error"), 500)
