"""
Preview catalogue for 1448 Auctions.

Creates 20 test sellers and labelled is_demo lots with representative
studio photography. These are not live seller listings.
"""
from io import BytesIO

import requests
from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from PIL import Image

from network.auction.schedule import ensure_week
from network.models_auction import AuctionLot, AuctionLotImage

User = get_user_model()

U = "https://images.unsplash.com"
Q = "auto=format&fit=crop&w=1600&q=80"

# Representative studio / still-life frames only — not attributed to a real 1448 seller.
CATALOGUE = [
    {
        "title": "Closed-back wireless headphones",
        "category": "electronics",
        "brand_model": "Studio reference",
        "condition": "like_new",
        "city": "Lagos",
        "state": "Lagos",
        "starting": "45000",
        "market": "120000",
        "images": [
            f"{U}/photo-1505740420928-5e560c06d30e?{Q}",
            f"{U}/photo-1484704849700-f032a568e944?{Q}",
            f"{U}/photo-1546435770-a3e426bf472b?{Q}",
        ],
    },
    {
        "title": "Smartphone on a pale ground",
        "category": "electronics",
        "brand_model": "Studio reference",
        "condition": "new",
        "city": "Abuja",
        "state": "FCT",
        "starting": "80000",
        "market": "210000",
        "images": [
            f"{U}/photo-1511707171634-5f897ff02aa9?{Q}",
            f"{U}/photo-1592899677977-9c10ca588bbd?{Q}",
            f"{U}/photo-1580910051074-3eb694886505?{Q}",
        ],
    },
    {
        "title": "Notebook computer",
        "category": "electronics",
        "brand_model": "Studio reference",
        "condition": "good",
        "city": "Ibadan",
        "state": "Oyo",
        "starting": "95000",
        "market": "280000",
        "images": [
            f"{U}/photo-1496181133206-80ce9b88a853?{Q}",
            f"{U}/photo-1517336714731-489689fd1ca8?{Q}",
            f"{U}/photo-1484788984921-03950022c9ef?{Q}",
        ],
    },
    {
        "title": "Rangefinder-style camera",
        "category": "electronics",
        "brand_model": "Studio reference",
        "condition": "good",
        "city": "Port Harcourt",
        "state": "Rivers",
        "starting": "70000",
        "market": "190000",
        "images": [
            f"{U}/photo-1516035069371-29a1b244cc32?{Q}",
            f"{U}/photo-1502920917128-1aa500764cbd?{Q}",
            f"{U}/photo-1495707902641-75cac588d2e9?{Q}",
        ],
    },
    {
        "title": "Wrist computer",
        "category": "electronics",
        "brand_model": "Studio reference",
        "condition": "like_new",
        "city": "Kano",
        "state": "Kano",
        "starting": "35000",
        "market": "95000",
        "images": [
            f"{U}/photo-1523275335684-37898b6baf30?{Q}",
            f"{U}/photo-1434493789847-2f02dc6ce581?{Q}",
            f"{U}/photo-1579586337278-3befd40fd17a?{Q}",
        ],
    },
    {
        "title": "Structured leather tote",
        "category": "fashion",
        "brand_model": "Studio reference",
        "condition": "like_new",
        "city": "Lagos",
        "state": "Lagos",
        "starting": "18000",
        "market": "65000",
        "images": [
            f"{U}/photo-1548036328-c9fa89d128fa?{Q}",
            f"{U}/photo-1590874103328-eac38a94180d?{Q}",
            f"{U}/photo-1584917865442-de89df76afd3?{Q}",
        ],
    },
    {
        "title": "Low-profile trainers",
        "category": "fashion",
        "brand_model": "Studio reference",
        "condition": "new",
        "city": "Abeokuta",
        "state": "Ogun",
        "starting": "12000",
        "market": "42000",
        "images": [
            f"{U}/photo-1542291026-7eec264c27ff?{Q}",
            f"{U}/photo-1460353581641-37baddab0fa2?{Q}",
            f"{U}/photo-1549298916-b41d501d3772?{Q}",
        ],
    },
    {
        "title": "Wool-blend overcoat",
        "category": "fashion",
        "brand_model": "Studio reference",
        "condition": "good",
        "city": "Jos",
        "state": "Plateau",
        "starting": "25000",
        "market": "85000",
        "images": [
            f"{U}/photo-1539533018447-63fcce2678e3?{Q}",
            f"{U}/photo-1591047139829-d91aecb6caea?{Q}",
            f"{U}/photo-1489987707025-afc232f7ea0f?{Q}",
        ],
    },
    {
        "title": "Round acetate sunglasses",
        "category": "fashion",
        "brand_model": "Studio reference",
        "condition": "new",
        "city": "Enugu",
        "state": "Enugu",
        "starting": "8000",
        "market": "28000",
        "images": [
            f"{U}/photo-1511499767150-a48a237f0083?{Q}",
            f"{U}/photo-1473496169904-658ba7c44d8a?{Q}",
            f"{U}/photo-1572635196237-14b3f2816f27?{Q}",
        ],
    },
    {
        "title": "Gold-tone bracelet watch",
        "category": "fashion",
        "brand_model": "Studio reference",
        "condition": "like_new",
        "city": "Ilorin",
        "state": "Kwara",
        "starting": "22000",
        "market": "78000",
        "images": [
            f"{U}/photo-1524592094714-0f0654e20314?{Q}",
            f"{U}/photo-1522312346375-d1a52e2b99b3?{Q}",
            f"{U}/photo-1533139502658-0198f920d8e8?{Q}",
        ],
    },
    {
        "title": "Upholstered lounge chair",
        "category": "home",
        "brand_model": "Studio reference",
        "condition": "good",
        "city": "Ikeja",
        "state": "Lagos",
        "starting": "55000",
        "market": "180000",
        "images": [
            f"{U}/photo-1567538096630-e0c55bd6374c?{Q}",
            f"{U}/photo-1586023492125-27b2c045efd7?{Q}",
            f"{U}/photo-1555041469-a586c61ea9bc?{Q}",
        ],
    },
    {
        "title": "Paper shade table lamp",
        "category": "home",
        "brand_model": "Studio reference",
        "condition": "new",
        "city": "Benin City",
        "state": "Edo",
        "starting": "9000",
        "market": "32000",
        "images": [
            f"{U}/photo-1507473880760-e37cfdf71fe7?{Q}",
            f"{U}/photo-1513506003901-1e6a229e2d15?{Q}",
            f"{U}/photo-1543198126-a8ad8e47fb22?{Q}",
        ],
    },
    {
        "title": "Stoneware vessel",
        "category": "home",
        "brand_model": "Studio reference",
        "condition": "new",
        "city": "Owerri",
        "state": "Imo",
        "starting": "6000",
        "market": "22000",
        "images": [
            f"{U}/photo-1578500494198-246f612d3b3d?{Q}",
            f"{U}/photo-1610701596007-11502861dcfa?{Q}",
            f"{U}/photo-1565193566173-7a0ee3dbe50d?{Q}",
        ],
    },
    {
        "title": "Washed linen bedding",
        "category": "home",
        "brand_model": "Studio reference",
        "condition": "new",
        "city": "Calabar",
        "state": "Cross River",
        "starting": "15000",
        "market": "48000",
        "images": [
            f"{U}/photo-1522771739844-6a9f6d5f14af?{Q}",
            f"{U}/photo-1505693412463-278714dd176b?{Q}",
            f"{U}/photo-1631049307264-da0ec9d70304?{Q}",
        ],
    },
    {
        "title": "Low pile wool rug",
        "category": "home",
        "brand_model": "Studio reference",
        "condition": "good",
        "city": "Kaduna",
        "state": "Kaduna",
        "starting": "20000",
        "market": "70000",
        "images": [
            f"{U}/photo-1600166898405-da9535204843?{Q}",
            f"{U}/photo-1555041469-a586c61ea9bc?{Q}",
            f"{U}/photo-1616486338812-3dadae4b4ace?{Q}",
        ],
    },
    {
        "title": "Espresso machine",
        "category": "appliances",
        "brand_model": "Studio reference",
        "condition": "like_new",
        "city": "Lekki",
        "state": "Lagos",
        "starting": "65000",
        "market": "195000",
        "images": [
            f"{U}/photo-1517668808822-9ebb02f2a0e6?{Q}",
            f"{U}/photo-1495474472287-4d71bcdd2085?{Q}",
            f"{U}/photo-1509042239860-f550ce710b93?{Q}",
        ],
    },
    {
        "title": "Countertop blender",
        "category": "appliances",
        "brand_model": "Studio reference",
        "condition": "good",
        "city": "Osogbo",
        "state": "Osun",
        "starting": "14000",
        "market": "45000",
        "images": [
            f"{U}/photo-1570222094114-d054a817e56b?{Q}",
            f"{U}/photo-1585515320310-259814833e62?{Q}",
            f"{U}/photo-1578500494198-246f612d3b3d?{Q}",
        ],
    },
    {
        "title": "Planetary stand mixer",
        "category": "appliances",
        "brand_model": "Studio reference",
        "condition": "like_new",
        "city": "Abeokuta",
        "state": "Ogun",
        "starting": "40000",
        "market": "135000",
        "images": [
            f"{U}/photo-1556910103-1c02745aae4d?{Q}",
            f"{U}/photo-1556912173-3d6dbd65e3b8?{Q}",
            f"{U}/photo-1506368249639-73a05d6f6488?{Q}",
        ],
    },
    {
        "title": "Electric kettle",
        "category": "appliances",
        "brand_model": "Studio reference",
        "condition": "new",
        "city": "Warri",
        "state": "Delta",
        "starting": "7000",
        "market": "24000",
        "images": [
            f"{U}/photo-1544787219-7f47ccb76574?{Q}",
            f"{U}/photo-1563820115975-159ac85c7520?{Q}",
            f"{U}/photo-1495474472287-4d71bcdd2085?{Q}",
        ],
    },
    {
        "title": "Tower fan",
        "category": "appliances",
        "brand_model": "Studio reference",
        "condition": "good",
        "city": "Maiduguri",
        "state": "Borno",
        "starting": "16000",
        "market": "52000",
        "images": [
            f"{U}/photo-1556911220-e15b29be8c8f?{Q}",
            f"{U}/photo-1581578731548-c64695cc6952?{Q}",
            f"{U}/photo-1556912173-46c336c7fd55?{Q}",
        ],
    },
]

DISCLAIMER = (
    "Preview catalogue. Photographs are representative studio stills used to "
    "show how 1448 Auctions presents product imagery. They are not pictures of "
    "a specific seller’s item and this lot is not available to bid."
)


def editorial_jpeg(raw: bytes) -> bytes:
    im = Image.open(BytesIO(raw)).convert("RGB")
    w, h = im.size
    target = 4 / 5
    if w / h > target:
        nw = int(h * target)
        left = (w - nw) // 2
        im = im.crop((left, 0, left + nw, h))
    else:
        nh = int(w / target)
        top = max((h - nh) // 2, 0)
        im = im.crop((0, top, w, min(top + nh, h)))
    im = im.resize((1200, 1500), Image.Resampling.LANCZOS)
    out = BytesIO()
    im.save(out, format="JPEG", quality=86, optimize=True)
    return out.getvalue()


def fetch(url: str) -> bytes | None:
    try:
        r = requests.get(
            url,
            timeout=10,
            headers={"User-Agent": "1448-Auctions-Preview/1.0"},
        )
        r.raise_for_status()
        if len(r.content) < 4000:
            return None
        return editorial_jpeg(r.content)
    except Exception:
        return None


class Command(BaseCommand):
    help = "Seed 20 labelled auction preview lots (not real seller inventory)."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Delete previous auction_preview_* lots and users.")

    def handle(self, *args, **options):
        week = ensure_week()
        if options["reset"]:
            users = User.objects.filter(username__startswith="auction_preview_")
            AuctionLot.objects.filter(seller__in=users).delete()
            users.delete()
            self.stdout.write("Cleared previous preview sellers.")

        created = 0
        for i, item in enumerate(CATALOGUE, start=1):
            username = f"auction_preview_{i:02d}"
            user, _ = User.objects.get_or_create(
                username=username,
                defaults={
                    "email": f"{username}@invalid.1448",
                    "first_name": "Preview",
                    "last_name": f"{item['category'].title()} {i:02d}",
                    "city": item["city"],
                    "state": item["state"],
                    "country": "Nigeria",
                    "is_active": True,
                },
            )
            user.set_unusable_password()
            user.save()
            if AuctionLot.objects.filter(seller=user, is_demo=True, title=item["title"]).exists():
                self.stdout.write(f"Skip existing {username}")
                continue
            with transaction.atomic():
                lot = AuctionLot.objects.create(
                    seller=user,
                    week=week,
                    title=item["title"],
                    description=DISCLAIMER,
                    category=item["category"],
                    brand_model=item["brand_model"],
                    condition=item["condition"],
                    city=item["city"],
                    state=item["state"],
                    fulfilment="nationwide",
                    delivery_notes="Preview only — no fulfilment.",
                    collection_available=False,
                    starting_bid=item["starting"],
                    market_value=item["market"],
                    market_value_evidence="Catalogue figure for layout, not an asking price from a seller.",
                    status="scheduled",
                    is_demo=True,
                    opens_at=week.bidding_open_at,
                    closes_at=week.bidding_close_at,
                )
                roles = ["hero", "angle", "condition"]
                saved = 0
                for j, url in enumerate(item["images"]):
                    data = fetch(url)
                    if not data:
                        self.stdout.write(self.style.WARNING(f"  image fail {username} #{j}"))
                        continue
                    img = AuctionLotImage(lot=lot, role=roles[j] if j < 3 else "extra", sort_order=j)
                    img.image.save(f"preview-{i:02d}-{j}.jpg", ContentFile(data), save=True)
                    saved += 1
                if saved == 0:
                    lot.delete()
                    self.stdout.write(self.style.ERROR(f"Dropped {username}: no images"))
                    continue
            created += 1
            self.stdout.write(self.style.SUCCESS(f"{username}: {item['title']} ({saved} frames)"))
        self.stdout.write(self.style.SUCCESS(f"Preview lots created this run: {created}"))
