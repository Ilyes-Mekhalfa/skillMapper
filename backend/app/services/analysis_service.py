"""Analysis orchestration, state management, and background processing."""

import logging
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID

from fastapi import UploadFile
from pydantic import ValidationError
from sqlalchemy import func, select, update
from sqlalchemy.engine import CursorResult
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.ai import pipeline
from app.ai.ads_provider import DbAdsProvider
from app.ai.errors import AnalysisError
from app.ai.taxonomy import load_field_config
from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.db.session import SessionLocal, get_engine
from app.models.analysis import Analysis
from app.models.user import User
from app.schemas.analysis import (
    AnalysisForm,
    AnalysisHistoryCategory,
    AnalysisHistoryItem,
    AnalysisHistoryPage,
    AnalysisHistoryStatus,
    AnalysisHistorySummary,
)
from app.schemas.analysis_result import AnalysisResultSchema
from app.utils.upload import store_validated_pdf

logger = logging.getLogger(__name__)


def _rowcount(result: object) -> int:
    if isinstance(result, CursorResult):
        return result.rowcount
    return 0


def _serialize_result(
    result: AnalysisResultSchema,
    institution_name: str,
) -> dict[str, object]:
    """Include the analysis's institution snapshot in its public result metadata."""
    result_data = result.model_dump(mode="json")
    result_data["meta"]["institution_name"] = institution_name
    return AnalysisResultSchema.model_validate(result_data).model_dump(mode="json")


ERROR_MESSAGES = {
    "INVALID_PDF": "Le fichier PDF est invalide.",
    "EMPTY_TEXT": "Le PDF ne contient pas suffisamment de texte exploitable.",
    "NO_SKILLS_FOUND": "Aucune compétence reconnue n’a été trouvée dans le syllabus.",
    "NO_MARKET_DATA": "Pas assez d’offres d’emploi sont disponibles pour ce domaine.",
    "TIMEOUT": "L’analyse a dépassé le délai maximal autorisé.",
    "INTERNAL_ERROR": "Une erreur interne est survenue pendant l’analyse.",
}


def _now() -> datetime:
    return datetime.now(UTC)


def _log_transition(
    analysis: Analysis,
    old_status: str,
    new_status: str,
    started_at: datetime | None = None,
) -> None:
    finished_at = analysis.finished_at
    duration = None
    if started_at is not None and finished_at is not None:
        duration = round((finished_at - started_at).total_seconds(), 3)
    logger.info(
        "Analysis status transition",
        extra={
            "analysis_id": str(analysis.id),
            "user_id": str(analysis.user_id),
            "old_status": old_status,
            "new_status": new_status,
            "duration": duration,
        },
    )


def _delete_file(stored_path: str) -> None:
    try:
        Path(stored_path).unlink(missing_ok=True)
    except OSError:
        logger.warning("Stored analysis file could not be removed.")


def sweep_stuck_analyses(session: Session, user_id: UUID | None = None) -> int:
    settings = get_settings()
    now = _now()
    changed = 0

    processing_cutoff = now - timedelta(seconds=settings.ANALYSIS_TIMEOUT_SECONDS)
    processing_query = select(Analysis).where(
        Analysis.status == "processing",
        Analysis.started_at.is_not(None),
        Analysis.started_at < processing_cutoff,
    )
    if user_id is not None:
        processing_query = processing_query.where(Analysis.user_id == user_id)
    for analysis in session.scalars(processing_query).all():
        old_status = analysis.status
        analysis.status = "failed"
        analysis.error_code = "TIMEOUT"
        analysis.error_message = ERROR_MESSAGES["TIMEOUT"]
        analysis.finished_at = now
        analysis.progress = 100
        analysis.current_step = "Échec"
        changed += 1
        session.flush()
        _log_transition(analysis, old_status, "failed")

    queued_cutoff = now - timedelta(seconds=settings.QUEUED_STALE_SECONDS)
    queued_query = select(Analysis).where(
        Analysis.status == "queued",
        Analysis.created_at < queued_cutoff,
    )
    if user_id is not None:
        queued_query = queued_query.where(Analysis.user_id == user_id)
    for analysis in session.scalars(queued_query).all():
        old_status = analysis.status
        analysis.status = "failed"
        analysis.error_code = "INTERNAL_ERROR"
        analysis.error_message = "L’analyse a été interrompue. Vous pouvez la relancer."
        analysis.finished_at = now
        analysis.progress = 100
        analysis.current_step = "Échec"
        changed += 1
        session.flush()
        _log_transition(analysis, old_status, "failed")

    if changed:
        session.commit()
    return changed


def get_owned_analysis(session: Session, user: User, analysis_id: UUID) -> Analysis:
    analysis = session.scalar(
        select(Analysis).where(
            Analysis.id == analysis_id,
            Analysis.user_id == user.id,
        )
    )
    if analysis is None:
        raise AppError(
            404,
            "ANALYSIS_NOT_FOUND",
            "Analyse introuvable.",
        )
    return analysis


def get_active_analysis(session: Session, user: User) -> Analysis | None:
    sweep_stuck_analyses(session, user.id)
    session.expire_all()
    return session.scalar(
        select(Analysis)
        .where(
            Analysis.user_id == user.id,
            Analysis.status.in_(("queued", "processing")),
        )
        .order_by(Analysis.created_at.desc())
        .limit(1)
    )


def list_user_analyses(
    session: Session,
    user: User,
    page: int,
    page_size: int,
    status: AnalysisHistoryStatus,
) -> AnalysisHistoryPage:
    """Return one page of safe analysis metadata belonging to the current user."""
    filters = (Analysis.user_id == user.id, Analysis.status == status)
    total = session.scalar(select(func.count(Analysis.id)).where(*filters))
    rows = session.execute(
        select(
            Analysis.id,
            Analysis.module_name,
            Analysis.department,
            Analysis.academic_year,
            Analysis.field,
            Analysis.status,
            Analysis.created_at,
            Analysis.finished_at,
            Analysis.result_json,
        )
        .where(*filters)
        .order_by(Analysis.created_at.desc(), Analysis.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).mappings()

    items: list[AnalysisHistoryItem] = []
    for row in rows:
        summary = None
        by_category: list[AnalysisHistoryCategory] = []
        if status == "done":
            result_json = row["result_json"]
            if not isinstance(result_json, dict):
                raise AppError(
                    500,
                    "ANALYSIS_RESULT_INVALID",
                    "Les données enregistrées de cette analyse sont invalides.",
                )
            raw_summary = result_json.get("summary")
            raw_categories = result_json.get("by_category")
            if not isinstance(raw_summary, dict) or not isinstance(raw_categories, list):
                raise AppError(
                    500,
                    "ANALYSIS_RESULT_INVALID",
                    "Les données enregistrées de cette analyse sont invalides.",
                )
            try:
                summary = AnalysisHistorySummary.model_validate(raw_summary)
                by_category = [
                    AnalysisHistoryCategory.model_validate(category) for category in raw_categories
                ]
            except ValidationError as exc:
                raise AppError(
                    500,
                    "ANALYSIS_RESULT_INVALID",
                    "Les données enregistrées de cette analyse sont invalides.",
                ) from exc

        items.append(
            AnalysisHistoryItem(
                id=row["id"],
                module_name=row["module_name"],
                department=row["department"],
                academic_year=row["academic_year"],
                field=row["field"],
                status=row["status"],
                created_at=row["created_at"],
                finished_at=row["finished_at"],
                summary=summary,
                by_category=by_category,
            )
        )

    return AnalysisHistoryPage(
        items=items,
        page=page,
        page_size=page_size,
        total=total or 0,
    )


async def create_analysis(
    session: Session,
    user: User,
    form: AnalysisForm,
    upload: UploadFile | None,
    settings: Settings,
) -> Analysis:
    sweep_stuck_analyses(session, user.id)

    active = session.scalar(
        select(Analysis).where(
            Analysis.user_id == user.id,
            Analysis.status.in_(("queued", "processing")),
        )
    )
    if active is not None:
        raise AppError(
            409,
            "ANALYSIS_ALREADY_RUNNING",
            "Une analyse est déjà en cours.",
        )

    stored = await store_validated_pdf(upload, settings)

    analysis = Analysis(
        user_id=user.id,
        institution_name=user.institution_name,
        department=form.department,
        module_name=form.module_name,
        academic_year=form.academic_year,
        field=form.field,
        original_filename=stored.original_filename,
        stored_path=str(stored.stored_path),
        file_size=stored.file_size,
        status="queued",
        progress=0,
        current_step="En attente",
    )
    session.add(analysis)
    try:
        session.commit()
        session.refresh(analysis)
    except IntegrityError as exc:
        session.rollback()
        _delete_file(str(stored.stored_path))
        raise AppError(
            409,
            "ANALYSIS_ALREADY_RUNNING",
            "Une analyse est déjà en cours.",
        ) from exc
    except Exception:
        session.rollback()
        _delete_file(str(stored.stored_path))
        raise
    return analysis


def run_analysis(analysis_id: UUID) -> None:
    """Plain threadpool worker entry point; each run owns a database session."""
    settings = get_settings()
    with SessionLocal(bind=get_engine(settings)) as session:
        analysis = session.get(Analysis, analysis_id)
        if analysis is None or analysis.status != "queued":
            return

        old_status = analysis.status
        now = _now()
        result = session.execute(
            update(Analysis)
            .where(
                Analysis.id == analysis_id,
                Analysis.status == "queued",
            )
            .values(
                status="processing",
                started_at=now,
                progress=5,
                current_step="Lecture du PDF",
            )
        )
        session.commit()
        if _rowcount(result) != 1:
            return
        session.refresh(analysis)
        _log_transition(analysis, old_status, "processing", now)

        def progress_callback(progress: int, step: str) -> None:
            session.execute(
                update(Analysis)
                .where(
                    Analysis.id == analysis_id,
                    Analysis.status == "processing",
                )
                .values(progress=max(0, min(progress, 99)), current_step=step)
            )
            session.commit()

        try:
            config = load_field_config(analysis.field)
            ads_provider = DbAdsProvider(
                session,
                analysis.field,
                min_real_ads=config.min_ads,
            )
            result_model = pipeline.run(
                Path(analysis.stored_path),
                analysis.field,
                ads=ads_provider,
                module_name=analysis.module_name,
                progress=progress_callback,
            )
            result_saved = session.execute(
                update(Analysis)
                .where(
                    Analysis.id == analysis_id,
                    Analysis.status == "processing",
                )
                .values(
                    progress=95,
                    current_step="Génération du rapport",
                    result_json=_serialize_result(result_model, analysis.institution_name),
                    error_code=None,
                    error_message=None,
                )
            )
            session.commit()
            if _rowcount(result_saved) == 1:
                session.refresh(analysis)
                from app.services.report_service import ensure_report

                report_path: str | None = None
                try:
                    report = ensure_report(session, analysis)
                    report_path = str(
                        report.relative_to(Path(get_settings().REPORT_DIR).resolve()).as_posix()
                    )
                except Exception:
                    logger.error(
                        "Report generation failed",
                        extra={
                            "analysis_id": str(analysis_id),
                            "user_id": str(analysis.user_id),
                        },
                        exc_info=True,
                    )

                final_result = session.execute(
                    update(Analysis)
                    .where(
                        Analysis.id == analysis_id,
                        Analysis.status == "processing",
                    )
                    .values(
                        status="done",
                        progress=100,
                        current_step="Terminé",
                        report_path=report_path,
                        finished_at=_now(),
                    )
                )
                session.commit()
                if _rowcount(final_result) == 1:
                    session.refresh(analysis)
                    _log_transition(
                        analysis,
                        "processing",
                        "done",
                        analysis.started_at,
                    )
        except AnalysisError as exc:
            code = exc.code.value
            message = ERROR_MESSAGES.get(code, ERROR_MESSAGES["INTERNAL_ERROR"])
            failed = session.execute(
                update(Analysis)
                .where(
                    Analysis.id == analysis_id,
                    Analysis.status == "processing",
                )
                .values(
                    status="failed",
                    error_code=code,
                    error_message=message,
                    progress=100,
                    current_step="Échec",
                    finished_at=_now(),
                )
            )
            session.commit()
            if _rowcount(failed) == 1:
                session.refresh(analysis)
                _log_transition(
                    analysis,
                    "processing",
                    "failed",
                    analysis.started_at,
                )
        except Exception:
            logger.error(
                "Analysis worker failed",
                extra={
                    "analysis_id": str(analysis_id),
                    "user_id": str(analysis.user_id),
                },
                exc_info=True,
            )
            failed = session.execute(
                update(Analysis)
                .where(
                    Analysis.id == analysis_id,
                    Analysis.status == "processing",
                )
                .values(
                    status="failed",
                    error_code="INTERNAL_ERROR",
                    error_message=ERROR_MESSAGES["INTERNAL_ERROR"],
                    progress=100,
                    current_step="Échec",
                    finished_at=_now(),
                )
            )
            session.commit()
            if _rowcount(failed) == 1:
                session.refresh(analysis)
                _log_transition(
                    analysis,
                    "processing",
                    "failed",
                    analysis.started_at,
                )
