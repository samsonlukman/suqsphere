# Generated manually for state-based order grouping

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('network', '0059_remove_contentreport_network_con_status_0f1a2b_idx_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='order',
            name='state',
            field=models.CharField(
                blank=True,
                default='',
                help_text='State/region where items in this order ship from (matches product.state group)',
                max_length=100,
            ),
        ),
    ]
