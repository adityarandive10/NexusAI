"""Add revocation flags to external and workspace memberships.

Revision ID: b7e5c4a1d92f
Revises: a41c6d9e3f20
Create Date: 2026-11-25
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "b7e5c4a1d92f"
down_revision: str | Sequence[str] | None = "a41c6d9e3f20"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "user_identities",
        sa.Column(
            "is_active",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
    )
    op.add_column(
        "workspace_memberships",
        sa.Column(
            "is_active",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_column("workspace_memberships", "is_active")
    op.drop_column("user_identities", "is_active")
