from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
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


REQUIRED_FIELDS = {"id", "question", "answer", "category"}


def validate_record(rec: dict) -> list[str]:
    errors = []
    for field in REQUIRED_FIELDS:
        if not str(rec.get(field, "")).strip():
            errors.append(f"missing {field}")
    if not isinstance(rec.get("keywords", []), list):
        errors.append("keywords must be a list")
    return errors


async def get_gemini_api_key(workspace_id: str) -> str:
    async with AsyncSessionLocal() as session:
        key = await credential_service.get_provider_key(session, workspace_id, "gemini")
    if not key:
        raise RuntimeError(f"No Gemini API key configured for workspace '{workspace_id}'.")
    return key


async def seed(path: Path, workspace_id: str, dry_run: bool = False) -> int:
    data = json.loads(path.read_text())
    api_key = None if dry_run else await get_gemini_api_key(workspace_id)
    if not isinstance(data, list):
        raise RuntimeError("FAQ JSON must be a list of records.")


    ok = 0
    failed = 0
    for rec in data:
        faq_id = rec.get("id")
        errors = validate_record(rec)
        if errors:
            print(f"[FAIL] {faq_id or '<no-id>'}: {', '.join(errors)}")
            failed += 1
            continue

        question = rec["question"].strip()
        answer = rec["answer"].strip()
        category = rec["category"].strip()
        keywords = rec.get("keywords") or []
        source = rec.get("source")
        regulation_year = rec.get("regulation_year")
        is_active = bool(rec.get("is_active", True))

        try:
            if dry_run:
                print(f"[OK] {faq_id} (validated)")
                ok += 1
                continue

            embed_text = f"Question: {question}\nCategory: {category}\nKeywords: {', '.join(map(str, keywords))}\nAnswer: {answer}"
            embedding = await embedding_service.embed_document(embed_text, api_key=api_key)

            async with AsyncSessionLocal() as session:
                existing = await session.get(ExamFAQ, faq_id)
                if existing:
                    existing.question = question
                    existing.answer = answer
                    existing.category = category
                    existing.keywords = keywords
                    existing.source = source
                    existing.regulation_year = regulation_year
                    existing.is_active = is_active
                    existing.embedding = embedding
                    action = "updated"
                else:
                    session.add(
                        ExamFAQ(
                            id=faq_id,
                            question=question,
                            answer=answer,
                            embedding=embedding,
                            category=category,
                            keywords=keywords,
                            source=source,
                            regulation_year=regulation_year,
                            is_active=is_active,
                        )
                    )
                    action = "inserted"
                await session.commit()
            print(f"[OK] {faq_id} ({action})")
            ok += 1
        except Exception as e:
            print(f"[FAIL] {faq_id}: {e}")
            failed += 1

    print(f"\nDone. success={ok} failed={failed} total={len(data)}")
    return 0 if failed == 0 else 1


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed exam FAQs into PostgreSQL (with embeddings).")
    parser.add_argument("--file", default=str(BACKEND_DIR / "data" / "exam_faqs.json"), help="Path to FAQ JSON file")
    parser.add_argument("--workspace-id", default="local-workspace", help="Workspace ID to read embedding provider API key from")
    parser.add_argument("--dry-run", action="store_true", help="Validate JSON only (no DB/embedding calls)")
    args = parser.parse_args()

    path = Path(args.file)
    if not path.exists():
        print(f"FAQ file not found: {path}")
        sys.exit(1)

    raise_code = asyncio.run(seed(path, args.workspace_id, args.dry_run))
    sys.exit(raise_code)


if __name__ == "__main__":
    main()
