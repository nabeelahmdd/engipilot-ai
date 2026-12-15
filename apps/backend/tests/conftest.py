"""Reject any pytest invocation outside explicit test mode."""

import os

import pytest
from django.conf import settings

if os.environ.get("DJANGO_ENV") != "test" or settings.ENVIRONMENT != "test":
    raise pytest.UsageError("Run with DJANGO_ENV=test (or make django-test).")
