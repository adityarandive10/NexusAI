from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.bootstrap_dev import bootstrap_development
from app.core.config import get_settings
from app.db.session import get_db
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.schemas import AuthenticatedUser, CurrentUserResponse

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.get("/me", response_model=CurrentUserResponse)
def get_authenticated_user(
    current_user: Annotated[AuthenticatedUser, Depends(get_current_user)],
) -> AuthenticatedUser:
    return current_user


@router.get("/development/config")
def get_development_config(
    db: Annotated[Session, Depends(get_db)],
) -> dict:
    settings = get_settings()
    if (
        settings.app_env.lower() != "development"
        or not settings.dev_auth_enabled
        or settings.dev_auth_secret is None
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Development configuration is not available",
        )
    return bootstrap_development(db)
