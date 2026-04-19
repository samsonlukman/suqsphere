# Generated manually — drops virtual-account columns and stored values.

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('network', '0064_user_flutterwave_virtual_account'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='user',
            name='flutterwave_virtual_bank_name',
        ),
        migrations.RemoveField(
            model_name='user',
            name='flutterwave_virtual_account_number',
        ),
        migrations.RemoveField(
            model_name='user',
            name='flutterwave_account_reference',
        ),
    ]
