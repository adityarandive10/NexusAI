import json
from datetime import UTC, datetime, timedelta

import jwt
from sqlalchemy import select

from app.core.config import get_settings
from app.db.session import get_session_factory
from app.models.membership import Membership
from app.models.organization import Organization
from app.models.user import User
from app.models.user_identity import UserIdentity
from app.models.workspace import Workspace
from app.models.workspace_membership import WorkspaceMembership
from app.modules.auth.tokens import (
    DEV_AUTH_AUDIENCE,
    DEV_AUTH_ISSUER,
    DEV_AUTH_PREFIX,
    DEV_AUTH_SUBJECT,
)

USER_EMAIL = "developer@nexusai.local"
USER_NAME = "NexusAI Development User"
ORGANIZATION_SLUG = "nexusai-development"
WORKSPACE_SLUG = "development"


def bootstrap_development(db=None) -> dict:
    settings = get_settings()
    if (
        settings.app_env.lower() != "development"
        or not settings.dev_auth_enabled
        or settings.dev_auth_secret is None
    ):
        raise RuntimeError(
            "Development authentication must be enabled for local bootstrap"
        )

    owns_db = db is None
    if db is None:
        db = get_session_factory()()
    try:
        organization = db.scalar(
            select(Organization).where(Organization.slug == ORGANIZATION_SLUG)
        )
        if organization is None:
            organization = Organization(
                name="NexusAI Development",
                slug=ORGANIZATION_SLUG,
                is_active=True,
            )
            db.add(organization)
            db.flush()
        elif not organization.is_active:
            raise RuntimeError("Development organization is inactive")

        user = db.scalar(select(User).where(User.email == USER_EMAIL))
        if user is None:
            user = User(
                email=USER_EMAIL,
                full_name=USER_NAME,
                is_active=True,
            )
            db.add(user)
            db.flush()
        elif not user.is_active:
            raise RuntimeError("Development user is inactive")

        identity = db.scalar(
            select(UserIdentity).where(
                UserIdentity.issuer == DEV_AUTH_ISSUER,
                UserIdentity.subject == DEV_AUTH_SUBJECT,
            )
        )
        if identity is None:
            identity = UserIdentity(
                user_id=user.id,
                issuer=DEV_AUTH_ISSUER,
                subject=DEV_AUTH_SUBJECT,
                is_active=True,
            )
            db.add(identity)
            db.flush()
        else:
            if identity.user_id != user.id:
                raise RuntimeError("Development identity belongs to a different user")
            identity.is_active = True

        membership = db.scalar(
            select(Membership).where(
                Membership.organization_id == organization.id,
                Membership.user_id == user.id,
            )
        )
        if membership is None:
            membership = Membership(
                organization_id=organization.id,
                user_id=user.id,
                role="owner",
                is_active=True,
            )
            db.add(membership)
            db.flush()
        else:
            membership.role = "owner"
            membership.is_active = True

        workspace = db.scalar(
            select(Workspace).where(
                Workspace.organization_id == organization.id,
                Workspace.slug == WORKSPACE_SLUG,
            )
        )
        if workspace is None:
            workspace = Workspace(
                organization_id=organization.id,
                name="Development Workspace",
                slug=WORKSPACE_SLUG,
                description="Local development document workspace",
                is_active=True,
            )
            db.add(workspace)
            db.flush()
        elif not workspace.is_active:
            raise RuntimeError("Development workspace is inactive")

        workspace_membership = db.scalar(
            select(WorkspaceMembership).where(
                WorkspaceMembership.organization_id == organization.id,
                WorkspaceMembership.workspace_id == workspace.id,
                WorkspaceMembership.membership_id == membership.id,
            )
        )
        if workspace_membership is None:
            workspace_membership = WorkspaceMembership(
                organization_id=organization.id,
                workspace_id=workspace.id,
                membership_id=membership.id,
                role="admin",
                is_active=True,
            )
            db.add(workspace_membership)
        else:
            workspace_membership.role = "admin"
            workspace_membership.is_active = True

        db.commit()

        now = datetime.now(UTC)
        claims = {
            "iss": DEV_AUTH_ISSUER,
            "aud": DEV_AUTH_AUDIENCE,
            "sub": DEV_AUTH_SUBJECT,
            "iat": int(now.timestamp()),
            "nbf": int(now.timestamp()),
            "exp": int((now + timedelta(hours=24)).timestamp()),
        }
        encoded = jwt.encode(
            claims,
            settings.dev_auth_secret.get_secret_value(),
            algorithm="HS256",
        )

        return {
            "workspace_uuid": str(workspace.id),
            "access_token": DEV_AUTH_PREFIX + encoded,
            "expires_at": (now + timedelta(hours=24)).isoformat(),
            "environment": "development",
        }
    except Exception:
        db.rollback()
        raise
    finally:
        if owns_db:
            db.close()


def main() -> None:
    print(json.dumps(bootstrap_development(), indent=2))


if __name__ == "__main__":
    main()
