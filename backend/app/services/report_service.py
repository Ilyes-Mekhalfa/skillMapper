"""Adapter and PDF report assembly."""

import argparse
import json
import os
import re
import unicodedata
from dataclasses import dataclass
from datetime import UTC, datetime
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from uuid import UUID, uuid4

import matplotlib
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import (
    Image,
    LongTable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.analysis import Analysis
from app.services.report_charts import render_category_chart
from app.services.report_labels import (
    DECISION_LIMIT,
    LOW_DEMAND_NOTICE,
    METHODOLOGY,
    PALETTE,
    SCOPE_LABELS,
)


class ReportDataError(ValueError):
    """Raised when required Phase 7 result data is absent."""


@dataclass(frozen=True)
class SkillRow:
    skill: str
    category: str
    demand: float
    severity: str = "Souhaitable"
    remark: str = ""


@dataclass(frozen=True)
class ReportContext:
    institution: str
    department: str
    module: str
    academic_year: str
    field_label: str
    generation_date: str
    short_id: str
    gap_rate: float
    coverage_rate: float
    ads_count: int
    syllabus_skills_count: int
    top_n: int
    taxonomy_version: str
    scope_label: str
    is_synthetic: bool
    missing: list[SkillRow]
    covered: list[SkillRow]
    low_demand: list[SkillRow]
    by_category: list[tuple[str, float]]
    recommendations: list[str]
    sources: dict[str, int]


def _text(value: Any, fallback: str) -> str:
    if not isinstance(value, str) or not value.strip():
        return fallback
    return value.strip()


def _ratio(value: Any) -> float:
    if not isinstance(value, (int, float)):
        return 0.0
    return max(0.0, min(1.0, float(value)))


def format_percent(value: float) -> str:
    return f"{value * 100:.1f}".replace(".", ",") + "\u00a0%"


def _severity(value: Any) -> str:
    severity = str(value or "").casefold()
    if severity == "critique":
        return "Critique"
    if severity in ("important", "importante"):
        return "Importante"
    return "Souhaitable"


def build_report_context(
    analysis: Analysis | dict[str, Any] | Any,
    result: dict[str, Any],
) -> ReportContext:
    """Adapt evolving Phase 7 JSON into presentation-only report data."""
    if not isinstance(result, dict):
        raise ReportDataError("Les données du rapport sont invalides.")

    summary = result.get("summary")
    missing_raw = result.get("missing")
    covered_raw = result.get("covered")
    if not isinstance(summary, dict):
        raise ReportDataError("La clé requise « summary » est absente.")
    if not isinstance(missing_raw, list):
        raise ReportDataError("La clé requise « missing » est absente.")
    if not isinstance(covered_raw, list):
        raise ReportDataError("La clé requise « covered » est absente.")

    meta = result.get("meta")
    meta = meta if isinstance(meta, dict) else {}
    if isinstance(analysis, dict):
        form = analysis
    else:
        form = getattr(analysis, "__dict__", {}) if analysis is not None else {}
    institution = _text(form.get("institution_name"), "Établissement de démonstration")
    department = _text(form.get("department"), "Département de démonstration")
    module = _text(form.get("module_name"), "Module de démonstration")
    academic_year = _text(form.get("academic_year"), "2026-2027")
    field = str(form.get("field", "it")).lower()
    field_label = "Informatique" if field == "it" else "Économie"
    short_id = str(getattr(analysis, "id", uuid4()))[:8]

    scope_raw = meta.get("gap_scope", "all")
    scope_categories = meta.get("scope_categories")
    category_names = (
        [str(item) for item in scope_categories if isinstance(item, str)]
        if isinstance(scope_categories, list)
        else []
    )
    if scope_raw == "categories_touched" and category_names:
        scope_label = "Comparaison limitée aux catégories abordées par le module : " + ", ".join(
            category_names
        )
    else:
        scope_label = SCOPE_LABELS.get(str(scope_raw), SCOPE_LABELS["all"])

    market = meta.get("market_data")
    market = market if isinstance(market, dict) else {}
    raw_sources = market.get("sources")
    sources = (
        {str(key): int(value) for key, value in raw_sources.items()}
        if isinstance(raw_sources, dict)
        else {}
    )
    is_synthetic = bool(meta.get("synthetic_data", False))

    missing = []
    for item in missing_raw:
        if isinstance(item, dict):
            missing.append(
                SkillRow(
                    skill=_text(item.get("skill"), "Compétence"),
                    category=_text(item.get("category"), "Non catégorisée"),
                    demand=_ratio(item.get("demand")),
                    severity=_severity(item.get("severity")),
                )
            )
    missing.sort(key=lambda row: (-row.demand, row.skill.casefold()))

    covered = []
    for item in covered_raw:
        if isinstance(item, dict):
            covered.append(
                SkillRow(
                    skill=_text(item.get("skill"), "Compétence"),
                    category=_text(item.get("category"), "Non catégorisée"),
                    demand=_ratio(item.get("demand")),
                )
            )

    outdated_raw = result.get("outdated")
    outdated_raw = outdated_raw if isinstance(outdated_raw, list) else []
    covered_names = {row.skill.casefold() for row in covered}
    low_demand = []
    for item in outdated_raw:
        if not isinstance(item, dict):
            continue
        skill_name = _text(item.get("skill"), "Compétence")
        if skill_name.casefold() in covered_names:
            continue
        low_demand.append(
            SkillRow(
                skill=skill_name,
                category=_text(item.get("category"), "Non catégorisée"),
                demand=_ratio(item.get("demand")),
            )
        )

    low_names = {
        _text(item.get("skill"), "").casefold() for item in outdated_raw if isinstance(item, dict)
    }
    covered = [
        SkillRow(
            skill=row.skill,
            category=row.category,
            demand=row.demand,
            remark="Peu demandée" if row.skill.casefold() in low_names else "",
        )
        for row in covered
    ]

    category_raw = result.get("by_category")
    category_raw = category_raw if isinstance(category_raw, list) else []
    by_category = []
    for item in category_raw:
        if isinstance(item, dict):
            by_category.append(
                (_text(item.get("category"), "Catégorie"), _ratio(item.get("coverage")))
            )

    recommendations_raw = result.get("recommendations")
    recommendations = (
        [_text(item, "") for item in recommendations_raw if isinstance(item, str)]
        if isinstance(recommendations_raw, list)
        else []
    )
    recommendations = [item for item in recommendations if item]

    return ReportContext(
        institution=institution,
        department=department,
        module=module,
        academic_year=academic_year,
        field_label=field_label,
        generation_date=datetime.now(UTC).strftime("%d/%m/%Y à %H:%M UTC"),
        short_id=short_id,
        gap_rate=_ratio(summary.get("gap_rate")),
        coverage_rate=_ratio(summary.get("coverage_rate")),
        ads_count=int(meta.get("ads_count", 0)) if str(meta.get("ads_count", 0)).isdigit() else 0,
        syllabus_skills_count=int(summary.get("syllabus_skills_count", 0)),
        top_n=int(summary.get("top_n", 30)),
        taxonomy_version=_text(meta.get("taxonomy_version"), "1.0"),
        scope_label=scope_label,
        is_synthetic=is_synthetic,
        missing=missing,
        covered=covered,
        low_demand=low_demand,
        by_category=by_category,
        recommendations=recommendations,
        sources=sources,
    )


def _register_fonts() -> tuple[str, str, str]:
    font_dir = Path(matplotlib.__file__).resolve().parent / "mpl-data" / "fonts" / "ttf"
    regular = font_dir / "DejaVuSans.ttf"
    bold = font_dir / "DejaVuSans-Bold.ttf"
    oblique = font_dir / "DejaVuSans-Oblique.ttf"
    if "SkillMapperDejaVu" not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont("SkillMapperDejaVu", str(regular)))
        pdfmetrics.registerFont(TTFont("SkillMapperDejaVuBold", str(bold)))
        pdfmetrics.registerFont(TTFont("SkillMapperDejaVuOblique", str(oblique)))
    return "SkillMapperDejaVu", "SkillMapperDejaVuBold", "SkillMapperDejaVuOblique"


class NumberedCanvas(Canvas):  # type: ignore[misc]
    """Canvas that adds the final page count in a second pass."""

    def __init__(self, *args: Any, context: ReportContext, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.context = context
        self._saved_page_states: list[dict[str, Any]] = []

    def showPage(self) -> None:
        state = dict(self.__dict__)
        state["states"] = [state.copy() for state in state.get("states", [])]
        self._saved_page_states.append(state)
        self._startPage()

    def save(self) -> None:
        page_count = len(self._saved_page_states)
        for page_number, state in enumerate(self._saved_page_states, start=1):
            self.__dict__.update(state)
            self._draw_header_footer(page_number, page_count)
            Canvas.showPage(self)
        Canvas.save(self)

    def _draw_header_footer(self, page_number: int, page_count: int) -> None:
        width, height = A4
        regular, bold, _ = _register_fonts()
        self.setFillColor(colors.HexColor(PALETTE["dark"]))
        self.setFont(bold, 9)
        self.drawString(18 * mm, height - 12 * mm, "SkillMapper")
        self.setFont(regular, 8)
        institution = self.context.institution[:100]
        self.drawRightString(width - 18 * mm, height - 12 * mm, institution)
        self.setStrokeColor(colors.HexColor(PALETTE["border"]))
        self.line(18 * mm, height - 15 * mm, width - 18 * mm, height - 15 * mm)

        footer = (
            f"{self.context.short_id}  |  {self.context.generation_date}  |  "
            f"Page {page_number} / {page_count}"
        )
        self.setFont(regular, 7)
        self.setFillColor(colors.HexColor(PALETTE["grey"]))
        self.drawString(18 * mm, 9 * mm, footer)
        if self.context.is_synthetic:
            self.drawRightString(
                width - 18 * mm,
                9 * mm,
                "Données de démonstration - ne pas utiliser comme preuve",
            )


def _paragraph(text: str, style: ParagraphStyle) -> Paragraph:
    escaped = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return Paragraph(escaped, style)


def generate_report_pdf(context: ReportContext) -> bytes:
    """Build a pure in-memory A4 French PDF report."""
    regular, bold, oblique = _register_fonts()
    styles = getSampleStyleSheet()
    body = ParagraphStyle(
        "ReportBody",
        parent=styles["BodyText"],
        fontName=regular,
        fontSize=9,
        leading=12,
        textColor=colors.HexColor(PALETTE["dark"]),
        splitLongWords=True,
    )
    heading = ParagraphStyle(
        "ReportHeading",
        parent=styles["Heading1"],
        fontName=bold,
        fontSize=14,
        leading=17,
        textColor=colors.HexColor(PALETTE["dark"]),
        spaceBefore=8,
        spaceAfter=5,
        keepWithNext=True,
    )
    subheading = ParagraphStyle(
        "ReportSubheading",
        parent=styles["Heading2"],
        fontName=bold,
        fontSize=11,
        leading=14,
        textColor=colors.HexColor(PALETTE["dark"]),
        spaceBefore=6,
        spaceAfter=4,
    )
    small = ParagraphStyle(
        "ReportSmall",
        parent=body,
        fontSize=7.5,
        leading=9,
    )

    output = BytesIO()
    document = SimpleDocTemplate(
        output,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=20 * mm,
        bottomMargin=16 * mm,
        title="Rapport d'analyse de l'écart de compétences",
        author="SkillMapper",
        subject="Analyse comparative des compétences d'un syllabus",
    )

    def canvas_factory(*args: Any, **kwargs: Any) -> NumberedCanvas:
        return NumberedCanvas(*args, context=context, **kwargs)

    story: list[Any] = []
    story.append(
        Paragraph(
            "Rapport d'analyse de l'écart de compétences",
            ParagraphStyle(
                "Title",
                parent=heading,
                fontSize=18,
                leading=21,
                alignment=TA_CENTER,
            ),
        )
    )
    header_data = [
        ["Établissement", context.institution],
        ["Département", context.department],
        ["Module", context.module],
        ["Année académique", context.academic_year],
        ["Domaine", context.field_label],
        ["Généré le", context.generation_date],
    ]
    header_table = Table(
        [
            [_paragraph(str(left), small), _paragraph(str(right), body)]
            for left, right in header_data
        ],
        colWidths=[38 * mm, 132 * mm],
        repeatRows=0,
    )
    header_table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LINEBELOW", (0, 0), (-1, -1), 0.25, colors.HexColor(PALETTE["border"])),
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor(PALETTE["light"])),
                ("FONTNAME", (0, 0), (0, -1), bold),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    story.extend([header_table, Spacer(1, 4 * mm)])

    if context.is_synthetic:
        warning = Table(
            [
                [
                    _paragraph(
                        "Données de démonstration : les offres d'emploi utilisées "
                        "sont synthétiques. Ce rapport ne doit pas être utilisé comme preuve.",
                        body,
                    )
                ]
            ],
            colWidths=[170 * mm],
        )
        warning.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(PALETTE["warning"])),
                    ("BOX", (0, 0), (-1, -1), 1, colors.HexColor(PALETTE["warning_border"])),
                    ("LEFTPADDING", (0, 0), (-1, -1), 7),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                    ("TOPPADDING", (0, 0), (-1, -1), 7),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ]
            )
        )
        story.extend([warning, Spacer(1, 4 * mm)])

    story.append(Paragraph("Synthèse", heading))
    kpis = [
        ("Taux d'écart pondéré", format_percent(context.gap_rate)),
        ("Taux de couverture", format_percent(context.coverage_rate)),
        ("Offres analysées", str(context.ads_count)),
        ("Compétences détectées dans le syllabus", str(context.syllabus_skills_count)),
    ]
    kpi_cells = [
        Table(
            [
                [
                    _paragraph(name, small),
                    _paragraph(value, subheading),
                ]
            ],
            colWidths=[42 * mm],
            rowHeights=[16 * mm],
        )
        for name, value in kpis
    ]
    kpi_table = Table(
        [
            [kpi_cells[0], kpi_cells[1]],
            [kpi_cells[2], kpi_cells[3]],
        ],
        colWidths=[85 * mm, 85 * mm],
        rowHeights=[20 * mm, 20 * mm],
    )
    kpi_table.setStyle(
        TableStyle(
            [
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor(PALETTE["border"])),
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(PALETTE["light"])),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(kpi_table)
    gap_sentence = (
        "L'écart pondéré est élevé."
        if context.gap_rate >= 0.5
        else (
            "L'écart pondéré est intermédiaire."
            if context.gap_rate >= 0.25
            else "L'écart pondéré est limité."
        )
    )
    story.extend(
        [
            Spacer(1, 3 * mm),
            _paragraph(gap_sentence, body),
            _paragraph(context.scope_label, body),
        ]
    )

    story.append(Paragraph("Couverture par catégorie", heading))
    if context.by_category:
        chart = render_category_chart(context.by_category)
        story.append(Image(BytesIO(chart), width=170 * mm, height=75 * mm, kind="proportional"))
    else:
        story.append(_paragraph("Aucune donnée de couverture par catégorie disponible.", body))

    story.append(Paragraph("Compétences manquantes", heading))
    if context.missing:
        missing_rows: list[list[Any]] = [
            [
                _paragraph("Compétence", small),
                _paragraph("Catégorie", small),
                _paragraph("Demande", small),
                _paragraph("Gravité", small),
            ]
        ]
        for row in context.missing:
            missing_rows.append(
                [
                    _paragraph(row.skill, body),
                    _paragraph(row.category, body),
                    _paragraph(format_percent(row.demand), body),
                    _paragraph(row.severity, body),
                ]
            )
        missing_table = LongTable(
            missing_rows,
            colWidths=[44 * mm, 58 * mm, 25 * mm, 43 * mm],
            repeatRows=1,
            splitByRow=1,
        )
        missing_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(PALETTE["primary"])),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor(PALETTE["border"])),
                    (
                        "ROWBACKGROUNDS",
                        (0, 1),
                        (-1, -1),
                        [colors.white, colors.HexColor(PALETTE["light"])],
                    ),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 4),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(missing_table)
    else:
        story.append(
            _paragraph(
                "Aucune compétence manquante identifiée : le module couvre "
                "les compétences prioritaires du périmètre.",
                body,
            )
        )

    story.append(Paragraph("Compétences couvertes", heading))
    if context.covered:
        covered_rows: list[list[Any]] = [
            [
                _paragraph("Compétence", small),
                _paragraph("Catégorie", small),
                _paragraph("Demande", small),
                _paragraph("Remarque", small),
            ]
        ]
        for row in context.covered:
            covered_rows.append(
                [
                    _paragraph(row.skill, body),
                    _paragraph(row.category, body),
                    _paragraph(format_percent(row.demand), body),
                    _paragraph(row.remark or "Couverte", body),
                ]
            )
        covered_table = LongTable(
            covered_rows,
            colWidths=[44 * mm, 58 * mm, 25 * mm, 43 * mm],
            repeatRows=1,
            splitByRow=1,
        )
        covered_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(PALETTE["primary"])),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor(PALETTE["border"])),
                    (
                        "ROWBACKGROUNDS",
                        (0, 1),
                        (-1, -1),
                        [colors.white, colors.HexColor(PALETTE["light"])],
                    ),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 4),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(covered_table)
    else:
        story.append(_paragraph("Aucune compétence couverte n'a été identifiée.", body))

    if context.low_demand:
        story.append(Paragraph("Compétences à vérifier", heading))
        story.append(_paragraph(LOW_DEMAND_NOTICE, body))
        low_rows: list[list[Any]] = [
            [
                _paragraph("Compétence", small),
                _paragraph("Catégorie", small),
                _paragraph("Demande", small),
            ]
        ]
        for row in context.low_demand:
            low_rows.append(
                [
                    _paragraph(row.skill, body),
                    _paragraph(row.category, body),
                    _paragraph(format_percent(row.demand), body),
                ]
            )
        low_table = LongTable(
            low_rows,
            colWidths=[55 * mm, 75 * mm, 40 * mm],
            repeatRows=1,
            splitByRow=1,
        )
        low_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(PALETTE["primary"])),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor(PALETTE["border"])),
                    (
                        "ROWBACKGROUNDS",
                        (0, 1),
                        (-1, -1),
                        [colors.white, colors.HexColor(PALETTE["light"])],
                    ),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 4),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(low_table)

    if context.recommendations:
        story.append(Paragraph("Recommandations", heading))
        for index, recommendation in enumerate(context.recommendations, start=1):
            story.append(_paragraph(f"{index}. {recommendation}", body))

    story.append(Paragraph("Méthodologie et limites", heading))
    source_text = (
        ", ".join(f"{source} ({count})" for source, count in sorted(context.sources.items()))
        or "sources non disponibles"
    )
    methodology = [
        METHODOLOGY,
        f"Version de taxonomie : {context.taxonomy_version}. "
        f"Nombre d'offres analysées : {context.ads_count}. Sources : {source_text}. "
        f"Top N : {context.top_n}.",
        "La détection est fondée sur des alias de taxonomie : seules les compétences "
        "répertoriées dans cette taxonomie sont détectées.",
        "Seuils de gravité : demande ≥ 50 % critique ; 25–50 % importante ; "
        "demande < 25 % souhaitable.",
        DECISION_LIMIT,
    ]
    for item in methodology:
        story.append(_paragraph(item, body))
        story.append(Spacer(1, 2 * mm))

    document.build(
        story,
        canvasmaker=canvas_factory,
        onFirstPage=lambda canvas, doc: None,
        onLaterPages=lambda canvas, doc: None,
    )
    return output.getvalue()


def ensure_report(session: Session, analysis: Analysis) -> Path:
    """Reuse an existing report or atomically create and persist a new one."""
    settings = get_settings()
    report_dir = Path(settings.REPORT_DIR).resolve()
    report_dir.mkdir(parents=True, exist_ok=True)

    if analysis.report_path:
        stored = Path(analysis.report_path)
        resolved = stored.resolve() if stored.is_absolute() else (report_dir / stored).resolve()
        if report_dir != resolved and report_dir not in resolved.parents:
            raise ReportDataError("Le chemin du rapport est situé hors du répertoire autorisé.")
        if resolved.is_file():
            return resolved

    if not isinstance(analysis.result_json, dict):
        raise ReportDataError("Le résultat terminé est absent.")
    context = build_report_context(analysis, analysis.result_json)
    pdf_bytes = generate_report_pdf(context)
    filename = f"{uuid4()}.pdf"
    temporary = report_dir / f".{filename}.tmp"
    destination = report_dir / filename
    try:
        temporary.write_bytes(pdf_bytes)
        os.replace(temporary, destination)
    except OSError as error:
        temporary.unlink(missing_ok=True)
        destination.unlink(missing_ok=True)
        raise ReportDataError("Le fichier PDF n’a pas pu être enregistré.") from error

    relative = destination.relative_to(report_dir).as_posix()
    analysis.report_path = relative
    session.add(analysis)
    session.commit()
    session.refresh(analysis)
    return destination


def ascii_slug(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii").lower()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text).strip("-")
    return slug or "module"


def _preview() -> int:
    parser = argparse.ArgumentParser(prog="python -m app.services.report_service")
    parser.add_argument("--result", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    arguments = parser.parse_args()
    result = json.loads(arguments.result.read_text(encoding="utf-8"))
    if not isinstance(result, dict):
        raise ReportDataError("Le fichier de résultat doit contenir un objet JSON.")
    form = result.pop("form", {})
    form = form if isinstance(form, dict) else {}
    demo = {
        "institution_name": form.get("institution_name", "Université de démonstration"),
        "department": form.get("department", "Département Informatique"),
        "module_name": form.get("module_name", "Module de démonstration"),
        "academic_year": form.get("academic_year", "2026-2027"),
        "field": form.get("field", "it"),
    }
    preview = SimpleNamespace(
        id=UUID("00000000-0000-0000-0000-000000000001"),
        **demo,
    )
    context = build_report_context(preview, result)
    arguments.out.write_bytes(generate_report_pdf(context))
    print(f"Rapport généré : {arguments.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(_preview())
