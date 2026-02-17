"""
Management command to create sample market products and gigs for the 10 sample users.
Products get a placeholder image with seller initials. Gigs have no image model.
Usage: python manage.py create_sample_market_gigs
"""
from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from io import BytesIO
from decimal import Decimal

from network.models import (
    User,
    Category,
    Currency,
    Product,
    MarketImage,
    ServiceCategory,
    Gig,
)

# Same 10 users as create_sample_users_posts
SAMPLE_USERNAMES = [
    "amina_okafor", "chidi_nwosu", "fatima_ibrahim", "emeka_okoli", "ngozi_eze",
    "tunde_adeyemi", "blessing_uche", "ibrahim_suleiman", "chioma_nnamdi", "oluwaseun_bakare",
]

# Market categories (Category for products)
MARKET_CATEGORIES = [
    "Electronics",
    "Fashion",
    "Home & Living",
    "Books & Media",
    "Sports",
    "Handmade",
]

# Sample products: (title, description, price_low, price_high)
SAMPLE_PRODUCTS = [
    ("Wireless Earbuds", "Good quality wireless earbuds, barely used. Comes with case.", 8000, 15000),
    ("Canvas Backpack", "Sturdy canvas backpack, multiple pockets. Great for school or travel.", 5000, 12000),
    ("Table Lamp", "Modern table lamp, perfect for bedside or desk.", 4000, 9000),
    ("Python Programming Book", "Learn Python from scratch. Slightly used, no highlights.", 3000, 6000),
    ("Running Shoes", "Comfortable running shoes, size 42. Light use.", 12000, 22000),
    ("Handwoven Basket", "Traditional handwoven basket, local artisan made.", 2500, 5500),
    ("USB-C Hub", "4-in-1 USB-C hub with HDMI. Brand new.", 7000, 14000),
    ("Cotton T-Shirt", "100% cotton t-shirt, various colors. New with tags.", 2000, 4500),
    ("Desk Organizer", "Wooden desk organizer with slots for pens and phone.", 3500, 7000),
    ("Yoga Mat", "Non-slip yoga mat, includes carry strap.", 4000, 8000),
]

# Service categories for gigs (must exist; create_test_gigs_jobs or init_service_categories create them)
SERVICE_CATEGORY_NAMES = [
    "Web Development",
    "Graphic Design",
    "Content Writing",
    "Mobile App Development",
    "Digital Marketing",
]

# Sample gigs: (title, description, skills, budget_low, budget_high, days_from_now)
SAMPLE_GIGS = [
    ("Landing Page for Startup", "Need a simple, modern landing page for a tech startup. One page, responsive.", "HTML, CSS, JavaScript", 50000, 120000, 14),
    ("Logo Design", "Create a professional logo for a food delivery brand. Need 3 concepts.", "Logo design, Adobe Illustrator", 25000, 60000, 10),
    ("Blog Posts (5 articles)", "Need 5 SEO-friendly blog posts, 800 words each. Topic: small business tips.", "Content writing, SEO", 30000, 70000, 21),
    ("React Native App (MVP)", "Build an MVP for a booking app. List, detail, and simple booking flow.", "React Native, Firebase", 200000, 400000, 45),
    ("Social Media Graphics", "10 Instagram and Facebook graphics for a fitness brand. Templates preferred.", "Canva, Graphic design", 15000, 40000, 7),
    ("Django REST API", "Backend API for a mobile app. Auth, CRUD, file upload. Documentation required.", "Django, REST, PostgreSQL", 80000, 180000, 30),
    ("Product Photography", "Photograph 20 product images for e-commerce. White background.", "Photography, Lightroom", 20000, 50000, 14),
    ("Email Newsletter Setup", "Set up Mailchimp and design a welcome email sequence (5 emails).", "Email marketing, Copywriting", 25000, 55000, 10),
    ("Figma to React", "Convert 5 Figma screens to responsive React components.", "React, Figma", 60000, 130000, 21),
    ("Data Entry (100 rows)", "Enter 100 rows from PDF into Excel. Clear formatting required.", "Excel, Data entry", 5000, 15000, 3),
]


def make_placeholder_image(initials: str, size=(400, 400)):
    """Create a simple placeholder image with initials (e.g. 'AO'). Returns PNG bytes."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return None
    img = Image.new("RGB", size, color=(53, 75, 50))  # dark green #354b32
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 120)
    except (OSError, IOError):
        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 120)
        except (OSError, IOError):
            font = ImageFont.load_default()
    # Center text
    bbox = draw.textbbox((0, 0), initials, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x = (size[0] - tw) // 2
    y = (size[1] - th) // 2
    draw.text((x, y), initials, fill=(254, 227, 103), font=font)  # yellow #fee367
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


class Command(BaseCommand):
    help = "Create sample market products and gigs for the 10 sample users (with placeholder images)"

    def handle(self, *args, **options):
        # Resolve users
        users = list(User.objects.filter(username__in=SAMPLE_USERNAMES).order_by("id"))
        if len(users) < 10:
            self.stdout.write(
                self.style.ERROR(
                    f"Expected 10 sample users; found {len(users)}. Run create_sample_users_posts first."
                )
            )
            return

        # Currency (NGN)
        currency, _ = Currency.objects.get_or_create(
            currencyName="NGN",
            defaults={},
        )

        # Market categories
        for cat_name in MARKET_CATEGORIES:
            Category.objects.get_or_create(categoryName=cat_name)

        categories = list(Category.objects.filter(categoryName__in=MARKET_CATEGORIES))

        # Service categories (for gigs)
        for name in SERVICE_CATEGORY_NAMES:
            ServiceCategory.objects.get_or_create(
                name=name,
                defaults={"description": f"Services in {name}"},
            )
        service_cats = list(ServiceCategory.objects.filter(name__in=SERVICE_CATEGORY_NAMES))

        products_created = 0
        gigs_created = 0
        images_created = 0

        # --- Products (and placeholder images) per user
        for i, user in enumerate(users):
            initials = (user.first_name[:1] + user.last_name[:1]).upper() if (user.first_name and user.last_name) else user.username[:2].upper()
            image_bytes = make_placeholder_image(initials)

            for j in range(3):
                idx = (i * 3 + j) % len(SAMPLE_PRODUCTS)
                title, desc, low, high = SAMPLE_PRODUCTS[idx]
                price = Decimal(str((low + high) // 2))
                cat = categories[j % len(categories)]

                product = Product.objects.create(
                    title=f"{title} (by {user.username})",
                    description=desc,
                    seller=user,
                    category=cat,
                    currency=currency,
                    price=price,
                    stock_quantity=5,
                    weight=Decimal("1.5"),
                    is_active=True,
                    is_featured=(j == 0),
                    country="Nigeria",
                    state="LAGOS",
                    city="Ikeja",
                    address_line1="Sample address",
                )
                products_created += 1

                if image_bytes:
                    from django.core.files.base import ContentFile
                    mimg = MarketImage(product=product)
                    mimg.image.save(
                        f"placeholder_{product.id}_{initials}.png",
                        ContentFile(image_bytes),
                        save=True,
                    )
                    images_created += 1

            self.stdout.write(self.style.SUCCESS(f"  Products for {user.username}: 3"))

        # --- Gigs per user
        for i, user in enumerate(users):
            for j in range(2):
                idx = (i * 2 + j) % len(SAMPLE_GIGS)
                title, desc, skills, budget_low, budget_high, days = SAMPLE_GIGS[idx]
                budget = Decimal(str((budget_low + budget_high) // 2))
                deadline = timezone.now() + timedelta(days=days)
                cat = service_cats[j % len(service_cats)]

                Gig.objects.create(
                    title=title,
                    description=desc,
                    required_skills=skills,
                    client=user,
                    budget=budget,
                    currency=currency,
                    deadline=deadline,
                    status="open",
                    category=cat,
                )
                gigs_created += 1

            self.stdout.write(self.style.SUCCESS(f"  Gigs for {user.username}: 2"))

        self.stdout.write(
            self.style.SUCCESS(
                f"\nDone. {products_created} products, {images_created} placeholder images, {gigs_created} gigs created."
            )
        )
