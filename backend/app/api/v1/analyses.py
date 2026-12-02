"""Syllabus analysis upload and status API."""

from typing import Annotated, Any, Literal, cast
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, Query, UploadFile, status
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.api.deps import get_app_settings, get_current_user, get_db
from app.core.config import Settings
from app.core.errors import AppError
from app.core.rate_limit import limit_by_user
from app.models.analysis import Analysis
from app.models.user import User
from app.schemas.analysis import (
    AnalysisCreatedOut,
    AnalysisErrorOut,
    AnalysisForm,
    AnalysisHistoryPage,
    AnalysisHistoryStatus,
    AnalysisStatusOut,
    FieldName,
)
from app.schemas.analysis_result import AnalysisResultSchema
from app.schemas.common import ErrorResponse
from app.services import analysis_service

router = APIRouter(prefix="/analyses", tags=["Analyses"])

DatabaseSession = Annotated[Session, Depends(get_db)]
AppSettings = Annotated[Settings, Depends(get_app_settings)]
CurrentUser = Annotated[User, Depends(get_current_user)]


def _status_out(analysis: Analysis) -> AnalysisStatusOut:
    error = None
    if analysis.status == "failed":
        error = AnalysisErrorOut(
            code=analysis.error_code or "INTERNAL_ERROR",
            message=analysis.error_message or "Une erreur interne est survenue.",
        )
    return AnalysisStatusOut(
        id=analysis.id,
        status=cast(Literal["queued", "processing", "done", "failed"], analysis.status),
        progress=analysis.progress,
        current_step=analysis.current_step,
        error=error,
        institution_name=analysis.institution_name,
        department=analysis.department,
        module_name=analysis.module_name,
        academic_year=analysis.academic_year,
        field=cast(FieldName, analysis.field),
        original_filename=analysis.original_filename,
        created_at=analysis.created_at,
        started_at=analysis.started_at,
        finished_at=analysis.finished_at,
    )


def _parse_form(
    department: str,
    module_name: str,
    academic_year: str,
    field: str,
) -> AnalysisForm:
    try:
        return AnalysisForm(
            department=department,
            module_name=module_name,
            academic_year=academic_year,
            field=cast(FieldName, field),
        )
    except ValidationError as exc:
        details = [
            {
                "field": ".".join(str(part) for part in error["loc"]),
                "message": str(error["msg"]),
            }
            for error in exc.errors()
        ]
        raise AppError(
            422,
            "VALIDATION_ERROR",
            "Données invalides.",
            details=details,
        ) from exc


@router.post(
    "",
    response_model=AnalysisCreatedOut,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Create a syllabus analysis",
    description="Upload a PDF syllabus and queue one analysis for the authenticated user.",
    dependencies=[Depends(limit_by_user("analyses_minute", "analyses_day"))],
    responses={
        400: {"model": ErrorResponse, "description": "Invalid PDF content."},
        401: {"model": ErrorResponse, "description": "Missing or invalid bearer token."},
        409: {"model": ErrorResponse, "description": "An analysis is already active."},
        413: {"model": ErrorResponse, "description": "PDF exceeds the configured size."},
        415: {"model": ErrorResponse, "description": "Declared media type is not PDF."},
        422: {"model": ErrorResponse, "description": "Missing file or invalid form data."},
        429: {"model": ErrorResponse, "description": "Per-user rate limit exceeded."},
    },
)
async def create_analysis(
    background_tasks: BackgroundTasks,
    db: DatabaseSession,
    settings: AppSettings,
    user: CurrentUser,
    department: Annotated[
        str,
        Form(min_length=2, max_length=200, examples=["Informatique"]),
    ],
    module_name: Annotated[
        str,
        Form(min_length=2, max_length=200, examples=["Bases de données"]),
    ],
    academic_year: Annotated[
        str,
        Form(examples=["2026-2027"]),
    ],
    field: Annotated[str, Form(examples=["it"])],
    file: Annotated[UploadFile | None, File()] = None,
) -> AnalysisCreatedOut:
    form = _parse_form(department, module_name, academic_year, field)
    analysis = await analysis_service.create_analysis(
        db,
        user,
        form,
        file,
        settings,
    )
    background_tasks.add_task(analysis_service.run_analysis, analysis.id)
    return AnalysisCreatedOut(id=analysis.id, status="queued")


@router.get(
    "",
    response_model=AnalysisHistoryPage,
    summary="List the user's analyses",
    description=(
        "Return a paged list of the authenticated user's analyses. "
        "The default status is done; file paths, full result data, and error details are omitted."
    ),
    dependencies=[Depends(limit_by_user("user_default"))],
    responses={
        401: {"model": ErrorResponse, "description": "Missing or invalid bearer token."},
        422: {"model": ErrorResponse, "description": "Invalid pagination or status parameter."},
        429: {"model": ErrorResponse, "description": "Per-user rate limit exceeded."},
    },
)
def list_analyses(
    db: DatabaseSession,
    user: CurrentUser,
    page: Annotated[int, Query(ge=1, examples=[1])] = 1,
    page_size: Annotated[int, Query(ge=1, le=50, examples=[10])] = 10,
    status_filter: Annotated[
        AnalysisHistoryStatus,
        Query(alias="status", examples=["done"]),
    ] = "done",
) -> AnalysisHistoryPage:
    """Return a page of analyses owned by the authenticated user."""
    return analysis_service.list_user_analyses(
        db,
        user,
        page,
        page_size,
        status_filter,
    )


@router.get(
    "/active",
    response_model=AnalysisStatusOut | None,
    summary="Get the active analysis",
    description="Return the authenticated user's queued or processing analysis, or null.",
    dependencies=[Depends(limit_by_user("user_default"))],
)
def get_active(
    db: DatabaseSession,
    user: CurrentUser,
) -> AnalysisStatusOut | None:
    analysis_service.sweep_stuck_analyses(db, user.id)
    analysis = analysis_service.get_active_analysis(db, user)
    return _status_out(analysis) if analysis is not None else None


@router.get(
    "/{analysis_id}",
    response_model=AnalysisStatusOut,
    summary="Get analysis status",
    dependencies=[Depends(limit_by_user("user_default"))],
)
def get_status(
    analysis_id: UUID,
    db: DatabaseSession,
    user: CurrentUser,
) -> AnalysisStatusOut:
    analysis_service.sweep_stuck_analyses(db, user.id)
    analysis = analysis_service.get_owned_analysis(db, user, analysis_id)
    return _status_out(analysis)


@router.get(
    "/{analysis_id}/result",
    response_model=AnalysisResultSchema,
    summary="Get a completed analysis result",
    dependencies=[Depends(limit_by_user("user_default"))],
)
def get_result(
    analysis_id: UUID,
    db: DatabaseSession,
    user: CurrentUser,
) -> dict[str, Any]:
    analysis_service.sweep_stuck_analyses(db, user.id)
    analysis = analysis_service.get_owned_analysis(db, user, analysis_id)
    if analysis.status != "done" or analysis.result_json is None:
        raise AppError(
            409,
            "ANALYSIS_NOT_READY",
            "Le résultat n’est pas encore disponible.",
            details={"status": analysis.status},
        )
    return AnalysisResultSchema.model_validate(analysis.result_json).model_dump(mode="json")
