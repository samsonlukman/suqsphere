"""Close → 24h wallet pay → expire / next bidder. Never mark paid without a wallet move."""

from datetime import timedelta
from decimal import ROUND_HALF_UP, Decimal
import uuid

from django.db import transaction
from django.utils import timezone

from network.auction.conduct import record_unpaid_win
from network.models_auction import AuctionBid, AuctionSettlement


PAYMENT_HOURS = 24
NEXT_OFFER_HOURS = 6
_last_expire_at = None


class PayError(Exception):
    def __init__(self, code, message, status=400, extra=None):
        self.code = code
        self.status = status
        self.extra = extra or {}
        super().__init__(message)


def expire_due_settlements(now=None):
    global _last_expire_at
    now = now or timezone.now()
    if _last_expire_at and (now - _last_expire_at).total_seconds() < 5:
        return 0
    _last_expire_at = now
    due = list(
        AuctionSettlement.objects.select_related("lot", "buyer", "seller").filter(
            status="pending_payment",
            payment_deadline__lte=now,
        )
    )
    for settlement in due:
        _expire_one(settlement, now)
    return len(due)


def _expire_one(settlement, now):
    if settlement.status != "pending_payment":
        return
    defaulted = settlement.buyer
    settlement.defaulted_buyer = defaulted
    settlement.status = "expired"
    settlement.save(update_fields=["defaulted_buyer", "status", "updated_at"])
    if defaulted:
        record_unpaid_win(defaulted)
        _notify(
            defaulted,
            settlement.seller,
            "auction_info",
            f"You did not pay for “{settlement.lot.title}” in time. The win is cancelled.",
            settlement.lot,
        )
    nxt = (
        AuctionBid.objects.filter(lot_id=settlement.lot_id)
        .exclude(bidder_id=defaulted.id if defaulted else 0)
        .order_by("-amount", "created_at")
    )
    from network.auction.conduct import bid_block_reason

    chosen = None
    for bid in nxt:
        if bid_block_reason(bid.bidder):
            continue
        if settlement.defaulted_buyer_id and bid.bidder_id == settlement.defaulted_buyer_id:
            continue
        chosen = bid
        break
    lot = settlement.lot
    if chosen:
        settlement.buyer = chosen.bidder
        settlement.amount = chosen.amount
        settlement.status = "pending_payment"
        settlement.payment_deadline = now + timedelta(hours=NEXT_OFFER_HOURS)
        settlement.offer_round = (settlement.offer_round or 1) + 1
        settlement.wallet_reference = ""
        settlement.save()
        lot.high_bidder = chosen.bidder
        lot.current_bid = chosen.amount
        lot.status = "sold"
        lot.save(update_fields=["high_bidder", "current_bid", "status", "updated_at"])
        _notify(
            chosen.bidder,
            lot.seller,
            "auction_won",
            f"The previous winner did not pay. “{lot.title}” is yours at ₦{chosen.amount:,.0f}. Pay within {NEXT_OFFER_HOURS} hours.",
            lot,
        )
        return
    lot.status = "completed"
    lot.save(update_fields=["status", "updated_at"])


def _notify(recipient, sender, ntype, message, lot):
    from network.models import Notification

    if not recipient:
        return
    Notification.objects.create(
        recipient=recipient,
        sender=sender,
        notification_type=ntype,
        message=message,
        url=f"/auction/lot/{lot.pk}/",
        metadata={"lot_id": lot.pk},
    )


@transaction.atomic
def pay_settlement_from_wallet(user, lot_id):
    from network.embedly_client import EmbedlyAPIError, EmbedlyClient
    from network.embedly_service import _org_hub_account_digits, wallet_status_for_user
    from network.models import WalletHistoryEvent

    now = timezone.now()
    expire_due_settlements(now)
    settlement = (
        AuctionSettlement.objects.select_for_update()
        .select_related("lot", "buyer", "seller")
        .filter(lot_id=lot_id)
        .first()
    )
    if not settlement:
        raise PayError("no_settlement", "This lot is not waiting for payment.")
    if settlement.buyer_id != user.id:
        raise PayError("not_winner", "Only the winner can pay for this lot.")
    if settlement.status == "held":
        return settlement
    if settlement.status != "pending_payment":
        raise PayError("not_open", "This payment is no longer open.")
    if now >= settlement.payment_deadline:
        _expire_one(settlement, now)
        raise PayError("expired", "The 24-hour payment window has closed.")

    amount = Decimal(str(settlement.amount)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    from_acct = "".join(c for c in str(getattr(user, "embedly_virtual_account_number", "") or "") if c.isdigit())[:10]
    if len(from_acct) != 10:
        raise PayError(
            "no_wallet",
            "Your 1448 wallet is not set up. Open Wallet and complete provisioning, then pay.",
        )
    to_acct = _org_hub_account_digits()
    if len(to_acct) != 10:
        raise PayError("not_configured", "Auction wallet payments are not configured.", status=503)
    if from_acct == to_acct:
        raise PayError("bad_wallet", "Invalid wallet configuration.")

    ws = wallet_status_for_user(user)
    balances = ws.get("balances") if isinstance(ws, dict) else None
    available = None
    if isinstance(balances, dict) and balances.get("available") is not None:
        try:
            available = Decimal(str(balances.get("available"))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        except Exception:
            available = None
    if available is None:
        raise PayError("wallet_unread", "Could not read your wallet balance. Open Wallet and try again.", status=503)
    if available < amount:
        raise PayError(
            "insufficient_balance",
            f"Insufficient wallet balance. You need ₦{amount:,.0f}.",
            extra={"available_balance": str(available), "required_total": str(amount)},
        )

    amount_naira = int(amount.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    if amount_naira < 1:
        raise PayError("bad_amount", "Invalid payment amount.")

    tx_ref = (settlement.wallet_reference or "").strip()
    if not tx_ref:
        tx_ref = f"AUCT-{user.id}-{lot_id}-{uuid.uuid4().hex[:10]}"[:120]
        settlement.wallet_reference = tx_ref
        settlement.save(update_fields=["wallet_reference", "updated_at"])

    prior = WalletHistoryEvent.objects.filter(
        user=user, source="auction_wallet_pay", reference=tx_ref
    ).first()
    if prior:
        if settlement.status != "held":
            settlement.status = "held"
            settlement.save(update_fields=["status", "updated_at"])
        return settlement

    body = {
        "fromAccount": from_acct,
        "toAccount": to_acct,
        "amount": amount_naira,
        "transactionReference": tx_ref,
        "remarks": f"1448 Auction lot {lot_id}"[:240],
    }
    try:
        EmbedlyClient().wallet_to_wallet_transfer_v2(body)
    except EmbedlyAPIError as exc:
        code = exc.status_code or 502
        if code < 400:
            code = 502
        raise PayError("wallet_failed", str(exc) or "Wallet transfer failed.", status=code)

    WalletHistoryEvent.objects.create(
        user=user,
        direction=WalletHistoryEvent.Direction.DEBIT,
        amount=amount,
        currency="NGN",
        source="auction_wallet_pay",
        reference=tx_ref,
        note=f"Auction win lot {lot_id}",
        metadata={"lot_id": lot_id, "settlement_id": settlement.id},
    )
    settlement.status = "held"
    settlement.save(update_fields=["status", "wallet_reference", "updated_at"])
    _notify(
        settlement.seller,
        user,
        "escrow_held",
        f"Payment for “{settlement.lot.title}” is held in 1448 escrow.",
        settlement.lot,
    )
    return settlement
