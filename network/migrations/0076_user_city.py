from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("network", "0075_community_automation"),
    ]

    operations = [
        migrations.AddField(
            model_name="user",
            name="city",
            field=models.CharField(
                blank=True,
                help_text="City where user is located",
                max_length=100,
                null=True,
            ),
        ),
    ]
