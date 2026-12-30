#!/usr/bin/env python3
"""Controlled CSV import utility for academic data.

This is a standalone script. It does not modify the application schema, frontend,
credentials, student semester assignments, or existing records unless an explicit
documented update is requested with --update-existing.

Dry-run is the default. Nothing is written unless --apply is supplied.
"""

from __future__ import annotations

import argparse
import asyncio
import csv
import os
import re
import sys
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

try:
    import asyncpg
except ImportError as exc:  # pragma: no cover - dependency error path
    raise SystemExit(
        "Missing dependency 'asyncpg'. Run this script with backend/.venv/bin/python."
    ) from exc

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - optional convenience fallback
    load_dotenv = None

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA_DIR = Path(__file__).resolve().parent
DEFAULT_ENV_FILE = REPO_ROOT / ".env"
UTC = timezone.utc

EXPECTED_HEADERS: dict[str, list[str]] = {
    "subjects.csv": ["subject_code", "subject_name", "semester_number", "academic_year"],
    "enrollments.csv": ["student_usn", "subject_code"],
    "attendance.csv": [
        "student_usn",
        "subject_code",
        "attended_classes",
        "total_classes",
        "as_of_date",
    ],
    "assignments.csv": ["subject_code", "title", "description", "deadline"],
    "assignment_status.csv": [
        "student_usn",
        "subject_code",
        "assignment_title",
        "status",
        "submitted_at",
    ],
}

ALLOWED_ASSIGNMENT_STATUSES = ("upcoming", "completed", "missed")
ISO_DATE_RE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")
ACADEMIC_YEAR_RE = re.compile(r"^([0-9]{4})-([0-9]{4})$")
NON_NEGATIVE_INT_RE = re.compile(r"^[0-9]+$")
PLACEHOLDER_DATE_RE = re.compile(r"\b2099-[0-9]{2}-[0-9]{2}\b")


@dataclass
class IssueLog:
    errors: list[tuple[str, int | None, str]] = field(default_factory=list)
    warnings: list[tuple[str, int | None, str]] = field(default_factory=list)

    def error(self, filename: str, line: int | None, message: str) -> None:
        self.errors.append((filename, line, message))

    def warning(self, filename: str, line: int | None, message: str) -> None:
        self.warnings.append((filename, line, message))

    @property
    def has_errors(self) -> bool:
        return bool(self.errors)

    @staticmethod
    def _format(level: str, filename: str, line: int | None, message: str) -> str:
        location = f"{filename}:{line}" if line is not None else filename
        return f"{location}: {level}: {message}"

    def print_errors(self, stream=sys.stdout) -> None:
        for filename, line, message in self.errors:
            print(self._format("ERROR", filename, line, message), file=stream)

    def print_warnings(self, stream=sys.stdout) -> None:
        for filename, line, message in self.warnings:
            print(self._format("WARNING", filename, line, message), file=stream)


@dataclass(frozen=True)
class SubjectRow:
    line: int
    code: str
    name: str
    semester_number: int
    year_start: int
    year_end: int


@dataclass(frozen=True)
class EnrollmentRow:
    line: int
    usn: str
    subject_code: str


@dataclass(frozen=True)
class AttendanceRow:
    line: int
    usn: str
    subject_code: str
    attended: int
    total: int
    as_of_date: date


@dataclass(frozen=True)
class AssignmentRow:
    line: int
    subject_code: str
    title: str
    description: str | None
    deadline: datetime


@dataclass(frozen=True)
class AssignmentStatusRow:
    line: int
    usn: str
    subject_code: str
    assignment_title: str
    status: str
    submitted_at: datetime | None


@dataclass
class ParsedFiles:
    subjects: list[SubjectRow]
    enrollments: list[EnrollmentRow]
    attendance: list[AttendanceRow]
    assignments: list[AssignmentRow]
    assignment_status: list[AssignmentStatusRow]


@dataclass(frozen=True)
class SemesterRec:
    id: int
    number: int
    year_id: int
    year_start: int
    year_end: int


@dataclass(frozen=True)
class SubjectRec:
    id: int
    code: str
    name: str
    semester_id: int
    semester_number: int
    year_start: int
    year_end: int
    enrollment_refs: int
    assignment_refs: int
    syllabus_refs: int

    @property
    def reference_count(self) -> int:
        return self.enrollment_refs + self.assignment_refs + self.syllabus_refs


@dataclass(frozen=True)
class StudentRec:
    id: int
    usn: str
    semester_id: int


@dataclass(frozen=True)
class EnrollmentRec:
    id: int
    student_id: int
    subject_id: int
    subject_code: str


@dataclass(frozen=True)
class AttendanceRec:
    id: int
    student_subject_id: int
    attended: int
    total: int


@dataclass(frozen=True)
class AssignmentRec:
    id: int
    subject_id: int
    subject_code: str
    title: str
    description: str | None
    deadline: datetime
    announced_at: datetime


@dataclass(frozen=True)
class StudentAssignmentRec:
    id: int
    assignment_id: int
    student_id: int
    status: str
    submitted_at: datetime | None


@dataclass
class Snapshot:
    semesters_by_id: dict[int, SemesterRec] = field(default_factory=dict)
    semesters_by_key: dict[tuple[int, int, int], SemesterRec] = field(default_factory=dict)
    subjects_by_code: dict[str, list[SubjectRec]] = field(default_factory=dict)
    subjects_by_id: dict[int, SubjectRec] = field(default_factory=dict)
    students_by_id: dict[int, StudentRec] = field(default_factory=dict)
    students_by_usn: dict[str, list[StudentRec]] = field(default_factory=dict)
    enrollments: list[EnrollmentRec] = field(default_factory=list)
    enrollments_by_key: dict[tuple[int, str], EnrollmentRec] = field(default_factory=dict)
    attendance_by_ssid: dict[int, AttendanceRec] = field(default_factory=dict)
    assignments: list[AssignmentRec] = field(default_factory=list)
    assignments_by_key: dict[tuple[str, str], list[AssignmentRec]] = field(default_factory=dict)
    student_assignments_by_key: dict[tuple[int, int], StudentAssignmentRec] = field(
        default_factory=dict
    )


@dataclass
class SubjectState:
    code: str
    name: str
    semester_id: int
    semester_number: int
    year_start: int
    year_end: int
    existing_id: int | None
    action: str = "none"
    source: str | None = None
    line: int | None = None
    original_name: str | None = None
    original_semester_id: int | None = None
    original_semester_number: int | None = None


@dataclass
class EnrollmentState:
    student_id: int
    student_usn: str
    subject_code: str
    existing_id: int | None
    action: str = "none"
    source: str | None = None
    line: int | None = None


@dataclass
class AttendanceState:
    student_id: int
    student_usn: str
    subject_code: str
    enrollment: EnrollmentState
    existing_id: int | None
    student_subject_id: int | None
    attended: int
    total: int
    as_of_date: date
    action: str = "none"
    source: str | None = None
    line: int | None = None
    original_attended: int | None = None
    original_total: int | None = None


@dataclass
class AssignmentState:
    subject_code: str
    title: str
    description: str | None
    deadline: datetime
    existing_id: int | None
    action: str = "none"
    source: str | None = None
    line: int | None = None
    original_description: str | None = None
    original_deadline: datetime | None = None
    existing_subject_id: int | None = None


@dataclass
class PendingStudentAssignment:
    subject_code: str
    assignment_title: str
    student_id: int
    student_usn: str
    status: str = "upcoming"
    submitted_at: datetime | None = None


@dataclass
class StudentAssignmentUpdate:
    id: int
    subject_code: str
    assignment_title: str
    student_id: int
    student_usn: str
    old_status: str
    old_submitted_at: datetime | None
    status: str
    submitted_at: datetime | None
    source: str
    line: int


@dataclass
class ImportPlan:
    snapshot: Snapshot
    subject_states: dict[str, SubjectState]
    enrollment_states: dict[tuple[int, str], EnrollmentState]
    assignment_states: dict[tuple[str, str], AssignmentState]
    subject_changes: list[SubjectState]
    enrollment_changes: list[EnrollmentState]
    attendance_changes: list[AttendanceState]
    assignment_changes: list[AssignmentState]
    pending_student_assignments: dict[tuple[str, str, int], PendingStudentAssignment]
    student_assignment_updates: dict[int, StudentAssignmentUpdate]
    counts: dict[str, dict[str, int]]
    actions: list[str]


def normalize_usn(value: str) -> str:
    return value.strip().upper()


def normalize_subject_code(value: str) -> str:
    return value.strip().upper()


def normalize_deadline(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def format_dt(value: datetime | None) -> str:
    if value is None:
        return "blank"
    return normalize_deadline(value).isoformat().replace("+00:00", "Z")


def parse_required_text(
    raw: str,
    *,
    filename: str,
    line: int,
    field_name: str,
    max_length: int,
    issues: IssueLog,
    transform: Any | None = None,
) -> str | None:
    value = raw.strip()
    if not value:
        issues.error(filename, line, f"{field_name} is required.")
        return None
    if len(value) > max_length:
        issues.error(
            filename, line, f"{field_name} must be at most {max_length} characters."
        )
        return None
    if transform is not None:
        value = transform(value)
        if not value:
            issues.error(filename, line, f"{field_name} is required.")
            return None
    return value


def parse_optional_text(
    raw: str,
    *,
    filename: str,
    line: int,
    field_name: str,
    max_length: int,
    issues: IssueLog,
) -> str | None:
    value = raw.strip()
    if not value:
        return None
    if len(value) > max_length:
        issues.error(
            filename, line, f"{field_name} must be at most {max_length} characters."
        )
        return None
    return value


def parse_iso_datetime(
    raw: str,
    *,
    filename: str,
    line: int,
    field_name: str,
    issues: IssueLog,
) -> datetime | None:
    value = raw.strip()
    if not value:
        issues.error(filename, line, f"{field_name} is required.")
        return None
    candidate = value[:-1] + "+00:00" if value.endswith(("Z", "z")) else value
    try:
        parsed = datetime.fromisoformat(candidate)
    except ValueError:
        issues.error(
            filename,
            line,
            f"{field_name} must be a valid ISO-8601 date-time, got {value!r}.",
        )
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        issues.error(
            filename,
            line,
            f"{field_name} must include an explicit timezone or UTC 'Z': {value!r}.",
        )
        return None
    return parsed.astimezone(UTC)


def parse_optional_iso_datetime(
    raw: str,
    *,
    filename: str,
    line: int,
    field_name: str,
    issues: IssueLog,
) -> datetime | None:
    if not raw.strip():
        return None
    return parse_iso_datetime(
        raw, filename=filename, line=line, field_name=field_name, issues=issues
    )


def is_placeholder_row(row: list[str]) -> bool:
    for cell in row:
        value = cell.strip().upper()
        if not value:
            continue
        if (
            value.startswith("EXAMPLE")
            or "EXAMPLE_" in value
            or "DO_NOT_IMPORT" in value
            or "PLACEHOLDER" in value
            or "DELETE THIS EXAMPLE ROW" in value
            or PLACEHOLDER_DATE_RE.search(value)
        ):
            return True
    return False


def read_csv_rows(
    data_dir: Path, filename: str, issues: IssueLog
) -> list[tuple[int, dict[str, str]]]:
    path = data_dir / filename
    if not path.is_file():
        issues.error(filename, None, f"required CSV file not found: {path}")
        return []

    expected = EXPECTED_HEADERS[filename]
    rows: list[tuple[int, dict[str, str]]] = []
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.reader(handle, strict=True)
            try:
                header = next(reader)
            except StopIteration:
                issues.error(filename, 1, f"empty file; expected header: {','.join(expected)}")
                return []
            except csv.Error as exc:
                issues.error(filename, 1, f"CSV parse error: {exc}")
                return []

            if header != expected:
                issues.error(
                    filename,
                    1,
                    "invalid header. "
                    f"Expected {expected!r}, found {header!r}. "
                    f"Required header line: {','.join(expected)}",
                )
                return []

            while True:
                try:
                    raw_row = next(reader)
                except StopIteration:
                    break
                except csv.Error as exc:
                    issues.error(filename, reader.line_num, f"CSV parse error: {exc}")
                    break

                line_number = reader.line_num
                if not raw_row or all(cell.strip() == "" for cell in raw_row):
                    issues.error(filename, line_number, "blank rows are not allowed.")
                    continue
                if len(raw_row) != len(expected):
                    issues.error(
                        filename,
                        line_number,
                        f"expected {len(expected)} columns, found {len(raw_row)}.",
                    )
                    continue
                if is_placeholder_row(raw_row):
                    issues.error(
                        filename,
                        line_number,
                        "placeholder/example row rejected; delete the illustrative row before import.",
                    )
                    continue
                rows.append((line_number, dict(zip(expected, raw_row))))
    except (OSError, UnicodeDecodeError) as exc:
        issues.error(filename, None, f"could not read UTF-8 CSV file: {exc}")
        return []
    return rows


def parse_subjects(rows: list[tuple[int, dict[str, str]]], issues: IssueLog) -> list[SubjectRow]:
    filename = "subjects.csv"
    parsed: list[SubjectRow] = []
    for line, raw in rows:
        code = parse_required_text(
            raw["subject_code"],
            filename=filename,
            line=line,
            field_name="subject_code",
            max_length=50,
            issues=issues,
            transform=normalize_subject_code,
        )
        name = parse_required_text(
            raw["subject_name"],
            filename=filename,
            line=line,
            field_name="subject_name",
            max_length=255,
            issues=issues,
        )
        sem_text = raw["semester_number"].strip()
        semester_number: int | None = None
        if not sem_text:
            issues.error(filename, line, "semester_number is required.")
        elif not NON_NEGATIVE_INT_RE.fullmatch(sem_text) or int(sem_text) <= 0:
            issues.error(filename, line, "semester_number must be a positive integer.")
        else:
            semester_number = int(sem_text)

        year_text = raw["academic_year"].strip()
        year_start = year_end = None
        match = ACADEMIC_YEAR_RE.fullmatch(year_text)
        if not year_text:
            issues.error(filename, line, "academic_year is required.")
        elif not match:
            issues.error(
                filename, line, "academic_year must use format YYYY-YYYY (for example 2026-2027)."
            )
        else:
            year_start, year_end = int(match.group(1)), int(match.group(2))
            if year_start >= year_end:
                issues.error(filename, line, "academic_year start year must be before end year.")
                year_start = year_end = None

        if (
            code is not None
            and name is not None
            and semester_number is not None
            and year_start is not None
            and year_end is not None
        ):
            parsed.append(
                SubjectRow(line, code, name, semester_number, year_start, year_end)
            )
    return parsed


def parse_enrollments(
    rows: list[tuple[int, dict[str, str]]], issues: IssueLog
) -> list[EnrollmentRow]:
    filename = "enrollments.csv"
    parsed: list[EnrollmentRow] = []
    for line, raw in rows:
        usn = parse_required_text(
            raw["student_usn"],
            filename=filename,
            line=line,
            field_name="student_usn",
            max_length=50,
            issues=issues,
            transform=normalize_usn,
        )
        code = parse_required_text(
            raw["subject_code"],
            filename=filename,
            line=line,
            field_name="subject_code",
            max_length=50,
            issues=issues,
            transform=normalize_subject_code,
        )
        if usn is not None and code is not None:
            parsed.append(EnrollmentRow(line, usn, code))
    return parsed


def parse_attendance(
    rows: list[tuple[int, dict[str, str]]], issues: IssueLog
) -> list[AttendanceRow]:
    filename = "attendance.csv"
    parsed: list[AttendanceRow] = []
    for line, raw in rows:
        usn = parse_required_text(
            raw["student_usn"],
            filename=filename,
            line=line,
            field_name="student_usn",
            max_length=50,
            issues=issues,
            transform=normalize_usn,
        )
        code = parse_required_text(
            raw["subject_code"],
            filename=filename,
            line=line,
            field_name="subject_code",
            max_length=50,
            issues=issues,
            transform=normalize_subject_code,
        )
        attended: int | None = None
        total: int | None = None
        attended_text = raw["attended_classes"].strip()
        total_text = raw["total_classes"].strip()
        if not attended_text:
            issues.error(filename, line, "attended_classes is required.")
        elif not NON_NEGATIVE_INT_RE.fullmatch(attended_text):
            issues.error(filename, line, "attended_classes must be a non-negative integer.")
        else:
            attended = int(attended_text)
        if not total_text:
            issues.error(filename, line, "total_classes is required.")
        elif not NON_NEGATIVE_INT_RE.fullmatch(total_text):
            issues.error(filename, line, "total_classes must be a non-negative integer.")
        else:
            total = int(total_text)
        if attended is not None and total is not None and attended > total:
            issues.error(
                filename,
                line,
                f"attended_classes ({attended}) cannot exceed total_classes ({total}).",
            )
            attended = total = None

        as_of_text = raw["as_of_date"].strip()
        as_of: date | None = None
        if not as_of_text:
            issues.error(filename, line, "as_of_date is required.")
        elif not ISO_DATE_RE.fullmatch(as_of_text):
            issues.error(filename, line, "as_of_date must use format YYYY-MM-DD.")
        else:
            try:
                as_of = date.fromisoformat(as_of_text)
            except ValueError:
                issues.error(filename, line, "as_of_date must be a real calendar date.")

        if (
            usn is not None
            and code is not None
            and attended is not None
            and total is not None
            and as_of is not None
        ):
            parsed.append(AttendanceRow(line, usn, code, attended, total, as_of))
    return parsed


def parse_assignments(
    rows: list[tuple[int, dict[str, str]]], issues: IssueLog
) -> list[AssignmentRow]:
    filename = "assignments.csv"
    parsed: list[AssignmentRow] = []
    for line, raw in rows:
        code = parse_required_text(
            raw["subject_code"],
            filename=filename,
            line=line,
            field_name="subject_code",
            max_length=50,
            issues=issues,
            transform=normalize_subject_code,
        )
        title = parse_required_text(
            raw["title"],
            filename=filename,
            line=line,
            field_name="title",
            max_length=255,
            issues=issues,
        )
        description = parse_optional_text(
            raw["description"],
            filename=filename,
            line=line,
            field_name="description",
            max_length=5000,
            issues=issues,
        )
        has_description_error = len(raw["description"].strip()) > 5000
        deadline = parse_iso_datetime(
            raw["deadline"],
            filename=filename,
            line=line,
            field_name="deadline",
            issues=issues,
        )
        if (
            code is not None
            and title is not None
            and deadline is not None
            and not has_description_error
        ):
            parsed.append(AssignmentRow(line, code, title, description, deadline))
    return parsed


def parse_assignment_status(
    rows: list[tuple[int, dict[str, str]]], issues: IssueLog
) -> list[AssignmentStatusRow]:
    filename = "assignment_status.csv"
    parsed: list[AssignmentStatusRow] = []
    for line, raw in rows:
        usn = parse_required_text(
            raw["student_usn"],
            filename=filename,
            line=line,
            field_name="student_usn",
            max_length=50,
            issues=issues,
            transform=normalize_usn,
        )
        code = parse_required_text(
            raw["subject_code"],
            filename=filename,
            line=line,
            field_name="subject_code",
            max_length=50,
            issues=issues,
            transform=normalize_subject_code,
        )
        title = parse_required_text(
            raw["assignment_title"],
            filename=filename,
            line=line,
            field_name="assignment_title",
            max_length=255,
            issues=issues,
        )
        status = raw["status"].strip()
        if not status:
            issues.error(filename, line, "status is required.")
            status = ""
        elif status not in ALLOWED_ASSIGNMENT_STATUSES:
            issues.error(
                filename,
                line,
                "status must be exactly one of: upcoming, completed, missed.",
            )
            status = ""
        submitted_at = parse_optional_iso_datetime(
            raw["submitted_at"],
            filename=filename,
            line=line,
            field_name="submitted_at",
            issues=issues,
        )
        has_submitted_error = bool(raw["submitted_at"].strip()) and submitted_at is None
        if (
            usn is not None
            and code is not None
            and title is not None
            and status
            and not has_submitted_error
        ):
            parsed.append(
                AssignmentStatusRow(line, usn, code, title, status, submitted_at)
            )
    return parsed


def parse_all_files(data_dir: Path, issues: IssueLog) -> ParsedFiles:
    return ParsedFiles(
        subjects=parse_subjects(read_csv_rows(data_dir, "subjects.csv", issues), issues),
        enrollments=parse_enrollments(
            read_csv_rows(data_dir, "enrollments.csv", issues), issues
        ),
        attendance=parse_attendance(read_csv_rows(data_dir, "attendance.csv", issues), issues),
        assignments=parse_assignments(
            read_csv_rows(data_dir, "assignments.csv", issues), issues
        ),
        assignment_status=parse_assignment_status(
            read_csv_rows(data_dir, "assignment_status.csv", issues), issues
        ),
    )


async def load_snapshot(conn: asyncpg.Connection) -> Snapshot:
    snapshot = Snapshot()

    for row in await conn.fetch(
        """
        SELECT s.id, s.semester_number, s.academic_year_id,
               ay.start_year, ay.end_year
        FROM semesters s
        JOIN academic_years ay ON ay.id = s.academic_year_id
        ORDER BY ay.start_year, ay.end_year, s.semester_number, s.id
        """
    ):
        rec = SemesterRec(
            id=row["id"],
            number=row["semester_number"],
            year_id=row["academic_year_id"],
            year_start=row["start_year"],
            year_end=row["end_year"],
        )
        snapshot.semesters_by_id[rec.id] = rec
        snapshot.semesters_by_key[(rec.number, rec.year_start, rec.year_end)] = rec

    for row in await conn.fetch(
        """
        SELECT sub.id, sub.subject_code, sub.subject_name, sub.semester_id,
               sem.semester_number, ay.start_year, ay.end_year,
               (SELECT count(*) FROM student_subjects ss WHERE ss.subject_id = sub.id) AS enrollment_refs,
               (SELECT count(*) FROM assignments a WHERE a.subject_id = sub.id) AS assignment_refs,
               (SELECT count(*) FROM syllabus_documents sd WHERE sd.subject_id = sub.id) AS syllabus_refs
        FROM subjects sub
        JOIN semesters sem ON sem.id = sub.semester_id
        JOIN academic_years ay ON ay.id = sem.academic_year_id
        ORDER BY sub.id
        """
    ):
        rec = SubjectRec(
            id=row["id"],
            code=row["subject_code"],
            name=row["subject_name"],
            semester_id=row["semester_id"],
            semester_number=row["semester_number"],
            year_start=row["start_year"],
            year_end=row["end_year"],
            enrollment_refs=int(row["enrollment_refs"]),
            assignment_refs=int(row["assignment_refs"]),
            syllabus_refs=int(row["syllabus_refs"]),
        )
        snapshot.subjects_by_id[rec.id] = rec
        snapshot.subjects_by_code.setdefault(normalize_subject_code(rec.code), []).append(rec)

    for row in await conn.fetch(
        "SELECT id, usn, semester_id FROM students ORDER BY id"
    ):
        rec = StudentRec(id=row["id"], usn=row["usn"], semester_id=row["semester_id"])
        snapshot.students_by_id[rec.id] = rec
        snapshot.students_by_usn.setdefault(normalize_usn(rec.usn), []).append(rec)

    for row in await conn.fetch(
        """
        SELECT ss.id, ss.student_id, ss.subject_id, sub.subject_code
        FROM student_subjects ss
        JOIN subjects sub ON sub.id = ss.subject_id
        ORDER BY ss.id
        """
    ):
        rec = EnrollmentRec(
            id=row["id"],
            student_id=row["student_id"],
            subject_id=row["subject_id"],
            subject_code=row["subject_code"],
        )
        snapshot.enrollments.append(rec)
        snapshot.enrollments_by_key[(rec.student_id, rec.subject_code)] = rec

    for row in await conn.fetch(
        """
        SELECT id, student_subject_id, attended_classes, total_classes
        FROM attendance
        ORDER BY id
        """
    ):
        rec = AttendanceRec(
            id=row["id"],
            student_subject_id=row["student_subject_id"],
            attended=row["attended_classes"],
            total=row["total_classes"],
        )
        snapshot.attendance_by_ssid[rec.student_subject_id] = rec

    for row in await conn.fetch(
        """
        SELECT a.id, a.subject_id, sub.subject_code, a.title, a.description,
               a.deadline, a.announced_at
        FROM assignments a
        JOIN subjects sub ON sub.id = a.subject_id
        ORDER BY a.id
        """
    ):
        rec = AssignmentRec(
            id=row["id"],
            subject_id=row["subject_id"],
            subject_code=row["subject_code"],
            title=row["title"],
            description=row["description"],
            deadline=normalize_deadline(row["deadline"]),
            announced_at=normalize_deadline(row["announced_at"]),
        )
        snapshot.assignments.append(rec)
        snapshot.assignments_by_key.setdefault(
            (rec.subject_code, rec.title), []
        ).append(rec)

    for row in await conn.fetch(
        """
        SELECT id, assignment_id, student_id, status, submitted_at
        FROM student_assignments
        ORDER BY id
        """
    ):
        rec = StudentAssignmentRec(
            id=row["id"],
            assignment_id=row["assignment_id"],
            student_id=row["student_id"],
            status=row["status"],
            submitted_at=normalize_deadline(row["submitted_at"])
            if row["submitted_at"] is not None
            else None,
        )
        snapshot.student_assignments_by_key[(rec.assignment_id, rec.student_id)] = rec

    return snapshot


def resolve_student(
    snapshot: Snapshot,
    usn: str,
    *,
    filename: str,
    line: int,
    issues: IssueLog,
) -> StudentRec | None:
    matches = snapshot.students_by_usn.get(usn, [])
    if not matches:
        issues.error(
            filename,
            line,
            f"student_usn {usn!r} does not match any existing student (no student will be created).",
        )
        return None
    if len(matches) > 1:
        issues.error(
            filename,
            line,
            f"student_usn {usn!r} is ambiguous in the database after normalization.",
        )
        return None
    return matches[0]


def resolve_subject(
    subject_states: dict[str, SubjectState],
    ambiguous_codes: set[str],
    code: str,
    *,
    filename: str,
    line: int,
    issues: IssueLog,
) -> SubjectState | None:
    if code in ambiguous_codes:
        issues.error(
            filename,
            line,
            f"subject_code {code!r} is ambiguous in the database after normalization.",
        )
        return None
    state = subject_states.get(code)
    if state is None:
        issues.error(
            filename,
            line,
            f"subject_code {code!r} does not exist and is not provided in subjects.csv.",
        )
        return None
    return state


def empty_counts() -> dict[str, dict[str, int]]:
    return {
        "subjects": {"create": 0, "update": 0, "unchanged": 0},
        "enrollments": {"create": 0, "update": 0, "unchanged": 0},
        "attendance": {"create": 0, "update": 0, "unchanged": 0},
        "assignments": {"create": 0, "update": 0, "unchanged": 0},
        "student_assignments": {"create": 0, "update": 0, "unchanged": 0},
        "assignment_status": {"new": 0, "update": 0, "unchanged": 0},
    }


def build_plan(
    snapshot: Snapshot,
    parsed: ParsedFiles,
    *,
    update_existing: bool,
    issues: IssueLog,
) -> ImportPlan:
    counts = empty_counts()
    actions: list[str] = []

    ambiguous_subject_codes = {
        code for code, matches in snapshot.subjects_by_code.items() if len(matches) > 1
    }
    subject_states: dict[str, SubjectState] = {}
    for code, matches in snapshot.subjects_by_code.items():
        if len(matches) != 1:
            continue
        rec = matches[0]
        subject_states[code] = SubjectState(
            code=code,
            name=rec.name,
            semester_id=rec.semester_id,
            semester_number=rec.semester_number,
            year_start=rec.year_start,
            year_end=rec.year_end,
            existing_id=rec.id,
            action="none",
        )

    subject_changes: list[SubjectState] = []
    seen_subjects: dict[str, SubjectRow] = {}
    for row in parsed.subjects:
        if row.code in seen_subjects:
            first = seen_subjects[row.code]
            if (
                first.name == row.name
                and first.semester_number == row.semester_number
                and first.year_start == row.year_start
                and first.year_end == row.year_end
            ):
                issues.error(
                    "subjects.csv",
                    row.line,
                    f"duplicate subject_code {row.code!r} (first seen at subjects.csv:{first.line}).",
                )
            else:
                issues.error(
                    "subjects.csv",
                    row.line,
                    f"conflicting duplicate subject_code {row.code!r} "
                    f"(first seen at subjects.csv:{first.line}).",
                )
            continue
        seen_subjects[row.code] = row

        if row.code in ambiguous_subject_codes:
            issues.error(
                "subjects.csv",
                row.line,
                f"subject_code {row.code!r} is ambiguous in the database after normalization.",
            )
            continue

        semester = snapshot.semesters_by_key.get(
            (row.semester_number, row.year_start, row.year_end)
        )
        if semester is None:
            issues.error(
                "subjects.csv",
                row.line,
                f"semester {row.semester_number} for academic year "
                f"{row.year_start}-{row.year_end} does not exist. "
                "The importer cannot create academic years or semesters.",
            )
            continue

        existing_matches = snapshot.subjects_by_code.get(row.code, [])
        if existing_matches:
            existing = existing_matches[0]
            name_same = existing.name == row.name
            semester_same = existing.semester_id == semester.id
            if name_same and semester_same:
                state = subject_states[row.code]
                state.source = "subjects.csv"
                state.line = row.line
                counts["subjects"]["unchanged"] += 1
                continue

            if not update_existing:
                issues.error(
                    "subjects.csv",
                    row.line,
                    f"existing subject {row.code!r} differs from the CSV "
                    f"(existing name {existing.name!r}, semester {existing.semester_number}, "
                    f"{existing.year_start}-{existing.year_end}). "
                    "Rerun with --update-existing to apply documented subject updates.",
                )
                continue

            if not semester_same and existing.reference_count > 0:
                issues.error(
                    "subjects.csv",
                    row.line,
                    f"cannot change semester for subject {row.code!r}: it already has "
                    f"{existing.enrollment_refs} enrollment(s), "
                    f"{existing.assignment_refs} assignment(s), and "
                    f"{existing.syllabus_refs} syllabus document(s).",
                )
                continue

            state = SubjectState(
                code=existing.code,
                name=row.name,
                semester_id=semester.id,
                semester_number=semester.number,
                year_start=semester.year_start,
                year_end=semester.year_end,
                existing_id=existing.id,
                action="update",
                source="subjects.csv",
                line=row.line,
                original_name=existing.name,
                original_semester_id=existing.semester_id,
                original_semester_number=existing.semester_number,
            )
            subject_states[row.code] = state
            subject_changes.append(state)
            counts["subjects"]["update"] += 1
            changes: list[str] = []
            if existing.name != row.name:
                changes.append(f"name {existing.name!r} -> {row.name!r}")
            if existing.semester_id != semester.id:
                changes.append(
                    f"semester {existing.semester_number} -> {semester.number} "
                    f"(AY {semester.year_start}-{semester.year_end})"
                )
            actions.append(f"UPDATE subject {state.code}: " + "; ".join(changes))
            continue

        state = SubjectState(
            code=row.code,
            name=row.name,
            semester_id=semester.id,
            semester_number=semester.number,
            year_start=semester.year_start,
            year_end=semester.year_end,
            existing_id=None,
            action="create",
            source="subjects.csv",
            line=row.line,
        )
        subject_states[row.code] = state
        subject_changes.append(state)
        counts["subjects"]["create"] += 1
        actions.append(
            f"CREATE subject {state.code}: {state.name!r}, semester {state.semester_number}, "
            f"AY {state.year_start}-{state.year_end}"
        )

    enrollment_states: dict[tuple[int, str], EnrollmentState] = {}
    enrolled_student_ids_by_subject: dict[str, set[int]] = {}
    for rec in snapshot.enrollments:
        student = snapshot.students_by_id[rec.student_id]
        student_code = normalize_subject_code(rec.subject_code)
        enrollment_states[(rec.student_id, student_code)] = EnrollmentState(
            student_id=rec.student_id,
            student_usn=student.usn,
            subject_code=student_code,
            existing_id=rec.id,
            action="none",
        )
        enrolled_student_ids_by_subject.setdefault(student_code, set()).add(
            rec.student_id
        )

    enrollment_changes: list[EnrollmentState] = []
    new_enrollment_subject_codes: set[str] = set()
    seen_enrollments: dict[tuple[int, str], EnrollmentRow] = {}
    for row in parsed.enrollments:
        student = resolve_student(
            snapshot, row.usn, filename="enrollments.csv", line=row.line, issues=issues
        )
        if student is None:
            continue
        subject = resolve_subject(
            subject_states,
            ambiguous_subject_codes,
            row.subject_code,
            filename="enrollments.csv",
            line=row.line,
            issues=issues,
        )
        if subject is None:
            continue

        key = (student.id, subject.code)
        if key in seen_enrollments:
            first = seen_enrollments[key]
            issues.error(
                "enrollments.csv",
                row.line,
                f"duplicate enrollment ({row.usn}, {subject.code}) "
                f"(first seen at enrollments.csv:{first.line}).",
            )
            continue
        seen_enrollments[key] = row

        if student.semester_id != subject.semester_id:
            student_sem = snapshot.semesters_by_id.get(student.semester_id)
            student_sem_text = (
                f"{student_sem.number} (AY {student_sem.year_start}-{student_sem.year_end})"
                if student_sem
                else f"semester_id={student.semester_id}"
            )
            issues.error(
                "enrollments.csv",
                row.line,
                f"semester mismatch: student {student.usn} is assigned to semester "
                f"{student_sem_text}, but subject {subject.code} belongs to semester "
                f"{subject.semester_number} (AY {subject.year_start}-{subject.year_end}). "
                "Student semester assignments are never changed by this importer.",
            )
            continue

        existing_enrollment = enrollment_states.get(key)
        if existing_enrollment is not None:
            counts["enrollments"]["unchanged"] += 1
            continue

        state = EnrollmentState(
            student_id=student.id,
            student_usn=student.usn,
            subject_code=subject.code,
            existing_id=None,
            action="create",
            source="enrollments.csv",
            line=row.line,
        )
        enrollment_states[key] = state
        enrollment_changes.append(state)
        new_enrollment_subject_codes.add(subject.code)
        enrolled_student_ids_by_subject.setdefault(subject.code, set()).add(student.id)
        counts["enrollments"]["create"] += 1
        actions.append(f"CREATE enrollment {student.usn} -> {subject.code}")

    attendance_states: dict[tuple[int, str], AttendanceState] = {}
    enrollment_by_existing_id: dict[int, EnrollmentState] = {
        state.existing_id: state
        for state in enrollment_states.values()
        if state.existing_id is not None
    }
    for rec in snapshot.attendance_by_ssid.values():
        enrollment = enrollment_by_existing_id.get(rec.student_subject_id)
        if enrollment is None:
            continue
        attendance_states[(enrollment.student_id, enrollment.subject_code)] = AttendanceState(
            student_id=enrollment.student_id,
            student_usn=enrollment.student_usn,
            subject_code=enrollment.subject_code,
            enrollment=enrollment,
            existing_id=rec.id,
            student_subject_id=rec.student_subject_id,
            attended=rec.attended,
            total=rec.total,
            as_of_date=date.min,
            action="none",
            original_attended=rec.attended,
            original_total=rec.total,
        )

    attendance_changes: list[AttendanceState] = []
    seen_attendance: dict[tuple[int, str], AttendanceRow] = {}
    for row in parsed.attendance:
        student = resolve_student(
            snapshot, row.usn, filename="attendance.csv", line=row.line, issues=issues
        )
        if student is None:
            continue
        subject = resolve_subject(
            subject_states,
            ambiguous_subject_codes,
            row.subject_code,
            filename="attendance.csv",
            line=row.line,
            issues=issues,
        )
        if subject is None:
            continue
        enrollment = enrollment_states.get((student.id, subject.code))
        if enrollment is None:
            issues.error(
                "attendance.csv",
                row.line,
                f"no enrollment exists or is planned for student {student.usn} "
                f"in subject {subject.code}; import enrollments before attendance.",
            )
            continue
        if student.semester_id != subject.semester_id:
            issues.error(
                "attendance.csv",
                row.line,
                f"semester mismatch: student {student.usn} semester does not match "
                f"subject {subject.code} semester {subject.semester_number}.",
            )
            continue

        key = (student.id, subject.code)
        if key in seen_attendance:
            first = seen_attendance[key]
            is_conflict = (
                first.attended != row.attended
                or first.total != row.total
                or first.as_of_date != row.as_of_date
            )
            label = "conflicting duplicate" if is_conflict else "duplicate"
            issues.error(
                "attendance.csv",
                row.line,
                f"{label} attendance record ({row.usn}, {subject.code}) "
                f"(first seen at attendance.csv:{first.line}).",
            )
            continue
        seen_attendance[key] = row

        existing_att = attendance_states.get(key)
        if existing_att is not None and existing_att.existing_id is not None:
            if (
                existing_att.original_attended == row.attended
                and existing_att.original_total == row.total
            ):
                counts["attendance"]["unchanged"] += 1
                continue
            if not update_existing:
                issues.error(
                    "attendance.csv",
                    row.line,
                    f"existing attendance for ({row.usn}, {subject.code}) differs: "
                    f"database={existing_att.original_attended}/{existing_att.original_total}, "
                    f"CSV={row.attended}/{row.total}. "
                    "Rerun with --update-existing to overwrite aggregate attendance.",
                )
                continue
            existing_att.attended = row.attended
            existing_att.total = row.total
            existing_att.as_of_date = row.as_of_date
            existing_att.action = "update"
            existing_att.source = "attendance.csv"
            existing_att.line = row.line
            attendance_changes.append(existing_att)
            counts["attendance"]["update"] += 1
            actions.append(
                f"UPDATE attendance {student.usn} / {subject.code}: "
                f"{existing_att.original_attended}/{existing_att.original_total} -> "
                f"{row.attended}/{row.total} (as_of={row.as_of_date.isoformat()})"
            )
            continue

        state = AttendanceState(
            student_id=student.id,
            student_usn=student.usn,
            subject_code=subject.code,
            enrollment=enrollment,
            existing_id=None,
            student_subject_id=enrollment.existing_id,
            attended=row.attended,
            total=row.total,
            as_of_date=row.as_of_date,
            action="create",
            source="attendance.csv",
            line=row.line,
        )
        attendance_states[key] = state
        attendance_changes.append(state)
        counts["attendance"]["create"] += 1
        actions.append(
            f"CREATE attendance {student.usn} / {subject.code}: "
            f"{row.attended}/{row.total} (as_of={row.as_of_date.isoformat()})"
        )

    if parsed.attendance:
        issues.warning(
            "attendance.csv",
            None,
            "as_of_date is validated as source provenance only; the database schema "
            "does not store it.",
        )

    assignment_states: dict[tuple[str, str], AssignmentState] = {}
    ambiguous_assignment_keys: set[tuple[str, str]] = set()
    for key, matches in snapshot.assignments_by_key.items():
        subject_code = normalize_subject_code(key[0])
        normalized_key = (subject_code, key[1])
        if len(matches) != 1:
            ambiguous_assignment_keys.add(normalized_key)
            continue
        rec = matches[0]
        assignment_states[normalized_key] = AssignmentState(
            subject_code=subject_code,
            title=rec.title,
            description=rec.description,
            deadline=rec.deadline,
            existing_id=rec.id,
            action="none",
            original_description=rec.description,
            original_deadline=rec.deadline,
            existing_subject_id=rec.subject_id,
        )

    assignment_changes: list[AssignmentState] = []
    imported_assignment_keys: set[tuple[str, str]] = set()
    seen_assignments: dict[tuple[str, str], AssignmentRow] = {}
    for row in parsed.assignments:
        subject = resolve_subject(
            subject_states,
            ambiguous_subject_codes,
            row.subject_code,
            filename="assignments.csv",
            line=row.line,
            issues=issues,
        )
        if subject is None:
            continue
        key = (subject.code, row.title)
        if key in seen_assignments:
            first = seen_assignments[key]
            is_conflict = (
                first.description != row.description or first.deadline != row.deadline
            )
            label = "conflicting duplicate" if is_conflict else "duplicate"
            issues.error(
                "assignments.csv",
                row.line,
                f"{label} assignment ({subject.code}, {row.title!r}) "
                f"(first seen at assignments.csv:{first.line}).",
            )
            continue
        seen_assignments[key] = row

        enrolled_ids = enrolled_student_ids_by_subject.get(subject.code, set())
        if not enrolled_ids:
            issues.error(
                "assignments.csv",
                row.line,
                f"subject {subject.code} has no existing or planned enrollments; "
                "import enrollments before assignments.",
            )
            continue

        if key in ambiguous_assignment_keys:
            issues.error(
                "assignments.csv",
                row.line,
                f"multiple existing assignments use title {row.title!r} for subject "
                f"{subject.code}; resolve the ambiguity before import.",
            )
            continue

        imported_assignment_keys.add(key)
        existing_state = assignment_states.get(key)
        if existing_state is not None and existing_state.existing_id is not None:
            existing_state.source = "assignments.csv"
            existing_state.line = row.line
            same_description = (
                (existing_state.original_description or "").strip() or None
            ) == row.description
            same_deadline = existing_state.original_deadline == row.deadline
            if same_description and same_deadline:
                counts["assignments"]["unchanged"] += 1
                continue
            if not update_existing:
                issues.error(
                    "assignments.csv",
                    row.line,
                    f"existing assignment ({subject.code}, {row.title!r}) differs in "
                    "description or deadline. Rerun with --update-existing to update "
                    "description/deadline (announced_at is preserved).",
                )
                continue
            assert existing_state.original_deadline is not None
            changes = []
            if not same_description:
                changes.append(
                    f"description {(existing_state.original_description or None)!r} -> {row.description!r}"
                )
            if not same_deadline:
                changes.append(
                    f"deadline {format_dt(existing_state.original_deadline)} -> {format_dt(row.deadline)}"
                )
            existing_state.description = row.description
            existing_state.deadline = row.deadline
            existing_state.action = "update"
            assignment_changes.append(existing_state)
            counts["assignments"]["update"] += 1
            actions.append(
                f"UPDATE assignment {subject.code} / {row.title!r}: " + "; ".join(changes)
            )
            continue

        state = AssignmentState(
            subject_code=subject.code,
            title=row.title,
            description=row.description,
            deadline=row.deadline,
            existing_id=None,
            action="create",
            source="assignments.csv",
            line=row.line,
        )
        assignment_states[key] = state
        assignment_changes.append(state)
        counts["assignments"]["create"] += 1
        actions.append(
            f"CREATE assignment {subject.code} / {row.title!r}: "
            f"deadline={format_dt(row.deadline)}"
        )

    # Build baseline student_assignment creation rows consistent with existing
    # behavior: a new assignment attaches to all enrolled students, and a new
    # enrollment attaches to all assignments already in that subject.
    affected_assignment_keys = set(imported_assignment_keys)
    for code in new_enrollment_subject_codes:
        for key, state in assignment_states.items():
            if state.subject_code == code:
                affected_assignment_keys.add(key)

    pending_student_assignments: dict[
        tuple[str, str, int], PendingStudentAssignment
    ] = {}
    for key in sorted(affected_assignment_keys):
        state = assignment_states.get(key)
        if state is None:
            continue
        subject = subject_states.get(state.subject_code)
        if subject is None:
            continue
        enrolled_ids = sorted(enrolled_student_ids_by_subject.get(state.subject_code, set()))
        for student_id in enrolled_ids:
            if (
                state.existing_id is not None
                and (state.existing_id, student_id)
                in snapshot.student_assignments_by_key
            ):
                continue
            student = snapshot.students_by_id[student_id]
            if student.semester_id != subject.semester_id:
                issue_file = state.source or "assignments.csv"
                issue_line = state.line or 1
                issues.error(
                    issue_file,
                    issue_line,
                    f"cannot create student_assignment for {student.usn} / "
                    f"{state.subject_code} / {state.title!r}: existing enrollment's "
                    "student semester does not match the subject semester.",
                )
                continue
            pkey = (state.subject_code, state.title, student_id)
            pending_student_assignments[pkey] = PendingStudentAssignment(
                subject_code=state.subject_code,
                assignment_title=state.title,
                student_id=student_id,
                student_usn=student.usn,
            )

    student_assignment_updates: dict[int, StudentAssignmentUpdate] = {}
    seen_statuses: dict[tuple[int, str, str], AssignmentStatusRow] = {}
    now = datetime.now(UTC)
    for row in parsed.assignment_status:
        student = resolve_student(
            snapshot,
            row.usn,
            filename="assignment_status.csv",
            line=row.line,
            issues=issues,
        )
        if student is None:
            continue
        subject = resolve_subject(
            subject_states,
            ambiguous_subject_codes,
            row.subject_code,
            filename="assignment_status.csv",
            line=row.line,
            issues=issues,
        )
        if subject is None:
            continue

        status_row_key = (student.id, subject.code, row.assignment_title)
        if status_row_key in seen_statuses:
            first = seen_statuses[status_row_key]
            is_conflict = (
                first.status != row.status or first.submitted_at != row.submitted_at
            )
            label = "conflicting duplicate" if is_conflict else "duplicate"
            issues.error(
                "assignment_status.csv",
                row.line,
                f"{label} assignment status ({row.usn}, {subject.code}, "
                f"{row.assignment_title!r}) "
                f"(first seen at assignment_status.csv:{first.line}).",
            )
            continue
        seen_statuses[status_row_key] = row

        key = (subject.code, row.assignment_title)
        if key in ambiguous_assignment_keys:
            issues.error(
                "assignment_status.csv",
                row.line,
                f"multiple existing assignments use title {row.assignment_title!r} "
                f"for subject {subject.code}; resolve the ambiguity before import.",
            )
            continue
        assignment = assignment_states.get(key)
        if assignment is None:
            issues.error(
                "assignment_status.csv",
                row.line,
                f"assignment ({subject.code}, {row.assignment_title!r}) does not exist "
                "and is not provided in assignments.csv.",
            )
            continue

        enrollment = enrollment_states.get((student.id, subject.code))
        if enrollment is None:
            issues.error(
                "assignment_status.csv",
                row.line,
                f"no enrollment exists or is planned for student {student.usn} "
                f"in subject {subject.code}.",
            )
            continue
        if student.semester_id != subject.semester_id:
            issues.error(
                "assignment_status.csv",
                row.line,
                f"semester mismatch: student {student.usn} semester does not match "
                f"subject {subject.code} semester {subject.semester_number}.",
            )
            continue

        if row.status == "completed":
            if row.submitted_at is None:
                issues.warning(
                    "assignment_status.csv",
                    row.line,
                    f"completed status for ({row.usn}, {subject.code}, "
                    f"{row.assignment_title!r}) has blank submitted_at; the schema "
                    "allows this, but no submission timestamp will be stored.",
                )
            elif row.submitted_at > now:
                issues.error(
                    "assignment_status.csv",
                    row.line,
                    "submitted_at cannot be in the future.",
                )
                continue
        else:
            if row.submitted_at is not None:
                issues.error(
                    "assignment_status.csv",
                    row.line,
                    f"submitted_at must be blank when status is {row.status!r}.",
                )
                continue
            if row.status == "upcoming" and assignment.deadline <= now:
                issues.error(
                    "assignment_status.csv",
                    row.line,
                    f"status 'upcoming' conflicts with deadline {format_dt(assignment.deadline)} "
                    "which has already passed; use 'missed' or 'completed'.",
                )
                continue
            if row.status == "missed" and assignment.deadline > now:
                issues.error(
                    "assignment_status.csv",
                    row.line,
                    f"status 'missed' conflicts with future deadline "
                    f"{format_dt(assignment.deadline)}; use 'upcoming' or 'completed'.",
                )
                continue

        existing_sa: StudentAssignmentRec | None = None
        if assignment.existing_id is not None:
            existing_sa = snapshot.student_assignments_by_key.get(
                (assignment.existing_id, student.id)
            )

        if existing_sa is not None:
            if (
                existing_sa.status == row.status
                and existing_sa.submitted_at == row.submitted_at
            ):
                counts["assignment_status"]["unchanged"] += 1
                continue
            if not update_existing:
                issues.error(
                    "assignment_status.csv",
                    row.line,
                    f"existing student_assignment for ({row.usn}, {subject.code}, "
                    f"{row.assignment_title!r}) differs: "
                    f"database={existing_sa.status}/{format_dt(existing_sa.submitted_at)}, "
                    f"CSV={row.status}/{format_dt(row.submitted_at)}. "
                    "Rerun with --update-existing to update existing student-assignment status.",
                )
                continue
            if existing_sa.id in student_assignment_updates:
                issues.error(
                    "assignment_status.csv",
                    row.line,
                    "multiple status rows target the same existing student_assignment.",
                )
                continue
            student_assignment_updates[existing_sa.id] = StudentAssignmentUpdate(
                id=existing_sa.id,
                subject_code=subject.code,
                assignment_title=assignment.title,
                student_id=student.id,
                student_usn=student.usn,
                old_status=existing_sa.status,
                old_submitted_at=existing_sa.submitted_at,
                status=row.status,
                submitted_at=row.submitted_at,
                source="assignment_status.csv",
                line=row.line,
            )
            counts["assignment_status"]["update"] += 1
            continue

        pkey = (subject.code, assignment.title, student.id)
        pending = pending_student_assignments.get(pkey)
        if pending is not None:
            pending.status = row.status
            pending.submitted_at = row.submitted_at
        else:
            pending_student_assignments[pkey] = PendingStudentAssignment(
                subject_code=subject.code,
                assignment_title=assignment.title,
                student_id=student.id,
                student_usn=student.usn,
                status=row.status,
                submitted_at=row.submitted_at,
            )
        counts["assignment_status"]["new"] += 1

    pending_student_assignments = {
        key: item for key, item in pending_student_assignments.items()
    }
    counts["student_assignments"]["create"] = len(pending_student_assignments)
    counts["student_assignments"]["update"] = len(student_assignment_updates)
    counts["student_assignments"]["unchanged"] = counts["assignment_status"]["unchanged"]

    for key in sorted(pending_student_assignments):
        item = pending_student_assignments[key]
        actions.append(
            f"CREATE student_assignment {item.student_usn} / {item.subject_code} / "
            f"{item.assignment_title!r}: status={item.status}, "
            f"submitted_at={format_dt(item.submitted_at)}"
        )
    for update in sorted(
        student_assignment_updates.values(),
        key=lambda item: (item.subject_code, item.assignment_title, item.student_usn),
    ):
        actions.append(
            f"UPDATE student_assignment {update.student_usn} / {update.subject_code} / "
            f"{update.assignment_title!r}: "
            f"{update.old_status}/{format_dt(update.old_submitted_at)} -> "
            f"{update.status}/{format_dt(update.submitted_at)}"
        )

    return ImportPlan(
        snapshot=snapshot,
        subject_states=subject_states,
        enrollment_states=enrollment_states,
        assignment_states=assignment_states,
        subject_changes=subject_changes,
        enrollment_changes=enrollment_changes,
        attendance_changes=attendance_changes,
        assignment_changes=assignment_changes,
        pending_student_assignments=pending_student_assignments,
        student_assignment_updates=student_assignment_updates,
        counts=counts,
        actions=actions,
    )


async def apply_plan(conn: asyncpg.Connection, plan: ImportPlan) -> None:
    now = datetime.now(UTC)

    for state in plan.subject_changes:
        if state.action != "update":
            continue
        assert state.existing_id is not None
        await conn.execute(
            "UPDATE subjects SET subject_name = $1, semester_id = $2 WHERE id = $3",
            state.name,
            state.semester_id,
            state.existing_id,
        )

    for state in plan.enrollment_changes:
        subject = plan.subject_states[state.subject_code]
        if subject.existing_id is None:
            new_subject_id = await conn.fetchval(
                "INSERT INTO subjects (subject_code, subject_name, semester_id) "
                "VALUES ($1, $2, $3) RETURNING id",
                subject.code,
                subject.name,
                subject.semester_id,
            )
            subject.existing_id = new_subject_id
        new_enrollment_id = await conn.fetchval(
            "INSERT INTO student_subjects (student_id, subject_id) "
            "VALUES ($1, $2) RETURNING id",
            state.student_id,
            subject.existing_id,
        )
        state.existing_id = new_enrollment_id

    # Create subjects that are not referenced by an enrollment row.
    for state in plan.subject_changes:
        if state.action == "create" and state.existing_id is None:
            state.existing_id = await conn.fetchval(
                "INSERT INTO subjects (subject_code, subject_name, semester_id) "
                "VALUES ($1, $2, $3) RETURNING id",
                state.code,
                state.name,
                state.semester_id,
            )

    for state in plan.attendance_changes:
        enrollment = state.enrollment
        if enrollment.existing_id is None:
            # New enrollments already received their ID in the enrollment pass.
            raise RuntimeError(
                f"enrollment id missing for {state.student_usn} / {state.subject_code}"
            )
        if state.action == "create":
            await conn.execute(
                "INSERT INTO attendance "
                "(student_subject_id, attended_classes, total_classes, updated_at) "
                "VALUES ($1, $2, $3, $4)",
                enrollment.existing_id,
                state.attended,
                state.total,
                now,
            )
        elif state.action == "update":
            await conn.execute(
                "UPDATE attendance SET attended_classes = $1, total_classes = $2, "
                "updated_at = $3 WHERE id = $4",
                state.attended,
                state.total,
                now,
                state.existing_id,
            )

    for state in plan.assignment_changes:
        if state.action == "create":
            subject = plan.subject_states[state.subject_code]
            if subject.existing_id is None:
                raise RuntimeError(f"subject id missing for {state.subject_code}")
            state.existing_id = await conn.fetchval(
                "INSERT INTO assignments "
                "(subject_id, title, description, deadline, announced_at) "
                "VALUES ($1, $2, $3, $4, $5) RETURNING id",
                subject.existing_id,
                state.title,
                state.description,
                state.deadline,
                now,
            )
        elif state.action == "update":
            await conn.execute(
                "UPDATE assignments SET description = $1, deadline = $2 WHERE id = $3",
                state.description,
                state.deadline,
                state.existing_id,
            )

    for item in plan.pending_student_assignments.values():
        assignment = plan.assignment_states[(item.subject_code, item.assignment_title)]
        if assignment.existing_id is None:
            raise RuntimeError(
                f"assignment id missing for {item.subject_code} / {item.assignment_title}"
            )
        await conn.execute(
            "INSERT INTO student_assignments "
            "(assignment_id, student_id, status, submitted_at) "
            "VALUES ($1, $2, $3, $4)",
            assignment.existing_id,
            item.student_id,
            item.status,
            item.submitted_at,
        )

    for update in plan.student_assignment_updates.values():
        await conn.execute(
            "UPDATE student_assignments SET status = $1, submitted_at = $2 WHERE id = $3",
            update.status,
            update.submitted_at,
            update.id,
        )


def print_plan(plan: ImportPlan, issues: IssueLog, *, apply: bool) -> None:
    print(
        f"Mode: {'APPLY (--apply)' if apply else 'DRY RUN (default; use --apply to write; no database changes)'}"
    )
    if issues.errors:
        print(f"\nValidation errors ({len(issues.errors)}):")
        issues.print_errors()
    if issues.warnings:
        print(f"\nWarnings ({len(issues.warnings)}):")
        issues.print_warnings()

    print("\nPlanned records to create or update:")
    if plan.actions:
        for action in plan.actions:
            print(f"  - {action}")
    else:
        print("  (none)")

    counts = plan.counts
    print("\nSummary:")
    print(
        "  subjects: "
        f"create={counts['subjects']['create']}, "
        f"update={counts['subjects']['update']}, "
        f"unchanged={counts['subjects']['unchanged']}"
    )
    print(
        "  enrollments: "
        f"create={counts['enrollments']['create']}, "
        f"update={counts['enrollments']['update']}, "
        f"unchanged={counts['enrollments']['unchanged']}"
    )
    print(
        "  attendance: "
        f"create={counts['attendance']['create']}, "
        f"update={counts['attendance']['update']}, "
        f"unchanged={counts['attendance']['unchanged']}"
    )
    print(
        "  assignments: "
        f"create={counts['assignments']['create']}, "
        f"update={counts['assignments']['update']}, "
        f"unchanged={counts['assignments']['unchanged']}"
    )
    print(
        "  student_assignments: "
        f"create={counts['student_assignments']['create']}, "
        f"update={counts['student_assignments']['update']}, "
        f"unchanged={counts['student_assignments']['unchanged']}"
    )
    print(
        "  assignment_status rows: "
        f"applied_to_new={counts['assignment_status']['new']}, "
        f"update_existing={counts['assignment_status']['update']}, "
        f"unchanged={counts['assignment_status']['unchanged']}"
    )


def normalize_database_url(url: str) -> str:
    cleaned = url.strip()
    if cleaned.startswith("postgresql+asyncpg://"):
        return "postgresql://" + cleaned[len("postgresql+asyncpg://") :]
    if cleaned.startswith("postgres://"):
        return "postgresql://" + cleaned[len("postgres://") :]
    return cleaned


def safe_database_target(dsn: str) -> str:
    try:
        parts = urlsplit(dsn)
        user = parts.username or "unknown"
        host = parts.hostname or "unknown"
        port = parts.port or 5432
        database = parts.path.lstrip("/") or "unknown"
        return f"{user}@{host}:{port}/{database}"
    except ValueError:
        return "unknown database target"


async def run(
    *,
    data_dir: Path,
    database_url: str,
    apply: bool,
    update_existing: bool,
) -> int:
    issues = IssueLog()
    parsed = parse_all_files(data_dir, issues)
    dsn = normalize_database_url(database_url)
    print(f"CSV directory: {data_dir}")
    print(f"Database target: {safe_database_target(dsn)}")

    try:
        conn = await asyncpg.connect(dsn)
    except Exception as exc:  # noqa: BLE001 - connection failures need concise reporting
        print(f"ERROR: could not connect to database: {type(exc).__name__}: {exc}")
        return 2

    try:
        if apply:
            try:
                async with conn.transaction():
                    snapshot = await load_snapshot(conn)
                    plan = build_plan(
                        snapshot,
                        parsed,
                        update_existing=update_existing,
                        issues=issues,
                    )
                    if issues.has_errors:
                        print_plan(plan, issues, apply=apply)
                        print("\nImport aborted: validation failed. No changes were applied.")
                        return 1
                    print_plan(plan, issues, apply=apply)
                    await apply_plan(conn, plan)
            except Exception as exc:  # noqa: BLE001 - transaction context has rolled back
                print(
                    f"\nImport failed; transaction rolled back: "
                    f"{type(exc).__name__}: {exc}"
                )
                return 1
            print("\nImport committed successfully.")
            return 0
        else:
            async with conn.transaction(readonly=True):
                snapshot = await load_snapshot(conn)
                plan = build_plan(
                    snapshot,
                    parsed,
                    update_existing=update_existing,
                    issues=issues,
                )
                print_plan(plan, issues, apply=apply)
                if issues.has_errors:
                    print("\nDRY RUN failed validation. No database changes were made.")
                    return 1
                print("\nDRY RUN complete. No database changes were made.")
                return 0
    finally:
        await conn.close()


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Validate and import the five academic CSV templates. "
            "Dry-run is the default; use --apply to write in one transaction."
        )
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=DEFAULT_DATA_DIR,
        help=(
            "Directory containing subjects.csv, enrollments.csv, attendance.csv, "
            f"assignments.csv, and assignment_status.csv (default: {DEFAULT_DATA_DIR})."
        ),
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Apply validated changes in a single database transaction (default is dry-run).",
    )
    parser.add_argument(
        "--update-existing",
        action="store_true",
        help=(
            "Allow documented updates to existing subject name/semester, aggregate "
            "attendance, assignment description/deadline, and student-assignment "
            "status/submitted_at. Never enables deletes or student semester changes."
        ),
    )
    parser.add_argument(
        "--env-file",
        type=Path,
        default=DEFAULT_ENV_FILE,
        help=f"Path to .env file providing DATABASE_URL (default: {DEFAULT_ENV_FILE}).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)
    if load_dotenv is not None and args.env_file.is_file():
        load_dotenv(args.env_file, override=False)
    database_url = os.getenv("DATABASE_URL", "").strip()
    if not database_url:
        print(
            "ERROR: DATABASE_URL is required. Set it in the environment or the .env file.",
            file=sys.stderr,
        )
        return 2
    if not args.data_dir.is_dir():
        print(f"ERROR: CSV directory does not exist: {args.data_dir}", file=sys.stderr)
        return 2
    try:
        return asyncio.run(
            run(
                data_dir=args.data_dir.resolve(),
                database_url=database_url,
                apply=args.apply,
                update_existing=args.update_existing,
            )
        )
    except KeyboardInterrupt:
        print("\nInterrupted. Any open transaction was rolled back.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
