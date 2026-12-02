"""Authentication request and response schemas."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class LoginRequest(BaseModel):
    """Credentials submitted to the login endpoint."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [{"email": "admin@example.com", "password": "correct-horse-battery"}]
        },
    )

    email: EmailStr = Field(max_length=320)
    password: str = Field(min_length=1, max_length=1024)


class UserRead(BaseModel):
    """Safe public representation of an authenticated user."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: EmailStr
    full_name: str
    institution_name: str = Field(examples=["ESI-SBA"])
    is_active: bool
    created_at: datetime


class TokenResponse(BaseModel):
    """Access token and user details returned after authentication."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "access_token": "eyJ...signature",
                    "token_type": "bearer",
                    "expires_in": 900,
                    "user": {
                        "id": "59d5e0e6-927f-4efb-9700-ed678cb28f9d",
                        "email": "admin@example.com",
                        "full_name": "SkillMapper Admin",
                        "institution_name": "ESI-SBA",
                        "is_active": True,
                        "created_at": "2026-01-01T00:00:00Z",
                    },
                }
            ]
        }
    )

    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int
    user: UserRead
