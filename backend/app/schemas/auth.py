"""Authentication schemas."""

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator

from app.auth.security import validate_password_strength


class LoginRequest(BaseModel):
    usn: str = Field(..., min_length=1, max_length=50)
    password: str = Field(..., min_length=1, max_length=128)


class PasswordResetRequestCreate(BaseModel):
    usn: str = Field(..., min_length=1, max_length=50)
    new_password: str = Field(..., min_length=12, max_length=128)

    @field_validator("usn")
    @classmethod
    def clean_usn(cls, value: str) -> str:
        cleaned = value.strip().upper()
        if not cleaned:
            raise ValueError("USN is required.")
        if len(cleaned) > 50:
            raise ValueError("USN must be at most 50 characters.")
        return cleaned

    @field_validator("new_password")
    @classmethod
    def clean_password(cls, value: str) -> str:
        return validate_password_strength(value)


class MessageResponse(BaseModel):
    message: str


class AuthMeResponse(BaseModel):
    student_id: int
    usn: str
    name: str


class CsrfTokenResponse(BaseModel):
    csrf_token: str
    header_name: str
