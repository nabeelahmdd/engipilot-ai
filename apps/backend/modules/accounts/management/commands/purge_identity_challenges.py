"""Maintenance command for expired email proof records."""

from typing import Any

from django.core.management.base import BaseCommand

from modules.accounts.identity import purge_expired_challenges


class Command(BaseCommand):
    help = "Remove email identity challenges expired for more than two days."

    def handle(self, *args: Any, **options: Any) -> None:
        self.stdout.write(str(purge_expired_challenges()))
