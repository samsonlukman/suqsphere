from django.utils import timezone
from django.utils.timesince import timesince

from network.auction.bidding import lot_open_for_bids, next_minimum_bid, refresh_lot_status
from network.auction.conduct import bid_block_reason
from network.auction.schedule import force_live, hard_close_for


def naira(amount):
    if amount is None:
        return "—"
    return f"₦{amount:,.0f}"


def bidder_name(user):
    if not user:
        return "Bidder"
    return (user.get_full_name() or "").strip() or user.username


def serialize_bid(bid, viewer=None):
    name = bidder_name(bid.bidder)
    if viewer is not None and getattr(viewer, "is_authenticated", False) and bid.bidder_id == viewer.id:
        name = "You"
    created = bid.created_at
    return {
        "id": bid.id,
        "amount": naira(bid.amount),
        "amount_raw": str(bid.amount),
        "bidder": name,
        "bidder_id": bid.bidder_id,
        "created_at": created.isoformat() if created else "",
        "when_label": f"{timesince(created)} ago" if created else "",
    }


def lot_snapshot(lot, viewer=None, latest=None):
    bids = list(lot.bids.select_related("bidder")[:30])
    latest_row = latest or (bids[0] if bids else None)
    return {
        "lot_id": lot.pk,
        "status": lot.status,
        "current_bid": naira(lot.display_bid),
        "bid_count": lot.bid_count,
        "min_next": naira(next_minimum_bid(lot)),
        "min_next_raw": str(next_minimum_bid(lot)),
        "closes_at": lot.closes_at.isoformat() if lot.closes_at else "",
        "opens_at": lot.opens_at.isoformat() if lot.opens_at else "",
        "server_time": timezone.now().isoformat(),
        "bids": [serialize_bid(b, viewer) for b in bids],
        "latest": serialize_bid(latest_row, viewer) if latest_row else None,
        **_settlement_fields(lot, viewer),
    }


def _settlement_fields(lot, viewer):
    try:
        settlement = lot.settlement
    except Exception:
        settlement = None
    can_pay = bool(
        viewer
        and getattr(viewer, "is_authenticated", False)
        and settlement
        and settlement.buyer_id == getattr(viewer, "id", None)
        and settlement.payment_open()
    )
    return {
        "can_pay": can_pay,
        "pay_amount": naira(settlement.amount) if settlement else None,
        "pay_deadline": settlement.payment_deadline.isoformat()
        if settlement and settlement.payment_deadline
        else "",
        "pay_status": settlement.status if settlement else "",
    }


def public_lot(lot, request=None, include_reserve=False):
    refresh_lot_status(lot)
    hero = lot.images.order_by("sort_order", "id").first()
    watching = False
    if request and getattr(request.user, "is_authenticated", False):
        watching = lot.watches.filter(user=request.user).exists()
    now = timezone.now()
    viewer = getattr(request, "user", None) if request else None
    blocked = bid_block_reason(viewer) if viewer else None
    open_for_bids = lot_open_for_bids(lot, now)
    if lot.is_demo and not force_live():
        open_for_bids = False
    if not force_live() and lot.status != "live":
        open_for_bids = False
    can_bid = bool(open_for_bids and not blocked)
    try:
        settlement = lot.settlement
    except Exception:
        settlement = None
    can_pay = bool(
        viewer
        and getattr(viewer, "is_authenticated", False)
        and settlement
        and settlement.buyer_id == viewer.id
        and settlement.payment_open()
    )
    close_at = hard_close_for(lot) or lot.closes_at
    return {
        "lot": lot,
        "hero": hero,
        "images": list(lot.images.all()),
        "current": naira(lot.display_bid),
        "starting": naira(lot.starting_bid),
        "market": naira(lot.market_value),
        "min_next": naira(next_minimum_bid(lot)),
        "min_next_raw": str(next_minimum_bid(lot)),
        "watching": watching,
        "can_bid": can_bid,
        "bid_block": blocked,
        "can_pay": can_pay,
        "settlement": settlement,
        "pay_amount": naira(settlement.amount) if settlement else None,
        "pay_deadline_iso": settlement.payment_deadline.isoformat() if settlement and settlement.payment_deadline else "",
        "pay_status": settlement.status if settlement else "",
        "is_owner": bool(request and request.user.is_authenticated and request.user.id == lot.seller_id),
        "opens_iso": lot.opens_at.isoformat() if lot.opens_at else "",
        "closes_iso": close_at.isoformat() if close_at else (lot.closes_at.isoformat() if lot.closes_at else ""),
        "server_iso": now.isoformat(),
        "share_url": request.build_absolute_uri(f"/auction/lot/{lot.pk}/") if request else f"/auction/lot/{lot.pk}/",
        "reserve_label": None
        if not include_reserve
        else ("Reserve met" if lot.reserve_met() else "Reserve not yet met"),
        "seller_name": lot.seller.get_full_name() or lot.seller.username,
        "seller_verified": bool(getattr(lot.seller, "verified", False)),
        "location": f"{lot.city}, {lot.state}",
        "demo": lot.is_demo,
    }


def nearby_q(user):
    if not user or not user.is_authenticated:
        return {}
    filters = {}
    if user.state:
        filters["state__iexact"] = user.state
    return filters
