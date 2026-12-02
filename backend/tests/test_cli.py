"""Tests for the interactive user-provisioning CLI."""

from unittest.mock import Mock

from redis.exceptions import RedisError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import cli
from app.core.security import verify_password
from app.models.user import User
from tests.conftest import test_settings

PASSWORD = "correct-horse-battery"


def patch_cli_database(monkeypatch, test_db_engine) -> None:
    """Use the isolated in-memory database for CLI invocations."""
    monkeypatch.setattr(cli, "get_engine", lambda settings=None: test_db_engine)
    monkeypatch.setattr(cli, "get_settings", lambda: test_settings)


def patch_password_prompt(monkeypatch, first: str, second: str) -> None:
    """Provide deterministic values to the hidden password prompts."""
    prompts = iter((first, second))
    monkeypatch.setattr(cli.getpass, "getpass", lambda _: next(prompts))


def test_create_user_hashes_password_and_lowercases_email(
    monkeypatch,
    test_db_engine,
    db_session: Session,
    capsys,
) -> None:
    patch_cli_database(monkeypatch, test_db_engine)
    patch_password_prompt(monkeypatch, PASSWORD, PASSWORD)

    result = cli.main(
        [
            "create-user",
            "--email",
            "ADMIN@Example.com",
            "--full-name",
            " Admin User ",
            "--institution-name",
            " ESI-SBA ",
        ]
    )

    assert result == 0
    user = db_session.scalar(select(User))
    assert user is not None
    assert user.email == "admin@example.com"
    assert user.full_name == "Admin User"
    assert user.institution_name == "ESI-SBA"
    assert user.password_hash.startswith("$argon2id$")
    assert verify_password(PASSWORD, user.password_hash)
    assert PASSWORD not in capsys.readouterr().out


def test_make_create_user_mode_prompts_for_account_details(
    monkeypatch,
    test_db_engine,
    db_session: Session,
) -> None:
    patch_cli_database(monkeypatch, test_db_engine)
    patch_password_prompt(monkeypatch, PASSWORD, PASSWORD)
    answers = iter(("admin@example.com", "Admin User"))
    monkeypatch.setattr("builtins.input", lambda _: next(answers))

    result = cli.main(["create-user", "--institution-name", "ESI-SBA"])

    assert result == 0
    assert db_session.scalar(select(User.email)) == "admin@example.com"


def test_create_user_rejects_duplicate_email(
    monkeypatch,
    test_db_engine,
    db_session: Session,
) -> None:
    patch_cli_database(monkeypatch, test_db_engine)
    db_session.add(
        User(
            email="admin@example.com",
            password_hash="$argon2id$placeholder",
            full_name="Existing User",
            institution_name="ESI-SBA",
        )
    )
    db_session.commit()
    patch_password_prompt(monkeypatch, PASSWORD, PASSWORD)

    result = cli.main(
        [
            "create-user",
            "--email",
            "ADMIN@example.com",
            "--full-name",
            "Another User",
            "--institution-name",
            "ESI-SBA",
        ]
    )

    assert result == 1


def test_create_user_rejects_short_password(monkeypatch, test_db_engine) -> None:
    patch_cli_database(monkeypatch, test_db_engine)
    patch_password_prompt(monkeypatch, "too-short", "too-short")

    result = cli.main(
        [
            "create-user",
            "--email",
            "admin@example.com",
            "--full-name",
            "Admin User",
            "--institution-name",
            "ESI-SBA",
        ]
    )

    assert result == 1


def test_create_user_rejects_invalid_email(monkeypatch) -> None:
    patch_password_prompt(monkeypatch, PASSWORD, PASSWORD)

    result = cli.main(
        [
            "create-user",
            "--email",
            "not-an-email",
            "--full-name",
            "Admin User",
            "--institution-name",
            "ESI-SBA",
        ]
    )

    assert result == 1


def test_create_user_requires_password_not_command_line_argument() -> None:
    try:
        cli.main(
            [
                "create-user",
                "--email",
                "admin@example.com",
                "--full-name",
                "Admin User",
                "--institution-name",
                "ESI-SBA",
                "--password",
                PASSWORD,
            ]
        )
    except SystemExit as exc:
        assert exc.code == 2
    else:
        raise AssertionError("CLI accepted a password argument.")


def test_set_institution_updates_existing_user(
    monkeypatch,
    test_db_engine,
    db_session: Session,
) -> None:
    patch_cli_database(monkeypatch, test_db_engine)
    db_session.add(
        User(
            email="admin@example.com",
            password_hash="$argon2id$placeholder",
            full_name="Admin User",
            institution_name="Ancien établissement",
        )
    )
    db_session.commit()

    result = cli.main(
        [
            "set-institution",
            "--email",
            "ADMIN@example.com",
            "--name",
            "ESI-SBA",
        ]
    )

    db_session.expire_all()
    user = db_session.scalar(select(User))
    assert result == 0
    assert user is not None
    assert user.institution_name == "ESI-SBA"


def test_create_user_requires_institution_name() -> None:
    try:
        cli.main(["create-user", "--email", "admin@example.com", "--full-name", "Admin User"])
    except SystemExit as exc:
        assert exc.code == 2
    else:
        raise AssertionError("CLI accepted a missing institution name.")


def test_check_db_command_reports_status_and_latency(monkeypatch, capsys) -> None:
    monkeypatch.setattr(cli, "get_settings", lambda: test_settings)
    monkeypatch.setattr(cli, "check_database", lambda settings: True)

    result = cli.main(["check-db"])

    assert result == 0
    assert capsys.readouterr().out.startswith("database: OK (")


def test_check_redis_command_reports_status_without_exposing_url(
    monkeypatch,
    capsys,
) -> None:
    fake_client = Mock()
    fake_client.ping.return_value = True
    monkeypatch.setattr(cli, "get_settings", lambda: test_settings)
    monkeypatch.setattr(cli.Redis, "from_url", lambda *args, **kwargs: fake_client)

    result = cli.main(["check-redis"])

    output = capsys.readouterr().out
    assert result == 0
    assert output.startswith("redis: OK (")
    assert test_settings.REDIS_URL not in output
    fake_client.close.assert_called_once()


def test_check_redis_command_returns_failure_without_exception_details(
    monkeypatch,
    capsys,
) -> None:
    fake_client = Mock()
    fake_client.ping.side_effect = RedisError("redis://private-secret")
    monkeypatch.setattr(cli, "get_settings", lambda: test_settings)
    monkeypatch.setattr(cli.Redis, "from_url", lambda *args, **kwargs: fake_client)

    result = cli.main(["check-redis"])

    output = capsys.readouterr().out
    assert result == 1
    assert output.startswith("redis: FAILED (")
    assert "private-secret" not in output
