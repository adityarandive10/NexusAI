from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException, status
from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.membership import Membership
from app.models.organization import Organization
from app.models.workspace import Workspace
from app.models.workspace_membership import WorkspaceMembership
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.schemas import AuthenticatedUser

ORGANIZATION_ROLES = frozenset({"owner", "admin", "member"})
WORKSPACE_ROLES = frozenset({"admin", "editor", "viewer"})


def require_organization_roles(*allowed_roles: str):
    _validate_roles(allowed_roles, ORGANIZATION_ROLES, "organization")

    def dependency(
        organization_id: UUID,
        current_user: Annotated[AuthenticatedUser, Depends(get_current_user)],
        db: Annotated[Session, Depends(get_db)],
    ) -> Membership:
        membership = db.scalar(
            select(Membership)
            .join(Organization, Organization.id == Membership.organization_id)
            .where(
                Membership.organization_id == organization_id,
                Membership.user_id == current_user.id,
                Membership.is_active.is_(True),
                Organization.is_active.is_(True),
            )
        )
        if membership is None or membership.role not in allowed_roles:
            raise _forbidden()
        return membership

    return dependency


def require_workspace_roles(*allowed_roles: str):
    _validate_roles(allowed_roles, WORKSPACE_ROLES, "workspace")

    def dependency(
        workspace_id: UUID,
        current_user: Annotated[AuthenticatedUser, Depends(get_current_user)],
        db: Annotated[Session, Depends(get_db)],
    ) -> WorkspaceMembership:
        membership = db.scalar(
            select(WorkspaceMembership)
            .join(
                Membership,
                and_(
                    Membership.organization_id
                    == WorkspaceMembership.organization_id,
                    Membership.id == WorkspaceMembership.membership_id,
                ),
            )
            .join(
                Workspace,
                and_(
                    Workspace.organization_id
                    == WorkspaceMembership.organization_id,
                    Workspace.id == WorkspaceMembership.workspace_id,
                ),
            )
            .join(Organization, Organization.id == Workspace.organization_id)
            .where(
                WorkspaceMembership.workspace_id == workspace_id,
                WorkspaceMembership.is_active.is_(True),
                Membership.user_id == current_user.id,
                Membership.is_active.is_(True),
                Workspace.is_active.is_(True),
                Organization.is_active.is_(True),
            )
        )
        if membership is None or membership.role not in allowed_roles:
            raise _forbidden()
        return membership

    return dependency


def _validate_roles(
    requested_roles: tuple[str, ...],
    valid_roles: frozenset[str],
    scope: str,
) -> None:
    if not requested_roles or not set(requested_roles) <= valid_roles:
        raise ValueError(f"At least one valid {scope} role must be specified")


def _forbidden() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Insufficient permissions",
    )
