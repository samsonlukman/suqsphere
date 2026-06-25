# Generated manually for artisan quote flow

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('network', '0081_gigchatmessage'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='ArtisanQuote',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('quote_type', models.CharField(
                    choices=[('job', 'Job Quote'), ('inspection', 'Inspection / Call-out Fee'), ('change_order', 'Change Order')],
                    default='job', max_length=20,
                )),
                ('amount', models.DecimalField(decimal_places=2, max_digits=12)),
                ('message', models.TextField(blank=True)),
                ('status', models.CharField(
                    choices=[('pending', 'Pending'), ('accepted', 'Accepted'), ('rejected', 'Rejected'),
                             ('expired', 'Expired'), ('superseded', 'Superseded')],
                    default='pending', max_length=20,
                )),
                ('expires_at', models.DateTimeField(blank=True, null=True)),
                ('accepted_at', models.DateTimeField(blank=True, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('expert', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='artisan_quotes_sent', to=settings.AUTH_USER_MODEL)),
                ('gig', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='artisan_quotes', to='network.gig')),
                ('parent_quote', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='change_orders', to='network.artisanquote')),
            ],
            options={'ordering': ['-created_at']},
        ),
        migrations.AddField(
            model_name='gig',
            name='accepted_quote',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='accepted_for_gigs', to='network.artisanquote'),
        ),
        migrations.AddField(
            model_name='gig',
            name='agreed_price',
            field=models.DecimalField(blank=True, decimal_places=2, help_text='Locked price when client accepts an expert quote', max_digits=12, null=True),
        ),
        migrations.AddField(
            model_name='escrowtransaction',
            name='artisan_quote',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='escrow_transactions', to='network.artisanquote'),
        ),
        migrations.AddField(
            model_name='escrowtransaction',
            name='platform_fee',
            field=models.DecimalField(blank=True, decimal_places=2, max_digits=12, null=True),
        ),
        migrations.AddField(
            model_name='escrowtransaction',
            name='quote_amount',
            field=models.DecimalField(blank=True, decimal_places=2, max_digits=12, null=True),
        ),
    ]
