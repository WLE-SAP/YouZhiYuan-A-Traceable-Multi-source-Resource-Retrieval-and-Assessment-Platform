from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest


BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# Must be set before importing app.config / app.db.
os.environ.setdefault("DATABASE_URL", "sqlite:///./test_youzhiyuan.db")
os.environ["AUTO_SEED"] = "false"
os.environ["AUTO_CREATE_TABLES"] = "true"
os.environ["ENABLE_SCHEDULER"] = "false"
os.environ["ADMIN_TOKEN"] = "test-token"
os.environ["REDIS_URL"] = ""

from app.db import Base, SessionLocal, engine  # noqa: E402
from app.models import orm  # noqa: E402,F401


@pytest.fixture(scope="session", autouse=True)
def _prepare_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(autouse=True)
def _clean_database():
    with engine.begin() as connection:
        for table in reversed(Base.metadata.sorted_tables):
            connection.execute(table.delete())
    yield
    with engine.begin() as connection:
        for table in reversed(Base.metadata.sorted_tables):
            connection.execute(table.delete())


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()

