# Remove Kwik delivery; using Terminal Africa only

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('network', '0046_product_poor'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='order',
            name='kwik_delivery_id',
        ),
    ]
