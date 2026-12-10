from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "d9b4c8a12f63"
down_revision: str | Sequence[str] | None = "f2a91e7c6d34"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "conversations",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("workspace_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_conversations"),
        sa.ForeignKeyConstraint(
            ["created_by"],
            ["users.id"],
            ondelete="RESTRICT",
            name="fk_conversations_created_by_users",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "workspace_id"],
            ["workspaces.organization_id", "workspaces.id"],
            ondelete="CASCADE",
            name="fk_conversations_workspace_tenant",
        ),
        sa.UniqueConstraint(
            "organization_id",
            "workspace_id",
            "id",
            name="uq_conversations_tenant_workspace_id",
        ),
    )

    op.create_index(
        "ix_conversations_organization_workspace",
        "conversations",
        ["organization_id", "workspace_id"],
    )

    op.create_index(
        "ix_conversations_created_by",
        "conversations",
        ["created_by"],
    )

    op.create_index(
        "ix_conversations_updated_at",
        "conversations",
        ["updated_at"],
    )

    op.create_table(
        "messages",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("workspace_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("conversation_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("role", sa.Text(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("sequence_number", sa.Integer(), nullable=False),
        sa.Column("metadata", postgresql.JSONB(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_messages"),
        sa.ForeignKeyConstraint(
            ["organization_id", "workspace_id", "conversation_id"],
            [
                "conversations.organization_id",
                "conversations.workspace_id",
                "conversations.id",
            ],
            ondelete="CASCADE",
            name="fk_messages_conversation_tenant",
        ),
        sa.CheckConstraint(
            "role IN ('user', 'assistant', 'system')",
            name="ck_messages_role_valid",
        ),
        sa.CheckConstraint(
            "sequence_number >= 0",
            name="ck_messages_sequence_nonnegative",
        ),
        sa.UniqueConstraint(
            "conversation_id",
            "sequence_number",
            name="uq_messages_conversation_sequence",
        ),
    )

    op.create_index(
        "ix_messages_conversation_created",
        "messages",
        ["conversation_id", "created_at"],
    )

    op.create_index(
        "ix_messages_organization_workspace",
        "messages",
        ["organization_id", "workspace_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_messages_organization_workspace",
        table_name="messages",
    )
    op.drop_index(
        "ix_messages_conversation_created",
        table_name="messages",
    )
    op.drop_table("messages")

    op.drop_index(
        "ix_conversations_updated_at",
        table_name="conversations",
    )
    op.drop_index(
        "ix_conversations_created_by",
        table_name="conversations",
    )
    op.drop_index(
        "ix_conversations_organization_workspace",
        table_name="conversations",
    )
    op.drop_table("conversations")
