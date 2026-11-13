"""Server-side bidding. Client amounts and timers are never authoritative."""
from datetime import timedelta
from decimal import Decimal, ROUND_HALF_UP

from django.db import transaction
from django.utils import timezone

from network.auction.conduct import bid_block_reason
from network.auction.schedule import force_live, hard_close_for
from network.auction.settlement import PAYMENT_HOURS, expire_due_settlements
from network.models_auction import AuctionBid, AuctionLot, AuctionSettlement


class BidError(Exception):
    def __init__(self, code, message):
        self.code = code
        super().__init__(message)


def money(value):
    return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def minimum_increment(current):
    current = money(current)
    if current < 10000:
        return Decimal("500.00")
    if current < 50000:
        return Decimal("1000.00")
    if current < 200000:
        return Decimal("2500.00")
    return Decimal("5000.00")


def next_minimum_bid(lot):
    if not lot.current_bid or lot.current_bid <= 0 or lot.bid_count == 0:
        return money(lot.starting_bid)
    return money(lot.current_bid + minimum_increment(lot.current_bid))


def lot_open_for_bids(lot, now=None):
    now = now or timezone.now()
    if lot.status in ("sold", "completed", "reserve_not_met", "cancelled", "rejected"):
        return False
    hard = hard_close_for(lot)
    if hard and now >= hard:
        return False
    if lot.closes_at and now >= lot.closes_at:
        return False
    if lot.status == "live":
        return True
    if force_live() and lot.status in ("live", "scheduled", "approved"):
        return True
    return False


def refresh_lot_status(lot, now=None):
    """Close lots whose clock has elapsed. Safe to call on read paths."""
    now = now or timezone.now()
    expire_due_settlements(now)
    hard = hard_close_for(lot)
    if lot.closes_at and hard and lot.closes_at > hard:
        lot.closes_at = hard
        lot.save(update_fields=["closes_at", "updated_at"])
    if lot.status == "scheduled" and lot.opens_at and now >= lot.opens_at:
        if not hard or now < hard:
            lot.status = "live"
            lot.save(update_fields=["status", "updated_at"])
    closed_clock = (hard and now >= hard) or (lot.closes_at and now >= lot.closes_at)
    if lot.status in ("live", "scheduled", "approved") and closed_clock:
        _close_lot(lot, now)
    return lot


def _close_lot(lot, now):
    if lot.status in ("sold", "reserve_not_met", "completed", "cancelled"):
        return
    if lot.reserve_met():
        lot.status = "sold"
        high = lot.bids.order_by("-amount", "created_at").first()
        if high:
            high.is_winning_at_close = True
            high.save(update_fields=["is_winning_at_close"])
            lot.high_bidder = high.bidder
            AuctionSettlement.objects.get_or_create(
                lot=lot,
                defaults={
                    "buyer": high.bidder,
                    "seller": lot.seller,
                    "amount": high.amount,
                    "status": "pending_payment",
                    "payment_deadline": now + timedelta(hours=PAYMENT_HOURS),
                    "offer_round": 1,
                },
            )
            _notify(
                high.bidder,
                lot.seller,
                "auction_won",
                f"You won “{lot.title}”. Complete payment in 1448 within 24 hours.",
                lot,
            )
    else:
        lot.status = "reserve_not_met" if lot.bid_count else "completed"
    lot.save(update_fields=["status", "high_bidder", "updated_at"])


def _notify(recipient, sender, ntype, message, lot):
    from network.models import Notification

    Notification.objects.create(
        recipient=recipient,
        sender=sender,
        notification_type=ntype,
        message=message,
        url=f"/auction/lot/{lot.pk}/",
        metadata={"lot_id": lot.pk},
    )


@transaction.atomic
def place_bid(user, lot_id, amount):
    now = timezone.now()
    lot = AuctionLot.objects.select_for_update().select_related("seller").get(pk=lot_id)
    refresh_lot_status(lot, now)
    lot = AuctionLot.objects.select_for_update().select_related("seller").get(pk=lot_id)

    if lot.seller_id == user.id:
        raise BidError("own_lot", "You cannot bid on your own listing.")
    blocked = bid_block_reason(user)
    if blocked:
        raise BidError("floor_locked" if "locked" in blocked.lower() else "sit_out", blocked)
    testing = force_live()
    if not testing and lot.is_demo:
        raise BidError("demo", "Preview lots cannot be bid on.")
    if not lot_open_for_bids(lot, now):
        hard = hard_close_for(lot)
        if (hard and now >= hard) or (lot.closes_at and now >= lot.closes_at):
            raise BidError("closed", "This auction has closed.")
        raise BidError("not_live", "This auction is not open for bidding.")
    if not testing and lot.opens_at and now < lot.opens_at:
        raise BidError("not_open", "Bidding has not opened yet.")

    amount = money(amount)
    minimum = next_minimum_bid(lot)
    if amount < minimum:
        raise BidError("too_low", f"The next eligible bid is ₦{minimum:,.2f}.")

    previous = lot.high_bidder
    bid = AuctionBid.objects.create(lot=lot, bidder=user, amount=amount)
    lot.current_bid = amount
    lot.bid_count = lot.bid_count + 1
    lot.high_bidder = user
    update = ["current_bid", "bid_count", "high_bidder", "updated_at"]
    hard = hard_close_for(lot)
    if lot.closes_at and hard:
        remaining = (min(lot.closes_at, hard) - now).total_seconds()
        if remaining > 0 and remaining < lot.anti_snipe_seconds:
            extended = now + timedelta(seconds=lot.anti_snipe_seconds)
            lot.closes_at = min(extended, hard)
            update.append("closes_at")
    lot.save(update_fields=update)

    if previous_id := (previous.id if previous else None):
        if previous_id != user.id:
            _notify(
                previous,
                user,
                "auction_outbid",
                f"You have been outbid on “{lot.title}”.",
                lot,
            )
    _broadcast_bid(lot, bid)
    return bid, lot, minimum


def _broadcast_bid(lot, bid):
    """Push the new bid to anyone watching this lot. Bidding must not fail if the socket layer is down."""
    try:
        from asgiref.sync import async_to_sync
        from channels.layers import get_channel_layer

        from network.auction.floor import floor_event_payload
        from network.auction.present import lot_snapshot

        layer = get_channel_layer()
        if not layer:
            return
        payload = lot_snapshot(lot, latest=bid)
        payload["type"] = "lot_event"
        async_to_sync(layer.group_send)(f"auction_lot_{lot.pk}", payload)
        event = floor_event_payload(lot, bid)
        async_to_sync(layer.group_send)(
            "auction_floor",
            {"type": "floor_event", "event": event, "lot": event["lot"]},
        )
    except Exception:
        return
