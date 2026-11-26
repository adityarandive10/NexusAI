"""Create documents table.

Revision ID: c8f2a6d91b43
Revises: b7e5c4a1d92f
Create Date: 2026-11-27
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "c8f2a6d91b43"
down_revision: str | Sequence[str] | None = "b7e5c4a1d92f"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "documents",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column(
            "organization_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column(
            "workspace_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column(
            "uploaded_by",
            postgresql.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column(
            "original_filename",
            sa.String(length=255),
            nullable=False,
        ),
        sa.Column(
            "file_extension",
            sa.String(length=10),
            nullable=False,
        ),
        sa.Column(
            "content_type",
            sa.String(length=100),
            nullable=False,
        ),
        sa.Column(
            "size_bytes",
            sa.BigInteger(),
            nullable=False,
        ),
        sa.Column(
            "storage_key",
            sa.String(length=512),
            nullable=False,
        ),
        sa.Column(
            "status",
            sa.String(length=20),
            nullable=False,
        ),
        sa.Column(
            "processing_error",
            sa.String(length=500),
            nullable=True,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
        ),
        sa.Column(
            "processed_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.PrimaryKeyConstraint(
            "id",
            name="pk_documents",
        ),
        sa.ForeignKeyConstraint(
            ["uploaded_by"],
            ["users.id"],
            ondelete="RESTRICT",
            name="fk_documents_uploaded_by_users",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "workspace_id"],
            ["workspaces.organization_id", "workspaces.id"],
            ondelete="CASCADE",
            name="fk_documents_workspace_tenant",
        ),
        sa.UniqueConstraint(
            "storage_key",
            name="uq_documents_storage_key",
        ),
        sa.UniqueConstraint(
            "organization_id",
            "workspace_id",
            "id",
            name="uq_documents_tenant_workspace_id",
        ),
        sa.CheckConstraint(
            "size_bytes > 0",
            name="ck_documents_size_positive",
        ),
        sa.CheckConstraint(
            "status IN ('uploaded', 'queued', 'processing', 'completed', 'failed')",
            name="ck_documents_status_valid",
        ),
    )

    op.create_index(
        "ix_documents_organization_workspace",
        "documents",
        ["organization_id", "workspace_id"],
    )

    op.create_index(
        "ix_documents_created_at",
        "documents",
        ["created_at"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_documents_created_at",
        table_name="documents",
    )

    op.drop_index(
        "ix_documents_organization_workspace",
        table_name="documents",
    )

    op.drop_table("documents")
