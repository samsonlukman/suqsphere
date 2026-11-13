from django.db import migrations, models
import django.utils.timezone


class Migration(migrations.Migration):

    dependencies = [
        ("network", "0086_volunteerapplication"),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            state_operations=[
                migrations.AddField(
                    model_name="groupcomment",
                    name="timestamp",
                    field=models.DateTimeField(default=django.utils.timezone.now),
                ),
            ],
            database_operations=[
                migrations.RunSQL(
                    sql="""
                        ALTER TABLE network_groupcomment
                        ADD COLUMN IF NOT EXISTS timestamp timestamp with time zone DEFAULT NOW();
                        UPDATE network_groupcomment SET timestamp = NOW() WHERE timestamp IS NULL;
                        ALTER TABLE network_groupcomment ALTER COLUMN timestamp SET DEFAULT NOW();
                        ALTER TABLE network_groupcomment ALTER COLUMN timestamp SET NOT NULL;
                    """,
                    reverse_sql=(
                        "ALTER TABLE network_groupcomment DROP COLUMN IF EXISTS timestamp;"
                    ),
                ),
            ],
        ),
    ]
