"""Database-serialized fixed-window attempt limits across application workers."""

from datetime import timedelta

from django.db import transaction
from django.utils import timezone
from django.utils.crypto import salted_hmac

from modules.accounts.models import LoginAttemptBucket


@transaction.atomic
def consume_attempt(namespace: str, value: str, *, limit: int, seconds: int) -> bool:
    if limit < 1 or seconds < 1:
        raise ValueError("Invalid attempt limit.")
    key = salted_hmac(
        "inventory.auth.attempt.v1", f"{namespace}:{value}", algorithm="sha256"
    ).hexdigest()
    now = timezone.now()
    bucket, _ = LoginAttemptBucket.objects.select_for_update().get_or_create(
        key=key, defaults={"window_start": now}
    )
    if now >= bucket.window_start + timedelta(seconds=seconds):
        bucket.window_start = now
        bucket.attempts = 0
    if bucket.attempts >= limit:
        return False
    bucket.attempts += 1
    bucket.save(update_fields=["window_start", "attempts"])
    return True


def purge_expired_attempts() -> int:
    """Delete only expired buckets, never counters in active limit windows."""
    cutoff = timezone.now() - timedelta(days=2)
    deleted, _ = LoginAttemptBucket.objects.filter(window_start__lt=cutoff).delete()
    return deleted
