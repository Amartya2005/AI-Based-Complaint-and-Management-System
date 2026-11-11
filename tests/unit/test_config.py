import pytest

from app.config import Settings

STRONG_KEY = "0123456789abcdef0123456789abcdef"


def _settings(monkeypatch, **env):
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    return Settings(_env_file=None)


def test_allowed_origins_accepts_comma_separated_env(monkeypatch):
    settings = _settings(
        monkeypatch,
        SECRET_KEY=STRONG_KEY,
        ALLOWED_ORIGINS="http://localhost:5173, http://127.0.0.1:5173",
    )
    assert settings.ALLOWED_ORIGINS == ["http://localhost:5173", "http://127.0.0.1:5173"]


def test_allowed_origins_accepts_json_list_env(monkeypatch):
    settings = _settings(monkeypatch, SECRET_KEY=STRONG_KEY, ALLOWED_ORIGINS='["https://a.example"]')
    assert settings.ALLOWED_ORIGINS == ["https://a.example"]


def test_development_generates_temporary_key_when_missing(monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    monkeypatch.delenv("JWT_SECRET_KEY", raising=False)
    settings = _settings(monkeypatch, APP_ENV="development")
    assert len(settings.JWT_SECRET_KEY) >= 32


def test_production_rejects_weak_secret_key(monkeypatch):
    with pytest.raises(ValueError):
        _settings(monkeypatch, APP_ENV="production", SECRET_KEY="short")
