# Generated manually — migrate legacy order_type/quantity into multi-product fields

from django.db import migrations, models


def forwards_migrate_legacy(apps, schema_editor):
    WaitlistEntry = apps.get_model("ileyaorders", "WaitlistEntry")
    for row in WaitlistEntry.objects.all():
        ot = getattr(row, "order_type", None)
        q = getattr(row, "quantity", None) or 1
        if ot == "ram":
            row.ram_quantity = q
            row.cow_quantity = 0
        elif ot == "cow":
            row.ram_quantity = 0
            row.cow_quantity = q
        elif ot == "food":
            row.ram_quantity = 0
            row.cow_quantity = 0
            notes = (getattr(row, "notes", None) or "").strip()
            if notes:
                row.food_items = notes[:4000]
        else:
            row.ram_quantity = 0
            row.cow_quantity = 0
        row.save()


class Migration(migrations.Migration):

    dependencies = [
        ("ileyaorders", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="waitlistentry",
            name="ram_quantity",
            field=models.PositiveIntegerField(default=0),
        ),
        migrations.AddField(
            model_name="waitlistentry",
            name="cow_quantity",
            field=models.PositiveIntegerField(default=0),
        ),
        migrations.AddField(
            model_name="waitlistentry",
            name="food_items",
            field=models.TextField(blank=True, default="", help_text="Rice, beans, dates, corn, ginger — describe what you need"),
        ),
        migrations.AddField(
            model_name="waitlistentry",
            name="food_custom",
            field=models.TextField(blank=True, default="", help_text="Anything else not listed above"),
        ),
        migrations.RunPython(forwards_migrate_legacy, migrations.RunPython.noop),
        migrations.RemoveField(
            model_name="waitlistentry",
            name="order_type",
        ),
        migrations.RemoveField(
            model_name="waitlistentry",
            name="quantity",
        ),
        migrations.AlterField(
            model_name="waitlistentry",
            name="food_items",
            field=models.TextField(blank=True, help_text="Rice, beans, dates, corn, ginger — describe what you need"),
        ),
        migrations.AlterField(
            model_name="waitlistentry",
            name="food_custom",
            field=models.TextField(blank=True, help_text="Anything else not listed above"),
        ),
    ]
