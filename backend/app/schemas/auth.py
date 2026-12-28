"""Authentication schemas."""

from __future__ import annotations

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    usn: str = Field(..., min_length=1, max_length=50)
    password: str = Field(..., min_length=1, max_length=128)


class MessageResponse(BaseModel):
    message: str


class AuthMeResponse(BaseModel):
    student_id: int
    usn: str
    name: str


class CsrfTokenResponse(BaseModel):
    csrf_token: str
    header_name: str
