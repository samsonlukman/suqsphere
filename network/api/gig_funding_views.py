"""
Gig funding API — legacy card checkout removed. Use SuqSphere wallet flows where available.
"""
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.http import HttpResponse

from network.models import Gig
from network.api.serializers import GigSerializer


class GigFundingInitializeView(APIView):
    permission_classes = [IsAuthenticated]
    
    def post(self, request, pk):
        try:
            gig = Gig.objects.select_related("client", "currency").get(pk=pk)
        except Gig.DoesNotExist:
            return Response({"error": "Gig not found"}, status=status.HTTP_404_NOT_FOUND)

        if gig.client != request.user:
            return Response(
                {"error": "Only the gig client can fund the gig"},
                status=status.HTTP_403_FORBIDDEN,
            )
        fundable_statuses = ("open",)
        if gig.is_direct_booking:
            fundable_statuses = ("open", "in_progress")
        if gig.status not in fundable_statuses:
            return Response(
                {
                    "error": "This gig cannot be funded in its current state.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        if gig.is_funded:
            return Response({"error": "Gig is already funded"}, status=status.HTTP_400_BAD_REQUEST)

        return Response(
            {
                "error": "Online card funding for gigs is not available. Use supported payment options in the SuqSphere app.",
                "code": "gig_funding_unavailable",
            },
            status=status.HTTP_410_GONE,
        )


class GigFundingCallbackView(APIView):
    permission_classes = [AllowAny]
    
    def get(self, request, pk):
        return HttpResponse(
            "<html><body><p>This payment return URL is no longer used. "
            "Please use the SuqSphere app.</p></body></html>",
            content_type="text/html",
            status=410,
        )


class GigFundingVerifyView(APIView):
    permission_classes = [IsAuthenticated]
    
    def post(self, request, pk):
        try:
            gig = Gig.objects.select_related("client", "currency").get(pk=pk)
        except Gig.DoesNotExist:
            return Response({"error": "Gig not found"}, status=status.HTTP_404_NOT_FOUND)

        if gig.client != request.user:
            return Response(
                {"error": "Only the gig client can verify payment"},
                status=status.HTTP_403_FORBIDDEN,
            )
        if gig.is_funded:
            return Response(
                {
                    "message": "Gig is already funded",
                    "gig": GigSerializer(gig, context={"request": request}).data,
                },
                status=status.HTTP_200_OK,
            )

        return Response(
            {
                "error": "This verification flow is no longer available.",
                "code": "gig_funding_verify_unavailable",
            },
            status=status.HTTP_410_GONE,
        )
