import os
import subprocess
import sys

import pytest
from django.conf import settings
from django.db import connection


def test_database_and_api_defaults() -> None:
    assert settings.ENVIRONMENT == "test"
    assert settings.DEBUG is False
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


def test_configured_base_database_is_isolated() -> None:
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "from config.settings import DATABASES; print(DATABASES['default']['NAME'])",
        ],
        env={**os.environ, "DJANGO_ENV": "test"},
        capture_output=True,
        text=True,
        check=True,
    )
    assert result.stdout.strip() == "inventory_platform_test"


@pytest.mark.django_db
def test_actual_pytest_database_is_isolated() -> None:
    assert connection.settings_dict["NAME"] == "inventory_platform_test_run"
    assert connection.settings_dict["HOST"] in {"127.0.0.1", "localhost", "::1"}
    assert str(connection.settings_dict["PORT"]) in {"5437", "5432"}
