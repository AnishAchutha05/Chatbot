from __future__ import annotations

import argparse
import asyncio
import json
import sys
from collections import Counter
from pathlib import Path

from sqlalchemy import select

# Ensure backend/ is importable when run as script
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.db.models import ExamFAQ  # noqa: E402
from app.db.session import AsyncSessionLocal  # noqa: E402
from app.services.credential_service import credential_service  # noqa: E402
from app.services.embedding_service import embedding_service  # noqa: E402

REQUIRED_FIELDS = {
    "id", "question", "answer", "subject", "topic", "difficulty", "grade_level",
    "keywords", "explanation", "example", "content_type", "source_type"
}
EXPECTED_SUBJECTS = [
    "Mathematics", "Physics", "Chemistry", "Biology", "English",
    "History", "Geography", "Civics", "Economics", "Computer Science"
]


def validate_record(rec: dict) -> list[str]:
    errors = []
    for field in REQUIRED_FIELDS:
        val = rec.get(field)
        if field == "keywords":
            if not isinstance(val, list) or len(val) == 0:
                errors.append("keywords must be a non-empty list")
        elif not str(val or "").strip():
            errors.append(f"missing {field}")
    if rec.get("subject") and rec["subject"] not in EXPECTED_SUBJECTS:
        errors.append(f"unexpected subject: {rec.get('subject')}")
    return errors


def validate_dataset(data: list[dict]) -> list[str]:
    errors = []
    if len(data) != 100:
        errors.append(f"expected 100 records, got {len(data)}")
    counts = Counter(r.get("subject") for r in data)
    for subj in EXPECTED_SUBJECTS:
        if counts.get(subj, 0) != 10:
            errors.append(f"subject '{subj}' has {counts.get(subj, 0)} records (expected 10)")
    ids = [r.get("id") for r in data]
    dupes = [k for k, v in Counter(ids).items() if v > 1]
    if dupes:
        errors.append(f"duplicate ids: {dupes[:5]}")
    return errors


async def get_gemini_api_key(workspace_id: str) -> str:
    async with AsyncSessionLocal() as session:
        key = await credential_service.get_provider_key(session, workspace_id, "gemini")
    if not key:
        raise RuntimeError(
            f"No Gemini API key configured for workspace '{workspace_id}'. "
            "Configure Gemini in app Settings first."
        )
    return key


async def seed(path: Path, workspace_id: str, dry_run: bool = False) -> int:
    data = json.loads(path.read_text())
    if not isinstance(data, list):
        raise RuntimeError("Academic FAQ JSON must be a list of records.")

    ds_errors = validate_dataset(data)
    if ds_errors:
        print("Dataset validation errors:")
        for e in ds_errors:
            print(f"- {e}")
        return 1

    api_key = None if dry_run else await get_gemini_api_key(workspace_id)
    ok = updated = inserted = failed = 0

    for rec in data:
        faq_id = rec.get("id")
        errors = validate_record(rec)
        if errors:
            print(f"[FAIL] {faq_id or '<no-id>'}: {', '.join(errors)}")
            failed += 1
            continue

        question = rec["question"].strip()
        answer = rec["answer"].strip()
        subject = rec["subject"].strip()
        topic = rec["topic"].strip()
        difficulty = rec["difficulty"].strip()
        grade_level = rec["grade_level"].strip()
        keywords = rec.get("keywords") or []
        explanation = rec.get("explanation")
        example = rec.get("example")
        content_type = rec.get("content_type")
        source_type = rec.get("source_type")
        source = rec.get("source") or "Simulated educational content (not official board material)"
        category = rec.get("category") or subject
        is_active = bool(rec.get("is_active", True))

        try:
            if dry_run:
                print(f"[OK] {faq_id} (validated)")
                ok += 1
                continue

            embed_text = (
                f"Subject: {subject}\nTopic: {topic}\nDifficulty: {difficulty}\n"
                f"Question: {question}\nAnswer: {answer}\nExplanation: {explanation or ''}\n"
                f"Example: {example or ''}\nKeywords: {', '.join(map(str, keywords))}"
            )
            embedding = await embedding_service.embed_document(embed_text, api_key=api_key)

            async with AsyncSessionLocal() as session:
                existing = await session.get(ExamFAQ, faq_id)
                payload = dict(
                    question=question, answer=answer, embedding=embedding, category=category,
                    keywords=keywords, source=source, regulation_year=rec.get("regulation_year"),
                    is_active=is_active, subject=subject, topic=topic, difficulty=difficulty,
                    grade_level=grade_level, explanation=explanation, example=example,
                    content_type=content_type, source_type=source_type,
                )
                if existing:
                    for k, v in payload.items():
                        setattr(existing, k, v)
                    action = "updated"
                    updated += 1
                else:
                    session.add(ExamFAQ(id=faq_id, **payload))
                    action = "inserted"
                    inserted += 1
                await session.commit()
            print(f"[OK] {faq_id} ({action})")
            ok += 1
        except Exception as e:
            print(f"[FAIL] {faq_id}: {e}")
            failed += 1

    print(f"\nDone. success={ok} inserted={inserted} updated={updated} failed={failed} total={len(data)}")
    return 0 if failed == 0 else 1


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed academic FAQs into PostgreSQL (Gemini embeddings).")
    parser.add_argument("--file", default=str(BACKEND_DIR / "data" / "academic_faqs.json"))
    parser.add_argument("--workspace-id", default="local-workspace")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    path = Path(args.file)
    if not path.exists():
        print(f"FAQ file not found: {path}")
        sys.exit(1)
    sys.exit(asyncio.run(seed(path, args.workspace_id, args.dry_run)))


if __name__ == "__main__":
    main()
