import pytest

from src.config import Config


def test_config_validate_accepts_valid_configuration(monkeypatch):
    monkeypatch.setattr(Config, "SECRET_KEY", "test-secret")
    monkeypatch.setattr(
        Config,
        "SQLALCHEMY_DATABASE_URI",
        "sqlite:///:memory:",
    )

    Config.validate()


def test_config_validate_rejects_missing_secret_key(monkeypatch):
    monkeypatch.setattr(Config, "SECRET_KEY", None)
    monkeypatch.setattr(
        Config,
        "SQLALCHEMY_DATABASE_URI",
        "sqlite:///:memory:",
    )

    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        Config.validate()


def test_config_validate_rejects_missing_database_url(monkeypatch):
    monkeypatch.setattr(Config, "SECRET_KEY", "test-secret")
    monkeypatch.setattr(Config, "SQLALCHEMY_DATABASE_URI", None)

    with pytest.raises(
        RuntimeError,
        match="DATABASE_URL or PostgreSQL variables",
    ):
        Config.validate()


def test_config_validate_reports_all_missing_settings(monkeypatch):
    monkeypatch.setattr(Config, "SECRET_KEY", None)
    monkeypatch.setattr(Config, "SQLALCHEMY_DATABASE_URI", None)

    with pytest.raises(RuntimeError) as exc_info:
        Config.validate()

    assert "SECRET_KEY" in str(exc_info.value)
    assert "DATABASE_URL or PostgreSQL variables" in str(exc_info.value)