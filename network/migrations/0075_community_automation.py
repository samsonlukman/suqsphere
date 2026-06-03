# Community bot automation + post reaction display boost

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("network", "0073_adminloginchallenge"),
    ]

    operations = [
        migrations.AddField(
            model_name="post",
            name="reaction_display_boost",
            field=models.PositiveIntegerField(default=0),
        ),
        migrations.CreateModel(
            name="CommunityBotAccount",
            fields=[
                ("id", models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("is_active", models.BooleanField(default=True)),
                ("display_order", models.PositiveSmallIntegerField(default=0)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "user",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="community_bot",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "verbose_name": "Community bot account",
                "verbose_name_plural": "Community bot accounts",
                "ordering": ["display_order", "id"],
            },
        ),
        migrations.CreateModel(
            name="CommunityScheduledPost",
            fields=[
                ("id", models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("content", models.TextField()),
                (
                    "slot",
                    models.CharField(
                        choices=[("morning", "Morning"), ("evening", "Evening")],
                        max_length=16,
                    ),
                ),
                ("scheduled_at", models.DateTimeField(db_index=True)),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("pending", "Pending"),
                            ("publishing", "Publishing"),
                            ("published", "Published"),
                            ("failed", "Failed"),
                        ],
                        db_index=True,
                        default="pending",
                        max_length=16,
                    ),
                ),
                ("error_message", models.TextField(blank=True, default="")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "author",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="scheduled_posts",
                        to="network.communitybotaccount",
                    ),
                ),
                (
                    "published_post",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="community_scheduled_source",
                        to="network.post",
                    ),
                ),
            ],
            options={
                "verbose_name": "Community scheduled post",
                "verbose_name_plural": "Community scheduled posts",
                "ordering": ["scheduled_at"],
            },
        ),
        migrations.AddIndex(
            model_name="communityscheduledpost",
            index=models.Index(fields=["status", "scheduled_at"], name="network_com_status_8a1f2d_idx"),
        ),
        migrations.AddIndex(
            model_name="communityscheduledpost",
            index=models.Index(fields=["slot", "scheduled_at"], name="network_com_slot_sc_4c8e91_idx"),
        ),
    ]
