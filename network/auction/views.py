from django.contrib import messages
from django.contrib.auth import authenticate, login
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt, ensure_csrf_cookie

from network.middleware.csrf_cookie import origin_ok

from network.auction.bidding import next_minimum_bid, refresh_lot_status
from network.auction.conduct import bid_block_reason, status_for
from network.auction.floor import floor_state
from network.auction.settlement import expire_due_settlements
from network.auction.present import nearby_q, naira, public_lot, serialize_bid
from network.auction.schedule import ensure_week, force_live, phase_for
from network.models import User
from network.models_auction import (
    AuctionLot,
    AuctionLotImage,
    AuctionModerationEvent,
    AuctionSettlement,
    AuctionWatch,
)
from network.utils.upload_validation import validate_uploaded_image

CATEGORIES = AuctionLot.CATEGORY_CHOICES
CONDITIONS = AuctionLot.CONDITION_CHOICES
FULFILMENTS = AuctionLot.FULFILMENT_CHOICES


def _login_url(next_path):
    return f"/auction/login/?next={next_path}"


def _public_qs():
    """Approved catalogue, including labelled preview lots (is_demo)."""
    return AuctionLot.objects.select_related("seller", "week").prefetch_related("images").filter(
        status__in=AuctionLot.PUBLIC_STATUSES,
    )


def home(request):
    cycle = phase_for()
    week = ensure_week()
    qs = _public_qs()
    if force_live():
        live = qs.filter(status__in=("live", "scheduled", "approved"))
        upcoming = qs.none()
    else:
        live = qs.filter(status="live")
        upcoming = qs.filter(status__in=("scheduled", "approved")).order_by("opens_at")
    completed = qs.filter(status__in=("sold", "completed", "reserve_not_met")).order_by("-closes_at")[:8]
    nearby = []
    nq = nearby_q(request.user)
    if nq:
        nearby = list((live | upcoming).filter(**nq)[:8])
    featured = list((live if cycle["is_live"] else upcoming)[:7])
    if not featured:
        featured = list(upcoming[:7] or live[:7])
    featured_payload = [public_lot(l, request) for l in featured]
    drop = featured_payload[0] if featured_payload else None
    drop_id = drop["lot"].pk if drop else None
    live_payload = [public_lot(l, request) for l in live[:14]]
    ctx = {
        "cycle": cycle,
        "week": week,
        "drop": drop,
        "featured": featured_payload[1:7] if len(featured_payload) > 1 else featured_payload,
        "live": [row for row in live_payload if row["lot"].pk != drop_id][:12],
        "upcoming": [public_lot(l, request) for l in upcoming[:12]],
        "nearby": [public_lot(l, request) for l in nearby],
        "nationwide": [public_lot(l, request) for l in (live | upcoming).filter(fulfilment="nationwide")[:8]],
        "completed": [public_lot(l, request) for l in completed],
        "countdown_iso": cycle["countdown_to"].isoformat(),
        "nav": "home",
        "floor": floor_state(),
    }
    return render(request, "auction/home.html", ctx)


def discover(request):
    qs = _public_qs().filter(status__in=("live", "scheduled", "approved"))
    category = request.GET.get("category") or ""
    state = request.GET.get("state") or ""
    city = request.GET.get("city") or ""
    condition = request.GET.get("condition") or ""
    status_f = request.GET.get("status") or ""
    nearby = request.GET.get("nearby") == "1"
    if category:
        qs = qs.filter(category=category)
    if state:
        qs = qs.filter(state__icontains=state)
    if city:
        qs = qs.filter(city__icontains=city)
    if condition:
        qs = qs.filter(condition=condition)
    if status_f in ("live", "scheduled"):
        qs = qs.filter(status=status_f)
    if nearby:
        nq = nearby_q(request.user)
        if nq:
            qs = qs.filter(**nq)
    lots = [public_lot(l, request) for l in qs[:60]]
    return render(
        request,
        "auction/discover.html",
        {
            "lots": lots,
            "categories": CATEGORIES,
            "conditions": CONDITIONS,
            "filters": {
                "category": category,
                "state": state,
                "city": city,
                "condition": condition,
                "status": status_f,
                "nearby": nearby,
            },
            "nav": "discover",
            "cycle": phase_for(),
        },
    )


def upcoming(request):
    qs = _public_qs().filter(status__in=("scheduled", "approved")).order_by("opens_at")
    return render(
        request,
        "auction/upcoming.html",
        {"lots": [public_lot(l, request) for l in qs[:60]], "nav": "upcoming", "cycle": phase_for()},
    )


def live_auctions(request):
    if force_live():
        qs = _public_qs().filter(status__in=("live", "scheduled", "approved")).order_by("closes_at")
    else:
        qs = _public_qs().filter(status="live").order_by("closes_at")
    return render(
        request,
        "auction/live.html",
        {"lots": [public_lot(l, request) for l in qs[:60]], "nav": "live", "cycle": phase_for()},
    )


def how_it_works(request):
    return render(request, "auction/how.html", {"nav": "how", "cycle": phase_for()})


def lot_detail(request, pk):
    lot = get_object_or_404(AuctionLot.objects.select_related("seller", "week"), pk=pk)
    if lot.status not in AuctionLot.PUBLIC_STATUSES + ("draft", "submitted", "under_review", "info_required"):
        if not (request.user.is_authenticated and (request.user.id == lot.seller_id or request.user.is_staff)):
            raise Http404()
    if lot.status in ("draft", "submitted", "under_review", "info_required", "rejected") and not (
        request.user.is_authenticated and (request.user.id == lot.seller_id or request.user.is_staff)
    ):
        raise Http404()
    refresh_lot_status(lot)
    bids = list(lot.bids.select_related("bidder")[:30])
    payload = public_lot(lot, request, include_reserve=True)
    payload["bid_rows"] = [serialize_bid(b, request.user) for b in bids]
    payload["nav"] = "discover"
    payload["cycle"] = phase_for()
    payload["min_next_value"] = str(next_minimum_bid(lot))
    return render(request, "auction/detail.html", payload)


@csrf_exempt
@ensure_csrf_cookie
@never_cache
def auction_login(request):
    next_url = request.GET.get("next") or request.POST.get("next") or "/auction/"
    if not next_url.startswith("/auction"):
        next_url = "/auction/"
    error = ""
    if request.method == "POST":
        if not origin_ok(request):
            return render(
                request,
                "auction/login.html",
                {"next_url": next_url, "error": "Those details did not match a 1448 account.", "nav": "", "cycle": phase_for()},
            )
        login_value = (request.POST.get("username") or "").strip()
        password = request.POST.get("password") or ""
        username = login_value
        if "@" in login_value:
            found = User.objects.filter(email__iexact=login_value).first()
            if found:
                username = found.username
        user = authenticate(request, username=username, password=password)
        if user is not None and user.is_active:
            login(request, user)
            return redirect(next_url)
        error = "Those details did not match a 1448 account."
    return render(request, "auction/login.html", {"next_url": next_url, "error": error, "nav": "", "cycle": phase_for()})


@login_required(login_url="/auction/login/")
def mine(request):
    bids = (
        AuctionLot.objects.filter(bids__bidder=request.user)
        .distinct()
        .select_related("seller")
        .prefetch_related("images")
    )
    active, outbid, won = [], [], []
    for lot in bids:
        refresh_lot_status(lot)
        card = public_lot(lot, request)
        if lot.status == "live" and lot.high_bidder_id == request.user.id:
            active.append(card)
        elif lot.status == "live":
            outbid.append(card)
        elif lot.status in ("sold", "completed") and lot.high_bidder_id == request.user.id:
            won.append(card)
    expire_due_settlements()
    pending = AuctionSettlement.objects.filter(buyer=request.user, status="pending_payment").select_related("lot")
    held = AuctionSettlement.objects.filter(buyer=request.user, status="held").select_related("lot")
    saved = [
        public_lot(w.lot, request)
        for w in AuctionWatch.objects.filter(user=request.user).select_related("lot", "lot__seller").prefetch_related("lot__images")
    ]
    submitted = [
        public_lot(l, request)
        for l in AuctionLot.objects.filter(seller=request.user).prefetch_related("images")
    ]
    return render(
        request,
        "auction/mine.html",
        {
            "nav": "mine",
            "cycle": phase_for(),
            "active": active,
            "outbid": outbid,
            "won": won,
            "pending": pending,
            "held_settlements": held,
            "bid_block": bid_block_reason(request.user),
            "bidder_status": status_for(request.user),
            "saved": saved,
            "submitted": submitted,
        },
    )


@login_required(login_url="/auction/login/")
def sell(request):
    if request.method == "POST":
        return _submit_lot(request)
    return render(
        request,
        "auction/sell.html",
        {
            "nav": "sell",
            "cycle": phase_for(),
            "categories": CATEGORIES,
            "conditions": CONDITIONS,
            "fulfilments": FULFILMENTS,
        },
    )


def _submit_lot(request):
    data = request.POST
    files = request.FILES.getlist("photos")
    if len(files) < 3:
        messages.error(request, "Upload at least three photographs of the actual product.")
        return redirect("auction_sell")
    for f in files:
        err = validate_uploaded_image(f)
        if err:
            messages.error(request, err)
            return redirect("auction_sell")
    try:
        starting = data.get("starting_bid")
        market = data.get("market_value")
        reserve = data.get("reserve_price") or None
    except Exception:
        messages.error(request, "Check the prices you entered.")
        return redirect("auction_sell")
    title = (data.get("title") or "").strip()[:160]
    if not title or not (data.get("description") or "").strip():
        messages.error(request, "Name and description are required.")
        return redirect("auction_sell")
    week = ensure_week()
    lot = AuctionLot.objects.create(
        seller=request.user,
        week=week,
        title=title,
        description=(data.get("description") or "").strip(),
        category=data.get("category") or "other",
        brand_model=(data.get("brand_model") or "").strip(),
        condition=data.get("condition") or "good",
        city=(data.get("city") or "").strip(),
        state=(data.get("state") or "").strip(),
        fulfilment=data.get("fulfilment") or "arranged",
        delivery_notes=(data.get("delivery_notes") or "").strip(),
        collection_available=data.get("collection") == "on",
        starting_bid=starting,
        reserve_price=reserve or None,
        market_value=market,
        market_value_evidence=(data.get("market_value_evidence") or "").strip(),
        status="submitted",
        opens_at=week.bidding_open_at,
        closes_at=week.bidding_close_at,
    )
    roles = ["hero", "angle", "condition"]
    for i, f in enumerate(files[:8]):
        AuctionLotImage.objects.create(lot=lot, image=f, role=roles[i] if i < 3 else "extra", sort_order=i)
    AuctionModerationEvent.objects.create(lot=lot, actor=request.user, action="submitted", note="Seller submitted listing.")
    messages.success(request, "Submitted for review. 1448 will approve listings before Saturday preview.")
    return redirect("auction_sell_status", pk=lot.pk)


@login_required(login_url="/auction/login/")
def sell_status(request, pk):
    lot = get_object_or_404(AuctionLot, pk=pk, seller=request.user)
    card = public_lot(lot, request)
    return render(
        request,
        "auction/sell_status.html",
        {"payload": card, "lots": [card], "nav": "sell", "cycle": phase_for()},
    )


def _staff(request):
    if not request.user.is_authenticated or not request.user.is_staff:
        return False
    return True


@login_required(login_url="/auction/login/")
def staff_home(request):
    if not _staff(request):
        return HttpResponseForbidden("Staff only.")
    buckets = {
        "pending": AuctionLot.objects.filter(status__in=("submitted", "under_review")),
        "info": AuctionLot.objects.filter(status="info_required"),
        "approved": AuctionLot.objects.filter(status__in=("approved", "scheduled")),
        "rejected": AuctionLot.objects.filter(status="rejected"),
        "live": AuctionLot.objects.filter(status="live"),
        "done": AuctionLot.objects.filter(status__in=("sold", "completed", "reserve_not_met")),
    }
    return render(request, "auction/staff.html", {"buckets": buckets, "nav": "staff", "cycle": phase_for()})


@login_required(login_url="/auction/login/")
def staff_review(request, pk):
    if not _staff(request):
        return HttpResponseForbidden("Staff only.")
    lot = get_object_or_404(AuctionLot.objects.select_related("seller"), pk=pk)
    if request.method == "POST":
        action = request.POST.get("action")
        note = (request.POST.get("note") or "").strip()
        week = ensure_week()
        if action == "approve":
            lot.status = "scheduled"
            lot.week = week
            lot.opens_at = week.bidding_open_at
            lot.closes_at = week.bidding_close_at
            lot.rejection_reason = ""
            lot.save()
        elif action == "reject":
            lot.status = "rejected"
            lot.rejection_reason = note
            lot.save()
        elif action == "info":
            lot.status = "info_required"
            lot.info_request = note
            lot.save()
        elif action == "review":
            lot.status = "under_review"
            lot.save()
        AuctionModerationEvent.objects.create(lot=lot, actor=request.user, action=action or "edited", note=note)
        messages.success(request, "Decision recorded.")
        return redirect("auction_staff_review", pk=lot.pk)
    events = lot.moderation_events.select_related("actor")[:40]
    bids = lot.bids.select_related("bidder")[:50]
    return render(
        request,
        "auction/staff_review.html",
        {
            "payload": public_lot(lot, request, include_reserve=True),
            "lot": lot,
            "events": events,
            "bids": bids,
            "nav": "staff",
            "cycle": phase_for(),
        },
    )
