from django.db import models


class WaitlistEntry(models.Model):
    class Location(models.TextChoices):
        ILORIN = "ilorin", "Ilorin"
        OSOGBO = "osogbo", "Osogbo"
        IBADAN = "ibadan", "Ibadan"
        LAGOS = "lagos", "Lagos"

    full_name = models.CharField(max_length=200)
    email = models.EmailField(max_length=254)
    phone_number = models.CharField(max_length=32)
    location = models.CharField(
        max_length=32,
        choices=Location.choices,
        default=Location.ILORIN,
    )
    # Livestock — 0 means not ordering that item (users can order ram + cow together)
    ram_quantity = models.PositiveIntegerField(default=0)
    cow_quantity = models.PositiveIntegerField(default=0)
    # Food — free text for listed staples; optional extra line for items not on the list
    food_items = models.TextField(
        blank=True,
        help_text="Rice, beans, dates, corn, ginger — describe what you need",
    )
    food_custom = models.TextField(
        blank=True,
        help_text="Anything else not listed above",
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Waitlist entry"
        verbose_name_plural = "Waitlist entries"

    def __str__(self):
        parts = []
        if self.ram_quantity:
            parts.append(f"{self.ram_quantity} ram(s)")
        if self.cow_quantity:
            parts.append(f"{self.cow_quantity} cow(s)")
        if self.food_items or self.food_custom:
            parts.append("food")
        summary = ", ".join(parts) if parts else "—"
        return f"{self.full_name} — {summary} ({self.location})"


class LagosRamsLocationLead(models.Model):
    class Area(models.TextChoices):
        OSHODI = "Oshodi", "Oshodi"
        IYANA_IPAJA = "Iyana Ipaja", "Iyana Ipaja"
        OJOTA = "Ojota", "Ojota"
        MILE_12 = "Mile 12", "Mile 12"
        MILE_2 = "Mile 2", "Mile 2"
        IKOTUN = "Ikotun", "Ikotun"
        YABA = "Yaba", "Yaba"
        AGEGE = "Agege", "Agege"
        OJUELEGBA = "Ojuelegba", "Ojuelegba"
        AJAH = "Ajah", "Ajah"
        CMS = "CMS", "CMS"
        COASTAIN = "Coastain", "Coastain"
        MUSHIN = "Mushin", "Mushin"
        EBUTTE_METTA = "Ebutte Metta", "Ebutte Metta"
        IKEJA = "Ikeja", "Ikeja"
        APAPA = "Apapa", "Apapa"
        FESTAC = "Festac", "Festac"
        BADAGRY_IJANIKI = "Badagry(Ijaniki)", "Badagry(Ijaniki)"
        ABULE_EGBA = "Abule Egba", "Abule Egba"
        IKORODU = "Ikorodu", "Ikorodu"
        LASU = "Lasu", "Lasu"
        OJO = "Ojo", "Ojo"
        IDIMU = "Idimu", "Idimu"
        OKOTA_ISOLO = "Okota-Isolo", "Okota-Isolo"
        SURULERE = "Surulere", "Surulere"
        TOLL_GATE_BEFORE_SANGO = "Toll Gate Before Sango", "Toll Gate Before Sango"

    full_name = models.CharField(max_length=200)
    phone_number = models.CharField(max_length=32)
    area = models.CharField(max_length=40, choices=Area.choices)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Lagos Rams location lead"
        verbose_name_plural = "Lagos Rams location leads"

    def __str__(self):
        return f"{self.full_name} — {self.area}"


class Ileya26AccessCode(models.Model):
    """SUQ-####### access codes for /ileya26-dev (pool of 100; unused = not yet claimed)."""

    code = models.CharField(max_length=16, unique=True, db_index=True)
    claimed_at = models.DateTimeField(null=True, blank=True, db_index=True)

    class Meta:
        ordering = ["code"]
        verbose_name = "Ileya26 dev access code"
        verbose_name_plural = "Ileya26 dev access codes"

    def __str__(self):
        return self.code

    @property
    def is_unused(self) -> bool:
        return self.claimed_at is None


class Ileya26DevRegistration(models.Model):
    """Registration tied to a single access code (create on first save; update afterwards)."""

    class Location(models.TextChoices):
        ILORIN = "Ilorin", "Ilorin"
        OFFA = "Offa", "Offa"
        IBADAN = "Ibadan", "Ibadan"
        OSOGBO = "Osogbo", "Osogbo"
        ABEOKUTA = "Abeokuta", "Abeokuta"
        LAGOS = "Lagos", "Lagos"

    access_code = models.OneToOneField(
        Ileya26AccessCode,
        on_delete=models.CASCADE,
        related_name="registration",
    )
    full_name = models.CharField(max_length=200)
    location = models.CharField(max_length=32, choices=Location.choices)
    orders = models.TextField(blank=True, default="")
    livestock_tags = models.TextField(
        blank=True,
        default="",
        help_text="Ram, goat, cow tag(s) or identifiers",
    )
    phone_number = models.CharField(max_length=32)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        verbose_name = "Ileya26 dev registration"
        verbose_name_plural = "Ileya26 dev registrations"

    def __str__(self):
        return f"{self.full_name} ({self.access_code.code})"

