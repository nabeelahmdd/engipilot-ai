import os
import subprocess
import sys

from django.conf import settings


def test_database_and_api_defaults() -> None:
    assert settings.ENVIRONMENT == "test"
    assert settings.DEBUG is False
    assert settings.DATABASES["default"]["NAME"] == "inventory_platform_test"
    assert (
        settings.DATABASES["default"]["TEST"]["NAME"] == "inventory_platform_test_run"
    )
    assert settings.REST_FRAMEWORK["DEFAULT_PERMISSION_CLASSES"] == [
        "rest_framework.permissions.IsAuthenticated",
    ]
    assert settings.SESSION_COOKIE_HTTPONLY is True


def test_production_rejects_missing_secret() -> None:
    env = {**os.environ, "DJANGO_ENV": "production"}
    env.pop("DJANGO_SECRET_KEY", None)
    result = subprocess.run(
        [sys.executable, "-c", "import config.settings"],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode != 0
    assert "DJANGO_SECRET_KEY is required" in result.stderr
