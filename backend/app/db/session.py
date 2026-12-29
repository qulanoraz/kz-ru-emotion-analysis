import pathlib

from sqlalchemy import create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from ..core.config import settings
from .models import Base

engine = None
SessionLocal = sessionmaker(expire_on_commit=False)


def init_db():
    """Creates the SQLite file and the tables. PostgreSQL and Alembic follow in DIP-30."""
    global engine
    if engine is not None:
        engine.dispose()
    pathlib.Path(make_url(settings.database_url).database).parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(settings.database_url, connect_args={"check_same_thread": False, "timeout": 30})

    @event.listens_for(engine, "connect")
    def pragmas(conn, _):
        conn.execute("PRAGMA journal_mode=WAL")          # reading is possible while a batch is written
        conn.execute("PRAGMA foreign_keys=ON")

    SessionLocal.configure(bind=engine)
    Base.metadata.create_all(engine)


def get_db():
    with SessionLocal() as db:
        yield db
