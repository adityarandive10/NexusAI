from app import models  # noqa: F401
from app.db.base import Base


def test_all_identity_tables_are_registered():
    expected = {
        "users",
        "user_identities",
        "organizations",
        "memberships",
        "workspaces",
        "workspace_memberships",
    }

    assert set(Base.metadata.tables.keys()) == expected


def test_workspace_membership_has_tenant_composite_foreign_keys():
    table = Base.metadata.tables["workspace_memberships"]

    constraint_names = {
        constraint.name
        for constraint in table.foreign_key_constraints
    }

    assert "fk_workspace_memberships_workspace_tenant" in constraint_names
    assert "fk_workspace_memberships_membership_tenant" in constraint_names


def test_membership_has_unique_organization_user_constraint():
    table = Base.metadata.tables["memberships"]

    assert any(
        constraint.name == "uq_memberships_organization_user"
        for constraint in table.constraints
    )


def test_workspace_slug_is_unique_per_organization():
    table = Base.metadata.tables["workspaces"]

    assert any(
        constraint.name == "uq_workspaces_organization_slug"
        for constraint in table.constraints
    )
