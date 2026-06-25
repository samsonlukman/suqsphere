from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("network", "0083_artisan_milestones_open_job"),
    ]

    operations = [
        migrations.CreateModel(
            name="IslamicQuote",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("text", models.TextField()),
                ("source", models.CharField(blank=True, default="", max_length=255)),
                (
                    "category",
                    models.CharField(
                        choices=[("life", "Life"), ("business", "Business")],
                        default="life",
                        max_length=20,
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={
                "ordering": ["id"],
                "indexes": [
                    models.Index(fields=["category", "id"], name="network_isl_categor_8a1f2d_idx"),
                ],
            },
        ),
    ]
