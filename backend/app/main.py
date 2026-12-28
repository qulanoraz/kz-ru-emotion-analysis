"""Backend API.  From the repository root:  uvicorn backend.app.main:app --port 8000"""
import pathlib
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from .api.routes import router
from .core import errors
from .db.session import init_db


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="KZ-RU Emotion Analysis API", version="0.1.0", lifespan=lifespan)
errors.install(app)
app.include_router(router)
app.mount("/", StaticFiles(directory=pathlib.Path(__file__).parent / "static", html=True), name="ui")
