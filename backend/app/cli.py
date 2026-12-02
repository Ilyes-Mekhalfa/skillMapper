"""Administrative commands for provisioning authentication users."""

import argparse
import getpass
import sys
import time
from collections.abc import Sequence

from pydantic import EmailStr, TypeAdapter, ValidationError
from redis import Redis
from redis.exceptions import RedisError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.session import SessionLocal, check_database, get_engine
from app.models.user import User

_email_adapter = TypeAdapter(EmailStr)


def _create_user(email: str, full_name: str, institution_name: str, password: str) -> int:
    """Validate account data and persist one administrator-provisioned user."""
    normalized_email = email.strip().lower()
    try:
        normalized_email = str(_email_adapter.validate_python(normalized_email)).lower()
    except ValidationError:
        print("Adresse e-mail invalide.", file=sys.stderr)
        return 1

    normalized_name = full_name.strip()
    normalized_institution = institution_name.strip()
    if not normalized_name:
        print("Le nom complet est obligatoire.", file=sys.stderr)
        return 1
    if not normalized_institution:
        print("Le nom de l’établissement est obligatoire.", file=sys.stderr)
        return 1
    if len(normalized_email) > 320:
        print("L’adresse e-mail dépasse la longueur maximale autorisée.", file=sys.stderr)
        return 1
    if len(normalized_name) > 255:
        print("Le nom complet ne peut pas dépasser 255 caractères.", file=sys.stderr)
        return 1
    if len(normalized_institution) > 200:
        print("Le nom de l’établissement ne peut pas dépasser 200 caractères.", file=sys.stderr)
        return 1
    if len(password) < 12:
        print("Le mot de passe doit contenir au moins 12 caractères.", file=sys.stderr)
        return 1
    if len(password) > 1024:
        print("Le mot de passe ne peut pas dépasser 1024 caractères.", file=sys.stderr)
        return 1

    settings = get_settings()
    with SessionLocal(bind=get_engine(settings)) as db:
        if db.scalar(select(User.id).where(User.email == normalized_email)) is not None:
            print("Cette adresse e-mail est déjà utilisée.", file=sys.stderr)
            return 1
        db.add(
            User(
                email=normalized_email,
                password_hash=hash_password(password),
                full_name=normalized_name,
                institution_name=normalized_institution,
            )
        )
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            print("Cette adresse e-mail est déjà utilisée.", file=sys.stderr)
            return 1

    print(f"Utilisateur créé : {normalized_email}")
    return 0


def _set_institution(email: str, institution_name: str) -> int:
    """Update an existing user's institution name."""
    normalized_email = email.strip().lower()
    try:
        normalized_email = str(_email_adapter.validate_python(normalized_email)).lower()
    except ValidationError:
        print("Adresse e-mail invalide.", file=sys.stderr)
        return 1

    normalized_institution = institution_name.strip()
    if not normalized_institution:
        print("Le nom de l’établissement est obligatoire.", file=sys.stderr)
        return 1
    if len(normalized_institution) > 200:
        print("Le nom de l’établissement ne peut pas dépasser 200 caractères.", file=sys.stderr)
        return 1

    settings = get_settings()
    with SessionLocal(bind=get_engine(settings)) as db:
        user = db.scalar(select(User).where(User.email == normalized_email))
        if user is None:
            print("Aucun utilisateur ne correspond à cette adresse e-mail.", file=sys.stderr)
            return 1
        user.institution_name = normalized_institution
        db.commit()

    print(f"Établissement mis à jour : {normalized_email}")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Run one supported administrative command."""
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    commands = parser.add_subparsers(dest="command", required=True)
    create_user = commands.add_parser("create-user", help="Create a user account.")
    create_user.add_argument("--email")
    create_user.add_argument("--full-name")
    create_user.add_argument("--institution-name", required=True)
    set_institution = commands.add_parser(
        "set-institution",
        help="Set an existing user's institution name.",
    )
    set_institution.add_argument("--email", required=True)
    set_institution.add_argument("--name", required=True)
    commands.add_parser("check-db", help="Check PostgreSQL connectivity.")
    commands.add_parser("check-redis", help="Check Redis connectivity.")
    arguments = parser.parse_args(argv)

    if arguments.command == "check-db":
        started = time.perf_counter()
        success = check_database(get_settings())
        elapsed_ms = round((time.perf_counter() - started) * 1000)
        print(f"database: {'OK' if success else 'FAILED'} ({elapsed_ms} ms)")
        return 0 if success else 1

    if arguments.command == "check-redis":
        settings = get_settings()
        started = time.perf_counter()
        client = Redis.from_url(
            settings.REDIS_URL,
            decode_responses=True,
            socket_connect_timeout=1,
            socket_timeout=1,
        )
        try:
            client.ping()
            success = True
        except (RedisError, OSError):
            success = False
        finally:
            client.close()
        elapsed_ms = round((time.perf_counter() - started) * 1000)
        print(f"redis: {'OK' if success else 'FAILED'} ({elapsed_ms} ms)")
        return 0 if success else 1

    if arguments.command == "set-institution":
        return _set_institution(arguments.email, arguments.name)

    email = arguments.email if arguments.email is not None else input("Email: ")
    full_name = arguments.full_name if arguments.full_name is not None else input("Full name: ")
    password = getpass.getpass("Password: ")
    confirmation = getpass.getpass("Confirm password: ")
    if password != confirmation:
        print("Les mots de passe ne correspondent pas.", file=sys.stderr)
        return 1
    return _create_user(email, full_name, arguments.institution_name, password)


if __name__ == "__main__":
    raise SystemExit(main())
