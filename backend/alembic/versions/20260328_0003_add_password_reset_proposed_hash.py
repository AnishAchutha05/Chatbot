"""Store proposed password hashes and allow system/student audit entries.

Revision ID: 20260328_0003
Revises: 20260328_0002
Create Date: 2026-12-29
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "20260328_0003"
down_revision: Union[str, Sequence[str], None] = "20260328_0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "password_reset_requests",
        sa.Column("proposed_password_hash", sa.String(length=255), nullable=True),
    )
    op.alter_column(
        "audit_logs",
        "admin_id",
        existing_type=sa.Integer(),
        nullable=True,
    )


def downgrade() -> None:
    # System/student audit entries cannot be represented once admin_id is NOT NULL.
    op.execute("DELETE FROM audit_logs WHERE admin_id IS NULL")
    op.alter_column(
        "audit_logs",
        "admin_id",
        existing_type=sa.Integer(),
        nullable=False,
    )
    op.drop_column("password_reset_requests", "proposed_password_hash")
