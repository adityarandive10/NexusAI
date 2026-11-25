from dataclasses import dataclass
from uuid import UUID

from pydantic import BaseModel


@dataclass(frozen=True)
class VerifiedIdentity:
    issuer: str
    subject: str


@dataclass(frozen=True)
class AuthenticatedUser:
    id: UUID
    email: str
    full_name: str
    issuer: str
    subject: str


class CurrentUserResponse(BaseModel):
    id: UUID
    email: str
    full_name: str
