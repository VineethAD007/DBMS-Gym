import pytest

from backend.database import get_db_connection


def test_connection_requires_postgresql_environment(monkeypatch):
    for name in ("PGHOST", "PGPORT", "PGDATABASE", "PGUSER", "PGPASSWORD"):
        monkeypatch.delenv(name, raising=False)

    with pytest.raises(RuntimeError, match="Missing required PostgreSQL environment variables"):
        get_db_connection()
