"""Persist extracted document text."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "d9f4b8c2a617"
down_revision: str | Sequence[str] | None = "c8f2a6d91b43"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "documents",
        sa.Column("extracted_text", sa.Text(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("documents", "extracted_text")
