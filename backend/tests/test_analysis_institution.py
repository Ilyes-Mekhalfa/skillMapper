"""Tests for institution ownership and snapshot behavior on analysis creation."""

from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password
from app.models.analysis import Analysis
from app.models.user import User
from app.schemas.analysis_result import AnalysisResultSchema
from app.services import analysis_service
from app.utils.upload import StoredUpload


def test_analysis_uses_authenticated_user_institution(
    client: TestClient,
    db_session: Session,
    monkeypatch,
    tmp_path: Path,
) -> None:
    """Ignore client-supplied institution data and persist an account snapshot."""
    user = User(
        email="admin@example.com",
        password_hash=hash_password("correct-horse-battery"),
        full_name="SkillMapper Admin",
        institution_name="ESI-SBA",
    )
    db_session.add(user)
    db_session.commit()
    token, _ = create_access_token(user.id, client.app.state.settings)

    async def store_upload(upload, settings) -> StoredUpload:
        return StoredUpload("syllabus.pdf", tmp_path / "stored.pdf", 12)

    monkeypatch.setattr(analysis_service, "store_validated_pdf", store_upload)
    monkeypatch.setattr(analysis_service, "run_analysis", lambda analysis_id: None)

    response = client.post(
        "/api/v1/analyses",
        headers={"Authorization": f"Bearer {token}"},
        data={
            "institution_name": "Client-provided institution",
            "department": "Informatique",
            "module_name": "Bases de données",
            "academic_year": "2026-2027",
            "field": "it",
        },
        files={"file": ("syllabus.pdf", b"%PDF-test", "application/pdf")},
    )

    assert response.status_code == 202
    analysis = db_session.scalar(select(Analysis))
    assert analysis is not None
    assert analysis.institution_name == "ESI-SBA"

    user.institution_name = "Nom modifié après création"
    db_session.commit()
    db_session.refresh(analysis)
    assert analysis.institution_name == "ESI-SBA"


def test_result_meta_uses_analysis_institution_snapshot() -> None:
    """Preserve the institution in the result metadata for reports and clients."""
    example = AnalysisResultSchema.model_config["json_schema_extra"]["examples"][0]
    result = AnalysisResultSchema.model_validate(example)

    serialized = analysis_service._serialize_result(result, "Institution du compte")

    assert serialized["meta"]["institution_name"] == "Institution du compte"
