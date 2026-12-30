"""Small shared helpers for private admin endpoints."""

from __future__ import annotations

import math

from app.admin.schemas import PageMeta


def page_meta(*, total: int, page: int, page_size: int) -> PageMeta:
    return PageMeta(
        page=page,
        page_size=page_size,
        total=total,
        total_pages=max(1, math.ceil(total / page_size)) if total else 0,
    )


def percentage(attended: int, total: int) -> float:
    if total <= 0:
        return 0.0
    return round((attended / total) * 100, 2)
