# Day 04 — Authentication, Authorization, and Tenant RBAC

## Implemented

- Provider-neutral JWT verification using PyJWT and a configured JWKS URI.
- Signature validation restricted to configured asymmetric algorithms.
- Issuer, audience, expiration, issued-at, not-before, and required-claim
  validation.
- JWKS caching and key refresh through PyJWKClient, with a bounded refresh
  cooldown for unknown key IDs.
- `GET /api/v1/auth/me` resolves an active internal user from the verified
  issuer + subject identity and requires the identity record to be active.
- Unknown identities are rejected; email claims are not used to provision or
  link users.
- Organization and workspace dependencies enforce active membership, active
  organization/workspace status, and explicit role allowlists.

## Configuration

Set all of `OIDC_ISSUER`, `OIDC_AUDIENCE`, and `OIDC_JWKS_URI` in the API
environment. External endpoints must use HTTPS. HTTP is accepted only for
loopback hosts used during local development. The configured algorithm list
must use supported asymmetric algorithms; the default is `RS256`.

Requests with a bearer token return `503` while OIDC is not fully configured.
Missing or invalid credentials return `401`; unknown/inactive users and
insufficient permissions are rejected. No identity-provider login or callback
flow is included because a provider has not been selected.

## Authorization policy

Authorization is separate from authentication. Organization checks use the
existing `owner`, `admin`, and `member` values. Workspace checks use `admin`,
`editor`, and `viewer`. The dependency factories require route code to provide
an explicit allowed-role set; organization roles do not implicitly grant
workspace access. Membership, organization, and workspace active flags are
checked server-side, including workspace-membership and external-identity
active flags.

## Validation and limitations

The test suite covers token-signature and claim failures, identity resolution,
inactive/unknown users, role checks, and tenant-aware query conditions.
Validation uses local RSA keys, a local JWKS server, and a stub for provider
errors; it does not call an external identity provider. Live PostgreSQL/RLS
behavior remains unverified, and RLS policies are not implemented in this
phase.
