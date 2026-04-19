from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("network", "0065_remove_user_flutterwave_virtual_account"),
    ]

    operations = [
        migrations.AddField(
            model_name="user",
            name="embedly_customer_id",
            field=models.CharField(blank=True, db_index=True, max_length=36, null=True),
        ),
        migrations.AddField(
            model_name="user",
            name="embedly_wallet_id",
            field=models.CharField(blank=True, max_length=36, null=True),
        ),
        migrations.AddField(
            model_name="user",
            name="embedly_currency_id",
            field=models.CharField(blank=True, max_length=36, null=True),
        ),
        migrations.AddField(
            model_name="user",
            name="embedly_virtual_account_number",
            field=models.CharField(blank=True, max_length=32, null=True),
        ),
        migrations.AddField(
            model_name="user",
            name="embedly_virtual_bank_code",
            field=models.CharField(blank=True, max_length=16, null=True),
        ),
        migrations.AddField(
            model_name="user",
            name="embedly_virtual_bank_name",
            field=models.CharField(blank=True, max_length=128, null=True),
        ),
        migrations.AddField(
            model_name="user",
            name="embedly_wallet_provisioned_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="user",
            name="embedly_last_error",
            field=models.TextField(blank=True, default=""),
        ),
    ]
