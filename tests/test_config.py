from app.config import Settings


def test_database_url_loads_from_environment(monkeypatch):
    database_url = "postgresql://user:password@localhost:5432/support"
    monkeypatch.setenv("DATABASE_URL", database_url)

    settings = Settings(_env_file=None)

    assert settings.database_url == database_url
