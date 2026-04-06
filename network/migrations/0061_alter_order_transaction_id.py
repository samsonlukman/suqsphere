# Allow same Flutterwave transaction_id on multiple orders (split by state)

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('network', '0060_order_state'),
    ]

    operations = [
        migrations.AlterField(
            model_name='order',
            name='transaction_id',
            field=models.CharField(
                blank=True,
                help_text='Flutterwave transaction id (may be shared across orders from one payment)',
                max_length=200,
                null=True,
            ),
        ),
    ]
