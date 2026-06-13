"""Seed vocational artisan skills for SuqSphere Hire and Artisan discovery."""
from django.core.management.base import BaseCommand
from django.utils.text import slugify

from network.models import ArtisanSkill

HIRE_SKILLS = [
    ("Plumber", "Wrench", "Plumbing installation and repairs"),
    ("Electrician", "Zap", "Electrical wiring and repairs"),
    ("Carpenter", "Hammer", "Woodwork, furniture, and fixtures"),
    ("Mechanic", "Car", "Vehicle repair and maintenance"),
    ("Painter", "Paintbrush", "Interior and exterior painting"),
    ("Mason", "Brick", "Bricklaying and masonry"),
    ("Welder", "Flame", "Metal fabrication and welding"),
    ("AC Technician", "Wind", "Air conditioning service"),
    ("Generator Technician", "Power", "Generator repair and servicing"),
    ("Driver", "CarFront", "Professional driving services"),
    ("Cleaner", "Sparkles", "Home and office cleaning"),
    ("Gardener", "Leaf", "Landscaping and gardening"),
    ("Tiler", "Grid3X3", "Floor and wall tiling"),
    ("POP Installer", "Square", "Plaster of Paris ceiling work"),
    ("Roofer", "Home", "Roofing installation and repair"),
    ("Locksmith", "Key", "Lock installation and repair"),
    ("Tailor", "Scissors", "Custom clothing and alterations"),
    ("Vulcanizer", "Circle", "Tire repairs and replacement"),
    ("Phone Repair", "Smartphone", "Mobile device repairs"),
    ("Computer Repair", "Laptop", "PC and laptop repairs"),
    ("Aluminium Fitter", "Frame", "Aluminium doors and windows"),
]


class Command(BaseCommand):
    help = "Seed artisan skill categories (idempotent)."

    def handle(self, *args, **options):
        created = 0
        updated = 0
        for name, icon, description in HIRE_SKILLS:
            slug = slugify(name)
            _, was_created = ArtisanSkill.objects.update_or_create(
                slug=slug,
                defaults={"name": name, "icon": icon, "description": description},
            )
            if was_created:
                created += 1
            else:
                updated += 1
        total = ArtisanSkill.objects.count()
        self.stdout.write(
            self.style.SUCCESS(
                f"Artisan skills ready: {total} total ({created} created, {updated} updated)."
            )
        )
