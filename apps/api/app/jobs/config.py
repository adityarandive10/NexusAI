import procrastinate
from sqlalchemy.engine import make_url

from app.core.config import get_settings


def postgres_conninfo(database_url: str) -> str:
    url = make_url(database_url)
    if url.get_backend_name() != "postgresql":
        raise ValueError("Background jobs require a PostgreSQL database URL")

    return url.set(drivername="postgresql").render_as_string(hide_password=False)


def create_jobs_app(database_url: str | None = None) -> procrastinate.App:
    if database_url is None:
        database_url = get_settings().database_url

    return procrastinate.App(
        connector=procrastinate.PsycopgConnector(
            conninfo=postgres_conninfo(database_url)
        )
    )


job_app = create_jobs_app()
