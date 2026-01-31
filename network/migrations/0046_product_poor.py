# Generated migration for adding 'poor' field to Product model

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('network', '0045_order_delivery_address_json_order_shipping_cost_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='product',
            name='poor',
            field=models.BooleanField(default=False, help_text='Mark product as poor to push it to the end of listings'),
        ),
    ]
