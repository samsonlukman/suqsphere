from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('network', '0080_artisanprofile_latitude_longitude'),
    ]

    operations = [
        migrations.CreateModel(
            name='GigChatMessage',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('content', models.TextField()),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('is_read', models.BooleanField(default=False)),
                ('gig', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='chat_messages', to='network.gig')),
                ('recipient', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='gig_chat_received', to='network.user')),
                ('sender', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='gig_chat_sent', to='network.user')),
            ],
            options={
                'ordering': ['created_at'],
                'indexes': [models.Index(fields=['gig', 'created_at'], name='network_gig_gig_id_6e8f2a_idx')],
            },
        ),
    ]
