"""
API views for gig escrow records (release/refund). Card-based collection was removed.
"""
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone

from network.models import Gig, EscrowTransaction, Notification
from network.api.serializers import EscrowTransactionSerializer


class InitializeEscrowPaymentView(APIView):
    """Legacy endpoint — card escrow collection is not available."""

    permission_classes = [IsAuthenticated]
    
    def post(self, request, gig_id):
        return Response(
            {
                "error": "Card-based escrow checkout is not available. Use SuqSphere wallet where supported.",
                "code": "escrow_card_unavailable",
            },
            status=status.HTTP_410_GONE,
        )


class VerifyEscrowPaymentView(APIView):
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        return Response(
            {
                "error": "This escrow verification flow is no longer available.",
                "code": "escrow_verify_unavailable",
            },
            status=status.HTTP_410_GONE,
        )


class ReleaseEscrowView(APIView):
    """Release escrow to freelancer (client only, when gig completed)"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, escrow_id):
        try:
            escrow = EscrowTransaction.objects.select_related("gig", "freelancer").get(pk=escrow_id)
            gig = escrow.gig
            
            if escrow.client != request.user:
                return Response(
                    {"error": "Only the client can release escrow"},
                    status=status.HTTP_403_FORBIDDEN,
                )

            if escrow.status != "held":
                return Response(
                    {"error": "Escrow must be held to release"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if gig.status != "completed":
                return Response(
                    {"error": "Gig must be completed before releasing escrow"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            escrow.status = "released_to_freelancer"
            escrow.released_at = timezone.now()
            escrow.release_reason = request.data.get("reason", "Gig completed successfully")
            escrow.save()
            
            gig.escrow_status = "released"
            gig.save()
            
            Notification.objects.create(
                recipient=escrow.freelancer,
                sender=escrow.client,
                notification_type="escrow_released",
                message=f"Escrow payment for '{gig.title}' has been released!",
                url=f"/gigs/{gig.id}/",
                metadata={"gig_id": gig.id, "escrow_id": escrow.id},
            )

            return Response(
                {
                    "message": "Escrow released to freelancer",
                    "escrow": EscrowTransactionSerializer(escrow).data,
                },
                status=status.HTTP_200_OK,
            )
            
        except EscrowTransaction.DoesNotExist:
            return Response(
                {"error": "Escrow transaction not found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class RefundEscrowView(APIView):
    """Refund escrow to client (for disputes/cancellations)"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, escrow_id):
        try:
            escrow = EscrowTransaction.objects.select_related("gig", "client").get(pk=escrow_id)
            gig = escrow.gig
            
            if escrow.client != request.user and escrow.freelancer != request.user:
                return Response(
                    {"error": "Only client or freelancer can request refund"},
                    status=status.HTTP_403_FORBIDDEN,
                )

            if escrow.status != "held":
                return Response(
                    {"error": "Escrow must be held to refund"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            escrow.status = "refunded_to_client"
            escrow.refunded_at = timezone.now()
            escrow.release_reason = request.data.get("reason", "Escrow refunded")
            escrow.save()
            
            gig.escrow_status = "refunded"
            gig.save()
            
            Notification.objects.create(
                recipient=escrow.client,
                notification_type="escrow_held",
                message=f"Escrow payment for '{gig.title}' has been refunded.",
                url=f"/gigs/{gig.id}/",
                metadata={"gig_id": gig.id, "escrow_id": escrow.id},
            )

            return Response(
                {
                    "message": "Escrow refunded to client",
                    "escrow": EscrowTransactionSerializer(escrow).data,
                },
                status=status.HTTP_200_OK,
            )
            
        except EscrowTransaction.DoesNotExist:
            return Response(
                {"error": "Escrow transaction not found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class EscrowDetailView(APIView):
    """Get escrow transaction details"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, escrow_id):
        try:
            escrow = EscrowTransaction.objects.select_related(
                "gig", "client", "freelancer", "currency"
            ).get(pk=escrow_id)
            
            if escrow.client != request.user and escrow.freelancer != request.user:
                return Response({"error": "Access denied"}, status=status.HTTP_403_FORBIDDEN)
            
            serializer = EscrowTransactionSerializer(escrow)
            return Response(serializer.data, status=status.HTTP_200_OK)
            
        except EscrowTransaction.DoesNotExist:
            return Response(
                {"error": "Escrow transaction not found"},
                status=status.HTTP_404_NOT_FOUND,
            )
