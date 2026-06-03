from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("ileyaorders", "0005_ileya26_dev_codes_and_registration"),
    ]

    operations = [
        migrations.AddField(
            model_name="ileya26devregistration",
            name="livestock_tags",
            field=models.TextField(
                blank=True,
                default="",
                help_text="Ram, goat, cow tag(s) or identifiers",
            ),
        ),
    ]
