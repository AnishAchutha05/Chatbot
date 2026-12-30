# Academic Data CSV Templates and Controlled Importer

This folder contains data-preparation templates and a standalone, transaction-based import utility. The utility is **not run automatically** and nothing in these files has been imported into the application database.

> **Safety rule:** every template contains one clearly marked illustrative example row using `EXAMPLE_` values and/or `2099` dates. **Delete the example row before preparing a real file.** The importer explicitly rejects placeholder/example rows. Never replace example values with guessed student, subject, attendance, or assignment information.

## Files

| File | Purpose |
|---|---|
| `subjects.csv` | Subject catalog and subject-to-semester mapping |
| `enrollments.csv` | Student-to-subject enrollment mapping |
| `attendance.csv` | Aggregate attendance totals per student and subject |
| `assignments.csv` | Assignment definitions and deadlines |
| `assignment_status.csv` | Per-student completion/submission status for assignments |
| `import_academic_data.py` | Standalone validation and import utility (dry-run by default) |
| `tests/test_import_academic_data.py` | Integration tests using a disposable temporary database |

## Controlled importer usage

Run from the repository root with the backend virtual environment Python. The utility reads `DATABASE_URL` from the process environment first and otherwise from the repository `.env` (or `--env-file PATH`). It never prints the database password or queries/writes student credentials.

### 1. Dry-run (default; recommended first)

```bash
backend/.venv/bin/python academic-data-templates/import_academic_data.py \
  --data-dir academic-data-templates
```

Dry-run opens a **read-only database transaction**, validates all five CSV files, prints errors/warnings, lists every record that would be created or updated, prints a summary, and exits without modifying anything.

### 2. Actual import

```bash
backend/.venv/bin/python academic-data-templates/import_academic_data.py \
  --data-dir academic-data-templates \
  --apply
```

`--apply` is required to write. All changes run inside one database transaction. Validation must pass before any write occurs; any validation error aborts the import with zero changes. If an unexpected database error occurs, the transaction is rolled back and the process exits non-zero.

### 3. Apply documented updates to existing records

```bash
backend/.venv/bin/python academic-data-templates/import_academic_data.py \
  --data-dir academic-data-templates \
  --apply \
  --update-existing
```

Without `--update-existing`, any CSV value that differs from an existing subject, attendance count, assignment description/deadline, or student-assignment status is reported as a validation error. `--update-existing` only enables the specific updates documented below; it never enables deletes, unenrollment, credential changes, or student semester changes.

### Exit codes and files

- `0`: successful dry-run or committed apply.
- `1`: validation failure, aborted apply, or rolled-back transaction.
- `2`: configuration, missing argument, or connection error.
- All five CSV files must exist in `--data-dir`; a valid file with only its header row means “no rows for this file,” which allows staged imports.
- CSV row numbers in errors are physical line numbers: the header is line 1, so the first data row is line 2.
- All detected validation errors are printed as `filename:line: ERROR: message`; errors in one row do not hide other file errors.
- The utility uses only existing Python dependencies (`asyncpg`, optional `python-dotenv`) and does not require the application virtualenv to be on `PYTHONPATH`.

## Supported import operations

Rows are always processed in dependency order: **subjects → enrollments → attendance → assignments → student assignments/status**. Attendance and assignments require existing or same-run planned enrollments. Existing records are preserved unless `--update-existing` is supplied.

| CSV | Create behavior | Update behavior with `--update-existing` | Never does |
|---|---|---|---|
| `subjects.csv` | Creates a subject when its code is absent. | Updates `subject_name`; updates `semester_id` only when the subject has no existing enrollments, assignments, or syllabus documents. | Change `subject_code`, create branches/academic years/semesters, or change a subject semester after it has references. |
| `enrollments.csv` | Creates a `student_subjects` row when absent and semester roles match. | No update operation exists; exact existing rows are unchanged. | Unenroll/delete, change student semester/branch, create students, or enroll students whose semester differs from the subject semester. |
| `attendance.csv` | Creates one aggregate `attendance` row per enrollment. | Overwrites `attended_classes`, `total_classes`, and `updated_at` for an existing row. | Store `as_of_date`, create session/date-level attendance, or create enrollment. |
| `assignments.csv` | Creates an assignment with `announced_at = now()` and creates `student_assignments` (`upcoming`) for all currently enrolled and same-run planned enrolled students. | Updates `description` and `deadline`; preserves `announced_at` and assignment identity. | Backdate `announced_at`, change subject/title identity, delete assignments, or create duplicate titles. |
| `assignment_status.csv` | Creates a missing `student_assignments` row for an existing assignment/enrollment with the CSV status and `submitted_at`. | Updates `status` and `submitted_at` of an existing `student_assignments` row. | Delete assignment records, change enrollment, or store unsupported fields. |

Additional consistency behavior:

- Creating a new enrollment also creates missing `student_assignments` rows for all assignments already in that subject, matching the Admin Portal enrollment behavior.
- Re-running the same files is idempotent: exact matches are reported as unchanged and produce no writes.
- No SQL `DELETE` is executed. No existing student, subject, enrollment, attendance, assignment, or credential is deleted.
- Student credentials, passwords, admin accounts, refresh tokens, syllabus documents, and audit logs are never read or written by the importer.

## CSV conventions and validation rules

- Save files as **UTF-8 CSV** (BOM allowed) with a single exact header row using the column names shown.
- Header names and order must match exactly. Blank rows, wrong column counts, malformed CSV, missing files, and duplicate/conflicting records are errors.
- Placeholder/example rows containing tokens such as `EXAMPLE`, `EXAMPLE_`, `DO_NOT_IMPORT`, `PLACEHOLDER`, `DELETE THIS EXAMPLE ROW`, or a `2099-...` example date are rejected with their filename and line number.
- Text identifiers are trimmed; student USNs and subject codes are also uppercased for matching. There is no fuzzy matching or automatic correction of mismatched values: unmatched USNs/codes are errors.
- Any validation error prevents all writes in both dry-run and apply modes.

### 1. `subjects.csv`

```csv
subject_code,subject_name,semester_number,academic_year
```

| Column | Required | Validation |
|---|---|---|
| `subject_code` | Yes | Non-empty after trim/uppercase, at most 50 characters, unique within the file and globally in `subjects`. |
| `subject_name` | Yes | Non-empty after trim, at most 255 characters. |
| `semester_number` | Yes | Positive integer that must match an existing `semesters.semester_number` for the supplied academic year. |
| `academic_year` | Yes | Format `YYYY-YYYY` with start year before end year; must match an existing `academic_years.start_year`/`end_year` pair. |

- The importer cannot create branches, academic years, or semesters. Confirm those exist first.
- Existing subject differences are errors unless `--update-existing` is given. Semester changes remain blocked when the subject has existing enrollments, assignments, or syllabus documents.

### 2. `enrollments.csv`

```csv
student_usn,subject_code
```

| Column | Required | Validation |
|---|---|---|
| `student_usn` | Yes | Must match exactly one existing student after trim/uppercase normalization. Students are never created. |
| `subject_code` | Yes | Must match an existing subject or a subject planned in the same run's `subjects.csv`. |

- The `(student, subject)` pair must be unique within the file and not conflict with duplicates.
- The student's existing `students.semester_id` must equal the subject's `subjects.semester_id`; mismatches are errors and are never corrected.
- This file never changes student semester assignments.

### 3. `attendance.csv`

```csv
student_usn,subject_code,attended_classes,total_classes,as_of_date
```

| Column | Required | Validation |
|---|---|---|
| `student_usn` | Yes | Existing student. |
| `subject_code` | Yes | Existing or same-run planned subject. |
| `attended_classes` | Yes | Non-negative integer. |
| `total_classes` | Yes | Non-negative integer greater than or equal to `attended_classes`. |
| `as_of_date` | Yes | Real ISO date `YYYY-MM-DD`; validated only as source provenance and **not stored in the database**. |

- Requires an existing or same-run planned enrollment for `(student, subject)`, and student/subject semesters must match.
- One aggregate record per `(student, subject)` pair. There is no session/date-level attendance model.
- Duplicate rows with identical values are reported as duplicates; rows for the same pair with different values are reported as conflicting duplicates.
- Existing differing counts require `--update-existing`; updating overwrites the aggregate counts and `updated_at`, preserving the row's identity.

### 4. `assignments.csv`

```csv
subject_code,title,description,deadline
```

| Column | Required | Validation |
|---|---|---|
| `subject_code` | Yes | Existing or same-run planned subject with at least one existing or same-run planned enrollment. |
| `title` | Yes | Non-empty after trim, at most 255 characters; unique within the file and unambiguous among existing assignments for that subject. |
| `description` | No | Optional text, at most 5,000 characters; blank is stored as null. |
| `deadline` | Yes | Valid ISO-8601 date-time with explicit timezone or UTC `Z`; stored normalized to UTC. |

- Creating an assignment sets `announced_at` to current server/application import time. Historical announcement backdating is not supported.
- Assignment identity for matching is `(subject_code, trimmed title)`. Duplicate titles in one file are rejected; duplicate existing database titles for the same subject are reported as ambiguous and block dependent rows.
- Creating an assignment creates missing per-student assignment rows with status `upcoming` for enrolled students, consistent with the Admin Portal.
- Existing description/deadline differences require `--update-existing`; identity and `announced_at` are preserved.

### 5. `assignment_status.csv`

```csv
student_usn,subject_code,assignment_title,status,submitted_at
```

| Column | Required | Validation |
|---|---|---|
| `student_usn` | Yes | Existing student enrolled (or same-run planned enrolled) in the subject; student/subject semesters must match. |
| `subject_code` | Yes | Existing or same-run planned subject. |
| `assignment_title` | Yes | Must uniquely match an existing or same-run planned assignment title for that subject. |
| `status` | Yes | Exactly lowercase `upcoming`, `completed`, or `missed`. |
| `submitted_at` | No | Blank, or a valid ISO-8601 date-time with explicit timezone/UTC `Z`; normalized to UTC. |

- Multiple status rows targeting the same `(student, subject, assignment)` are rejected as duplicates/conflicts.
- `submitted_at` must be blank for `upcoming` and `missed`; it must not be in the future.
- `completed` may have a blank `submitted_at` (the schema allows status `completed` without a timestamp), but a warning is printed because no submission timestamp is stored.
- Status/deadline consistency is validated at import time: `upcoming` requires a future deadline; `missed` requires a past deadline; `completed` is allowed for any deadline.
- Missing student-assignment rows are created with the CSV's final status/submitted value. Existing differing rows require `--update-existing`.
- Because `upcoming`/`missed` validation depends on the current time, re-running a status file after its deadlines pass may require updating statuses from `upcoming` to `missed` or `completed`.

## How student USNs and subject codes are validated

- **Student USN:** trim whitespace, normalize to uppercase, and require an exact match to exactly one existing `students.usn` after normalization. The importer never creates or modifies students.
- **Subject code:** trim whitespace, normalize to uppercase, match an existing `subjects.subject_code` or a `subjects.csv` row in the same run, and require uniqueness. Subject codes remain globally unique and single-semester in the schema.
- **No silent correction:** unknown USNs, unknown subject codes, ambiguous exact matches, duplicates, and semester mismatches are rejected with file and line context. They are never auto-created, auto-corrected, or repaired.
- **Cross-file checks:** references are validated against both existing database rows and valid same-run planned rows. Attendance and assignment status require enrollment; assignment creation requires at least one enrolled student; status rows require an assignment.

## Admin Portal coverage versus controlled import

| Data | Admin Portal support | Safe route |
|---|---|---|
| `subjects.csv` | Manual create/edit via Subjects; cannot manage branches/years/semesters. | Importer creates/updates subjects when reference semesters exist. |
| `enrollments.csv` | Manual enroll/unenroll one student at a time; no semester enforcement or bulk import. | Importer adds enrollments only when student/subject semesters match; never deletes. |
| `attendance.csv` | Manual aggregate upsert per enrollment via Attendance. | Importer creates/updates aggregate counts; `as_of_date` remains external. |
| `assignments.csv` | Manual create/edit/delete via Assignments; `announced_at` auto-set now. | Importer creates/updates description/deadline only; never backdates `announced_at`. |
| `assignment_status.csv` | **Not supported** — no UI/API to set `completed` or `submitted_at`. | Importer supports status/submitted_at via controlled CSV import; existing rows require `--update-existing`. |
| Branches, academic years, semesters | Read-only reference data in the portal. | Still requires controlled database provisioning; not covered by the importer. |
| Historical `announced_at` | Not supported; always set to now on creation. | Still requires a separate controlled provisioning decision; not covered by the importer. |

The importer is a standalone controlled tool, not a new Admin Portal or backend feature. It does not write audit-log entries; retain dry-run/apply output and source CSV files as operational records.

## Current database schema limitations

1. **Subjects are single-semester and globally unique by code.** There is no branch-specific mapping or multi-semester reuse of the same code.
2. **Base reference data has no Admin Portal or importer management workflow.** Branches, academic years, and semesters must already exist.
3. **Attendance is aggregate only.** One row per student-subject enrollment stores attended/total counts; no dates, sessions, or `as_of_date` storage exists.
4. **Assignment titles are not unique by schema.** The importer treats duplicate existing titles within one subject as ambiguous and blocks dependent rows; it does not invent disambiguation.
5. **Assignment announcement time is automatic.** New assignments get `announced_at = now()`; `--update-existing` does not alter it.
6. **Student-assignment status is now importable via this standalone tool**, but remains unavailable in the Admin Portal; the schema allows `completed` without `submitted_at`.
7. **No deletes or unenrollment are supported.** Removing records requires a separate deliberate workflow; this importer never deletes academic records.
8. **No CSV import exists inside the application/Admin Portal.** The only app file upload is syllabus PDF ingestion, which is unrelated to this utility.

## Testing

Run the integration tests from the repository root:

```bash
backend/.venv/bin/python academic-data-templates/tests/test_import_academic_data.py
```

The tests:

- Create a randomly named disposable PostgreSQL database on the server configured by `DATABASE_URL`/`.env`, run the repository's Alembic migrations there, seed only disposable test records, and drop the database afterward. The database role needs `CREATE DATABASE` privilege.
- Use no application student, subject, or academic data for imports.
- Verify dry-run leaves the database unchanged.
- Verify valid creation of subjects, enrollments, attendance, assignments, and student-assignment rows.
- Verify invalid USNs, invalid subject codes, semester mismatches, duplicate/conflicting records, placeholder rows, invalid attendance counts, timezone-less deadlines/timestamps, and invalid assignment statuses are rejected.
- Verify existing-record updates require `--update-existing`, preserve `announced_at`, and remain idempotent on re-run.
- Verify unexpected database failure rolls back the entire transaction, including earlier created rows.
- Verify all five illustrative template rows are rejected.
- Fingerprint every public table of the existing application database before and after tests and assert it is unchanged.

## Recommended preparation order

1. Confirm existing branches, academic year, semesters, and the imported students' semester assignments against institution records.
2. Supply and validate `subjects.csv`.
3. Supply and validate `enrollments.csv`.
4. Supply and validate `attendance.csv` and `assignments.csv`.
5. Supply and validate `assignment_status.csv`.
6. Run the importer in dry-run mode; resolve every error and warning; confirm the printed database target and summary.
7. Re-run dry-run and apply with `--apply` only after review. Use `--update-existing` only for explicitly reviewed updates to existing records.
8. Keep source CSV files, `as_of_date` provenance, and dry-run/apply output as operational records.

## Unresolved data requirements

Before real population, the institution must still confirm/provide:

- Official subject codes, names, and semester mappings for each existing semester and academic year.
- Whether the existing `CS501 — Software Engineering` mapping should remain.
- Exact USN-to-subject enrollment lists aligned with each student's existing semester assignment.
- Aggregate attendance totals (`attended_classes`, `total_classes`) and an `as_of_date` reference.
- Assignment titles, optional descriptions, and timezone-qualified deadlines.
- Assignment completion/submission records, including actual `submitted_at` values where available.
- Any additional branch, academic year, or semester reference data, which neither the Admin Portal nor this importer can create.
- Confirmation whether historical `announced_at` timestamps are required; they are not supported by this importer or the portal.
