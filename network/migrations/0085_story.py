from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("network", "0084_islamicquote"),
    ]

    operations = [
        migrations.CreateModel(
            name="Story",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("media", models.FileField(upload_to="stories/media/")),
                ("thumbnail", models.ImageField(blank=True, null=True, upload_to="stories/thumbnails/")),
                (
                    "media_type",
                    models.CharField(choices=[("image", "Image"), ("video", "Video")], default="image", max_length=10),
                ),
                ("caption", models.CharField(blank=True, default="", max_length=500)),
                ("duration", models.FloatField(blank=True, help_text="Video duration in seconds", null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True)),
                ("expires_at", models.DateTimeField(db_index=True)),
                ("view_count", models.PositiveIntegerField(default=0)),
                ("moderation_removed", models.BooleanField(default=False)),
                (
                    "user",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="stories",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "ordering": ["created_at"],
            },
        ),
        migrations.CreateModel(
            name="StoryReaction",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                (
                    "reaction_type",
                    models.CharField(
                        choices=[
                            ("like", "Like"),
                            ("love", "Love"),
                            ("haha", "Haha"),
                            ("sad", "Sad"),
                            ("shock", "Shock"),
                        ],
                        max_length=10,
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "story",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="reactions",
                        to="network.story",
                    ),
                ),
                (
                    "user",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="story_reactions",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
        ),
        migrations.CreateModel(
            name="StoryView",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("viewed_at", models.DateTimeField(auto_now_add=True)),
                (
                    "story",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="view_records",
                        to="network.story",
                    ),
                ),
                (
                    "user",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="story_views",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "ordering": ["-viewed_at"],
            },
        ),
        migrations.AddIndex(
            model_name="story",
            index=models.Index(fields=["expires_at", "user"], name="network_sto_expires_user_idx"),
        ),
        migrations.AddIndex(
            model_name="story",
            index=models.Index(fields=["user", "-created_at"], name="network_sto_user_created_idx"),
        ),
        migrations.AlterUniqueTogether(
            name="storyreaction",
            unique_together={("story", "user")},
        ),
        migrations.AddIndex(
            model_name="storyreaction",
            index=models.Index(fields=["story", "reaction_type"], name="network_sto_story_react_idx"),
        ),
        migrations.AlterUniqueTogether(
            name="storyview",
            unique_together={("story", "user")},
        ),
        migrations.AlterField(
            model_name="userhiddencontent",
            name="content_type",
            field=models.CharField(
                choices=[
                    ("post", "Post"),
                    ("reel", "Reel"),
                    ("story", "Story"),
                    ("product", "Product"),
                    ("product_review", "Product Review"),
                    ("service_review", "Service Review"),
                ],
                max_length=32,
            ),
        ),
    ]
