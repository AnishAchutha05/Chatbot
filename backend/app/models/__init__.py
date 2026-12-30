"""SQLAlchemy model registry.

Import all models here so Alembic and metadata discovery see every table.
"""

from app.models.academic import AcademicYear, Branch, Semester, StudentSubject, Subject
from app.models.admin import Admin, AuditLog
from app.models.assignments import Assignment, StudentAssignment
from app.models.attendance import AttendanceRecord
from app.models.chat import Conversation, Memory, Message
from app.models.password_reset import PasswordResetRequest
from app.models.refresh_token import RefreshToken
from app.models.students import Student, UserCredential
from app.models.syllabus import DocumentChunk, SyllabusDocument

__all__ = [
    "AcademicYear",
    "Admin",
    "Assignment",
    "AttendanceRecord",
    "AuditLog",
    "Branch",
    "Conversation",
    "DocumentChunk",
    "Memory",
    "Message",
    "PasswordResetRequest",
    "RefreshToken",
    "Semester",
    "Student",
    "StudentAssignment",
    "StudentSubject",
    "Subject",
    "SyllabusDocument",
    "UserCredential",
]
