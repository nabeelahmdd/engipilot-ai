"""Configure an isolated test environment before application imports."""

import os
from collections.abc import Iterator

import pytest
from cryptography.fernet import Fernet
from sqlalchemy.engine import make_url

import engipilot_ai.models  # noqa: F401
from engipilot_ai.core.config import get_settings
from engipilot_ai.core.db_base import Base

Base.registry.configure()

DEFAULT_TEST_DATABASE_URL = (
    "postgresql+asyncpg://engipilot:test_only@127.0.0.1:5435/engipilot_test"
)


def pytest_configure(config: pytest.Config) -> None:
    """Set the baseline before collection imports the module-level FastAPI app."""
    database_url = os.environ.get("TEST_DATABASE_URL", DEFAULT_TEST_DATABASE_URL)
    url = make_url(database_url)
    if (
        url.drivername != "postgresql+asyncpg"
        or url.database != "engipilot_test"
        or url.host not in {"127.0.0.1", "localhost", "::1"}
        or url.query
    ):
        raise pytest.UsageError(
            "TEST_DATABASE_URL must point to an isolated local engipilot_test database"
        )

    env = pytest.MonkeyPatch()
    config.add_cleanup(env.undo)
    for name, value in {
        "APP_ENV": "test",
        "DATABASE_URL": database_url,
        "AUTH__EMAIL_PASSWORD": "true",
        "AUTH__EMAIL_OTP": "false",
        "AUTH__MOBILE_PASSWORD": "false",
        "AUTH__MOBILE_OTP": "false",
        "AUTH__GOOGLE": "false",
        "AUTH__APPLE": "false",
        "AUTH__GITHUB": "false",
        "AUTH__PUBLIC_REGISTRATION": "true",
        "AUTH_RATE_LIMIT_MAX_REQUESTS": "12",
        "AUTH_RATE_LIMIT_WINDOW_SECONDS": "60",
        "EMAIL_OUTBOX_KEY": Fernet.generate_key().decode("ascii"),
    }.items():
        env.setenv(name, value)

    get_settings.cache_clear()
    config.add_cleanup(get_settings.cache_clear)


@pytest.fixture(autouse=True)
def reset_settings_cache() -> Iterator[None]:
    """Prevent a test's temporary settings from leaking into the next test."""
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
