"""Initial database schema for Student Academic Assistant.

Revision ID: 20260328_0001
Revises: None
Create Date: 2026-03-28
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import pgvector.sqlalchemy
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "20260328_0001"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Enable pgvector extension (idempotent) for embedding storage.
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    op.create_table(
        "branches",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("code", sa.String(length=50), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_branches")),
        sa.UniqueConstraint("code", name=op.f("uq_branches_code")),
    )

    op.create_table(
        "academic_years",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("start_year", sa.Integer(), nullable=False),
        sa.Column("end_year", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_academic_years")),
        sa.UniqueConstraint(
            "start_year",
            "end_year",
            name="uq_academic_years_start_end_year",
        ),
    )

    op.create_table(
        "admins",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("username", sa.String(length=100), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_admins")),
        sa.UniqueConstraint("username", name=op.f("uq_admins_username")),
    )

    op.create_table(
        "semesters",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("semester_number", sa.Integer(), nullable=False),
        sa.Column("academic_year_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["academic_year_id"],
            ["academic_years.id"],
            name=op.f("fk_semesters_academic_year_id_academic_years"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_semesters")),
        sa.UniqueConstraint(
            "semester_number",
            "academic_year_id",
            name="uq_semesters_number_academic_year",
        ),
    )
    op.create_index(op.f("ix_semesters_academic_year_id"), "semesters", ["academic_year_id"], unique=False)

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("admin_id", sa.Integer(), nullable=False),
        sa.Column("action", sa.String(length=255), nullable=False),
        sa.Column("entity_type", sa.String(length=100), nullable=False),
        sa.Column("entity_id", sa.Integer(), nullable=True),
        sa.Column("timestamp", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["admin_id"],
            ["admins.id"],
            name=op.f("fk_audit_logs_admin_id_admins"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_audit_logs")),
    )
    op.create_index(op.f("ix_audit_logs_admin_id"), "audit_logs", ["admin_id"], unique=False)

    op.create_table(
        "students",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("usn", sa.String(length=50), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("serial_number", sa.String(length=100), nullable=True),
        sa.Column("branch_id", sa.Integer(), nullable=False),
        sa.Column("semester_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["branch_id"],
            ["branches.id"],
            name=op.f("fk_students_branch_id_branches"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["semester_id"],
            ["semesters.id"],
            name=op.f("fk_students_semester_id_semesters"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_students")),
        sa.UniqueConstraint("usn", name=op.f("uq_students_usn")),
    )
    op.create_index(op.f("ix_students_branch_id"), "students", ["branch_id"], unique=False)
    op.create_index(op.f("ix_students_semester_id"), "students", ["semester_id"], unique=False)

    op.create_table(
        "subjects",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("subject_code", sa.String(length=50), nullable=False),
        sa.Column("subject_name", sa.String(length=255), nullable=False),
        sa.Column("semester_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["semester_id"],
            ["semesters.id"],
            name=op.f("fk_subjects_semester_id_semesters"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_subjects")),
        sa.UniqueConstraint("subject_code", name=op.f("uq_subjects_subject_code")),
    )
    op.create_index(op.f("ix_subjects_semester_id"), "subjects", ["semester_id"], unique=False)

    op.create_table(
        "assignments",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("subject_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("deadline", sa.DateTime(timezone=True), nullable=False),
        sa.Column("announced_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["subject_id"],
            ["subjects.id"],
            name=op.f("fk_assignments_subject_id_subjects"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_assignments")),
    )
    op.create_index(op.f("ix_assignments_subject_id"), "assignments", ["subject_id"], unique=False)

    op.create_table(
        "conversations",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("student_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["student_id"],
            ["students.id"],
            name=op.f("fk_conversations_student_id_students"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_conversations")),
    )
    op.create_index(op.f("ix_conversations_student_id"), "conversations", ["student_id"], unique=False)

    op.create_table(
        "memories",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("student_id", sa.Integer(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["student_id"],
            ["students.id"],
            name=op.f("fk_memories_student_id_students"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_memories")),
    )
    op.create_index(op.f("ix_memories_student_id"), "memories", ["student_id"], unique=False)

    op.create_table(
        "password_reset_requests",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("student_id", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("requested_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("resolved_by", sa.Integer(), nullable=True),
        sa.CheckConstraint(
            "status IN ('pending', 'completed', 'rejected')",
            name=op.f("ck_password_reset_requests_status_allowed"),
        ),
        sa.ForeignKeyConstraint(
            ["resolved_by"],
            ["admins.id"],
            name=op.f("fk_password_reset_requests_resolved_by_admins"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["student_id"],
            ["students.id"],
            name=op.f("fk_password_reset_requests_student_id_students"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_password_reset_requests")),
    )
    op.create_index(op.f("ix_password_reset_requests_resolved_by"), "password_reset_requests", ["resolved_by"], unique=False)
    op.create_index(op.f("ix_password_reset_requests_student_id"), "password_reset_requests", ["student_id"], unique=False)

    op.create_table(
        "student_subjects",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("student_id", sa.Integer(), nullable=False),
        sa.Column("subject_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["student_id"],
            ["students.id"],
            name=op.f("fk_student_subjects_student_id_students"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["subject_id"],
            ["subjects.id"],
            name=op.f("fk_student_subjects_subject_id_subjects"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_student_subjects")),
        sa.UniqueConstraint(
            "student_id",
            "subject_id",
            name="uq_student_subjects_student_subject",
        ),
    )
    op.create_index(op.f("ix_student_subjects_student_id"), "student_subjects", ["student_id"], unique=False)
    op.create_index(op.f("ix_student_subjects_subject_id"), "student_subjects", ["subject_id"], unique=False)

    op.create_table(
        "syllabus_documents",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("subject_id", sa.Integer(), nullable=False),
        sa.Column("academic_year_id", sa.Integer(), nullable=False),
        sa.Column("version", sa.String(length=100), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["academic_year_id"],
            ["academic_years.id"],
            name=op.f("fk_syllabus_documents_academic_year_id_academic_years"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["subject_id"],
            ["subjects.id"],
            name=op.f("fk_syllabus_documents_subject_id_subjects"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_syllabus_documents")),
        sa.UniqueConstraint(
            "subject_id",
            "academic_year_id",
            "version",
            name="uq_syllabus_documents_subject_year_version",
        ),
    )
    op.create_index(op.f("ix_syllabus_documents_academic_year_id"), "syllabus_documents", ["academic_year_id"], unique=False)
    op.create_index(op.f("ix_syllabus_documents_subject_id"), "syllabus_documents", ["subject_id"], unique=False)

    op.create_table(
        "user_credentials",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("student_id", sa.Integer(), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("account_status", sa.String(length=50), nullable=False),
        sa.ForeignKeyConstraint(
            ["student_id"],
            ["students.id"],
            name=op.f("fk_user_credentials_student_id_students"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_user_credentials")),
        sa.UniqueConstraint("student_id", name=op.f("uq_user_credentials_student_id")),
    )

    op.create_table(
        "attendance",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("student_subject_id", sa.Integer(), nullable=False),
        sa.Column("attended_classes", sa.Integer(), nullable=False),
        sa.Column("total_classes", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["student_subject_id"],
            ["student_subjects.id"],
            name=op.f("fk_attendance_student_subject_id_student_subjects"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_attendance")),
        sa.UniqueConstraint("student_subject_id", name=op.f("uq_attendance_student_subject_id")),
    )

    op.create_table(
        "document_chunks",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("syllabus_document_id", sa.Integer(), nullable=False),
        sa.Column("subject_id", sa.Integer(), nullable=False),
        sa.Column("academic_year_id", sa.Integer(), nullable=False),
        sa.Column("chunk_content", sa.Text(), nullable=False),
        sa.Column("embedding", pgvector.sqlalchemy.Vector(384), nullable=False),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.ForeignKeyConstraint(
            ["academic_year_id"],
            ["academic_years.id"],
            name=op.f("fk_document_chunks_academic_year_id_academic_years"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["subject_id"],
            ["subjects.id"],
            name=op.f("fk_document_chunks_subject_id_subjects"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["syllabus_document_id"],
            ["syllabus_documents.id"],
            name=op.f("fk_document_chunks_syllabus_document_id_syllabus_documents"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_document_chunks")),
    )
    op.create_index(op.f("ix_document_chunks_academic_year_id"), "document_chunks", ["academic_year_id"], unique=False)
    op.create_index(op.f("ix_document_chunks_subject_id"), "document_chunks", ["subject_id"], unique=False)
    op.create_index(op.f("ix_document_chunks_syllabus_document_id"), "document_chunks", ["syllabus_document_id"], unique=False)

    op.create_table(
        "messages",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("conversation_id", sa.Integer(), nullable=False),
        sa.Column("role", sa.String(length=50), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["conversation_id"],
            ["conversations.id"],
            name=op.f("fk_messages_conversation_id_conversations"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_messages")),
    )
    op.create_index(op.f("ix_messages_conversation_id"), "messages", ["conversation_id"], unique=False)

    op.create_table(
        "student_assignments",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("assignment_id", sa.Integer(), nullable=False),
        sa.Column("student_id", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "status IN ('upcoming', 'completed', 'missed')",
            name=op.f("ck_student_assignments_status_allowed"),
        ),
        sa.ForeignKeyConstraint(
            ["assignment_id"],
            ["assignments.id"],
            name=op.f("fk_student_assignments_assignment_id_assignments"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["student_id"],
            ["students.id"],
            name=op.f("fk_student_assignments_student_id_students"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_student_assignments")),
        sa.UniqueConstraint(
            "assignment_id",
            "student_id",
            name="uq_student_assignments_assignment_student",
        ),
    )
    op.create_index(op.f("ix_student_assignments_assignment_id"), "student_assignments", ["assignment_id"], unique=False)
    op.create_index(op.f("ix_student_assignments_student_id"), "student_assignments", ["student_id"], unique=False)


def downgrade() -> None:
    # Drop tables in reverse dependency order.
    op.drop_index(op.f("ix_student_assignments_student_id"), table_name="student_assignments")
    op.drop_index(op.f("ix_student_assignments_assignment_id"), table_name="student_assignments")
    op.drop_table("student_assignments")

    op.drop_index(op.f("ix_messages_conversation_id"), table_name="messages")
    op.drop_table("messages")

    op.drop_index(op.f("ix_document_chunks_syllabus_document_id"), table_name="document_chunks")
    op.drop_index(op.f("ix_document_chunks_subject_id"), table_name="document_chunks")
    op.drop_index(op.f("ix_document_chunks_academic_year_id"), table_name="document_chunks")
    op.drop_table("document_chunks")

    op.drop_table("attendance")

    op.drop_table("user_credentials")

    op.drop_index(op.f("ix_syllabus_documents_subject_id"), table_name="syllabus_documents")
    op.drop_index(op.f("ix_syllabus_documents_academic_year_id"), table_name="syllabus_documents")
    op.drop_table("syllabus_documents")

    op.drop_index(op.f("ix_student_subjects_subject_id"), table_name="student_subjects")
    op.drop_index(op.f("ix_student_subjects_student_id"), table_name="student_subjects")
    op.drop_table("student_subjects")

    op.drop_index(op.f("ix_password_reset_requests_student_id"), table_name="password_reset_requests")
    op.drop_index(op.f("ix_password_reset_requests_resolved_by"), table_name="password_reset_requests")
    op.drop_table("password_reset_requests")

    op.drop_index(op.f("ix_memories_student_id"), table_name="memories")
    op.drop_table("memories")

    op.drop_index(op.f("ix_conversations_student_id"), table_name="conversations")
    op.drop_table("conversations")

    op.drop_index(op.f("ix_assignments_subject_id"), table_name="assignments")
    op.drop_table("assignments")

    op.drop_index(op.f("ix_subjects_semester_id"), table_name="subjects")
    op.drop_table("subjects")

    op.drop_index(op.f("ix_students_semester_id"), table_name="students")
    op.drop_index(op.f("ix_students_branch_id"), table_name="students")
    op.drop_table("students")

    op.drop_index(op.f("ix_audit_logs_admin_id"), table_name="audit_logs")
    op.drop_table("audit_logs")

    op.drop_index(op.f("ix_semesters_academic_year_id"), table_name="semesters")
    op.drop_table("semesters")

    op.drop_table("admins")
    op.drop_table("academic_years")
    op.drop_table("branches")

    # Optional for local dev: remove extension if no dependent objects remain.
    op.execute("DROP EXTENSION IF EXISTS vector")
