"""Weekly Tuesday auction cycle in Africa/Lagos. Never hardcode dates in templates."""
import os
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.conf import settings
from django.utils import timezone


def force_live():
    """Temporary test switch: skip the Tuesday-only gate. Off in production unless env is set."""
    env = (os.environ.get("AUCTION_FORCE_LIVE") or "").strip().lower()
    if env in ("1", "true", "yes"):
        return True
    if env in ("0", "false", "no"):
        return False
    return bool(getattr(settings, "DEBUG", False))

LAGOS = ZoneInfo("Africa/Lagos")
BIDDING_OPENS = time(11, 0)
BIDDING_CLOSES = time(17, 0)


def as_lagos(dt=None):
    dt = dt or timezone.now()
    if timezone.is_naive(dt):
        dt = timezone.make_aware(dt, timezone.get_current_timezone())
    return dt.astimezone(LAGOS)


def _aware(d, t):
    return datetime.combine(d, t, tzinfo=LAGOS)


def auction_tuesday_for(dt=None):
    """The Tuesday this visit belongs to (today if still before 17:00 Lagos, else the next one)."""
    local = as_lagos(dt)
    if local.weekday() == 1 and local < _aware(local.date(), BIDDING_CLOSES):
        return local.date()
    days = (1 - local.weekday()) % 7
    if days == 0:
        days = 7
    return local.date() + timedelta(days=days)


def cycle_bounds(auction_date):
    """Wed submit → Thu/Fri review → Sat–Mon preview → Tuesday live."""
    submit_wed = auction_date - timedelta(days=6)
    review_thu = auction_date - timedelta(days=5)
    preview_sat = auction_date - timedelta(days=3)
    return {
        "auction_date": auction_date,
        "submissions_open_at": _aware(submit_wed, time.min),
        "review_open_at": _aware(review_thu, time.min),
        "preview_open_at": _aware(preview_sat, time.min),
        "bidding_open_at": _aware(auction_date, BIDDING_OPENS),
        "bidding_close_at": _aware(auction_date, BIDDING_CLOSES),
    }


def phase_for(dt=None):
    local = as_lagos(dt)
    auction_date = auction_tuesday_for(local)
    bounds = cycle_bounds(auction_date)
    open_at = bounds["bidding_open_at"]
    close_at = bounds["bidding_close_at"]
    in_window = open_at <= local < close_at
    if force_live() or in_window:
        phase = "live"
    elif local >= bounds["preview_open_at"]:
        phase = "preview"
    elif local >= bounds["review_open_at"]:
        phase = "review"
    else:
        phase = "submit"
    countdown_to = bounds["bidding_open_at"] if phase != "live" else bounds["bidding_close_at"]
    return {
        "phase": phase,
        "is_live": phase == "live",
        "countdown_iso": countdown_to.isoformat(),
        "label": {
            "submit": "Sellers are submitting for Tuesday",
            "review": "1448 is reviewing this week’s lots",
            "preview": "Preview is open — bidding is 11:00–17:00 Tuesday",
            "live": "Live — bidding 11:00–17:00 Lagos" if force_live() else "Live Tuesday — 11:00–17:00 Lagos",
        }[phase],
        "countdown_to": countdown_to,
        **bounds,
    }


def ensure_week(dt=None):
    from network.models_auction import AuctionLot, AuctionWeek

    bounds = cycle_bounds(auction_tuesday_for(dt))
    week, _ = AuctionWeek.objects.get_or_create(
        auction_date=bounds["auction_date"],
        defaults={
            "submissions_open_at": bounds["submissions_open_at"],
            "review_open_at": bounds["review_open_at"],
            "preview_open_at": bounds["preview_open_at"],
            "bidding_open_at": bounds["bidding_open_at"],
            "bidding_close_at": bounds["bidding_close_at"],
        },
    )
    changed = False
    for field in (
        "submissions_open_at",
        "review_open_at",
        "preview_open_at",
        "bidding_open_at",
        "bidding_close_at",
    ):
        if getattr(week, field) != bounds[field]:
            setattr(week, field, bounds[field])
            changed = True
    if changed:
        week.save()
        AuctionLot.objects.filter(
            week=week,
            status__in=("draft", "submitted", "under_review", "info_required", "approved", "scheduled", "live"),
        ).update(opens_at=bounds["bidding_open_at"], closes_at=bounds["bidding_close_at"])
    return week


def hard_close_for(lot):
    week = getattr(lot, "week", None)
    if week and week.bidding_close_at:
        return week.bidding_close_at
    return lot.closes_at
