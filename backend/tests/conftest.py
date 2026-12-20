"""Fixtures communes aux tests."""

import os

os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+psycopg://scolarite:scolarite@localhost:5432/scolarite_test",
)

from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    """Client HTTP de l'application."""
    with TestClient(app) as test_client:
        yield test_client
