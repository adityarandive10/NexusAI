from functools import lru_cache
from typing import Any

import jwt
from jwt import PyJWKClient, PyJWKClientConnectionError, PyJWKClientError
from jwt.exceptions import PyJWTError

from app.core.config import Settings, get_settings
from app.modules.auth.errors import (
    AuthenticationConfigurationError,
    IdentityProviderUnavailableError,
    InvalidAccessTokenError,
)
from app.modules.auth.schemas import VerifiedIdentity


class OIDCVerifier:
    def __init__(
        self,
        settings: Settings,
        jwks_client: PyJWKClient | None = None,
    ) -> None:
        self._settings = settings
        self._jwks_client = jwks_client

    def verify(self, token: str) -> VerifiedIdentity:
        settings = self._settings
        if not (
            settings.oidc_issuer
            and settings.oidc_audience
            and settings.oidc_jwks_uri
        ):
            raise AuthenticationConfigurationError(
                "OIDC authentication is not fully configured"
            )

        if not token or len(token) > 16_384:
            raise InvalidAccessTokenError("Bearer token is invalid")

        jwks_client = self._jwks_client
        if jwks_client is None:
            jwks_client = PyJWKClient(
                settings.oidc_jwks_uri,
                cache_jwk_set=True,
                lifespan=settings.oidc_jwks_cache_ttl_seconds,
                timeout=settings.oidc_jwks_timeout_seconds,
                cooldown_duration=settings.oidc_jwks_refresh_cooldown_seconds,
            )
            self._jwks_client = jwks_client

        try:
            signing_key = jwks_client.get_signing_key_from_jwt(token)
        except PyJWKClientConnectionError as exc:
            raise IdentityProviderUnavailableError(
                "Unable to retrieve OIDC signing keys"
            ) from exc
        except (PyJWKClientError, PyJWTError) as exc:
            raise InvalidAccessTokenError("Bearer token is invalid") from exc

        try:
            claims: dict[str, Any] = jwt.decode(
                token,
                signing_key.key,
                algorithms=settings.oidc_allowed_algorithms,
                audience=settings.oidc_audience,
                issuer=settings.oidc_issuer,
                leeway=settings.oidc_clock_skew_seconds,
                options={
                    "require": ["exp", "iat", "iss", "aud", "sub"],
                    "verify_signature": True,
                    "verify_exp": True,
                    "verify_iat": True,
                    "verify_nbf": True,
                    "verify_iss": True,
                    "verify_aud": True,
                },
            )
        except PyJWTError as exc:
            raise InvalidAccessTokenError("Bearer token is invalid") from exc

        issuer = claims.get("iss")
        subject = claims.get("sub")
        if not isinstance(issuer, str) or not issuer:
            raise InvalidAccessTokenError("Bearer token is invalid")
        if not isinstance(subject, str) or not subject:
            raise InvalidAccessTokenError("Bearer token is invalid")

        return VerifiedIdentity(issuer=issuer, subject=subject)


@lru_cache
def get_oidc_verifier() -> OIDCVerifier:
    return OIDCVerifier(get_settings())
