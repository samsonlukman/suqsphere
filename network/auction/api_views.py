from decimal import Decimal, InvalidOperation

from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.authentication import SessionAuthentication
from rest_framework import status

from network.api.authentication import LenientTokenAuthentication
from network.auction.bidding import BidError, place_bid, refresh_lot_status
from network.auction.settlement import PayError, pay_settlement_from_wallet
from network.auction.floor import floor_state
from network.auction.present import lot_snapshot, naira, public_lot
from network.models_auction import AuctionLot, AuctionWatch


class CsrfExemptSessionAuthentication(SessionAuthentication):
    def enforce_csrf(self, request):
        return


_AUTH = [LenientTokenAuthentication, CsrfExemptSessionAuthentication]


class AuctionLotBidView(APIView):
    authentication_classes = _AUTH
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        raw = request.data.get("amount")
        try:
            amount = Decimal(str(raw))
        except (InvalidOperation, TypeError):
            return Response({"error": "Enter a valid bid amount.", "code": "invalid"}, status=400)
        try:
            bid, lot, _minimum = place_bid(request.user, pk, amount)
        except AuctionLot.DoesNotExist:
            return Response({"error": "Lot not found.", "code": "missing"}, status=404)
        except BidError as exc:
            return Response({"error": str(exc), "code": exc.code}, status=400)
        snap = lot_snapshot(lot, request.user, latest=bid)
        snap.update(
            {
                "ok": True,
                "bid_id": bid.id,
                "amount": str(bid.amount),
                "message": f"Bid of {naira(bid.amount)} accepted.",
            }
        )
        return Response(snap)


class AuctionFloorView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        return Response(floor_state())


class AuctionLotStateView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, pk):
        try:
            lot = AuctionLot.objects.get(pk=pk)
        except AuctionLot.DoesNotExist:
            return Response({"error": "Lot not found."}, status=404)
        refresh_lot_status(lot)
        payload = public_lot(lot, request)
        snap = lot_snapshot(lot, request.user)
        snap["can_bid"] = payload["can_bid"]
        return Response(snap)


class AuctionWatchView(APIView):
    authentication_classes = _AUTH
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        lot = AuctionLot.objects.filter(pk=pk).first()
        if not lot:
            return Response({"error": "Lot not found."}, status=404)
        watch, created = AuctionWatch.objects.get_or_create(lot=lot, user=request.user)
        if not created:
            watch.delete()
            return Response({"watching": False})
        return Response({"watching": True})


class AuctionPayWalletView(APIView):
    authentication_classes = _AUTH
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        try:
            settlement = pay_settlement_from_wallet(request.user, pk)
        except PayError as exc:
            body = {"error": str(exc), "code": exc.code}
            body.update(exc.extra)
            return Response(body, status=exc.status)
        except AuctionLot.DoesNotExist:
            return Response({"error": "Lot not found.", "code": "missing"}, status=404)
        return Response(
            {
                "ok": True,
                "status": settlement.status,
                "amount": str(settlement.amount),
                "reference": settlement.wallet_reference,
                "message": "Payment held in 1448 escrow.",
            }
        )
