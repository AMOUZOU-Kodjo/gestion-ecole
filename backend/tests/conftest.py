"""Fixtures communes : base PostgreSQL réelle et client HTTP."""

import os

os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("JWT_SECRET", "test-secret-jwt-au-moins-32-caracteres")
os.environ.setdefault("RECEIPT_HMAC_SECRET", "test-secret-hmac")
os.environ.setdefault("EMAIL_BACKEND", "smtp")
DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://scolarite:scolarite@localhost:5432/scolarite_test",
)
os.environ["DATABASE_URL"] = DATABASE_URL

from collections.abc import Generator  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402
from sqlalchemy.pool import NullPool  # noqa: E402

import app.models  # noqa: E402
from app.core.deps import get_db  # noqa: E402
from app.core.rate_limit import login_limiter  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def reset_rate_limiter() -> None:
    """Isoler les tests de limitation de tentatives de connexion."""
    login_limiter.reset()


@pytest.fixture
def db_session() -> Generator[Session, None, None]:
    """Schéma propre par test, sur une vraie base PostgreSQL."""
    engine = create_engine(DATABASE_URL, poolclass=NullPool)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def client(db_session: Session) -> Generator[TestClient, None, None]:
    """Client HTTP utilisant la session de test."""

    def override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
