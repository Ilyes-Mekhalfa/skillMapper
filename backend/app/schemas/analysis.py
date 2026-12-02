"""Request and response schemas for syllabus analyses."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

FieldName = Literal["it"]
AnalysisHistoryStatus = Literal["queued", "processing", "done", "failed"]


class AnalysisForm(BaseModel):
    model_config = ConfigDict(extra="forbid")

    department: str = Field(min_length=2, max_length=200)
    module_name: str = Field(min_length=2, max_length=200)
    academic_year: str = Field(examples=["2026-2027"])
    field: FieldName = "it"

    @field_validator(
        "department",
        "module_name",
        mode="before",
    )
    @classmethod
    def trim_required_text(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("department", "module_name")
    @classmethod
    def reject_blank_text(cls, value: str) -> str:
        if not value:
            raise ValueError("Ce champ ne peut pas être vide.")
        return value

    @field_validator("academic_year")
    @classmethod
    def validate_academic_year(cls, value: str) -> str:
        if len(value) != 9 or value[4] != "-":
            raise ValueError("L’année académique doit être au format YYYY-YYYY.")
        first_text, second_text = value.split("-", 1)
        if not (first_text.isdigit() and second_text.isdigit()):
            raise ValueError("L’année académique doit être au format YYYY-YYYY.")
        first = int(first_text)
        second = int(second_text)
        if second != first + 1:
            raise ValueError("La deuxième année doit suivre immédiatement la première.")
        return value


class AnalysisCreatedOut(BaseModel):
    id: UUID
    status: Literal["queued"]


class AnalysisErrorOut(BaseModel):
    code: str
    message: str


class AnalysisStatusOut(BaseModel):
    id: UUID
    status: Literal["queued", "processing", "done", "failed"]
    progress: int = Field(ge=0, le=100)
    current_step: str | None
    error: AnalysisErrorOut | None = None
    institution_name: str
    department: str
    module_name: str
    academic_year: str
    field: FieldName
    original_filename: str
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None


class AnalysisHistorySummary(BaseModel):
    """Coverage summary exposed in the user's paged history."""

    gap_rate: float = Field(ge=0, le=1, examples=[0.41])
    coverage_rate: float = Field(ge=0, le=1, examples=[0.59])


class AnalysisHistoryCategory(BaseModel):
    """Category coverage exposed in the user's paged history."""

    category: str = Field(examples=["Web"])
    coverage: float = Field(ge=0, le=1, examples=[0.45])


class AnalysisHistoryItem(BaseModel):
    """Safe, compact metadata for one analysis in history."""

    id: UUID
    module_name: str
    department: str
    academic_year: str
    field: FieldName
    status: AnalysisHistoryStatus
    created_at: datetime
    finished_at: datetime | None
    summary: AnalysisHistorySummary | None = None
    by_category: list[AnalysisHistoryCategory] = Field(default_factory=list)


class AnalysisHistoryPage(BaseModel):
    """One page of analyses owned by the authenticated user."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "items": [
                        {
                            "id": "59d5e0e6-927f-4efb-9700-ed678cb28f9d",
                            "module_name": "Bases de données",
                            "department": "Informatique",
                            "academic_year": "2026-2027",
                            "field": "it",
                            "status": "done",
                            "created_at": "2026-12-01T10:00:00Z",
                            "finished_at": "2026-12-01T10:00:45Z",
                            "summary": {"gap_rate": 0.41, "coverage_rate": 0.59},
                            "by_category": [{"category": "Web", "coverage": 0.45}],
                        }
                    ],
                    "page": 1,
                    "page_size": 10,
                    "total": 23,
                }
            ]
        }
    )

    items: list[AnalysisHistoryItem]
    page: int = Field(ge=1, examples=[1])
    page_size: int = Field(ge=1, le=50, examples=[10])
    total: int = Field(ge=0, examples=[23])
