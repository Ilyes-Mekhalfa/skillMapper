"""SQLite coverage for the reversible user institution migration."""

import importlib.util
from pathlib import Path

import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, inspect


def test_institution_migration_backfills_and_rolls_back() -> None:
    """Apply the migration to a legacy user table, then verify its downgrade."""
    migration_path = (
        Path(__file__).resolve().parents[1]
        / "app"
        / "db"
        / "migrations"
        / "versions"
        / "20261202_0005_user_institution_name.py"
    )
    spec = importlib.util.spec_from_file_location("user_institution_migration", migration_path)
    assert spec is not None and spec.loader is not None
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)

    engine = create_engine("sqlite://")
    try:
        with engine.begin() as connection:
            connection.exec_driver_sql(
                "CREATE TABLE users (id INTEGER PRIMARY KEY, email VARCHAR(320) NOT NULL)"
            )
            connection.exec_driver_sql(
                "INSERT INTO users (id, email) VALUES (1, 'legacy@example.com')"
            )

            with Operations.context(MigrationContext.configure(connection)):
                migration.upgrade()

            institution = connection.scalar(
                sa.text("SELECT institution_name FROM users WHERE id = 1")
            )
            column = next(
                column
                for column in inspect(connection).get_columns("users")
                if column["name"] == "institution_name"
            )
            assert institution == "Établissement non renseigné"
            assert column["nullable"] is False

            with Operations.context(MigrationContext.configure(connection)):
                migration.downgrade()

            assert "institution_name" not in {
                column["name"] for column in inspect(connection).get_columns("users")
            }
    finally:
        engine.dispose()
