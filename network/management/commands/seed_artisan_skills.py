from django.core.management.base import BaseCommand
from network.models import ArtisanSkill

HANDY_PROS_SKILLS = [
    ('Plumber', 'plumber', 'Wrench', 'Pipe repairs, installations, and water systems'),
    ('Electrician', 'electrician', 'Zap', 'Electrical wiring, repairs, and installations'),
    ('Carpenter', 'carpenter', 'Hammer', 'Woodwork, furniture, and fixtures'),
    ('Mechanic', 'mechanic', 'Car', 'Vehicle repairs and maintenance'),
    ('AC Technician', 'ac-technician', 'Wind', 'Air conditioning installation and repairs'),
    ('Generator Repair', 'generator-repair', 'Power', 'Generator servicing and repairs'),
    ('Painter', 'painter', 'Paintbrush', 'Interior and exterior painting'),
    ('Welder', 'welder', 'Flame', 'Metal fabrication and welding'),
    ('Tailor', 'tailor', 'Scissors', 'Custom clothing and alterations'),
    ('Vulcanizer', 'vulcanizer', 'Circle', 'Tire repairs and replacement'),
    ('Phone Repair', 'phone-repair', 'Smartphone', 'Mobile device repairs'),
    ('Computer Repair', 'computer-repair', 'Laptop', 'PC and laptop repairs'),
    ('Mason', 'mason', 'Brick', 'Bricklaying and construction'),
    ('Tiler', 'tiler', 'Grid3X3', 'Floor and wall tiling'),
    ('POP & Ceiling', 'pop-ceiling', 'Square', 'Plaster of Paris and ceiling work'),
    ('Aluminium Fitter', 'aluminium-fitter', 'Frame', 'Aluminium doors and windows'),
]


class Command(BaseCommand):
    help = 'Seed handy-pros artisan skill categories (16 trades).'

    def handle(self, *args, **options):
        created = 0
        for name, slug, icon, description in HANDY_PROS_SKILLS:
            _, was_created = ArtisanSkill.objects.update_or_create(
                slug=slug,
                defaults={'name': name, 'icon': icon, 'description': description},
            )
            if was_created:
                created += 1
        total = ArtisanSkill.objects.count()
        self.stdout.write(self.style.SUCCESS(f'Artisan skills ready: {total} total ({created} newly created).'))
