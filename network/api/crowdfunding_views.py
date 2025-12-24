"""
API Views for Crowdfunding System (GoFundMe-like)
"""
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, serializers
from rest_framework.permissions import IsAuthenticated, AllowAny, IsAdminUser
from rest_framework.generics import ListAPIView, RetrieveAPIView, CreateAPIView, UpdateAPIView
from django.utils import timezone
from django.db.models import Q, Count, Sum, F
from django.shortcuts import get_object_or_404
from django.conf import settings
import requests
import json
from decimal import Decimal
import uuid
from datetime import timedelta

from network.models import (
    Campaign, CampaignCategory, CampaignEvidence, Donation, CampaignEscrow,
    WithdrawalRequest, CampaignUpdate, CampaignUpdateImage, CampaignComment,
    CampaignReport, CampaignAdminAction, Currency, User, Notification
)
from network.api.serializers import (
    CampaignCategorySerializer, CampaignSerializer, CampaignCreateSerializer,
    CampaignEvidenceSerializer, DonationSerializer, DonationCreateSerializer,
    WithdrawalRequestSerializer, WithdrawalRequestCreateSerializer,
    CampaignUpdateSerializer, CampaignCommentSerializer,
    CampaignReportSerializer, CampaignReportCreateSerializer,
    CampaignAdminActionSerializer, CampaignEscrowSerializer
)

# Donation disclaimer
DONATION_DISCLAIMER = (
    "⚠️ DISCLAIMER: Donations are voluntary. Suqsphere is not responsible for "
    "off-platform arrangements or disputes. All donations go through Suqsphere's "
    "escrow system for your protection."
)


# ============================================================================
# CAMPAIGN CATEGORIES
# ============================================================================

class CampaignCategoryListView(ListAPIView):
    """List all campaign categories"""
    permission_classes = [AllowAny]
    queryset = CampaignCategory.objects.all()
    serializer_class = CampaignCategorySerializer


# ============================================================================
# CAMPAIGNS
# ============================================================================

class CampaignListView(ListAPIView):
    """List campaigns with filtering"""
    permission_classes = [AllowAny]
    serializer_class = CampaignSerializer
    
    def get_queryset(self):
        queryset = Campaign.objects.select_related(
            'creator', 'category', 'currency'
        ).prefetch_related('evidence')
        
        # Filters
        status_filter = self.request.query_params.get('status')
        category_id = self.request.query_params.get('category')
        creator_id = self.request.query_params.get('creator')
        search = self.request.query_params.get('search')
        approved_only = self.request.query_params.get('approved_only', 'false').lower() == 'true'
        
        if approved_only:
            queryset = queryset.filter(status='approved')
        
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        if category_id:
            queryset = queryset.filter(category_id=category_id)
        
        if creator_id:
            queryset = queryset.filter(creator_id=creator_id)
        
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search) | Q(description__icontains=search)
            )
        
        return queryset.order_by('-created_at')


class CampaignCreateView(CreateAPIView):
    """Create a new campaign (starts as draft)"""
    permission_classes = [IsAuthenticated]
    serializer_class = CampaignCreateSerializer
    
    def perform_create(self, serializer):
        campaign = serializer.save()
        # Create escrow balance tracking
        CampaignEscrow.objects.create(campaign=campaign)
        # Create notification
        Notification.objects.create(
            recipient=campaign.creator,
            notification_type='system',
            message=f"Your campaign '{campaign.title}' has been created. Please submit it for review when ready.",
            metadata={'campaign_id': campaign.id}
        )


class CampaignDetailView(RetrieveAPIView):
    """Get campaign details"""
    permission_classes = [AllowAny]
    queryset = Campaign.objects.select_related(
        'creator', 'category', 'currency'
    ).prefetch_related('evidence')
    serializer_class = CampaignSerializer
    lookup_field = 'pk'
    
    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        data = serializer.data
        
        # Add disclaimer
        data['donation_disclaimer'] = DONATION_DISCLAIMER
        
        # Add donor list (non-anonymous only)
        donations = instance.donations.filter(
            status='confirmed', is_anonymous=False
        ).select_related('donor').order_by('-created_at')[:50]
        data['recent_donors'] = [
            {
                'id': d.donor.id,
                'username': d.donor.username,
                'profile_pics': str(d.donor.profile_pics) if d.donor.profile_pics else None,
                'amount': str(d.amount),
                'donated_at': d.created_at.isoformat() if d.created_at else None,
            }
            for d in donations
        ]
        
        return Response(data)


class CampaignSubmitForReviewView(APIView):
    """Submit draft campaign for admin review"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, pk):
        campaign = get_object_or_404(Campaign, pk=pk, creator=request.user)
        
        if campaign.status != 'draft':
            return Response(
                {'error': 'Only draft campaigns can be submitted for review'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Require at least one evidence
        if not campaign.evidence.exists():
            return Response(
                {'error': 'Please upload at least one evidence document before submitting'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        campaign.status = 'pending_review'
        campaign.save()
        
        # Log admin action
        CampaignAdminAction.objects.create(
            campaign=campaign,
            admin=None,
            action_type='pending_review',
            notes='Campaign submitted for review by creator'
        )
        
        # Create notification for admin (if needed)
        Notification.objects.create(
            recipient=campaign.creator,
            notification_type='system',
            message=f"Your campaign '{campaign.title}' has been submitted for review.",
            metadata={'campaign_id': campaign.id}
        )
        
        return Response({
            'message': 'Campaign submitted for review',
            'campaign': CampaignSerializer(campaign, context={'request': request}).data
        }, status=status.HTTP_200_OK)


class CampaignUpdateView(UpdateAPIView):
    """Update campaign (only if draft or pending_review)"""
    permission_classes = [IsAuthenticated]
    serializer_class = CampaignCreateSerializer
    
    def get_queryset(self):
        return Campaign.objects.filter(creator=self.request.user)
    
    def update(self, request, *args, **kwargs):
        campaign = self.get_object()
        
        # Only allow updates if draft or pending review
        if campaign.status not in ['draft', 'pending_review']:
            return Response(
                {'error': 'You can only edit campaigns that are in draft or pending review'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Prevent changing immutable fields after approval (future-proof)
        if campaign.status == 'pending_review':
            immutable_fields = ['target_amount', 'creator']
            for field in immutable_fields:
                if field in request.data:
                    return Response(
                        {'error': f'Cannot change {field} after submission'},
                        status=status.HTTP_400_BAD_REQUEST
                    )
        
        return super().update(request, *args, **kwargs)


class MyCampaignsView(ListAPIView):
    """Get campaigns created by current user"""
    permission_classes = [IsAuthenticated]
    serializer_class = CampaignSerializer
    
    def get_queryset(self):
        return Campaign.objects.filter(
            creator=self.request.user
        ).select_related('category', 'currency').prefetch_related('evidence')


# ============================================================================
# CAMPAIGN EVIDENCE
# ============================================================================

class CampaignEvidenceCreateView(CreateAPIView):
    """Upload evidence for a campaign"""
    permission_classes = [IsAuthenticated]
    serializer_class = CampaignEvidenceSerializer
    
    def perform_create(self, serializer):
        campaign = serializer.validated_data['campaign']
        
        # Verify ownership
        if campaign.creator != self.request.user:
            raise serializers.ValidationError(
                'You can only add evidence to your own campaigns'
            )
        
        # Only allow if draft or pending review
        if campaign.status not in ['draft', 'pending_review']:
            raise serializers.ValidationError(
                'Evidence can only be added to campaigns in draft or pending review'
            )
        
        serializer.save()


class CampaignEvidenceDeleteView(APIView):
    """Delete evidence"""
    permission_classes = [IsAuthenticated]
    
    def delete(self, request, pk):
        evidence = get_object_or_404(CampaignEvidence, pk=pk)
        
        if evidence.campaign.creator != request.user:
            return Response(
                {'error': 'You can only delete evidence from your own campaigns'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        if evidence.campaign.status not in ['draft', 'pending_review']:
            return Response(
                {'error': 'Cannot delete evidence after campaign is reviewed'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        evidence.delete()
        return Response({'message': 'Evidence deleted'}, status=status.HTTP_204_NO_CONTENT)


# ============================================================================
# DONATIONS
# ============================================================================

class DonationListView(ListAPIView):
    """List donations (filtered by campaign or donor)"""
    permission_classes = [AllowAny]
    serializer_class = DonationSerializer
    
    def get_queryset(self):
        queryset = Donation.objects.select_related('donor', 'campaign')
        
        campaign_id = self.request.query_params.get('campaign_id')
        my_donations = self.request.query_params.get('my_donations', 'false').lower() == 'true'
        confirmed_only = self.request.query_params.get('confirmed_only', 'true').lower() == 'true'
        
        if my_donations and self.request.user.is_authenticated:
            queryset = queryset.filter(donor=self.request.user)
        elif campaign_id:
            queryset = queryset.filter(campaign_id=campaign_id)
        
        if confirmed_only:
            queryset = queryset.filter(status='confirmed')
        
        return queryset.order_by('-created_at')


class DonationCreateView(CreateAPIView):
    """Create donation and initialize Flutterwave payment"""
    permission_classes = [IsAuthenticated]
    serializer_class = DonationCreateSerializer
    
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        campaign = serializer.validated_data['campaign']
        amount = serializer.validated_data['amount']
        
        # Create donation record
        donation = serializer.save()
        
        # Initialize Flutterwave payment
        payment_data = self._initialize_flutterwave_payment(donation, campaign, amount)
        
        return Response({
            'donation': DonationSerializer(donation, context={'request': request}).data,
            'payment_init': payment_data
        }, status=status.HTTP_201_CREATED)
    
    def _initialize_flutterwave_payment(self, donation, campaign, amount):
        """Initialize Flutterwave payment"""
        FLW_SECRET_KEY = getattr(settings, 'FLW_SECRET_KEY', '')
        
        if not FLW_SECRET_KEY:
            return {'error': 'Payment gateway not configured'}
        
        # Get currency code
        currency_code = campaign.currency.currencyName if campaign.currency else 'NGN'
        
        # Prepare payment data
        payment_data = {
            "tx_ref": donation.flutterwave_tx_ref,
            "amount": str(amount),
            "currency": currency_code,
            "redirect_url": f"{settings.ALLOWED_HOSTS[0] if settings.ALLOWED_HOSTS else 'http://localhost:8000'}/api/crowdfunding/donations/{donation.id}/verify/",
            "payment_options": "card,account,banktransfer",
            "meta": {
                "donation_id": donation.id,
                "campaign_id": campaign.id,
                "donor_id": donation.donor.id,
            },
            "customer": {
                "email": donation.donor.email,
                "name": donation.donor.get_full_name() or donation.donor.username,
            },
            "customizations": {
                "title": f"Donation to {campaign.title}",
                "description": f"Supporting {campaign.title}",
            }
        }
        
        # Call Flutterwave API
        headers = {
            'Authorization': f'Bearer {FLW_SECRET_KEY}',
            'Content-Type': 'application/json'
        }
        
        try:
            response = requests.post(
                'https://api.flutterwave.com/v3/payments',
                headers=headers,
                json=payment_data,
                timeout=10
            )
            response.raise_for_status()
            result = response.json()
            
            if result.get('status') == 'success':
                return {
                    'payment_link': result['data']['link'],
                    'tx_ref': donation.flutterwave_tx_ref,
                }
            else:
                return {'error': 'Failed to initialize payment'}
        except Exception as e:
            return {'error': str(e)}


class DonationVerifyView(APIView):
    """Verify Flutterwave payment via webhook or redirect"""
    permission_classes = [AllowAny]
    
    def post(self, request, donation_id):
        """Webhook endpoint for Flutterwave"""
        donation = get_object_or_404(Donation, pk=donation_id)
        
        # Verify webhook signature (implement proper verification)
        tx_ref = request.data.get('tx_ref')
        transaction_id = request.data.get('transaction_id')
        status_code = request.data.get('status')
        
        if tx_ref != donation.flutterwave_tx_ref:
            return Response({'error': 'Invalid transaction reference'}, status=status.HTTP_400_BAD_REQUEST)
        
        # Only process if still pending
        if donation.status != 'pending':
            return Response({'message': 'Donation already processed'}, status=status.HTTP_200_OK)
        
        # Verify with Flutterwave
        verification_result = self._verify_flutterwave_payment(tx_ref)
        
        if verification_result.get('status') == 'success':
            payment_data = verification_result.get('data', {})
            
            if payment_data.get('status') == 'successful' and payment_data.get('amount') >= donation.amount:
                # Update donation
                donation.status = 'confirmed'
                donation.flutterwave_transaction_id = payment_data.get('id')
                donation.confirmed_at = timezone.now()
                donation.save()
                
                # Update campaign escrow
                escrow = donation.campaign.escrow_balance
                if escrow:
                    escrow.update_balance()
                
                # Create notification for campaign creator
                Notification.objects.create(
                    recipient=donation.campaign.creator,
                    sender=donation.donor,
                    notification_type='campaign_donation',
                    message=f"{'Anonymous' if donation.is_anonymous else donation.donor.username} donated {donation.amount} to your campaign",
                    url=f"/campaigns/{donation.campaign.id}/",
                    metadata={
                        'campaign_id': donation.campaign.id,
                        'donation_id': donation.id,
                    }
                )
                
                return Response({
                    'message': 'Payment verified successfully',
                    'donation': DonationSerializer(donation).data
                }, status=status.HTTP_200_OK)
        
        # Payment failed
        donation.status = 'failed'
        donation.save()
        
        return Response({'error': 'Payment verification failed'}, status=status.HTTP_400_BAD_REQUEST)
    
    def _verify_flutterwave_payment(self, tx_ref):
        """Verify payment with Flutterwave"""
        FLW_SECRET_KEY = getattr(settings, 'FLW_SECRET_KEY', '')
        
        if not FLW_SECRET_KEY:
            return {'status': 'error', 'message': 'Payment gateway not configured'}
        
        headers = {
            'Authorization': f'Bearer {FLW_SECRET_KEY}',
            'Content-Type': 'application/json'
        }
        
        try:
            response = requests.get(
                f'https://api.flutterwave.com/v3/transactions/{tx_ref}/verify',
                headers=headers,
                timeout=10
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            return {'status': 'error', 'message': str(e)}
    
    def get(self, request, donation_id):
        """Handle redirect from Flutterwave"""
        # Same logic as POST
        return self.post(request, donation_id)


# ============================================================================
# CAMPAIGN UPDATES
# ============================================================================

class CampaignUpdateListView(ListAPIView):
    """List updates for a campaign"""
    permission_classes = [AllowAny]
    serializer_class = CampaignUpdateSerializer
    
    def get_queryset(self):
        campaign_id = self.request.query_params.get('campaign_id')
        if campaign_id:
            return CampaignUpdate.objects.filter(
                campaign_id=campaign_id
            ).select_related('posted_by', 'campaign').prefetch_related('images')
        return CampaignUpdate.objects.none()


class CampaignUpdateCreateView(CreateAPIView):
    """Create campaign update"""
    permission_classes = [IsAuthenticated]
    serializer_class = CampaignUpdateSerializer
    
    def perform_create(self, serializer):
        campaign = serializer.validated_data['campaign']
        
        # Verify ownership
        if campaign.creator != self.request.user:
            raise serializers.ValidationError(
                'You can only post updates to your own campaigns'
            )
        
        # Don't allow updates for suspended campaigns
        if campaign.status == 'suspended':
            raise serializers.ValidationError(
                'Cannot post updates to suspended campaigns'
            )
        
        update = serializer.save(posted_by=self.request.user)
        
        # Create notification for donors
        donors = campaign.donations.filter(
            status='confirmed'
        ).values_list('donor', flat=True).distinct()
        
        for donor_id in donors:
            Notification.objects.create(
                recipient_id=donor_id,
                sender=self.request.user,
                notification_type='campaign_update',
                message=f"{campaign.title} has a new update",
                url=f"/campaigns/{campaign.id}/",
                metadata={'campaign_id': campaign.id, 'update_id': update.id}
            )


# ============================================================================
# CAMPAIGN COMMENTS
# ============================================================================

class CampaignCommentListView(ListAPIView):
    """List comments for a campaign"""
    permission_classes = [AllowAny]
    serializer_class = CampaignCommentSerializer
    
    def get_queryset(self):
        campaign_id = self.request.query_params.get('campaign_id')
        if campaign_id:
            campaign = get_object_or_404(Campaign, pk=campaign_id)
            # Disable comments if suspended
            if campaign.status == 'suspended':
                return CampaignComment.objects.none()
            
            return CampaignComment.objects.filter(
                campaign_id=campaign_id
            ).select_related('commenter', 'campaign')
        return CampaignComment.objects.none()


class CampaignCommentCreateView(CreateAPIView):
    """Create comment on campaign"""
    permission_classes = [IsAuthenticated]
    serializer_class = CampaignCommentSerializer
    
    def perform_create(self, serializer):
        campaign = serializer.validated_data['campaign']
        
        # Don't allow comments on suspended campaigns
        if campaign.status == 'suspended':
            raise serializers.ValidationError(
                'Comments are disabled for suspended campaigns'
            )
        
        comment = serializer.save(commenter=self.request.user)
        
        # Notify campaign creator
        if campaign.creator != self.request.user:
            Notification.objects.create(
                recipient=campaign.creator,
                sender=self.request.user,
                notification_type='campaign_comment',
                message=f"{'Anonymous' if comment.is_anonymous else self.request.user.username} commented on your campaign",
                url=f"/campaigns/{campaign.id}/",
                metadata={'campaign_id': campaign.id, 'comment_id': comment.id}
            )


# ============================================================================
# WITHDRAWAL REQUESTS
# ============================================================================

class WithdrawalRequestListView(ListAPIView):
    """List withdrawal requests"""
    permission_classes = [IsAuthenticated]
    serializer_class = WithdrawalRequestSerializer
    
    def get_queryset(self):
        queryset = WithdrawalRequest.objects.select_related(
            'campaign', 'requested_by', 'currency'
        )
        
        # Filter by campaign or user's requests
        campaign_id = self.request.query_params.get('campaign_id')
        my_requests = self.request.query_params.get('my_requests', 'false').lower() == 'true'
        
        if my_requests:
            queryset = queryset.filter(requested_by=self.request.user)
        elif campaign_id:
            campaign = get_object_or_404(Campaign, pk=campaign_id)
            # Only campaign creator can see their withdrawal requests
            if campaign.creator != self.request.user:
                return WithdrawalRequest.objects.none()
            queryset = queryset.filter(campaign_id=campaign_id)
        
        return queryset.order_by('-created_at')


class WithdrawalRequestCreateView(CreateAPIView):
    """Create withdrawal request"""
    permission_classes = [IsAuthenticated]
    serializer_class = WithdrawalRequestCreateSerializer
    
    def perform_create(self, serializer):
        request_obj = serializer.save()
        
        # Create notification for admin
        Notification.objects.create(
            recipient=request_obj.campaign.creator,
            notification_type='system',
            message=f"Withdrawal request of {request_obj.amount} has been submitted for review",
            metadata={'withdrawal_id': request_obj.id, 'campaign_id': request_obj.campaign.id}
        )


# ============================================================================
# CAMPAIGN REPORTS
# ============================================================================

class CampaignReportCreateView(CreateAPIView):
    """Report a campaign"""
    permission_classes = [IsAuthenticated]
    serializer_class = CampaignReportCreateSerializer
    
    def perform_create(self, serializer):
        report = serializer.save()
        
        # Increment fraud score
        campaign = report.campaign
        campaign.fraud_score += 1
        campaign.save()
        
        # Create notification for admin (implementation depends on admin notification system)


# ============================================================================
# ADMIN VIEWS (IsAdminUser required)
# ============================================================================

class CampaignAdminApproveView(APIView):
    """Approve campaign (admin only)"""
    permission_classes = [IsAdminUser]
    
    def post(self, request, pk):
        campaign = get_object_or_404(Campaign, pk=pk)
        
        if campaign.status != 'pending_review':
            return Response(
                {'error': 'Only pending campaigns can be approved'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Update campaign
        campaign.status = 'approved'
        campaign.approved_by = request.user
        campaign.approved_at = timezone.now()
        campaign.admin_approval_notes = request.data.get('notes', '')
        campaign.is_verified = request.data.get('verify', False)
        campaign.save()
        
        # Log admin action
        CampaignAdminAction.objects.create(
            campaign=campaign,
            admin=request.user,
            action_type='approved',
            notes=request.data.get('notes', ''),
            metadata={'verified': campaign.is_verified}
        )
        
        # Create notification
        Notification.objects.create(
            recipient=campaign.creator,
            notification_type='campaign_approved',
            message=f"Your campaign '{campaign.title}' has been approved!",
            url=f"/campaigns/{campaign.id}/",
            metadata={'campaign_id': campaign.id}
        )
        
        return Response({
            'message': 'Campaign approved',
            'campaign': CampaignSerializer(campaign, context={'request': request}).data
        }, status=status.HTTP_200_OK)


class CampaignAdminRejectView(APIView):
    """Reject campaign (admin only)"""
    permission_classes = [IsAdminUser]
    
    def post(self, request, pk):
        campaign = get_object_or_404(Campaign, pk=pk)
        
        if campaign.status != 'pending_review':
            return Response(
                {'error': 'Only pending campaigns can be rejected'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        rejection_reason = request.data.get('reason', '')
        if not rejection_reason:
            return Response(
                {'error': 'Rejection reason is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Update campaign
        campaign.status = 'rejected'
        campaign.rejected_by = request.user
        campaign.rejected_at = timezone.now()
        campaign.rejection_reason = rejection_reason
        campaign.save()
        
        # Log admin action
        CampaignAdminAction.objects.create(
            campaign=campaign,
            admin=request.user,
            action_type='rejected',
            notes=rejection_reason
        )
        
        # Create notification
        Notification.objects.create(
            recipient=campaign.creator,
            notification_type='campaign_rejected',
            message=f"Your campaign '{campaign.title}' was not approved. Reason: {rejection_reason}",
            url=f"/campaigns/{campaign.id}/",
            metadata={'campaign_id': campaign.id}
        )
        
        return Response({
            'message': 'Campaign rejected',
            'campaign': CampaignSerializer(campaign, context={'request': request}).data
        }, status=status.HTTP_200_OK)


class CampaignAdminSuspendView(APIView):
    """Suspend campaign (admin only)"""
    permission_classes = [IsAdminUser]
    
    def post(self, request, pk):
        campaign = get_object_or_404(Campaign, pk=pk)
        
        suspension_reason = request.data.get('reason', '')
        if not suspension_reason:
            return Response(
                {'error': 'Suspension reason is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Update campaign
        was_suspended = campaign.status == 'suspended'
        campaign.status = 'suspended'
        campaign.suspended_by = request.user
        campaign.suspended_at = timezone.now()
        campaign.suspension_reason = suspension_reason
        campaign.save()
        
        # Freeze escrow if exists
        escrow = campaign.escrow_balance
        if escrow:
            escrow.is_frozen = True
            escrow.frozen_by = request.user
            escrow.frozen_at = timezone.now()
            escrow.freeze_reason = suspension_reason
            escrow.save()
        
        # Log admin action
        CampaignAdminAction.objects.create(
            campaign=campaign,
            admin=request.user,
            action_type='suspended' if not was_suspended else 'suspended',  # Already suspended
            notes=suspension_reason
        )
        
        # Create notification
        Notification.objects.create(
            recipient=campaign.creator,
            notification_type='campaign_suspended',
            message=f"Your campaign '{campaign.title}' has been suspended. Reason: {suspension_reason}",
            url=f"/campaigns/{campaign.id}/",
            metadata={'campaign_id': campaign.id}
        )
        
        return Response({
            'message': 'Campaign suspended',
            'campaign': CampaignSerializer(campaign, context={'request': request}).data
        }, status=status.HTTP_200_OK)


class WithdrawalRequestAdminApproveView(APIView):
    """Approve withdrawal request (admin only)"""
    permission_classes = [IsAdminUser]
    
    def post(self, request, pk):
        withdrawal = get_object_or_404(WithdrawalRequest, pk=pk)
        
        if withdrawal.status != 'pending':
            return Response(
                {'error': 'Only pending withdrawal requests can be approved'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Check available balance
        escrow = withdrawal.campaign.escrow_balance
        if escrow:
            escrow.update_balance()
            if withdrawal.amount > escrow.available_balance:
                return Response(
                    {'error': 'Insufficient balance'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            if escrow.is_frozen:
                return Response(
                    {'error': 'Funds are frozen'},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        # Update withdrawal
        withdrawal.status = 'approved'
        withdrawal.reviewed_by = request.user
        withdrawal.reviewed_at = timezone.now()
        withdrawal.admin_notes = request.data.get('notes', '')
        withdrawal.save()
        
        # Update escrow
        if escrow:
            escrow.update_balance()
        
        # Log admin action
        CampaignAdminAction.objects.create(
            campaign=withdrawal.campaign,
            admin=request.user,
            action_type='approved_withdrawal',
            notes=f"Approved withdrawal of {withdrawal.amount}",
            metadata={'withdrawal_id': withdrawal.id}
        )
        
        # Create notification
        Notification.objects.create(
            recipient=withdrawal.requested_by,
            notification_type='withdrawal_approved',
            message=f"Your withdrawal request of {withdrawal.amount} has been approved",
            metadata={'withdrawal_id': withdrawal.id, 'campaign_id': withdrawal.campaign.id}
        )
        
        return Response({
            'message': 'Withdrawal approved',
            'withdrawal': WithdrawalRequestSerializer(withdrawal, context={'request': request}).data
        }, status=status.HTTP_200_OK)


class WithdrawalRequestAdminRejectView(APIView):
    """Reject withdrawal request (admin only)"""
    permission_classes = [IsAdminUser]
    
    def post(self, request, pk):
        withdrawal = get_object_or_404(WithdrawalRequest, pk=pk)
        
        if withdrawal.status != 'pending':
            return Response(
                {'error': 'Only pending withdrawal requests can be rejected'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        rejection_reason = request.data.get('reason', '')
        if not rejection_reason:
            return Response(
                {'error': 'Rejection reason is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Update withdrawal
        withdrawal.status = 'rejected'
        withdrawal.reviewed_by = request.user
        withdrawal.reviewed_at = timezone.now()
        withdrawal.rejection_reason = rejection_reason
        withdrawal.save()
        
        # Log admin action
        CampaignAdminAction.objects.create(
            campaign=withdrawal.campaign,
            admin=request.user,
            action_type='rejected_withdrawal',
            notes=f"Rejected withdrawal: {rejection_reason}",
            metadata={'withdrawal_id': withdrawal.id}
        )
        
        # Create notification
        Notification.objects.create(
            recipient=withdrawal.requested_by,
            notification_type='withdrawal_rejected',
            message=f"Your withdrawal request was rejected. Reason: {rejection_reason}",
            metadata={'withdrawal_id': withdrawal.id, 'campaign_id': withdrawal.campaign.id}
        )
        
        return Response({
            'message': 'Withdrawal rejected',
            'withdrawal': WithdrawalRequestSerializer(withdrawal, context={'request': request}).data
        }, status=status.HTTP_200_OK)


class CampaignAdminListView(ListAPIView):
    """List all campaigns for admin review"""
    permission_classes = [IsAdminUser]
    serializer_class = CampaignSerializer
    
    def get_queryset(self):
        status_filter = self.request.query_params.get('status', 'pending_review')
        return Campaign.objects.filter(
            status=status_filter
        ).select_related('creator', 'category', 'currency').prefetch_related('evidence')


class WithdrawalRequestAdminListView(ListAPIView):
    """List all withdrawal requests for admin review"""
    permission_classes = [IsAdminUser]
    serializer_class = WithdrawalRequestSerializer
    
    def get_queryset(self):
        status_filter = self.request.query_params.get('status', 'pending')
        return WithdrawalRequest.objects.filter(
            status=status_filter
        ).select_related('campaign', 'requested_by', 'currency')

