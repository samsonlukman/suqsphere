# Existing waitlist rows get a placeholder; replace in admin if needed.

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("ileyaorders", "0002_waitlist_multi_product"),
    ]

    operations = [
        migrations.AddField(
            model_name="waitlistentry",
            name="email",
            field=models.EmailField(
                default="legacy@waitlist.local",
                max_length=254,
            ),
            preserve_default=False,
        ),
    ]
