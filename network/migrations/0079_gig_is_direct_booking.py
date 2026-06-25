from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('network', '0078_gig_artisan_booking_fields'),
    ]

    operations = [
        migrations.AddField(
            model_name='gig',
            name='is_direct_booking',
            field=models.BooleanField(
                default=False,
                help_text='True when client booked a specific expert directly',
            ),
        ),
        migrations.AddIndex(
            model_name='gig',
            index=models.Index(
                fields=['is_direct_booking', 'status', '-created_at'],
                name='network_gig_direct_idx',
            ),
        ),
    ]
