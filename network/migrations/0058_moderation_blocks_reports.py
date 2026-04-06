# Generated manually for UGC moderation

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('network', '0057_reel_view_tracking'),
    ]

    operations = [
        migrations.AddField(
            model_name='post',
            name='moderation_notes',
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name='post',
            name='moderation_removed',
            field=models.BooleanField(default=False, help_text='Hidden from feeds when True (admin moderation)'),
        ),
        migrations.AddField(
            model_name='reel',
            name='moderation_notes',
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name='reel',
            name='moderation_removed',
            field=models.BooleanField(default=False, help_text='Hidden from feeds when True (admin moderation)'),
        ),
        migrations.AddField(
            model_name='product',
            name='moderation_notes',
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name='product',
            name='moderation_removed',
            field=models.BooleanField(default=False, help_text='Hidden from marketplace when True (admin moderation)'),
        ),
        migrations.AddField(
            model_name='review',
            name='moderation_notes',
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name='review',
            name='moderation_removed',
            field=models.BooleanField(default=False, help_text='Hidden when True (admin moderation)'),
        ),
        migrations.AddField(
            model_name='servicereview',
            name='moderation_notes',
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name='servicereview',
            name='moderation_removed',
            field=models.BooleanField(default=False, help_text='Hidden when True (admin moderation)'),
        ),
        migrations.CreateModel(
            name='UserBlock',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('blocked', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='blocks_received', to=settings.AUTH_USER_MODEL)),
                ('blocker', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='blocks_initiated', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'unique_together': {('blocker', 'blocked')},
            },
        ),
        migrations.AddIndex(
            model_name='userblock',
            index=models.Index(fields=['blocker', 'blocked'], name='network_use_blocker_3f8e1b_idx'),
        ),
        migrations.CreateModel(
            name='UserHiddenContent',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('content_type', models.CharField(choices=[('post', 'Post'), ('reel', 'Reel'), ('product', 'Product'), ('product_review', 'Product Review'), ('service_review', 'Service Review')], max_length=32)),
                ('object_id', models.PositiveIntegerField()),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='hidden_feed_items', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'unique_together': {('user', 'content_type', 'object_id')},
            },
        ),
        migrations.AddIndex(
            model_name='userhiddencontent',
            index=models.Index(fields=['user', 'content_type'], name='network_use_user_id_9a2c4e_idx'),
        ),
        migrations.CreateModel(
            name='ContentReport',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('category', models.CharField(choices=[('spam', 'Spam'), ('harassment', 'Harassment or bullying'), ('hate', 'Hate speech'), ('violence', 'Violence or threats'), ('sexual', 'Sexual content'), ('illegal', 'Illegal activity'), ('scam', 'Scam or fraud'), ('other', 'Other')], default='other', max_length=32)),
                ('description', models.TextField(blank=True)),
                ('status', models.CharField(choices=[('pending', 'Pending review'), ('no_violation', 'No policy violation'), ('removed', 'Content removed'), ('user_warned', 'User warned'), ('user_removed', 'User removed from platform')], default='pending', max_length=32)),
                ('resolution_message', models.TextField(blank=True, help_text='Sent to reporter when resolved')),
                ('resolved_at', models.DateTimeField(blank=True, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('post', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='content_reports', to='network.post')),
                ('product', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='content_reports', to='network.product')),
                ('product_review', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='content_reports', to='network.review')),
                ('reel', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='content_reports', to='network.reel')),
                ('reported_user', models.ForeignKey(help_text='Author of the reported content', on_delete=django.db.models.deletion.CASCADE, related_name='content_reports_against', to=settings.AUTH_USER_MODEL)),
                ('reporter', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='content_reports_submitted', to=settings.AUTH_USER_MODEL)),
                ('service_review', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='content_reports', to='network.servicereview')),
            ],
            options={
                'ordering': ['-created_at'],
            },
        ),
        migrations.AddIndex(
            model_name='contentreport',
            index=models.Index(fields=['status', 'created_at'], name='network_con_status_0f1a2b_idx'),
        ),
        migrations.AddIndex(
            model_name='contentreport',
            index=models.Index(fields=['reported_user', 'created_at'], name='network_con_reported_4c5d6e_idx'),
        ),
    ]
