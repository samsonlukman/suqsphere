from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('network', '0082_artisanquote'),
    ]

    operations = [
        migrations.AddField(
            model_name='gig',
            name='is_open_job',
            field=models.BooleanField(
                default=False,
                help_text='True when client posted a job open to multiple expert proposals',
            ),
        ),
        migrations.CreateModel(
            name='ArtisanQuoteMilestone',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('title', models.CharField(max_length=200)),
                ('description', models.TextField(blank=True)),
                ('amount', models.DecimalField(decimal_places=2, max_digits=12)),
                ('sort_order', models.PositiveIntegerField(default=0)),
                ('status', models.CharField(
                    choices=[
                        ('pending', 'Pending funding'),
                        ('funded', 'Funded in escrow'),
                        ('in_progress', 'In progress'),
                        ('completed_pending_payout', 'Complete — pending admin payout'),
                        ('paid_out', 'Paid out to expert'),
                        ('cancelled', 'Cancelled'),
                    ],
                    default='pending',
                    max_length=30,
                )),
                ('completed_at', models.DateTimeField(blank=True, null=True)),
                ('funded_at', models.DateTimeField(blank=True, null=True)),
                ('paid_out_at', models.DateTimeField(blank=True, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('quote', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='milestones',
                    to='network.artisanquote',
                )),
            ],
            options={
                'ordering': ['sort_order', 'id'],
            },
        ),
        migrations.CreateModel(
            name='ArtisanMilestoneEscrow',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('quote_amount', models.DecimalField(decimal_places=2, max_digits=12)),
                ('platform_fee', models.DecimalField(decimal_places=2, max_digits=12)),
                ('amount', models.DecimalField(decimal_places=2, help_text='Total charged to client', max_digits=12)),
                ('flutterwave_tx_ref', models.CharField(max_length=255, unique=True)),
                ('status', models.CharField(
                    choices=[
                        ('held', 'Funds Held'),
                        ('released_to_freelancer', 'Released to Expert'),
                        ('refunded_to_client', 'Refunded to Client'),
                        ('failed', 'Payment Failed'),
                    ],
                    default='held',
                    max_length=30,
                )),
                ('released_at', models.DateTimeField(blank=True, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('client', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='milestone_escrows_as_client',
                    to='network.user',
                )),
                ('expert', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='milestone_escrows_as_expert',
                    to='network.user',
                )),
                ('gig', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='milestone_escrows',
                    to='network.gig',
                )),
                ('milestone', models.OneToOneField(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='escrow_payment',
                    to='network.artisanquotemilestone',
                )),
            ],
            options={
                'ordering': ['-created_at'],
            },
        ),
    ]
