# Notification type choices include values longer than 20 chars (e.g. friend_request_accepted)

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('network', '0047_remove_order_kwik_delivery_id'),
    ]

    operations = [
        migrations.AlterField(
            model_name='notification',
            name='notification_type',
            field=models.CharField(max_length=30),
        ),
    ]
