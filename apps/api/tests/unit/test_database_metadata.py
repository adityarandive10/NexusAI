from app.db.base import Base


def test_all_identity_tables_are_registered():
    expected = {
        "users",
        "user_identities",
        "organizations",
        "memberships",
        "workspaces",
        "workspace_memberships",
        "documents",
        "document_chunks",
        "conversations",
        "messages",
    }

    assert set(Base.metadata.tables.keys()) == expected
