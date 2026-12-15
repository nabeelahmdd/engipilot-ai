"""Select test mode before Django settings are loaded."""

import os

os.environ["DJANGO_ENV"] = "test"
os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
