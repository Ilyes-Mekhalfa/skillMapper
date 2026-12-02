"""Typed, serializable schema for a syllabus-to-market analysis result."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_serializer, field_validator

Severity = Literal["critique", "important", "souhaitable"]
GapScope = Literal["all", "categories_touched"]


class AnalysisMarketData(BaseModel):
    """Provenance summary for the advertisements used in one analysis."""

    model_config = ConfigDict(extra="forbid")

    sources: dict[str, int] = Field(examples=[{"synthetic_seed": 92}])
    synthetic_ads: int = Field(ge=0, examples=[92])
    date_range: list[date] = Field(examples=[["2026-09-01", "2026-11-19"]])


class AnalysisMeta(BaseModel):
    """Analysis identity, market provenance, and selected comparison scope."""

    model_config = ConfigDict(extra="forbid")

    field: str = Field(examples=["it"])
    institution_name: str | None = Field(default=None, examples=["ESI-SBA"])
    module_name: str | None = Field(default=None, examples=["Bases de données"])
    ads_count: int = Field(ge=0, examples=[92])
    taxonomy_version: str = Field(examples=["1.0"])
    generated_at: datetime = Field(examples=["2026-11-28T10:00:00Z"])
    synthetic_data: bool = Field(examples=[True])
    market_data: AnalysisMarketData
    gap_scope: GapScope
    scope_categories: list[str] = Field(examples=[["Bases de données"]])
    scope_fallback: bool = Field(examples=[False])

    @field_validator("generated_at")
    @classmethod
    def require_utc_timestamp(cls, value: datetime) -> datetime:
        offset = value.utcoffset()
        if value.tzinfo is None or offset is None or offset.total_seconds() != 0:
            raise ValueError("generated_at must be a UTC timestamp.")
        return value


class AnalysisSummary(BaseModel):
    """Global weighted coverage summary."""

    model_config = ConfigDict(extra="forbid")

    gap_rate: float = Field(ge=0, le=1, examples=[0.41])
    coverage_rate: float = Field(ge=0, le=1, examples=[0.59])
    syllabus_skills_count: int = Field(ge=0, examples=[18])
    top_n: int = Field(ge=1, examples=[30])

    @field_serializer("gap_rate", "coverage_rate")
    def round_rates(self, value: float) -> float:
        return round(value, 4)


class DemandSkill(BaseModel):
    """A covered skill and its market prevalence."""

    model_config = ConfigDict(extra="forbid")

    skill: str = Field(examples=["SQL"])
    category: str = Field(examples=["Bases de données"])
    demand: float = Field(ge=0, le=1, examples=[0.71])

    @field_serializer("demand")
    def round_demand(self, value: float) -> float:
        return round(value, 4)


class MissingSkill(DemandSkill):
    """A demanded skill absent from the syllabus."""

    severity: Severity


class OutdatedSkill(DemandSkill):
    """A technology skill with low demand in this dataset."""


class CategoryCoverage(BaseModel):
    """Weighted syllabus coverage for one market category."""

    model_config = ConfigDict(extra="forbid")

    category: str = Field(examples=["Web (front/back)"])
    coverage: float = Field(ge=0, le=1, examples=[0.45])
    weight: float = Field(ge=0, le=1, examples=[0.30])

    @field_serializer("coverage", "weight")
    def round_rates(self, value: float) -> float:
        return round(value, 4)


class SyllabusSkill(BaseModel):
    """One extracted syllabus skill with its evidence and matching methods."""

    model_config = ConfigDict(extra="forbid")

    skill: str = Field(examples=["SQL"])
    category: str = Field(examples=["Bases de données"])
    count: int = Field(ge=1, examples=[6])
    match_types: list[str] = Field(examples=[["exact"]])
    evidence: list[str] = Field(examples=[["Le langage SQL est étudié."]])


class AnalysisResultSchema(BaseModel):
    """Complete analysis result schema consumed by later API and report phases."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [
                {
                    "meta": {
                        "field": "it",
                        "institution_name": "ESI-SBA",
                        "module_name": "Bases de données",
                        "ads_count": 92,
                        "taxonomy_version": "1.0",
                        "generated_at": "2026-11-28T10:00:00Z",
                        "synthetic_data": True,
                        "market_data": {
                            "sources": {"synthetic_seed": 92},
                            "synthetic_ads": 92,
                            "date_range": ["2026-09-01", "2026-11-19"],
                        },
                        "gap_scope": "categories_touched",
                        "scope_categories": ["Bases de données"],
                        "scope_fallback": False,
                    },
                    "summary": {
                        "gap_rate": 0.41,
                        "coverage_rate": 0.59,
                        "syllabus_skills_count": 18,
                        "top_n": 30,
                    },
                    "covered": [{"skill": "SQL", "category": "Bases de données", "demand": 0.71}],
                    "missing": [
                        {
                            "skill": "Docker",
                            "category": "DevOps & Cloud",
                            "demand": 0.62,
                            "severity": "critique",
                        }
                    ],
                    "outdated": [
                        {"skill": "Pascal", "category": "Langages de programmation", "demand": 0.02}
                    ],
                    "by_category": [
                        {"category": "Web (front/back)", "coverage": 0.45, "weight": 0.30}
                    ],
                    "recommendations": ["Intégrer Docker au module."],
                    "syllabus_skills": [
                        {
                            "skill": "SQL",
                            "category": "Bases de données",
                            "count": 6,
                            "match_types": ["exact"],
                            "evidence": ["Le langage SQL est étudié."],
                        }
                    ],
                }
            ]
        },
    )

    meta: AnalysisMeta
    summary: AnalysisSummary
    covered: list[DemandSkill]
    missing: list[MissingSkill]
    outdated: list[OutdatedSkill]
    by_category: list[CategoryCoverage]
    recommendations: list[str]
    syllabus_skills: list[SyllabusSkill]
