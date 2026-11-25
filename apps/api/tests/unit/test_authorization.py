from typing import Annotated
from uuid import uuid4

import pytest
from fastapi import Depends, FastAPI, HTTPException
from fastapi.testclient import TestClient

from app.db.session import get_db
from app.modules.auth.authorization import (
    require_organization_roles,
    require_workspace_roles,
)
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.schemas import AuthenticatedUser


class StaticSession:
    def __init__(self, result=None) -> None:
        self.result = result
        self.statement = None

    def scalar(self, statement):
        self.statement = statement
        return self.result


@pytest.fixture
def principal():
    return AuthenticatedUser(
        id=uuid4(),
        email="user@example.com",
        full_name="User",
        issuer="https://issuer.example.com/",
        subject="provider-subject",
    )


def test_organization_role_guard_allows_explicit_allowed_role(principal):
    membership = type("MembershipResult", (), {"role": "admin"})()
    session = StaticSession(result=membership)
    organization_id = uuid4()
    authorize = require_organization_roles("owner", "admin")

    result = authorize(
        organization_id=organization_id,
        current_user=principal,
        db=session,
    )

    assert result is membership
    sql = str(session.statement)
    assert "memberships.user_id" in sql
    assert "memberships.is_active IS true" in sql
    assert "organizations.is_active IS true" in sql
    assert organization_id in session.statement.compile().params.values()
    assert principal.id in session.statement.compile().params.values()


def test_organization_role_guard_denies_wrong_role_or_missing_membership(
    principal,
):
    organization_id = uuid4()

    for membership in (
        type("MembershipResult", (), {"role": "member"})(),
        None,
    ):
        authorize = require_organization_roles("owner", "admin")
        with pytest.raises(HTTPException) as error:
            authorize(
                organization_id=organization_id,
                current_user=principal,
                db=StaticSession(result=membership),
            )
        assert error.value.status_code == 403


def test_role_guard_factories_reject_empty_or_unknown_role_sets():
    with pytest.raises(ValueError):
        require_organization_roles()
    with pytest.raises(ValueError):
        require_organization_roles("superadmin")
    with pytest.raises(ValueError):
        require_workspace_roles("owner")


def test_workspace_guard_joins_membership_and_workspace_by_tenant(principal):
    access = type("WorkspaceAccess", (), {"role": "editor"})()
    session = StaticSession(result=access)
    workspace_id = uuid4()
    authorize = require_workspace_roles("admin", "editor")

    result = authorize(
        workspace_id=workspace_id,
        current_user=principal,
        db=session,
    )

    assert result is access
    sql = str(session.statement)
    assert "memberships.organization_id = workspace_memberships.organization_id" in sql
    assert "workspaces.organization_id = workspace_memberships.organization_id" in sql
    assert "memberships.user_id" in sql
    assert "memberships.is_active IS true" in sql
    assert "workspace_memberships.is_active IS true" in sql
    assert "workspaces.is_active IS true" in sql
    assert "organizations.is_active IS true" in sql
    params = set(session.statement.compile().params.values())
    assert workspace_id in params
    assert principal.id in params


def test_workspace_guard_denies_missing_membership(principal):
    authorize = require_workspace_roles("viewer")

    with pytest.raises(HTTPException) as error:
        authorize(
            workspace_id=uuid4(),
            current_user=principal,
            db=StaticSession(result=None),
        )

    assert error.value.status_code == 403


@pytest.mark.parametrize(
    ("path", "dependency", "role"),
    [
        (
            "/organizations/{organization_id}",
            require_organization_roles("admin"),
            "admin",
        ),
        (
            "/workspaces/{workspace_id}",
            require_workspace_roles("editor"),
            "editor",
        ),
    ],
)
def test_role_dependencies_bind_to_route_path_and_enforce_roles(
    principal,
    path,
    dependency,
    role,
):
    session = StaticSession(result=type("RoleResult", (), {"role": role})())
    test_app = FastAPI()
    test_app.dependency_overrides[get_current_user] = lambda: principal
    test_app.dependency_overrides[get_db] = lambda: session

    @test_app.get(path)
    def protected_endpoint(
        access: Annotated[object, Depends(dependency)],
    ):
        return {"role": access.role}

    route_id = uuid4()
    response = TestClient(test_app).get(
        path.format(
            organization_id=route_id,
            workspace_id=route_id,
        )
    )

    assert response.status_code == 200
    assert response.json() == {"role": role}
