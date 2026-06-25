from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("network", "0076_user_city"),
    ]

    operations = [
        migrations.AlterField(
            model_name="user",
            name="state",
            field=models.CharField(
                blank=True,
                help_text="State or region where user is located",
                max_length=100,
                null=True,
            ),
        ),
    ]
