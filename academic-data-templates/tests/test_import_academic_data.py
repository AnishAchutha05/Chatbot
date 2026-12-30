#!/usr/bin/env python3
"""Integration tests for the controlled academic CSV importer.

The tests create and drop a disposable PostgreSQL database on the same server
configured by DATABASE_URL (or the repository .env). They only read a
fingerprint from the existing application database to prove it was unchanged.
"""

from __future__ import annotations

import asyncio
import csv
import os
import secrets
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

try:
    import asyncpg
except ImportError as exc:  # pragma: no cover
    raise SystemExit("Run tests with backend/.venv/bin/python.") from exc

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover
    load_dotenv = None

REPO_ROOT = Path(__file__).resolve().parents[2]
TEMPLATE_DIR = REPO_ROOT / "academic-data-templates"
UTILITY = TEMPLATE_DIR / "import_academic_data.py"
BACKEND_DIR = REPO_ROOT / "backend"
ENV_FILE = REPO_ROOT / ".env"
TMP_ROOT = Path("/tmp/opencode")

HEADERS = {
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


def replace_database(url: str, database: str, *, scheme: str | None = None) -> str:
    parts = urlsplit(url)
    return urlunsplit(
        (
            scheme or parts.scheme,
            parts.netloc,
            f"/{database}",
            parts.query,
            parts.fragment,
        )
    )


def write_dataset(directory: Path, data: dict[str, list[list[str]]]) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    for filename, headers in HEADERS.items():
        path = directory / filename
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle, lineterminator="\n")
            writer.writerow(headers)
            writer.writerows(data.get(filename, []))


async def run_utility(directory: Path, database_url: str, *extra_args: str) -> tuple[int, str]:
    env = os.environ.copy()
    env["DATABASE_URL"] = database_url
    process = await asyncio.create_subprocess_exec(
        sys.executable,
        str(UTILITY),
        "--data-dir",
        str(directory),
        "--env-file",
        str(directory / "__test_no_env_file__"),
        *extra_args,
        cwd=str(REPO_ROOT),
        env=env,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
    )
    stdout, _ = await process.communicate()
    return process.returncode, stdout.decode("utf-8")


async def database_fingerprint(conn: asyncpg.Connection) -> tuple[tuple[str, int, str], ...]:
    tables = await conn.fetch(
        """
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = 'public' AND table_type = 'BASE TABLE'
        ORDER BY table_name
        """
    )
    result: list[tuple[str, int, str]] = []
    for row in tables:
        table_name = row["table_name"]
        quoted = '"' + table_name.replace('"', '""') + '"'
        summary = await conn.fetchrow(
            f"""
            SELECT count(*) AS row_count,
                   md5(coalesce(string_agg(t::text, '|' ORDER BY t::text), '')) AS digest
            FROM {quoted} AS t
            """
        )
        result.append((table_name, int(summary["row_count"]), str(summary["digest"])))
    return tuple(result)


async def fetch_temp_state(conn: asyncpg.Connection) -> dict[str, object]:
    return {
        "subjects": await conn.fetch(
            "SELECT id, subject_code, subject_name, semester_id FROM subjects ORDER BY id"
        ),
        "enrollments": await conn.fetch(
            "SELECT student_id, subject_id FROM student_subjects ORDER BY student_id, subject_id"
        ),
        "attendance": await conn.fetch(
            "SELECT student_subject_id, attended_classes, total_classes FROM attendance ORDER BY student_subject_id"
        ),
        "assignments": await conn.fetch(
            "SELECT id, subject_id, title, description, deadline, announced_at FROM assignments ORDER BY id"
        ),
        "student_assignments": await conn.fetch(
            "SELECT assignment_id, student_id, status, submitted_at FROM student_assignments ORDER BY assignment_id, student_id"
        ),
        "students": await conn.fetch(
            "SELECT usn, semester_id FROM students ORDER BY usn"
        ),
    }


def check(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


async def main() -> int:
    if load_dotenv is not None and ENV_FILE.is_file():
        load_dotenv(ENV_FILE, override=False)
    source_url = os.getenv("DATABASE_URL", "").strip()
    if not source_url:
        raise RuntimeError("DATABASE_URL is required for test server connection.")

    app_async_dsn = source_url
    if app_async_dsn.startswith("postgresql+asyncpg://"):
        app_async_dsn = "postgresql://" + app_async_dsn[len("postgresql+asyncpg://") :]
    app_parts = urlsplit(app_async_dsn)
    app_database = app_parts.path.lstrip("/")
    if not app_database:
        raise RuntimeError("Could not determine application database name from DATABASE_URL.")

    temp_db_name = f"saa_import_test_{os.getpid()}_{secrets.token_hex(4)}"
    if temp_db_name == app_database:
        raise RuntimeError("Refusing to run tests against the application database name.")
    temp_async_dsn = replace_database(app_async_dsn, temp_db_name, scheme="postgresql")
    temp_alembic_dsn = replace_database(app_async_dsn, temp_db_name, scheme="postgresql+asyncpg")
    admin_dsn = replace_database(app_async_dsn, "postgres", scheme="postgresql")

    TMP_ROOT.mkdir(parents=True, exist_ok=True)
    temp_workdir = tempfile.TemporaryDirectory(prefix="academic_import_tests_", dir=str(TMP_ROOT))
    data_root = Path(temp_workdir.name)

    admin_conn = await asyncpg.connect(admin_dsn)
    created = False
    try:
        await admin_conn.execute(f'CREATE DATABASE "{temp_db_name}"')
        created = True

        migration_env = os.environ.copy()
        migration_env["DATABASE_URL"] = temp_alembic_dsn
        migration = subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"],
            cwd=str(BACKEND_DIR),
            env=migration_env,
            capture_output=True,
            text=True,
        )
        if migration.returncode != 0:
            raise RuntimeError(
                f"Temp database migration failed:\n{migration.stdout}\n{migration.stderr}"
            )

        temp_conn = await asyncpg.connect(temp_async_dsn)
        try:
            branch_id = await temp_conn.fetchval(
                "INSERT INTO branches (code, name) VALUES ($1, $2) RETURNING id",
                "CSE",
                "Computer Science and Engineering",
            )
            year_id = await temp_conn.fetchval(
                "INSERT INTO academic_years (start_year, end_year) VALUES ($1, $2) RETURNING id",
                2026,
                2027,
            )
            semester_ids: dict[int, int] = {}
            for number in (3, 5, 7):
                semester_ids[number] = await temp_conn.fetchval(
                    "INSERT INTO semesters (semester_number, academic_year_id) "
                    "VALUES ($1, $2) RETURNING id",
                    number,
                    year_id,
                )
            for usn, name, semester_number in (
                ("TESTUSN001", "Disposable Test Student One", 5),
                ("TESTUSN002", "Disposable Test Student Two", 5),
                ("TESTUSN003", "Disposable Test Student Three", 3),
            ):
                await temp_conn.execute(
                    "INSERT INTO students (usn, name, serial_number, branch_id, semester_id) "
                    "VALUES ($1, $2, NULL, $3, $4)",
                    usn,
                    name,
                    branch_id,
                    semester_ids[semester_number],
                )
        finally:
            await temp_conn.close()

        app_conn = await asyncpg.connect(app_async_dsn)
        try:
            async with app_conn.transaction(readonly=True):
                app_fingerprint_before = await database_fingerprint(app_conn)
        finally:
            await app_conn.close()

        # 1. Dry-run does not modify, apply creates consistent records, repeat is idempotent.
        valid_dir = data_root / "valid"
        valid_data = {
            "subjects.csv": [["TST501", "Testing Subject", "5", "2026-2027"]],
            "enrollments.csv": [
                ["TESTUSN001", "TST501"],
                ["TESTUSN002", "TST501"],
            ],
            "attendance.csv": [
                ["TESTUSN001", "TST501", "8", "10", "2026-12-30"],
                ["TESTUSN002", "TST501", "7", "12", "2026-12-30"],
            ],
            "assignments.csv": [
                ["TST501", "Lab 1", "First lab", "2027-06-01T12:00:00Z"]
            ],
            "assignment_status.csv": [
                ["TESTUSN001", "TST501", "Lab 1", "completed", "2026-12-29T10:00:00Z"],
                ["TESTUSN002", "TST501", "Lab 1", "upcoming", ""],
            ],
        }
        write_dataset(valid_dir, valid_data)
        temp_conn = await asyncpg.connect(temp_async_dsn)
        try:
            before_dry = await database_fingerprint(temp_conn)
        finally:
            await temp_conn.close()
        rc, output = await run_utility(valid_dir, temp_async_dsn)
        check(rc == 0, f"valid dry-run failed:\n{output}")
        check("DRY RUN" in output and "--apply" in output, "dry-run mode not clearly reported")
        check("CREATE subject TST501" in output, "dry-run did not show subject creation")
        check("CREATE enrollment TESTUSN001 -> TST501" in output, "dry-run did not show enrollment")
        check("CREATE attendance TESTUSN001 / TST501" in output, "dry-run did not show attendance")
        check("CREATE assignment TST501 / 'Lab 1'" in output, "dry-run did not show assignment")
        check("CREATE student_assignment TESTUSN001 / TST501 / 'Lab 1'" in output, "dry-run did not show student assignment")
        temp_conn = await asyncpg.connect(temp_async_dsn)
        try:
            after_dry = await database_fingerprint(temp_conn)
        finally:
            await temp_conn.close()
        check(before_dry == after_dry, "dry-run modified the temp database")

        rc, output = await run_utility(valid_dir, temp_async_dsn, "--apply")
        check(rc == 0, f"valid apply failed:\n{output}")
        check("Import committed successfully." in output, "apply did not report commit")
        temp_conn = await asyncpg.connect(temp_async_dsn)
        try:
            state = await fetch_temp_state(temp_conn)
            check(len(state["subjects"]) == 1, "subject was not created")
            check(state["subjects"][0]["subject_code"] == "TST501", "wrong subject code")
            check(state["subjects"][0]["semester_id"] == semester_ids[5], "wrong subject semester")
            check(len(state["enrollments"]) == 2, "enrollments were not created")
            check(len(state["attendance"]) == 2, "attendance rows were not created")
            attendance_map = {
                row["student_subject_id"]: (row["attended_classes"], row["total_classes"])
                for row in state["attendance"]
            }
            check(sorted(attendance_map.values()) == [(7, 12), (8, 10)], "wrong attendance values")
            check(len(state["assignments"]) == 1, "assignment was not created")
            check(len(state["student_assignments"]) == 2, "student assignments were not created")
            sa_by_status = {row["status"]: row for row in state["student_assignments"]}
            check("completed" in sa_by_status and sa_by_status["completed"]["submitted_at"] is not None, "completed status not stored")
            check("upcoming" in sa_by_status and sa_by_status["upcoming"]["submitted_at"] is None, "upcoming status not stored")
            check(
                [(r["usn"], r["semester_id"]) for r in state["students"]]
                == [("TESTUSN001", semester_ids[5]), ("TESTUSN002", semester_ids[5]), ("TESTUSN003", semester_ids[3])],
                "student semester assignments changed unexpectedly",
            )
            after_apply = await database_fingerprint(temp_conn)
        finally:
            await temp_conn.close()

        rc, output = await run_utility(valid_dir, temp_async_dsn, "--apply")
        check(rc == 0, f"repeated apply failed:\n{output}")
        check("(none)" in output, "repeated apply was not a no-op")
        check("subjects: create=0, update=0, unchanged=1" in output, "repeated subject import not unchanged")
        check("enrollments: create=0, update=0, unchanged=2" in output, "repeated enrollment import not unchanged")
        check("attendance: create=0, update=0, unchanged=2" in output, "repeated attendance import not unchanged")
        temp_conn = await asyncpg.connect(temp_async_dsn)
        try:
            after_repeat = await database_fingerprint(temp_conn)
        finally:
            await temp_conn.close()
        check(after_apply == after_repeat, "repeated import changed data")

        # 2. Comprehensive validation errors, including duplicates, placeholders, mismatches.
        invalid_dir = data_root / "invalid"
        write_dataset(
            invalid_dir,
            {
                "subjects.csv": [
                    ["TST502", "Another Subject", "5", "2026-2027"],
                    ["TST502", "Conflicting Name", "5", "2026-2027"],
                    ["EXAMPLE_ONLY_SUBJECT", "Example Subject", "3", "2099-2100"],
                ],
                "enrollments.csv": [
                    ["NO_SUCH_USN", "TST501"],
                    ["TESTUSN001", "NO_SUCH_SUBJECT"],
                    ["TESTUSN003", "TST501"],
                    ["TESTUSN001", "TST502"],
                    ["TESTUSN001", "TST502"],
                ],
                "attendance.csv": [
                    ["TESTUSN001", "TST501", "11", "10", "2026-12-30"],
                    ["TESTUSN001", "TST501", "8", "10", "not-a-date"],
                ],
                "assignments.csv": [
                    ["TST501", "Bad Deadline", "desc", "2027-01-01T00:00:00"],
                    ["TST501", "Lab 1", "Different description", "2027-06-01T12:00:00Z"],
                ],
                "assignment_status.csv": [
                    ["TESTUSN001", "TST501", "Lab 1", "completed", "not-a-time"],
                    ["TESTUSN001", "TST501", "Lab 1", "completed", "2026-12-29T10:00:00"],
                    ["TESTUSN001", "TST501", "Lab 1", "bogus", ""],
                    ["TESTUSN002", "TST501", "Lab 1", "upcoming", ""],
                    ["TESTUSN002", "TST501", "Lab 1", "upcoming", ""],
                ],
            },
        )
        temp_conn = await asyncpg.connect(temp_async_dsn)
        try:
            before_invalid = await database_fingerprint(temp_conn)
        finally:
            await temp_conn.close()
        rc, output = await run_utility(invalid_dir, temp_async_dsn)
        check(rc == 1, f"invalid dataset should fail validation:\n{output}")
        expected_fragments = [
            "subjects.csv:3: ERROR: conflicting duplicate subject_code 'TST502'",
            "subjects.csv:4: ERROR: placeholder/example row rejected",
            "enrollments.csv:2: ERROR: student_usn 'NO_SUCH_USN' does not match",
            "enrollments.csv:3: ERROR: subject_code 'NO_SUCH_SUBJECT' does not exist",
            "enrollments.csv:4: ERROR: semester mismatch",
            "enrollments.csv:6: ERROR: duplicate enrollment",
            "attendance.csv:2: ERROR: attended_classes (11) cannot exceed total_classes (10)",
            "attendance.csv:3: ERROR: as_of_date must use format YYYY-MM-DD",
            "assignments.csv:2: ERROR: deadline must include an explicit timezone",
            "assignments.csv:3: ERROR: existing assignment",
            "assignment_status.csv:2: ERROR: submitted_at must be a valid ISO-8601",
            "assignment_status.csv:3: ERROR: submitted_at must include an explicit timezone",
            "assignment_status.csv:4: ERROR: status must be exactly one of",
            "assignment_status.csv:6: ERROR: duplicate assignment status",
        ]
        for fragment in expected_fragments:
            check(fragment in output, f"missing validation error fragment: {fragment!r}\n{output}")
        temp_conn = await asyncpg.connect(temp_async_dsn)
        try:
            after_invalid = await database_fingerprint(temp_conn)
        finally:
            await temp_conn.close()
        check(before_invalid == after_invalid, "invalid dry-run modified the temp database")

        # 3. Existing records require --update-existing, and updates preserve identity/announced_at.
        update_dir = data_root / "updates"
        write_dataset(
            update_dir,
            {
                "subjects.csv": [["TST501", "Testing Subject Renamed", "5", "2026-2027"]],
                "enrollments.csv": [["TESTUSN001", "TST501"], ["TESTUSN002", "TST501"]],
                "attendance.csv": [["TESTUSN001", "TST501", "9", "10", "2026-12-30"]],
                "assignments.csv": [["TST501", "Lab 1", "Updated lab", "2027-06-01T12:00:00Z"]],
                "assignment_status.csv": [
                    ["TESTUSN001", "TST501", "Lab 1", "completed", "2026-12-29T11:00:00Z"]
                ],
            },
        )
        temp_conn = await asyncpg.connect(temp_async_dsn)
        try:
            before_update = await database_fingerprint(temp_conn)
            announced_before = await temp_conn.fetchval(
                "SELECT announced_at FROM assignments WHERE title = 'Lab 1'"
            )
        finally:
            await temp_conn.close()
        rc, output = await run_utility(update_dir, temp_async_dsn, "--apply")
        check(rc == 1, f"updates without flag should fail:\n{output}")
        check("--update-existing" in output, "update conflict should mention --update-existing")
        temp_conn = await asyncpg.connect(temp_async_dsn)
        try:
            after_rejected_update = await database_fingerprint(temp_conn)
        finally:
            await temp_conn.close()
        check(before_update == after_rejected_update, "rejected update changed temp database")

        rc, output = await run_utility(
            update_dir, temp_async_dsn, "--apply", "--update-existing"
        )
        check(rc == 0, f"explicit updates failed:\n{output}")
        temp_conn = await asyncpg.connect(temp_async_dsn)
        try:
            state = await fetch_temp_state(temp_conn)
            check(state["subjects"][0]["subject_name"] == "Testing Subject Renamed", "subject name was not updated")
            attendance_map = {
                row["student_subject_id"]: (row["attended_classes"], row["total_classes"])
                for row in state["attendance"]
            }
            check((9, 10) in attendance_map.values(), "attendance update not applied")
            check(len(state["attendance"]) == 2, "attendance count changed unexpectedly")
            check(state["assignments"][0]["description"] == "Updated lab", "assignment description not updated")
            check(state["assignments"][0]["announced_at"] == announced_before, "announced_at changed during update")
            completed = [row for row in state["student_assignments"] if row["status"] == "completed"]
            check(len(completed) == 1, "completed status count unexpected")
            check(completed[0]["submitted_at"] is not None, "submitted_at was not updated")
            check(len(state["enrollments"]) == 2, "enrollment count changed during updates")
            check(
                [(r["usn"], r["semester_id"]) for r in state["students"]]
                == [("TESTUSN001", semester_ids[5]), ("TESTUSN002", semester_ids[5]), ("TESTUSN003", semester_ids[3])],
                "student semester assignments changed during updates",
            )
            after_update = await database_fingerprint(temp_conn)
        finally:
            await temp_conn.close()
        rc, output = await run_utility(
            update_dir, temp_async_dsn, "--apply", "--update-existing"
        )
        check(rc == 0, f"repeated update apply failed:\n{output}")
        check("(none)" in output, "repeated update apply was not a no-op")
        temp_conn = await asyncpg.connect(temp_async_dsn)
        try:
            after_update_repeat = await database_fingerprint(temp_conn)
        finally:
            await temp_conn.close()
        check(after_update == after_update_repeat, "repeated update apply changed data")

        # Subject semester changes remain blocked when references exist.
        semester_change_dir = data_root / "subject_semester_change"
        write_dataset(
            semester_change_dir,
            {"subjects.csv": [["TST501", "Testing Subject Renamed", "7", "2026-2027"]]},
        )
        rc, output = await run_utility(
            semester_change_dir, temp_async_dsn, "--apply", "--update-existing"
        )
        check(rc == 1, f"subject semester change with references should fail:\n{output}")
        check("cannot change semester for subject 'TST501'" in output, "missing blocked semester change error")

        # 4. Unexpected failure rolls back all earlier writes in the transaction.
        rollback_dir = data_root / "rollback"
        write_dataset(
            rollback_dir,
            {
                "subjects.csv": [["TST503", "Rollback Subject", "5", "2026-2027"]],
                "enrollments.csv": [["TESTUSN001", "TST503"]],
                "attendance.csv": [["TESTUSN001", "TST503", "2", "3", "2026-12-30"]],
                "assignments.csv": [["TST503", "Rollback Assignment", "", "2027-06-01T12:00:00Z"]],
                "assignment_status.csv": [["TESTUSN001", "TST503", "Rollback Assignment", "upcoming", ""]],
            },
        )
        temp_conn = await asyncpg.connect(temp_async_dsn)
        try:
            await temp_conn.execute(
                """
                CREATE OR REPLACE FUNCTION test_force_rollback() RETURNS trigger AS $$
                BEGIN
                    RAISE EXCEPTION 'forced test failure';
                END;
                $$ LANGUAGE plpgsql
                """
            )
            await temp_conn.execute(
                """
                CREATE TRIGGER test_force_rollback_trigger
                BEFORE INSERT ON student_assignments
                FOR EACH ROW EXECUTE FUNCTION test_force_rollback()
                """
            )
            before_rollback = await database_fingerprint(temp_conn)
        finally:
            await temp_conn.close()
        rc, output = await run_utility(rollback_dir, temp_async_dsn, "--apply")
        check(rc == 1, f"forced failure should fail:\n{output}")
        check("transaction rolled back" in output, "rollback not reported")
        check("forced test failure" in output, "forced failure not surfaced")
        temp_conn = await asyncpg.connect(temp_async_dsn)
        try:
            after_rollback = await database_fingerprint(temp_conn)
            check(before_rollback == after_rollback, "transaction did not roll back all writes")
            check(
                await temp_conn.fetchval("SELECT count(*) FROM subjects WHERE subject_code = 'TST503'") == 0,
                "rolled-back subject persisted",
            )
            await temp_conn.execute("DROP TRIGGER test_force_rollback_trigger ON student_assignments")
            await temp_conn.execute("DROP FUNCTION test_force_rollback()")
        finally:
            await temp_conn.close()

        # 5. Illustrative template rows themselves are rejected and never imported.
        temp_conn = await asyncpg.connect(temp_async_dsn)
        try:
            before_templates = await database_fingerprint(temp_conn)
        finally:
            await temp_conn.close()
        rc, output = await run_utility(TEMPLATE_DIR, temp_async_dsn)
        check(rc == 1, f"template example rows should be rejected:\n{output}")
        check(output.count("placeholder/example row rejected") == 5, f"expected 5 rejected example rows:\n{output}")
        temp_conn = await asyncpg.connect(temp_async_dsn)
        try:
            after_templates = await database_fingerprint(temp_conn)
        finally:
            await temp_conn.close()
        check(before_templates == after_templates, "template example rows changed temp database")

        # 6. Existing application database fingerprint must be identical before/after tests.
        app_conn = await asyncpg.connect(app_async_dsn)
        try:
            async with app_conn.transaction(readonly=True):
                app_fingerprint_after = await database_fingerprint(app_conn)
        finally:
            await app_conn.close()
        check(
            app_fingerprint_before == app_fingerprint_after,
            "existing application database fingerprint changed during tests",
        )

        print("PASS: dry-run does not modify database")
        print("PASS: valid import creates subjects, enrollments, attendance, assignments, and student assignments")
        print("PASS: invalid USNs, subject codes, semester mismatches, duplicates, placeholders, counts, deadlines, timestamps, and statuses are rejected")
        print("PASS: existing-record updates require --update-existing and preserve identity/announced_at")
        print("PASS: unexpected failure rolls back the whole transaction")
        print("PASS: repeated import is idempotent")
        print("PASS: illustrative template rows are rejected")
        print("PASS: existing application database fingerprint is unchanged")
        return 0
    finally:
        await admin_conn.close()
        temp_workdir.cleanup()
        if created:
            cleanup_conn = await asyncpg.connect(admin_dsn)
            try:
                await cleanup_conn.execute(f'DROP DATABASE IF EXISTS "{temp_db_name}" WITH (FORCE)')
            finally:
                await cleanup_conn.close()


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
