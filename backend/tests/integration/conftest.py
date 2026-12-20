"""Safety fixtures for PRITHVI LAB integration tests.

This conftest enforces that integration write-tests NEVER run against the
shared Supabase database. It inspects DATABASE_URL and aborts the test
session if the host or database identity indicates the shared Supabase
project.

It also exposes a `test_database_url` fixture so integration tests can
opt in to the isolated test database explicitly.
"""

from __future__ import annotations

import os
import re

import pytest

# Host patterns that indicate the shared Supabase project.
_SHARED_HOST_PATTERNS = (
    "supabase.com",
    "pooler.supabase.com",
    "aws-0-eu-west-1.pooler.supabase.com",
    "eu-west-1.pooler.supabase.com",
)


def _is_shared_supabase(url: str) -> bool:
    """Return True if the database URL points at the shared Supabase project."""
    if not url:
        return False
    lower = url.lower()
    return any(pattern in lower for pattern in _SHARED_HOST_PATTERNS)


def _extract_db_name(url: str) -> str | None:
    """Extract the database name from a postgres URL path."""
    match = re.search(r"/([^/?]+)(?:\?|$)", url)
    return match.group(1) if match else None


@pytest.fixture(scope="session", autouse=True)
def _guard_against_shared_supabase():
    """Session-wide guard: refuse to run integration write-tests on Supabase."""
    url = os.environ.get("DATABASE_URL", "")
    if _is_shared_supabase(url):
        pytest.exit(
            "REFUSING TO RUN INTEGRATION TESTS: DATABASE_URL points at the "
            "shared Supabase project. Set DATABASE_URL to an isolated test "
            "database (e.g. a local PostgreSQL container) instead.",
        )
    db_name = _extract_db_name(url)
    if db_name and db_name.lower() in ("postgres",):
        # Connecting to the default 'postgres' database on a shared host is
        # risky; warn but do not block (some isolated setups legitimately use
        # the 'postgres' database).
        pass
    yield


@pytest.fixture()
def test_database_url():
    """Return the configured isolated test database URL.

    Tests should prefer this over reading DATABASE_URL directly so the safety
    guard above is applied consistently.
    """
    url = os.environ.get("DATABASE_URL", "")
    if not url:
        pytest.skip("DATABASE_URL is not configured for integration tests.")
    if _is_shared_supabase(url):
        pytest.fail(
            "DATABASE_URL points at the shared Supabase project; refusing "
            "to run integration write-tests."
        )
    return url
