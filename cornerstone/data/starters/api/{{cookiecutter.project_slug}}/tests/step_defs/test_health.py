"""BDD step definitions for tests/features/health.feature."""

import pytest
import pytest_asyncio
from pytest_bdd import given, scenarios, then, when

scenarios("../features/health.feature")


# ---------------------------------------------------------------------------
# Shared fixture
# ---------------------------------------------------------------------------


@pytest.fixture
def ctx():
    return {"response": None}


# ---------------------------------------------------------------------------
# When steps
# ---------------------------------------------------------------------------


@when("I GET /health")
async def get_health(client, ctx):
    ctx["response"] = await client.get("/health")


@when("I GET /healthz")
async def get_healthz(client, ctx):
    ctx["response"] = await client.get("/healthz")


# ---------------------------------------------------------------------------
# Then steps
# ---------------------------------------------------------------------------


@then("the response status code should be 200")
def status_200(ctx):
    assert ctx["response"].status_code == 200, (
        f"Expected 200, got {ctx['response'].status_code}. "
        f"Body: {ctx['response'].text}"
    )


@then('the response body should contain a "status" field')
def body_has_status(ctx):
    data = ctx["response"].json()
    assert "status" in data, f"No 'status' key in response: {data}"
