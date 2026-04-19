from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("network", "0066_user_embedly_wallet_fields"),
    ]

    operations = [
        migrations.AddField(
            model_name="user",
            name="embedly_registered_email",
            field=models.CharField(blank=True, max_length=120, null=True),
        ),
        migrations.AddField(
            model_name="user",
            name="embedly_registered_phone",
            field=models.CharField(blank=True, max_length=20, null=True),
        ),
    ]
