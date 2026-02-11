# Generated migration: ClientRequestApplication + artisan_application notification type

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('network', '0050_artisan_models'),
    ]

    operations = [
        migrations.CreateModel(
            name='ClientRequestApplication',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('artisan', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='artisan_applications', to=settings.AUTH_USER_MODEL)),
                ('client_request', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='applications', to='network.clientrequest')),
            ],
            options={
                'ordering': ['-created_at'],
                'unique_together': {('client_request', 'artisan')},
            },
        ),
        migrations.AlterField(
            model_name='notification',
            name='notification_type',
            field=models.CharField(
                choices=[
                    ('follow', 'Follow'), ('reaction', 'Reaction'), ('comment', 'Comment'), ('purchase', 'Purchase'),
                    ('message', 'Message'), ('msg_request_accepted', 'Message Request Accepted'), ('post', 'Post'),
                    ('system', 'System'), ('ai_daily', 'AI Daily'), ('daily_market_update', 'Daily Market Update'),
                    ('gig_application', 'Gig Application'), ('gig_accepted', 'Gig Accepted'), ('gig_completed', 'Gig Completed'),
                    ('job_application', 'Job Application'), ('escrow_held', 'Escrow Held'), ('escrow_released', 'Escrow Released'),
                    ('campaign_approved', 'Campaign Approved'), ('campaign_rejected', 'Campaign Rejected'), ('campaign_suspended', 'Campaign Suspended'),
                    ('campaign_donation', 'Campaign Donation'), ('campaign_update', 'Campaign Update'), ('campaign_comment', 'Campaign Comment'),
                    ('withdrawal_approved', 'Withdrawal Approved'), ('withdrawal_rejected', 'Withdrawal Rejected'), ('new_product', 'New Product'),
                    ('reply', 'Reply'), ('tag', 'Tag'), ('mention', 'Mention'), ('like', 'Like'),
                    ('friend_request', 'Friend Request'), ('friend_request_accepted', 'Friend Request Accepted'),
                    ('message_request', 'Message Request'), ('artisan_request', 'Artisan Request'),
                    ('artisan_application', 'Artisan Application'),
                ],
                max_length=30,
            ),
        ),
    ]
