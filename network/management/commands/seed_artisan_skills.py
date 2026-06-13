"""Seed ArtisanSkill rows for the Artisans feature (vocational / local trades)."""
from django.core.management.base import BaseCommand

from network.models import ArtisanSkill

DEFAULT_SKILLS = [
    ("Plumber", "plumber", "Plumbing installation and repairs"),
    ("Electrician", "electrician", "Electrical wiring and repairs"),
    ("Carpenter", "carpenter", "Woodwork and furniture"),
    ("Mechanic", "mechanic", "Vehicle repair and maintenance"),
    ("Painter", "painter", "Interior and exterior painting"),
    ("Mason", "mason", "Bricklaying and masonry"),
    ("Welder", "welder", "Metal fabrication and welding"),
    ("AC Technician", "ac-technician", "Air conditioning service"),
    ("Generator Technician", "generator-technician", "Generator repair and servicing"),
    ("Driver", "driver", "Professional driving services"),
    ("Cleaner", "cleaner", "Home and office cleaning"),
    ("Gardener", "gardener", "Landscaping and gardening"),
    ("Tiler", "tiler", "Floor and wall tiling"),
    ("POP Installer", "pop-installer", "Plaster of Paris ceiling work"),
    ("Roofer", "roofer", "Roofing installation and repair"),
    ("Locksmith", "locksmith", "Lock installation and repair"),
]


class Command(BaseCommand):
    help = "Seed artisan skill categories (idempotent)."

    def handle(self, *args, **options):
        created = 0
        for name, slug, description in DEFAULT_SKILLS:
            _, was_created = ArtisanSkill.objects.get_or_create(
                slug=slug,
                defaults={"name": name, "description": description},
            )
            if was_created:
                created += 1
        total = ArtisanSkill.objects.count()
        self.stdout.write(self.style.SUCCESS(f"Artisan skills ready: {total} total ({created} newly created)."))
