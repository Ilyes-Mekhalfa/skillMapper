"""Tests for authenticated, paged analysis history responses."""

from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password
from app.models.analysis import Analysis
from app.models.user import User
from app.services import analysis_service


def create_user(db: Session, email: str) -> User:
    user = User(
        email=email,
        password_hash=hash_password("correct-horse-battery"),
        full_name=email.split("@", maxsplit=1)[0],
        institution_name="ESI-SBA",
    )
    db.add(user)
    db.flush()
    return user


def create_analysis(
    db: Session,
    user: User,
    *,
    module_name: str,
    status: str,
    created_at: datetime,
) -> Analysis:
    result_json = (
        {
            "summary": {"gap_rate": 0.25, "coverage_rate": 0.75},
            "by_category": [{"category": "Web", "coverage": 0.8}],
        }
        if status == "done"
        else None
    )
    analysis = Analysis(
        user_id=user.id,
        institution_name=user.institution_name,
        department="Informatique",
        module_name=module_name,
        academic_year="2026-2027",
        field="it",
        original_filename="syllabus.pdf",
        stored_path="private/uploads/syllabus.pdf",
        file_size=100,
        status=status,
        progress=100 if status in {"done", "failed"} else 10,
        current_step="Terminé" if status == "done" else "En cours",
        result_json=result_json,
        finished_at=created_at + timedelta(seconds=30) if status == "done" else None,
        created_at=created_at,
    )
    db.add(analysis)
    db.flush()
    return analysis


def test_history_is_user_scoped_done_only_and_paginated(
    client: TestClient,
    db_session: Session,
) -> None:
    user = create_user(db_session, "admin@example.com")
    other_user = create_user(db_session, "other@example.com")
    now = datetime.now(UTC)
    older = create_analysis(
        db_session,
        user,
        module_name="Algorithmique",
        status="done",
        created_at=now - timedelta(days=2),
    )
    newest = create_analysis(
        db_session,
        user,
        module_name="Bases de données",
        status="done",
        created_at=now - timedelta(days=1),
    )
    create_analysis(
        db_session,
        user,
        module_name="Analyse en cours",
        status="queued",
        created_at=now,
    )
    create_analysis(
        db_session,
        user,
        module_name="Analyse échouée",
        status="failed",
        created_at=now - timedelta(hours=12),
    )
    create_analysis(
        db_session,
        other_user,
        module_name="Autre utilisateur",
        status="done",
        created_at=now + timedelta(days=1),
    )
    db_session.commit()
    token, _ = create_access_token(user.id, client.app.state.settings)
    headers = {"Authorization": f"Bearer {token}"}

    first_page = client.get(
        "/api/v1/analyses",
        params={"page": 1, "page_size": 1},
        headers=headers,
    )
    second_page = client.get(
        "/api/v1/analyses",
        params={"page": 2, "page_size": 1},
        headers=headers,
    )
    failed_analyses = client.get(
        "/api/v1/analyses",
        params={"status": "failed"},
        headers=headers,
    )

    assert first_page.status_code == second_page.status_code == failed_analyses.status_code == 200
    first_body = first_page.json()
    second_body = second_page.json()
    assert first_body["page"] == 1
    assert first_body["page_size"] == 1
    assert first_body["total"] == 2
    assert first_body["items"][0]["id"] == str(newest.id)
    assert first_body["items"][0]["module_name"] == "Bases de données"
    assert first_body["items"][0]["summary"] == {
        "gap_rate": 0.25,
        "coverage_rate": 0.75,
    }
    assert first_body["items"][0]["by_category"] == [{"category": "Web", "coverage": 0.8}]
    assert second_body["items"][0]["id"] == str(older.id)
    assert {
        "stored_path",
        "result_json",
        "error_code",
        "error_message",
    }.isdisjoint(first_body["items"][0])
    failed_body = failed_analyses.json()
    assert failed_body["total"] == 1
    assert failed_body["items"][0]["status"] == "failed"
    assert failed_body["items"][0]["summary"] is None


def test_history_requires_auth_and_active_route_remains_available(
    client: TestClient,
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert client.get("/api/v1/analyses").status_code == 401
    monkeypatch.setattr(
        analysis_service,
        "get_settings",
        lambda: client.app.state.settings,
    )

    user = create_user(db_session, "admin@example.com")
    analysis = create_analysis(
        db_session,
        user,
        module_name="Bases de données",
        status="queued",
        created_at=datetime.now(UTC),
    )
    db_session.commit()
    token, _ = create_access_token(user.id, client.app.state.settings)

    response = client.get(
        "/api/v1/analyses/active",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["id"] == str(analysis.id)
    assert response.json()["status"] == "queued"
