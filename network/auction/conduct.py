"""Unpaid-win sit-out and auction-floor lock. Does not lock the rest of 1448."""

from datetime import timedelta

from django.utils import timezone

from network.auction.schedule import auction_tuesday_for, cycle_bounds
from network.models_auction import AuctionBidderStatus


def status_for(user, create=False):
    if not user or not getattr(user, "is_authenticated", True) or not getattr(user, "id", None):
        return None
    if create:
        st, _ = AuctionBidderStatus.objects.get_or_create(user=user)
        return st
    return AuctionBidderStatus.objects.filter(user=user).first()


def bid_block_reason(user):
    if not user or not getattr(user, "is_authenticated", False):
        return None
    st = status_for(user)
    if not st:
        return None
    now = timezone.now()
    if st.floor_locked:
        return "1448 Auctions is locked on this account after two unpaid wins."
    if st.sit_out_until and now < st.sit_out_until:
        return "You sit out this Tuesday after an unpaid win."
    return None


def record_unpaid_win(user):
    st = status_for(user, create=True)
    st.unpaid_wins = (st.unpaid_wins or 0) + 1
    now = timezone.now()
    if st.unpaid_wins >= 2:
        st.floor_locked = True
        st.locked_at = now
        st.sit_out_until = None
    else:
        nxt = auction_tuesday_for(now + timedelta(hours=1))
        st.sit_out_until = cycle_bounds(nxt)["bidding_close_at"]
    st.save()
    return st
