"""
API Views for Escrow Payment System using Flutterwave
"""
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone
from django.conf import settings
import requests
import json
from decimal import Decimal

from network.models import (
    Gig, EscrowTransaction, Currency, Notification
)
from network.api.serializers import EscrowTransactionSerializer

# Flutterwave API endpoints
FLUTTERWAVE_BASE_URL = "https://api.flutterwave.com/v3"
FLUTTERWAVE_SECRET_KEY = getattr(settings, 'FLW_SECRET_KEY', 'FLWSECK-PLACEHOLDER-SECRET-KEY')
FLUTTERWAVE_PUBLIC_KEY = getattr(settings, 'FLW_PUBLIC_KEY', 'FLWPUBK-PLACEHOLDER-PUBLIC-KEY')


def get_flutterwave_headers():
    """Get headers for Flutterwave API requests"""
    return {
        "Authorization": f"Bearer {FLUTTERWAVE_SECRET_KEY}",
        "Content-Type": "application/json"
    }


class InitializeEscrowPaymentView(APIView):
    """Initialize escrow payment for a gig"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, gig_id):
        try:
            gig = Gig.objects.select_related('client', 'selected_freelancer', 'currency').get(pk=gig_id)
            
            # Verify user is the client
            if gig.client != request.user:
                return Response({'error': 'Only the gig client can initiate escrow payment'}, status=status.HTTP_403_FORBIDDEN)
            
            # Check if gig has selected freelancer
            if not gig.selected_freelancer:
                return Response({'error': 'No freelancer selected for this gig'}, status=status.HTTP_400_BAD_REQUEST)
            
            # Check if gig is in progress
            if gig.status != 'in_progress':
                return Response({'error': 'Gig must be in progress to create escrow'}, status=status.HTTP_400_BAD_REQUEST)
            
            # Check if escrow already exists
            if EscrowTransaction.objects.filter(gig=gig).exists():
                return Response({'error': 'Escrow already exists for this gig'}, status=status.HTTP_400_BAD_REQUEST)
            
            # Get amount from request or use proposed price
            amount = request.data.get('amount')
            if not amount:
                if gig.selected_application:
                    amount = gig.selected_application.proposed_price
                else:
                    return Response({'error': 'Amount is required'}, status=status.HTTP_400_BAD_REQUEST)
            else:
                amount = Decimal(str(amount))
            
            # Generate transaction reference
            tx_ref = f"ESCROW-{gig.id}-{gig.client.id}-{timezone.now().strftime('%Y%m%d%H%M%S')}"
            
            # Initialize Flutterwave payment
            payload = {
                "tx_ref": tx_ref,
                "amount": str(amount),
                "currency": gig.currency.currencyName if gig.currency else "NGN",
                "redirect_url": f"{getattr(settings, 'FRONTEND_URL', 'https://suqsphere.com')}/escrow/callback/",
                "payment_options": "card, banktransfer, ussd",
                "customer": {
                    "email": gig.client.email,
                    "phonenumber": gig.client.phone_number or "08000000000",
                    "name": f"{gig.client.first_name} {gig.client.last_name}"
                },
                "customizations": {
                    "title": "Suqsphere Escrow Payment",
                    "description": f"Escrow payment for gig: {gig.title}",
                    "logo": f"{getattr(settings, 'FRONTEND_URL', 'https://suqsphere.com')}/static/logo.png"
                },
                "meta": {
                    "gig_id": gig.id,
                    "client_id": gig.client.id,
                    "freelancer_id": gig.selected_freelancer.id,
                    "type": "escrow"
                }
            }
            
            # Call Flutterwave API
            response = requests.post(
                f"{FLUTTERWAVE_BASE_URL}/payments",
                headers=get_flutterwave_headers(),
                json=payload
            )
            
            if response.status_code == 200:
                data = response.json()
                
                # Create escrow transaction record
                escrow = EscrowTransaction.objects.create(
                    gig=gig,
                    client=gig.client,
                    freelancer=gig.selected_freelancer,
                    amount=amount,
                    currency=gig.currency,
                    flutterwave_tx_ref=tx_ref,
                    status='pending'
                )
                
                # Update gig escrow info
                gig.escrow_amount = amount
                gig.escrow_transaction_ref = tx_ref
                gig.escrow_status = 'pending'
                gig.save()
                
                return Response({
                    'message': 'Escrow payment initialized',
                    'payment_link': data.get('data', {}).get('link'),
                    'tx_ref': tx_ref,
                    'escrow': EscrowTransactionSerializer(escrow).data
                }, status=status.HTTP_200_OK)
            else:
                return Response({
                    'error': 'Failed to initialize payment',
                    'details': response.json()
                }, status=status.HTTP_400_BAD_REQUEST)
                
        except Gig.DoesNotExist:
            return Response({'error': 'Gig not found'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class VerifyEscrowPaymentView(APIView):
    """Verify and update escrow payment status"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        tx_ref = request.data.get('tx_ref')
        transaction_id = request.data.get('transaction_id')
        
        if not tx_ref:
            return Response({'error': 'tx_ref is required'}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            escrow = EscrowTransaction.objects.select_related('gig', 'client', 'freelancer').get(flutterwave_tx_ref=tx_ref)
            
            # Verify payment with Flutterwave
            if transaction_id:
                response = requests.get(
                    f"{FLUTTERWAVE_BASE_URL}/transactions/{transaction_id}/verify",
                    headers=get_flutterwave_headers()
                )
            else:
                # Get transaction by tx_ref
                response = requests.get(
                    f"{FLUTTERWAVE_BASE_URL}/transactions?tx_ref={tx_ref}",
                    headers=get_flutterwave_headers()
                )
            
            if response.status_code == 200:
                data = response.json()
                transaction_data = data.get('data', {})
                
                # Check payment status
                payment_status = transaction_data.get('status', '').lower()
                
                if payment_status == 'successful':
                    # Update escrow status
                    escrow.status = 'held'
                    escrow.flutterwave_transaction_id = transaction_data.get('id')
                    escrow.save()
                    
                    # Update gig escrow status
                    escrow.gig.escrow_status = 'held'
                    escrow.gig.save()
                    
                    # Create notifications
                    Notification.objects.create(
                        recipient=escrow.client,
                        notification_type='escrow_held',
                        message=f"Escrow payment for '{escrow.gig.title}' has been confirmed and held.",
                        url=f"/gigs/{escrow.gig.id}/",
                        metadata={'gig_id': escrow.gig.id, 'escrow_id': escrow.id}
                    )
                    
                    Notification.objects.create(
                        recipient=escrow.freelancer,
                        notification_type='escrow_held',
                        message=f"Escrow payment for '{escrow.gig.title}' has been confirmed. Complete the work to receive payment.",
                        url=f"/gigs/{escrow.gig.id}/",
                        metadata={'gig_id': escrow.gig.id, 'escrow_id': escrow.id}
                    )
                    
                    return Response({
                        'message': 'Payment verified and escrow held',
                        'escrow': EscrowTransactionSerializer(escrow).data
                    }, status=status.HTTP_200_OK)
                else:
                    escrow.status = 'failed'
                    escrow.save()
                    
                    escrow.gig.escrow_status = 'pending'
                    escrow.gig.save()
                    
                    return Response({
                        'message': 'Payment not successful',
                        'status': payment_status
                    }, status=status.HTTP_400_BAD_REQUEST)
            else:
                return Response({
                    'error': 'Failed to verify payment',
                    'details': response.json()
                }, status=status.HTTP_400_BAD_REQUEST)
                
        except EscrowTransaction.DoesNotExist:
            return Response({'error': 'Escrow transaction not found'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class ReleaseEscrowView(APIView):
    """Release escrow to freelancer (client only, when gig completed)"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, escrow_id):
        try:
            escrow = EscrowTransaction.objects.select_related('gig', 'freelancer').get(pk=escrow_id)
            gig = escrow.gig
            
            # Verify user is the client
            if escrow.client != request.user:
                return Response({'error': 'Only the client can release escrow'}, status=status.HTTP_403_FORBIDDEN)
            
            # Check escrow status
            if escrow.status != 'held':
                return Response({'error': 'Escrow must be held to release'}, status=status.HTTP_400_BAD_REQUEST)
            
            # Check if gig is completed
            if gig.status != 'completed':
                return Response({'error': 'Gig must be completed before releasing escrow'}, status=status.HTTP_400_BAD_REQUEST)
            
            # Update escrow status (in real implementation, would transfer funds via Flutterwave)
            escrow.status = 'released_to_freelancer'
            escrow.released_at = timezone.now()
            escrow.release_reason = request.data.get('reason', 'Gig completed successfully')
            escrow.save()
            
            # Update gig escrow status
            gig.escrow_status = 'released'
            gig.save()
            
            # Create notification
            Notification.objects.create(
                recipient=escrow.freelancer,
                sender=escrow.client,
                notification_type='escrow_released',
                message=f"Escrow payment for '{gig.title}' has been released!",
                url=f"/gigs/{gig.id}/",
                metadata={'gig_id': gig.id, 'escrow_id': escrow.id}
            )
            
            return Response({
                'message': 'Escrow released to freelancer',
                'escrow': EscrowTransactionSerializer(escrow).data
            }, status=status.HTTP_200_OK)
            
        except EscrowTransaction.DoesNotExist:
            return Response({'error': 'Escrow transaction not found'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class RefundEscrowView(APIView):
    """Refund escrow to client (for disputes/cancellations)"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, escrow_id):
        try:
            escrow = EscrowTransaction.objects.select_related('gig', 'client').get(pk=escrow_id)
            gig = escrow.gig
            
            # Verify user is client or freelancer (or admin in real implementation)
            if escrow.client != request.user and escrow.freelancer != request.user:
                return Response({'error': 'Only client or freelancer can request refund'}, status=status.HTTP_403_FORBIDDEN)
            
            # Check escrow status
            if escrow.status != 'held':
                return Response({'error': 'Escrow must be held to refund'}, status=status.HTTP_400_BAD_REQUEST)
            
            # Update escrow status (in real implementation, would refund via Flutterwave)
            escrow.status = 'refunded_to_client'
            escrow.refunded_at = timezone.now()
            escrow.release_reason = request.data.get('reason', 'Escrow refunded')
            escrow.save()
            
            # Update gig escrow status
            gig.escrow_status = 'refunded'
            gig.save()
            
            # Create notification
            Notification.objects.create(
                recipient=escrow.client,
                notification_type='escrow_held',
                message=f"Escrow payment for '{gig.title}' has been refunded.",
                url=f"/gigs/{gig.id}/",
                metadata={'gig_id': gig.id, 'escrow_id': escrow.id}
            )
            
            return Response({
                'message': 'Escrow refunded to client',
                'escrow': EscrowTransactionSerializer(escrow).data
            }, status=status.HTTP_200_OK)
            
        except EscrowTransaction.DoesNotExist:
            return Response({'error': 'Escrow transaction not found'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class EscrowDetailView(APIView):
    """Get escrow transaction details"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, escrow_id):
        try:
            escrow = EscrowTransaction.objects.select_related('gig', 'client', 'freelancer', 'currency').get(pk=escrow_id)
            
            # Verify user has access (client or freelancer)
            if escrow.client != request.user and escrow.freelancer != request.user:
                return Response({'error': 'Access denied'}, status=status.HTTP_403_FORBIDDEN)
            
            serializer = EscrowTransactionSerializer(escrow)
            return Response(serializer.data, status=status.HTTP_200_OK)
            
        except EscrowTransaction.DoesNotExist:
            return Response({'error': 'Escrow transaction not found'}, status=status.HTTP_404_NOT_FOUND)

