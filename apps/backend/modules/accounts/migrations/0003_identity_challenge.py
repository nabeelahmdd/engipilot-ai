"""Add one-use email identity proof records."""

import django.db.models.deletion
import django.db.models.functions.text
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("accounts", "0002_login_attempt_bucket")]

    operations = [
        migrations.CreateModel(
            name="IdentityChallenge",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "purpose",
                    models.CharField(
                        choices=[
                            ("register", "Registration"),
                            ("reset", "Password reset"),
                        ],
                        max_length=12,
                    ),
                ),
                ("email", models.EmailField(max_length=254)),
                ("token_digest", models.CharField(max_length=64, unique=True)),
                ("auth_version", models.PositiveBigIntegerField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("expires_at", models.DateTimeField()),
                ("consumed_at", models.DateTimeField(blank=True, null=True)),
                (
                    "user",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="identity_challenges",
                        to="accounts.user",
                    ),
                ),
            ],
            options={
                "indexes": [
                    models.Index(
                        fields=["expires_at"], name="accounts_identity_expiry_idx"
                    ),
                ],
                "constraints": [
                    models.CheckConstraint(
                        condition=models.Q(
                            purpose="register",
                            user__isnull=True,
                            auth_version__isnull=True,
                        )
                        | models.Q(
                            purpose="reset",
                            user__isnull=False,
                            auth_version__gte=1,
                            auth_version__isnull=False,
                        ),
                        name="accounts_identity_purpose_shape",
                    ),
                    models.CheckConstraint(
                        condition=models.Q(token_digest__regex=r"^[0-9a-f]{64}$"),
                        name="accounts_identity_digest",
                    ),
                    models.CheckConstraint(
                        condition=models.Q(
                            email=django.db.models.functions.text.Lower("email"),
                            email__gt="",
                        ),
                        name="accounts_identity_email",
                    ),
                    models.CheckConstraint(
                        condition=models.Q(expires_at__gt=models.F("created_at")),
                        name="accounts_identity_expiry",
                    ),
                    models.CheckConstraint(
                        condition=models.Q(consumed_at__isnull=True)
                        | models.Q(
                            consumed_at__gte=models.F("created_at"),
                            consumed_at__lt=models.F("expires_at"),
                        ),
                        name="accounts_identity_consumption",
                    ),
                ],
            },
        ),
    ]
