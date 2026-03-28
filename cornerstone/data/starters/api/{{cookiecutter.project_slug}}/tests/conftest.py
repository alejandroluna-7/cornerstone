"""Shared test fixtures for {{ cookiecutter.project_name }} API tests.

Uses an in-memory stub database so no real PostgreSQL is required during testing.
The stub satisfies all SQLAlchemy async patterns used by the routers.
"""

from __future__ import annotations

import uuid
from typing import Any, AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.db import get_db
from app.main import app


# ---------------------------------------------------------------------------
# Stub database session
# ---------------------------------------------------------------------------


class _ScalarResult:
    """Minimal stand-in for SQLAlchemy ScalarResult."""

    def __init__(self, value: Any = 0) -> None:
        self._value = value

    def scalar_one(self) -> Any:
        return self._value

    def scalars(self) -> "_ScalarResult":
        return self

    def all(self) -> list:
        return []


class _StubSession:
    """In-memory stub that satisfies router db.add / commit / refresh / execute patterns."""

    def add(self, obj: Any) -> None:
        if not getattr(obj, "id", None):
            obj.id = uuid.uuid4()

    async def commit(self) -> None:
        pass

    async def refresh(self, obj: Any) -> None:
        pass

    async def execute(self, *args: Any, **kwargs: Any) -> _ScalarResult:
        return _ScalarResult(0)


# ---------------------------------------------------------------------------
# Dependency override
# ---------------------------------------------------------------------------


async def _override_get_db() -> AsyncGenerator[_StubSession, None]:
    yield _StubSession()


app.dependency_overrides[get_db] = _override_get_db


# ---------------------------------------------------------------------------
# Shared fixtures
# ---------------------------------------------------------------------------


@pytest_asyncio.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    """Async HTTP client wired to the FastAPI app with stub database."""
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        yield ac
