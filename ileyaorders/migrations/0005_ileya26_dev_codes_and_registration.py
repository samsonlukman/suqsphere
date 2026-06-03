# Ileya26 dev: access codes + registrations; seeds 100 SUQ-####### codes.

import secrets

import django.db.models.deletion
from django.db import migrations, models


def seed_100_codes(apps, schema_editor):
    Ileya26AccessCode = apps.get_model("ileyaorders", "Ileya26AccessCode")
    alias = schema_editor.connection.alias
    seen = set()
    batch = []
    while len(seen) < 100:
        n = secrets.randbelow(10**7)
        digits = f"{n:07d}"
        code = f"SUQ-{digits}"
        if code in seen:
            continue
        seen.add(code)
        batch.append(Ileya26AccessCode(code=code))
    Ileya26AccessCode.objects.using(alias).bulk_create(batch)


def unseed_codes(apps, schema_editor):
    Ileya26AccessCode = apps.get_model("ileyaorders", "Ileya26AccessCode")
    Ileya26AccessCode.objects.all().delete()


class Migration(migrations.Migration):

    dependencies = [
        ("ileyaorders", "0004_lagosramslocationlead"),
    ]

    operations = [
        migrations.CreateModel(
            name="Ileya26AccessCode",
            fields=[
                ("id", models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("code", models.CharField(db_index=True, max_length=16, unique=True)),
                ("claimed_at", models.DateTimeField(blank=True, db_index=True, null=True)),
            ],
            options={
                "verbose_name": "Ileya26 dev access code",
                "verbose_name_plural": "Ileya26 dev access codes",
                "ordering": ["code"],
            },
        ),
        migrations.CreateModel(
            name="Ileya26DevRegistration",
            fields=[
                ("id", models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("full_name", models.CharField(max_length=200)),
                (
                    "location",
                    models.CharField(
                        choices=[
                            ("Ilorin", "Ilorin"),
                            ("Offa", "Offa"),
                            ("Ibadan", "Ibadan"),
                            ("Osogbo", "Osogbo"),
                            ("Abeokuta", "Abeokuta"),
                            ("Lagos", "Lagos"),
                        ],
                        max_length=32,
                    ),
                ),
                ("orders", models.TextField(blank=True, default="")),
                ("phone_number", models.CharField(max_length=32)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "access_code",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="registration",
                        to="ileyaorders.ileya26accesscode",
                    ),
                ),
            ],
            options={
                "verbose_name": "Ileya26 dev registration",
                "verbose_name_plural": "Ileya26 dev registrations",
                "ordering": ["-updated_at"],
            },
        ),
        migrations.RunPython(seed_100_codes, unseed_codes),
    ]
