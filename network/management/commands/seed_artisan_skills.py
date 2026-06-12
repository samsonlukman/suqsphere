"""Seed vocational artisan skills matching handy-pros-africa categories."""
from django.core.management.base import BaseCommand
from django.utils.text import slugify

from network.models import ArtisanSkill

HIRE_SKILLS = [
    ("Plumber", "Wrench", "Pipe repairs, installations, and water systems"),
    ("Electrician", "Zap", "Electrical wiring, repairs, and installations"),
    ("Carpenter", "Hammer", "Woodwork, furniture, and fixtures"),
    ("Mechanic", "Car", "Vehicle repairs and maintenance"),
    ("AC Technician", "Wind", "Air conditioning installation and repairs"),
    ("Generator Repair", "Power", "Generator servicing and repairs"),
    ("Painter", "Paintbrush", "Interior and exterior painting"),
    ("Welder", "Flame", "Metal fabrication and welding"),
    ("Tailor", "Scissors", "Custom clothing and alterations"),
    ("Vulcanizer", "Circle", "Tire repairs and replacement"),
    ("Phone Repair", "Smartphone", "Mobile device repairs"),
    ("Computer Repair", "Laptop", "PC and laptop repairs"),
    ("Mason", "Brick", "Bricklaying and construction"),
    ("Tiler", "Grid3X3", "Floor and wall tiling"),
    ("POP & Ceiling", "Square", "Plaster of Paris and ceiling work"),
    ("Aluminium Fitter", "Frame", "Aluminium doors and windows"),
]


class Command(BaseCommand):
    help = "Seed artisan skills for SuqSphere Hire (gigs feature)"

    def handle(self, *args, **options):
        created = 0
        updated = 0
        for name, icon, description in HIRE_SKILLS:
            slug = slugify(name)
            skill, was_created = ArtisanSkill.objects.update_or_create(
                slug=slug,
                defaults={"name": name, "icon": icon, "description": description},
            )
            if was_created:
                created += 1
            else:
                updated += 1
        self.stdout.write(
            self.style.SUCCESS(f"Artisan skills: {created} created, {updated} updated.")
        )
