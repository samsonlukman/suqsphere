from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("network", "0069_embedly_payout_transfer"),
    ]

    operations = [
        migrations.AddField(
            model_name="user",
            name="embedly_last_available_balance",
            field=models.DecimalField(blank=True, decimal_places=2, max_digits=20, null=True),
        ),
        migrations.AddField(
            model_name="user",
            name="embedly_last_credit_notified_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
