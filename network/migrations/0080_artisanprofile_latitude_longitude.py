from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('network', '0079_gig_is_direct_booking'),
    ]

    operations = [
        migrations.AddField(
            model_name='artisanprofile',
            name='latitude',
            field=models.DecimalField(blank=True, decimal_places=6, max_digits=9, null=True),
        ),
        migrations.AddField(
            model_name='artisanprofile',
            name='longitude',
            field=models.DecimalField(blank=True, decimal_places=6, max_digits=9, null=True),
        ),
    ]
