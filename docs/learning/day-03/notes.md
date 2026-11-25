# Day 03 — Database Foundation

## Objectives
- Establish SQLAlchemy 2 database foundation.
- Implement identity and multi-tenant organization models.
- Configure database sessions.
- Prepare Alembic migration infrastructure.
- Add automated metadata tests.

## Concepts Learned

### SQLAlchemy
- DeclarativeBase and MetaData.
- Mapped and mapped_column.
- UUID primary keys.
- ForeignKey and ForeignKeyConstraint.
- UniqueConstraint and CheckConstraint.
- Database sessions and connection pooling.

### Multi-tenancy
- Users can belong to multiple organizations.
- Membership connects users and organizations.
- Workspaces belong to organizations.
- WorkspaceMembership controls workspace access.
- Composite foreign keys enforce tenant consistency.

### Identity
- UserIdentity maps external OIDC issuer and subject to an internal user.
- Authentication and authorization are separate concerns.

### Alembic
- Migration configuration created.
- Migration environment connected to Base.metadata.
- Offline and online migration execution configured.
- Initial migration authored for all six models and rendered offline; it has
  not been generated against or applied to a live PostgreSQL database.

## Implemented Models
1. User
2. UserIdentity
3. Organization
4. Membership
5. Workspace
6. WorkspaceMembership

## Database Engineering Decisions
- PostgreSQL is the source of truth.
- UUID primary keys.
- Organization-specific workspace slugs.
- Unique organization-user membership.
- Composite tenant-aware foreign keys.
- R2/S3 object storage remains separate from relational metadata.
- SQLAlchemy metadata is imported through app.models.

## Testing and Verification
- Python compilation passed.
- Six models registered successfully.
- Two composite workspace tenant foreign keys verified.
- Four metadata tests passed.
- Alembic history, heads, and offline SQL generation executed successfully.
- Docker Compose configuration parsed successfully; runtime remains unavailable.

## Issues and Debugging
- Windows Application Control blocked the Psycopg binary DLL.
- Windows Application Control also blocked direct pytest and Alembic executable launchers.
- Python module invocation worked for pytest and Alembic.
- PowerShell initially wrote a UTF-8 BOM into alembic.ini.
- Rewriting alembic.ini as UTF-8 without BOM resolved the parsing error.
- Database engine initialization was deferred until a session is requested.

## Production Readiness Review

### Completed
- ORM metadata validation.
- Named tenant-aware foreign keys.
- Role and uniqueness constraints.
- Migration scaffolding.
- Initial schema migration and offline DDL review.
- Unit tests for metadata.

### Pending
- PostgreSQL runtime connection.
- Initial migration application.
- PostgreSQL Row-Level Security policies.
- Cross-tenant access security tests.
- Database integration tests.
- Connection pool behavior under load.
- Production credential and secret management.
- Migration rollback and recovery testing.

## Important Limitation
The PostgreSQL listener was reachable on localhost, but Psycopg could not load
its binary driver because Windows Application Control blocked the DLL. No live
database connection, migration, or schema operation has been verified.
Docker Desktop's daemon was unavailable, so the Compose services were not
started. Metadata tests and offline migration SQL do not prove PostgreSQL
constraints or RLS policies work at runtime.

## Next Day
- PostgreSQL and pgvector runtime setup.
- Initial Alembic migration.
- OIDC authentication design.
- Organization and workspace authorization.
- Tenant isolation and RLS implementation.
