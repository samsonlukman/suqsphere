"""Homepage floor rankings from real AuctionBid / AuctionWatch rows. Never invented."""

from datetime import timedelta

from django.db.models import Count, Q
from django.utils import timezone

from network.auction.present import naira
from network.auction.schedule import force_live, phase_for
from network.models_auction import AuctionBid, AuctionLot


TREND_WINDOW = timedelta(minutes=10)


def _catalogue():
    return AuctionLot.objects.select_related("seller", "week").prefetch_related("images")


def live_qs():
    qs = _catalogue()
    if force_live():
        return qs.filter(status__in=("live", "scheduled", "approved"))
    return qs.filter(status="live")


def upcoming_qs():
    return _catalogue().filter(status__in=("scheduled", "approved"))


def completed_qs():
    return _catalogue().filter(status__in=("sold", "completed")).order_by("-closes_at")


def _hero_url(lot):
    images = list(lot.images.all())
    if not images:
        return ""
    try:
        return images[0].image.url
    except Exception:
        return ""


def floor_card(lot, extra=None):
    extra = extra or {}
    live = lot.status == "live" or (
        force_live() and lot.status in ("live", "scheduled", "approved")
    )
    sold = lot.status in ("sold", "completed")
    return {
        "id": lot.pk,
        "title": lot.title,
        "url": f"/auction/lot/{lot.pk}/",
        "photo": _hero_url(lot),
        "current_bid": naira(lot.display_bid),
        "bid_count": int(lot.bid_count or 0),
        "city": lot.city or "",
        "state": lot.state or "",
        "closes_at": lot.closes_at.isoformat() if lot.closes_at else "",
        "opens_at": lot.opens_at.isoformat() if lot.opens_at else "",
        "status": lot.status,
        "live": bool(live),
        "recent_bids": int(extra.get("recent_bids") or getattr(lot, "recent_bids", 0) or 0),
        "watch_count": int(extra.get("watch_count") or getattr(lot, "watch_count", 0) or 0),
        "winning": naira(lot.current_bid) if sold and lot.current_bid else None,
    }


def _cards(qs, limit=5):
    return [floor_card(lot) for lot in qs[:limit]]


def _with_recent(qs):
    since = timezone.now() - TREND_WINDOW
    return qs.annotate(recent_bids=Count("bids", filter=Q(bids__created_at__gte=since)))


def _with_watches(qs):
    return qs.annotate(watch_count=Count("watches", distinct=True))


def recent_events(limit=8):
    """Accepted bids only. No bidder identity."""
    lots = live_qs()
    rows = (
        AuctionBid.objects.select_related("lot")
        .filter(lot__in=lots)
        .order_by("-created_at")[:limit]
    )
    events = []
    for bid in rows:
        events.append(
            {
                "bid_id": bid.id,
                "lot_id": bid.lot_id,
                "title": bid.lot.title,
                "amount": naira(bid.amount),
                "created_at": bid.created_at.isoformat() if bid.created_at else "",
            }
        )
    return events


def floor_event_payload(lot, bid):
    return {
        "bid_id": bid.id,
        "lot_id": lot.pk,
        "title": lot.title,
        "amount": naira(bid.amount),
        "created_at": bid.created_at.isoformat() if bid.created_at else "",
        "lot": floor_card(lot),
    }


def floor_state():
    cycle = phase_for()
    live = _with_recent(live_qs())
    upcoming = _with_watches(upcoming_qs())
    trending = live.filter(recent_bids__gt=0).order_by("-recent_bids", "-bid_count", "closes_at")
    contested = live.filter(bid_count__gt=0).order_by("-bid_count", "-current_bid", "closes_at")
    closing = live.filter(closes_at__isnull=False).order_by("closes_at")
    active = list(contested[:5])
    if len(active) < 5:
        seen = {lot.pk for lot in active}
        for lot in live.order_by("-bid_count", "closes_at"):
            if lot.pk in seen:
                continue
            active.append(lot)
            seen.add(lot.pk)
            if len(active) >= 5:
                break
    watched = upcoming.filter(watch_count__gt=0).order_by("-watch_count", "-market_value")
    anticipated = upcoming.order_by("-watch_count", "-market_value", "opens_at")
    approved = upcoming.order_by("-updated_at", "-created_at")
    completed = completed_qs()
    return {
        "mode": "live" if cycle["is_live"] else "quiet",
        "phase": cycle["phase"],
        "is_live": cycle["is_live"],
        "active": [floor_card(lot) for lot in active[:5]],
        "trending": _cards(trending, 5),
        "contested": _cards(contested, 5),
        "closing": _cards(closing, 5),
        "watched": _cards(watched, 5),
        "anticipated": _cards(anticipated, 5),
        "approved": _cards(approved, 5),
        "completed": _cards(completed, 5),
        "events": recent_events(),
        "server_time": timezone.now().isoformat(),
    }
