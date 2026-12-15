"""Maintenance command for expired login attempt counters."""

from typing import Any

from django.core.management.base import BaseCommand

from modules.accounts.rate_limits import purge_expired_attempts


class Command(BaseCommand):
    help = "Remove authentication attempt counters older than two days."

    def handle(self, *args: Any, **options: Any) -> None:
        self.stdout.write(str(purge_expired_attempts()))
