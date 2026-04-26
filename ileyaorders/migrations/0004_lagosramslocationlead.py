from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("ileyaorders", "0003_add_email"),
    ]

    operations = [
        migrations.CreateModel(
            name="LagosRamsLocationLead",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("full_name", models.CharField(max_length=200)),
                ("phone_number", models.CharField(max_length=32)),
                (
                    "area",
                    models.CharField(
                        choices=[
                            ("Oshodi", "Oshodi"),
                            ("Iyana Ipaja", "Iyana Ipaja"),
                            ("Ojota", "Ojota"),
                            ("Mile 12", "Mile 12"),
                            ("Mile 2", "Mile 2"),
                            ("Ikotun", "Ikotun"),
                            ("Yaba", "Yaba"),
                            ("Agege", "Agege"),
                            ("Ojuelegba", "Ojuelegba"),
                            ("Ajah", "Ajah"),
                            ("CMS", "CMS"),
                            ("Coastain", "Coastain"),
                            ("Mushin", "Mushin"),
                            ("Ebutte Metta", "Ebutte Metta"),
                            ("Ikeja", "Ikeja"),
                            ("Apapa", "Apapa"),
                            ("Festac", "Festac"),
                            ("Badagry(Ijaniki)", "Badagry(Ijaniki)"),
                            ("Abule Egba", "Abule Egba"),
                        ],
                        max_length=40,
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={
                "verbose_name": "Lagos Rams location lead",
                "verbose_name_plural": "Lagos Rams location leads",
                "ordering": ["-created_at"],
            },
        ),
    ]
