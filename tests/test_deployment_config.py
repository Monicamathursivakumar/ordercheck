import importlib

import pytest

import config


def test_vercel_uses_temporary_database_and_disables_demo_login(monkeypatch):
    try:
        with monkeypatch.context() as env:
            env.setenv("VERCEL", "1")
            env.setenv("SECRET_KEY", "test-deployment-secret")
            env.delenv("DATABASE_URL", raising=False)
            env.delenv("ORDERCHECK_DEMO_LOGIN", raising=False)

            settings = importlib.reload(config).Config

            assert settings.SQLALCHEMY_DATABASE_URI == "sqlite:////tmp/ordercheck.db"
            assert settings.DEMO_LOGIN_ENABLED is False
    finally:
        importlib.reload(config)


def test_vercel_requires_a_configured_secret_key(monkeypatch):
    try:
        with monkeypatch.context() as env:
            env.setenv("VERCEL", "1")
            env.delenv("SECRET_KEY", raising=False)

            with pytest.raises(RuntimeError, match="Set SECRET_KEY"):
                importlib.reload(config)
    finally:
        importlib.reload(config)
