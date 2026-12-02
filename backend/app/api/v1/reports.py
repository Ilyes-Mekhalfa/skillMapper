"""PDF report download route."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.core.errors import AppError
from app.core.rate_limit import limit_by_user
from app.models.user import User
from app.schemas.common import ErrorResponse
from app.services import analysis_service
from app.services.report_service import ReportDataError, ascii_slug, ensure_report

router = APIRouter(prefix="/analyses", tags=["Reports"])

DatabaseSession = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.get(
    "/{analysis_id}/report",
    response_class=FileResponse,
    summary="Download the analysis PDF report",
    description="Download a finished analysis as a French PDF report.",
    dependencies=[Depends(limit_by_user("user_default"))],
    responses={
        401: {"model": ErrorResponse, "description": "Missing or invalid bearer token."},
        404: {"model": ErrorResponse, "description": "Analysis not found."},
        409: {"model": ErrorResponse, "description": "The analysis is not done."},
        429: {"model": ErrorResponse, "description": "Per-user rate limit exceeded."},
        500: {"model": ErrorResponse, "description": "The report could not be generated."},
    },
)
def download_report(
    analysis_id: UUID,
    db: DatabaseSession,
    user: CurrentUser,
) -> FileResponse:
    analysis_service.sweep_stuck_analyses(db, user.id)
    analysis = analysis_service.get_owned_analysis(db, user, analysis_id)
    if analysis.status != "done":
        raise AppError(
            409,
            "ANALYSIS_NOT_READY",
            "Le résultat n’est pas encore disponible.",
            details={"status": analysis.status},
        )
    try:
        report_path = ensure_report(db, analysis)
    except (ReportDataError, OSError, ValueError):
        raise AppError(
            500,
            "REPORT_GENERATION_FAILED",
            "Le rapport n'a pas pu être généré. Veuillez réessayer.",
        ) from None

    filename = (
        f"rapport-skillmapper-{ascii_slug(analysis.module_name)}-" f"{analysis.academic_year}.pdf"
    )
    return FileResponse(
        path=report_path,
        media_type="application/pdf",
        filename=filename,
        content_disposition_type="attachment",
    )
