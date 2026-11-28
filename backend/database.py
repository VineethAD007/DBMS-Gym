import os

import psycopg


_REQUIRED_DATABASE_SETTINGS = (
    "PGHOST",
    "PGPORT",
    "PGDATABASE",
    "PGUSER",
    "PGPASSWORD",
)


def get_db_connection():
    """Open a PostgreSQL connection using settings from the environment."""
    database_url = os.getenv("DATABASE_URL")
    if database_url:
        return psycopg.connect(database_url)

    settings = {key: os.getenv(key) for key in _REQUIRED_DATABASE_SETTINGS}
    missing_settings = [key for key, value in settings.items() if not value]
    if missing_settings:
        names = ", ".join(missing_settings)
        raise RuntimeError(f"Missing required PostgreSQL environment variables: {names}")

    settings["PGPORT"] = int(settings["PGPORT"])
    return psycopg.connect(
        host=settings["PGHOST"],
        port=settings["PGPORT"],
        dbname=settings["PGDATABASE"],
        user=settings["PGUSER"],
        password=settings["PGPASSWORD"],
    )
