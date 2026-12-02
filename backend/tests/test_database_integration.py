"""Opt-in database integration test; never runs in the default test suite."""

import os
from pathlib import Path

import pytest

from app.core.config import Settings
from app.db.session import check_database

ENV_FILE = Path(__file__).resolve().parents[1] / ".env"


@pytest.mark.integration
def test_database_integration() -> None:
    """Connect to the configured PostgreSQL database and execute SELECT 1."""
    if not os.getenv("DATABASE_URL") and not ENV_FILE.is_file():
        pytest.skip("Set DATABASE_URL or provide backend/.env to run integration tests.")

    assert check_database(Settings())
