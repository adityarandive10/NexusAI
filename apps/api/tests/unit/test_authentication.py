import json
from datetime import UTC, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from types import SimpleNamespace
from typing import ClassVar
from uuid import uuid4

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from jwt import PyJWKClientConnectionError
from pydantic import ValidationError
from sqlalchemy import UniqueConstraint

from app.core.config import Settings
from app.db.session import get_db
from app.main import app
from app.models.user import User
from app.models.user_identity import UserIdentity
from app.modules.auth import dependencies
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.errors import (
    AuthenticationConfigurationError,
    IdentityProviderUnavailableError,
    InvalidAccessTokenError,
)
from app.modules.auth.schemas import VerifiedIdentity
from app.modules.auth.tokens import (
    DEV_AUTH_AUDIENCE,
    DEV_AUTH_ISSUER,
    DEV_AUTH_PREFIX,
    DEV_AUTH_SUBJECT,
    DevelopmentTokenVerifier,
    OIDCVerifier,
)

ISSUER = "https://issuer.example.com/"
AUDIENCE = "nexusai-api"
SUBJECT = "provider-subject-123"


def development_settings(**overrides) -> Settings:
    values = {
        "app_env": "development",
        "dev_auth_enabled": True,
        "dev_auth_secret": "local-development-secret-that-is-at-least-32-chars",
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)


@pytest.fixture(scope="module")
def rsa_keys():
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    return private_key, private_key.public_key()


def oidc_settings(**overrides) -> Settings:
    values = {
        "oidc_issuer": ISSUER,
        "oidc_audience": AUDIENCE,
        "oidc_jwks_uri": "https://issuer.example.com/.well-known/jwks.json",
        "oidc_allowed_algorithms": ["RS256"],
        "oidc_jwks_refresh_cooldown_seconds": 0,
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)


def make_token(
    signing_key,
    *,
    algorithm: str = "RS256",
    claim_overrides: dict | None = None,
    removed_claims: tuple[str, ...] = (),
    key_id: str = "test-key",
) -> str:
    now = datetime.now(UTC)
    claims = {
        "iss": ISSUER,
        "aud": AUDIENCE,
        "sub": SUBJECT,
        "iat": int(now.timestamp()),
        "nbf": int((now - timedelta(seconds=5)).timestamp()),
        "exp": int((now + timedelta(minutes=5)).timestamp()),
    }
    if claim_overrides:
        claims.update(claim_overrides)
    for claim in removed_claims:
        claims.pop(claim, None)
    return jwt.encode(
        claims,
        signing_key,
        algorithm=algorithm,
        headers={"kid": key_id},
    )


class StaticJwksClient:
    def __init__(self, key=None, error: Exception | None = None) -> None:
        self.key = key
        self.error = error

    def get_signing_key_from_jwt(self, token: str):
        if self.error is not None:
            raise self.error
        return SimpleNamespace(key=self.key)


class MutableJwksHandler(BaseHTTPRequestHandler):
    keys: ClassVar[list[dict]] = []

    def do_GET(self):
        body = json.dumps({"keys": self.keys}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        return


def public_jwk(public_key, key_id: str) -> dict:
    key = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(public_key))
    key.update({"kid": key_id, "alg": "RS256", "use": "sig"})
    return key


def test_verifies_signature_and_returns_only_stable_identity(rsa_keys):
    private_key, public_key = rsa_keys
    verifier = OIDCVerifier(
        oidc_settings(),
        jwks_client=StaticJwksClient(public_key),
    )

    identity = verifier.verify(make_token(private_key, removed_claims=("nbf",)))

    assert identity == VerifiedIdentity(issuer=ISSUER, subject=SUBJECT)
    assert not hasattr(identity, "email")


def test_internal_users_can_have_multiple_external_identities():
    unique_column_sets = {
        tuple(constraint.columns.keys())
        for constraint in UserIdentity.__table__.constraints
        if isinstance(constraint, UniqueConstraint)
    }

    assert ("issuer", "subject") in unique_column_sets
    assert ("user_id",) not in unique_column_sets
    assert UserIdentity.__table__.c.is_active.nullable is False


def test_jwks_refresh_supports_signing_key_rotation():
    first_private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048,
    )
    second_private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048,
    )
    MutableJwksHandler.keys = [public_jwk(first_private_key.public_key(), "first-key")]
    server = ThreadingHTTPServer(("127.0.0.1", 0), MutableJwksHandler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        jwks_uri = f"http://127.0.0.1:{server.server_port}/jwks"
        verifier = OIDCVerifier(
            oidc_settings(oidc_jwks_uri=jwks_uri),
        )
        first_token = make_token(first_private_key, key_id="first-key")
        assert verifier.verify(first_token).subject == SUBJECT

        MutableJwksHandler.keys = [
            public_jwk(second_private_key.public_key(), "second-key")
        ]
        second_token = make_token(second_private_key, key_id="second-key")
        assert verifier.verify(second_token).subject == SUBJECT
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


@pytest.mark.parametrize(
    ("claim_overrides", "removed_claims"),
    [
        ({"iss": "https://attacker.example/"}, ()),
        ({"aud": "other-api"}, ()),
        (
            {"exp": int((datetime.now(UTC) - timedelta(minutes=5)).timestamp())},
            (),
        ),
        (
            {"nbf": int((datetime.now(UTC) + timedelta(minutes=5)).timestamp())},
            (),
        ),
        (
            {"iat": int((datetime.now(UTC) + timedelta(minutes=5)).timestamp())},
            (),
        ),
        ({}, ("iat",)),
        ({}, ("sub",)),
        ({}, ("exp",)),
        ({}, ("iss",)),
        ({}, ("aud",)),
    ],
)
def test_rejects_invalid_or_incomplete_claims(
    rsa_keys,
    claim_overrides,
    removed_claims,
):
    private_key, public_key = rsa_keys
    verifier = OIDCVerifier(
        oidc_settings(),
        jwks_client=StaticJwksClient(public_key),
    )
    token = make_token(
        private_key,
        claim_overrides=claim_overrides,
        removed_claims=removed_claims,
    )

    with pytest.raises(InvalidAccessTokenError):
        verifier.verify(token)


def test_rejects_token_signed_by_an_untrusted_key(rsa_keys):
    _, trusted_public_key = rsa_keys
    untrusted_private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048,
    )
    verifier = OIDCVerifier(
        oidc_settings(),
        jwks_client=StaticJwksClient(trusted_public_key),
    )

    with pytest.raises(InvalidAccessTokenError):
        verifier.verify(make_token(untrusted_private_key))


def test_rejects_algorithm_outside_the_configured_allowlist(rsa_keys):
    _, public_key = rsa_keys
    verifier = OIDCVerifier(
        oidc_settings(),
        jwks_client=StaticJwksClient(public_key),
    )

    token = make_token(
        b"local-test-secret-that-is-at-least-32-bytes",
        algorithm="HS256",
    )
    with pytest.raises(InvalidAccessTokenError):
        verifier.verify(token)


def test_rejects_malformed_and_oversized_tokens(rsa_keys):
    _, public_key = rsa_keys
    verifier = OIDCVerifier(
        oidc_settings(),
        jwks_client=StaticJwksClient(public_key),
    )

    with pytest.raises(InvalidAccessTokenError):
        verifier.verify("not-a-jwt")
    with pytest.raises(InvalidAccessTokenError):
        verifier.verify("x" * 16_385)


def test_development_token_verifier_accepts_only_configured_dev_claims():
    settings = development_settings()
    verifier = DevelopmentTokenVerifier(settings)
    now = datetime.now(UTC)
    token = jwt.encode(
        {
            "iss": DEV_AUTH_ISSUER,
            "aud": DEV_AUTH_AUDIENCE,
            "sub": DEV_AUTH_SUBJECT,
            "iat": int(now.timestamp()),
            "nbf": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=10)).timestamp()),
        },
        settings.dev_auth_secret.get_secret_value(),
        algorithm="HS256",
    )

    identity = verifier.verify(DEV_AUTH_PREFIX + token)

    assert identity == VerifiedIdentity(
        issuer=DEV_AUTH_ISSUER,
        subject=DEV_AUTH_SUBJECT,
    )


def test_development_auth_is_rejected_outside_development():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            app_env="production",
            dev_auth_enabled=True,
            dev_auth_secret="local-development-secret-that-is-at-least-32-chars",
        )


@pytest.mark.parametrize(
    "claims",
    [
        {"aud": "other-api"},
        {"iss": "https://attacker.example/"},
        {"sub": "other-subject"},
    ],
)
def test_development_token_verifier_rejects_invalid_claims(claims):
    settings = development_settings()
    now = datetime.now(UTC)
    base_claims = {
        "iss": DEV_AUTH_ISSUER,
        "aud": DEV_AUTH_AUDIENCE,
        "sub": DEV_AUTH_SUBJECT,
        "iat": int(now.timestamp()),
        "nbf": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=10)).timestamp()),
    }
    base_claims.update(claims)
    token = jwt.encode(
        base_claims,
        settings.dev_auth_secret.get_secret_value(),
        algorithm="HS256",
    )

    with pytest.raises(InvalidAccessTokenError):
        DevelopmentTokenVerifier(settings).verify(DEV_AUTH_PREFIX + token)


def test_unconfigured_oidc_fails_closed():
    verifier = OIDCVerifier(Settings(_env_file=None))

    with pytest.raises(AuthenticationConfigurationError):
        verifier.verify("token")


def test_jwks_connection_failure_is_distinguished_from_invalid_token():
    verifier = OIDCVerifier(
        oidc_settings(),
        jwks_client=StaticJwksClient(error=PyJWKClientConnectionError("unavailable")),
    )

    with pytest.raises(IdentityProviderUnavailableError):
        verifier.verify("token")


@pytest.mark.parametrize("algorithm", ["none", "HS256"])
def test_settings_reject_insecure_external_urls_and_algorithms(algorithm):
    with pytest.raises(ValidationError):
        oidc_settings(oidc_jwks_uri="http://issuer.example.com/keys")
    with pytest.raises(ValidationError):
        oidc_settings(oidc_allowed_algorithms=[algorithm])
    with pytest.raises(ValidationError):
        Settings(_env_file=None, oidc_issuer=ISSUER)

    local_settings = oidc_settings(
        oidc_issuer="http://localhost:9000/",
        oidc_jwks_uri="http://localhost:9000/keys",
    )
    assert local_settings.oidc_issuer == "http://localhost:9000/"


class StaticVerifier:
    def __init__(self, result=None, error: Exception | None = None) -> None:
        self.result = result
        self.error = error

    def verify(self, token: str):
        assert token == "signed-token"
        if self.error is not None:
            raise self.error
        return self.result


class StaticSession:
    def __init__(self, result=None) -> None:
        self.result = result
        self.statement = None

    def scalar(self, statement):
        self.statement = statement
        return self.result


def bearer_credentials():
    return HTTPAuthorizationCredentials(
        scheme="Bearer",
        credentials="signed-token",
    )


def test_resolves_internal_user_by_issuer_and_subject(monkeypatch):
    user = User(
        id=uuid4(),
        email="internally-provisioned@example.com",
        full_name="Provisioned User",
        is_active=True,
    )
    session = StaticSession(result=user)
    monkeypatch.setattr(
        dependencies,
        "get_oidc_verifier",
        lambda: StaticVerifier(result=VerifiedIdentity(issuer=ISSUER, subject=SUBJECT)),
    )

    principal = get_current_user(bearer_credentials(), session)

    assert principal.id == user.id
    assert principal.email == user.email
    query = session.statement.compile()
    assert {ISSUER, SUBJECT}.issubset(set(query.params.values()))
    assert user.email not in query.params.values()
    assert "user_identities.is_active IS true" in str(query)


@pytest.mark.parametrize("user", [None, User(is_active=False)])
def test_rejects_unknown_or_inactive_internal_users(monkeypatch, user):
    session = StaticSession(result=user)
    monkeypatch.setattr(
        dependencies,
        "get_oidc_verifier",
        lambda: StaticVerifier(result=VerifiedIdentity(issuer=ISSUER, subject=SUBJECT)),
    )

    with pytest.raises(HTTPException) as error:
        get_current_user(bearer_credentials(), session)

    assert error.value.status_code == 403


def test_missing_bearer_token_is_rejected_without_database_lookup():
    session = StaticSession()

    with pytest.raises(HTTPException) as error:
        get_current_user(None, session)

    assert error.value.status_code == 401
    assert session.statement is None


@pytest.mark.parametrize(
    ("verifier_error", "expected_status"),
    [
        (AuthenticationConfigurationError(), 503),
        (IdentityProviderUnavailableError(), 503),
        (InvalidAccessTokenError(), 401),
    ],
)
def test_maps_authentication_failures_to_safe_http_responses(
    monkeypatch,
    verifier_error,
    expected_status,
):
    monkeypatch.setattr(
        dependencies,
        "get_oidc_verifier",
        lambda: StaticVerifier(error=verifier_error),
    )

    with pytest.raises(HTTPException) as error:
        get_current_user(bearer_credentials(), StaticSession())

    assert error.value.status_code == expected_status
    assert "signed-token" not in error.value.detail


def test_auth_me_route_returns_only_internal_profile_fields(monkeypatch):
    from fastapi.testclient import TestClient

    from app.modules.auth.schemas import AuthenticatedUser

    principal = AuthenticatedUser(
        id=uuid4(),
        email="user@example.com",
        full_name="User",
        issuer=ISSUER,
        subject=SUBJECT,
    )
    previous_override = app.dependency_overrides.get(get_current_user)
    app.dependency_overrides[get_current_user] = lambda: principal

    try:
        response = TestClient(app).get("/api/v1/auth/me")
    finally:
        if previous_override is None:
            app.dependency_overrides.pop(get_current_user, None)
        else:
            app.dependency_overrides[get_current_user] = previous_override

    assert response.status_code == 200
    assert response.json() == {
        "id": str(principal.id),
        "email": principal.email,
        "full_name": principal.full_name,
    }


def test_auth_me_route_rejects_missing_bearer_token():
    app.dependency_overrides[get_db] = lambda: StaticSession()

    try:
        from fastapi.testclient import TestClient

        response = TestClient(app).get("/api/v1/auth/me")
    finally:
        app.dependency_overrides.pop(get_db, None)

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
