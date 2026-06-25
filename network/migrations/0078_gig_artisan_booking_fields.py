from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('network', '0077_user_state_free_text'),
    ]

    operations = [
        migrations.AddField(
            model_name='gig',
            name='artisan_skill',
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='gigs',
                to='network.artisanskill',
            ),
        ),
        migrations.AddField(
            model_name='gig',
            name='location_state',
            field=models.CharField(blank=True, max_length=100),
        ),
        migrations.AddField(
            model_name='gig',
            name='location_city',
            field=models.CharField(blank=True, max_length=100),
        ),
        migrations.AddField(
            model_name='gig',
            name='location_area',
            field=models.CharField(blank=True, max_length=100),
        ),
        migrations.AddField(
            model_name='gig',
            name='location_address',
            field=models.CharField(blank=True, max_length=255),
        ),
        migrations.AddField(
            model_name='gig',
            name='scheduled_date',
            field=models.DateField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='gig',
            name='scheduled_time',
            field=models.TimeField(blank=True, null=True),
        ),
    ]
