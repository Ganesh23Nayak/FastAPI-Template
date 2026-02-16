"""Tests for app.core.config (settings validation and derived values)."""
import pytest

from app.core.config import settings, Settings


def test_settings_has_required_attributes():
    """Settings loads and exposes expected attributes."""
    assert hasattr(settings, "PROJECT_NAME")
    assert hasattr(settings, "SECRET_KEY")
    assert hasattr(settings, "DATABASE_URL")
    assert hasattr(settings, "ACCESS_TOKEN_EXPIRE_MINUTES")
    assert hasattr(settings, "FRONTEND_URL")


def test_database_url_is_set():
    """DATABASE_URL is built from DB_* and is non-empty."""
    assert settings.DATABASE_URL
    assert "postgresql" in settings.DATABASE_URL or "sqlite" in settings.DATABASE_URL.lower()


def test_microsoft_urls_are_derived():
    """Microsoft OAuth URLs are derived from tenant."""
    assert hasattr(settings, "MICROSOFT_AUTHORIZATION_URL")
    assert hasattr(settings, "MICROSOFT_TOKEN_URL")
    assert settings.MICROSOFT_TENANT_ID in settings.MICROSOFT_AUTHORIZATION_URL
