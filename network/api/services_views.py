"""
API Views for Services Marketplace (Gigs) and Job Board
"""
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from django.utils import timezone
from django.db.models import Q, Count, Avg
from django.conf import settings
import requests
import json
from decimal import Decimal

from network.models import (
    ServiceCategory, Gig, GigApplication, JobCategory, JobListing, JobApplication,
    PlatformPolicyAcceptance, FraudReport, EscrowTransaction, Currency, User, Notification,
    Conversation, ServiceProfile, ServiceSkill, ServicePortfolio, ServicePortfolioImage,
    ServiceReview
)
from network.moderation_utils import filter_service_reviews_for_viewer
from network.notifications.service import NotificationService
from network.api.serializers import (
    GigPublicSerializer,
    ServiceCategorySerializer, GigSerializer, GigCreateSerializer,
    GigApplicationSerializer, GigApplicationCreateSerializer,
    JobCategorySerializer, JobListingSerializer, JobListingCreateSerializer,
    JobApplicationSerializer, JobApplicationCreateSerializer,
    FraudReportSerializer, FraudReportCreateSerializer,
    EscrowTransactionSerializer, ServiceProfileSerializer, ServiceProfileCreateUpdateSerializer,
    ServiceSkillSerializer, ServicePortfolioSerializer, ServicePortfolioImageSerializer,
    ServiceReviewSerializer, ServiceReviewCreateSerializer
)
from network.api.gig_funding_views import GigFundingInitializeView, GigFundingCallbackView, GigFundingVerifyView

def _user_sees_gig_financials(user, gig) -> bool:
    if not user or not getattr(user, "is_authenticated", False):
        return False
    if getattr(user, "is_staff", False):
        return True
    return gig.client_id == user.id or gig.selected_freelancer_id == user.id


def _serialize_gig(gig, request):
    ctx = {"request": request}
    if _user_sees_gig_financials(request.user, gig):
        return GigSerializer(gig, context=ctx).data
    return GigPublicSerializer(gig, context=ctx).data


def _marketplace_gigs_queryset(base=None):
    """Public gigs board — artisan hire jobs use is_direct_booking and live under Artisans."""
    qs = base if base is not None else Gig.objects.all()
    return qs.filter(is_direct_booking=False)


def _marketplace_applications_queryset(base=None):
    """Gig applications for the services marketplace only (not artisan direct/open hire)."""
    qs = base if base is not None else GigApplication.objects.all()
    return qs.filter(gig__is_direct_booking=False)


# Policy warning message
PLATFORM_POLICY_WARNING = (
    "⚠️ IMPORTANT WARNING: Do not take this job or payment outside of Suqsphere. "
    "Suqsphere is not liable for disputes, fraud, or losses that occur outside the platform. "
    "All communication and payments must remain within the Suqsphere platform for your protection."
)


# ============================================================================
# SERVICE CATEGORIES
# ============================================================================

class ServiceCategoryListView(APIView):
    """List all service categories"""
    permission_classes = [AllowAny]
    
    def get(self, request):
        categories = ServiceCategory.objects.all()
        serializer = ServiceCategorySerializer(categories, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


# ============================================================================
# GIGS (Services Marketplace)
# ============================================================================

class GigListView(APIView):
    """List all gigs with filtering options"""
    permission_classes = [AllowAny]
    
    def get(self, request):
        queryset = _marketplace_gigs_queryset(
            Gig.objects.select_related('client', 'category', 'currency', 'selected_freelancer')
        ).annotate(
            applications_count=Count('applications')
        )
        
        # Filters
        status_filter = request.query_params.get('status')
        category_id = request.query_params.get('category')
        client_id = request.query_params.get('client')
        search = request.query_params.get('search')
        listing_type_filter = request.query_params.get('listing_type')

        if listing_type_filter in ('hire', 'offer'):
            queryset = queryset.filter(listing_type=listing_type_filter)

        if status_filter:
            queryset = queryset.filter(status=status_filter)
        if category_id:
            queryset = queryset.filter(category_id=category_id)
        if client_id:
            queryset = queryset.filter(client_id=client_id)
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search) | Q(description__icontains=search) | Q(required_skills__icontains=search)
            )
        
        # If user is authenticated, prioritize by relevance, otherwise just by time
        if request.user.is_authenticated:
            # Calculate relevance scores and sort
            gigs_with_scores = []
            for gig in queryset:
                score = calculate_gig_relevance_score(gig, request.user)
                # Add base time score (newer = higher)
                time_score = (timezone.now() - gig.created_at).total_seconds() / 86400  # days
                total_score = score - time_score  # Subtract days to prioritize newer
                gigs_with_scores.append((gig, total_score))
            
            # Sort by score (descending)
            gigs_with_scores.sort(key=lambda x: x[1], reverse=True)
            ordered_gigs = [gig for gig, score in gigs_with_scores]
        else:
            # Not authenticated, just order by time
            ordered_gigs = queryset.order_by('-created_at')
        
        ctx = {"request": request}
        payload = []
        for gig in ordered_gigs:
            payload.append(_serialize_gig(gig, request))
        return Response(payload, status=status.HTTP_200_OK)


class GigCreateView(APIView):
    """Create a new gig"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        serializer = GigCreateSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            gig = serializer.save()
            return Response(
                GigSerializer(gig, context={'request': request}).data,
                status=status.HTTP_201_CREATED
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class GigDetailView(APIView):
    """Get, update, or delete a specific gig"""
    permission_classes = [AllowAny]
    
    def get(self, request, pk):
        try:
            gig = Gig.objects.select_related('client', 'category', 'currency', 'selected_freelancer').prefetch_related('applications').get(pk=pk)
            if gig.is_direct_booking and not getattr(request.user, 'is_staff', False):
                return Response(
                    {'error': 'This is an artisan hire job. Open it from Artisans → Bookings.'},
                    status=status.HTTP_404_NOT_FOUND,
                )
            if _user_sees_gig_financials(request.user, gig):
                data = GigSerializer(gig, context={"request": request}).data
            else:
                data = GigPublicSerializer(gig, context={"request": request}).data
            # Add policy warning
            data['policy_warning'] = PLATFORM_POLICY_WARNING
            return Response(data, status=status.HTTP_200_OK)
        except Gig.DoesNotExist:
            return Response({'error': 'Gig not found'}, status=status.HTTP_404_NOT_FOUND)
    
    def put(self, request, pk):
        try:
            gig = Gig.objects.get(pk=pk)
            if gig.client != request.user:
                return Response({'error': 'You can only edit your own gigs'}, status=status.HTTP_403_FORBIDDEN)
            
            serializer = GigCreateSerializer(gig, data=request.data, partial=True, context={'request': request})
            if serializer.is_valid():
                serializer.save()
                return Response(
                    GigSerializer(gig, context={'request': request}).data,
                    status=status.HTTP_200_OK
                )
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        except Gig.DoesNotExist:
            return Response({'error': 'Gig not found'}, status=status.HTTP_404_NOT_FOUND)
    
    def delete(self, request, pk):
        try:
            gig = Gig.objects.get(pk=pk)
            if gig.client != request.user:
                return Response({'error': 'You can only delete your own gigs'}, status=status.HTTP_403_FORBIDDEN)
            
            if gig.status == 'in_progress':
                return Response(
                    {'error': 'Cannot delete gig that is in progress'}, 
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            gig.delete()
            return Response({'message': 'Gig deleted successfully'}, status=status.HTTP_204_NO_CONTENT)
        except Gig.DoesNotExist:
            return Response({'error': 'Gig not found'}, status=status.HTTP_404_NOT_FOUND)


class MyGigsView(APIView):
    """Get gigs for the current user (as client, expert, or both)."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        role = (request.query_params.get('role') or 'client').lower()
        direct_only = request.query_params.get('direct_only', '').lower() in ('1', 'true', 'yes')
        qs = Gig.objects.select_related(
            'category', 'currency', 'selected_freelancer', 'artisan_skill'
        )

        if direct_only:
            qs = qs.filter(is_direct_booking=True)
        else:
            qs = qs.filter(is_direct_booking=False)

        if role == 'expert':
            qs = qs.filter(
                Q(selected_freelancer=request.user)
                | Q(applications__freelancer=request.user)
            ).distinct()
        elif role == 'all':
            qs = qs.filter(
                Q(client=request.user)
                | Q(selected_freelancer=request.user)
                | Q(applications__freelancer=request.user)
            ).distinct()
        else:
            qs = qs.filter(client=request.user)

        qs = qs.order_by('-created_at')
        serializer = GigSerializer(qs, many=True, context={'request': request})
        return Response(serializer.data, status=status.HTTP_200_OK)


# ============================================================================
# GIG APPLICATIONS
# ============================================================================

class GigApplicationListView(APIView):
    """List applications for a gig (client only) or applications by user"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        gig_id = request.query_params.get('gig_id')
        my_applications = request.query_params.get('my_applications', 'false').lower() == 'true'
        
        if my_applications:
            applications = _marketplace_applications_queryset(
                GigApplication.objects.filter(freelancer=request.user)
            ).select_related('gig', 'freelancer')
        elif gig_id:
            try:
                gig = Gig.objects.get(pk=gig_id)
                if gig.is_direct_booking:
                    return Response(
                        {'error': 'Artisan bookings are managed under Artisans, not Services gigs.'},
                        status=status.HTTP_404_NOT_FOUND,
                    )
                if gig.client != request.user:
                    return Response({'error': 'You can only view applications for your own gigs'}, status=status.HTTP_403_FORBIDDEN)
                applications = GigApplication.objects.filter(gig_id=gig_id).select_related('freelancer', 'gig')
            except Gig.DoesNotExist:
                return Response({'error': 'Gig not found'}, status=status.HTTP_404_NOT_FOUND)
        else:
            return Response({'error': 'Provide either gig_id or my_applications=true'}, status=status.HTTP_400_BAD_REQUEST)
        
        serializer = GigApplicationSerializer(applications.order_by('-created_at'), many=True, context={'request': request})
        return Response(serializer.data, status=status.HTTP_200_OK)


class GigApplicationCreateView(APIView):
    """Apply for a gig"""
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]  # Support file uploads
    
    def post(self, request):
        # Check if policy is accepted
        if not request.data.get('policy_accepted'):
            return Response({
                'error': 'You must accept the platform policy',
                'policy_warning': PLATFORM_POLICY_WARNING
            }, status=status.HTTP_400_BAD_REQUEST)
        
        serializer = GigApplicationCreateSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            gig = serializer.validated_data['gig']

            if getattr(gig, 'is_direct_booking', False):
                return Response(
                    {
                        'error': 'This is an artisan hire job. Apply from Artisans or manage it in Bookings.',
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if getattr(gig, 'listing_type', 'hire') != 'hire':
                return Response(
                    {
                        'error': 'This listing is a service offer. Open the provider’s profile and use Messages to contact them.',
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Check if user already applied
            if GigApplication.objects.filter(gig=gig, freelancer=request.user).exists():
                return Response({'error': 'You have already applied for this gig'}, status=status.HTTP_400_BAD_REQUEST)
            
            # Check if gig is still open
            if gig.status != 'open':
                return Response({'error': 'This gig is no longer accepting applications'}, status=status.HTTP_400_BAD_REQUEST)
            
            # Don't allow client to apply for their own gig
            if gig.client == request.user:
                return Response({'error': 'You cannot apply for your own gig'}, status=status.HTTP_400_BAD_REQUEST)
            
            application = serializer.save()
            
            # Record policy acceptance
            PlatformPolicyAcceptance.objects.create(
                user=request.user,
                policy_type='gig_application',
                related_gig=gig,
                ip_address=self._get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', ''),
                warning_message_shown=PLATFORM_POLICY_WARNING
            )
            
            # Create notification for client (poster) and send push
            NotificationService.create(
                recipient=gig.client,
                sender=request.user,
                notification_type='gig_application',
                message=f"{request.user.username} applied for your gig: {gig.title}",
                metadata={'gig_id': gig.id, 'application_id': application.id}
            )
            
            return Response(
                GigApplicationSerializer(application, context={'request': request}).data,
                status=status.HTTP_201_CREATED
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    def _get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip


class GigApplicationAcceptView(APIView):
    """Accept a gig application (client only)"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, application_id):
        try:
            application = GigApplication.objects.select_related('gig', 'freelancer').get(pk=application_id)
            gig = application.gig
            
            if gig.client != request.user:
                return Response({'error': 'You can only accept applications for your own gigs'}, status=status.HTTP_403_FORBIDDEN)
            
            if gig.status != 'open':
                return Response({'error': 'This gig is no longer open'}, status=status.HTTP_400_BAD_REQUEST)
            
            if application.status != 'pending':
                return Response({'error': 'This application is not pending'}, status=status.HTTP_400_BAD_REQUEST)
            
            # Check policy acceptance
            if not request.data.get('policy_accepted'):
                return Response({
                    'error': 'You must accept the platform policy',
                    'policy_warning': PLATFORM_POLICY_WARNING
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Update gig status
            gig.status = 'in_progress'
            gig.selected_freelancer = application.freelancer
            gig.selected_application = application
            gig.save()
            
            # Update application status
            application.status = 'accepted'
            application.save()
            
            # Reject other applications
            GigApplication.objects.filter(
                gig=gig,
                status='pending'
            ).exclude(pk=application_id).update(status='rejected')
            
            # Record policy acceptance
            PlatformPolicyAcceptance.objects.create(
                user=request.user,
                policy_type='gig_acceptance',
                related_gig=gig,
                ip_address=self._get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', ''),
                warning_message_shown=PLATFORM_POLICY_WARNING
            )
            
            # Notify freelancer (applicant) and send push
            NotificationService.create(
                recipient=application.freelancer,
                sender=request.user,
                notification_type='gig_accepted',
                message=f"Your application for '{gig.title}' has been accepted!",
                metadata={'gig_id': gig.id, 'application_id': application.id}
            )
            
            return Response({
                'message': 'Application accepted successfully',
                'gig': GigSerializer(gig, context={'request': request}).data
            }, status=status.HTTP_200_OK)
            
        except GigApplication.DoesNotExist:
            return Response({'error': 'Application not found'}, status=status.HTTP_404_NOT_FOUND)
    
    def _get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip


class GigApplicationRejectView(APIView):
    """Reject a gig application (client only)"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, application_id):
        try:
            application = GigApplication.objects.select_related('gig').get(pk=application_id)
            gig = application.gig
            
            if gig.client != request.user:
                return Response({'error': 'You can only reject applications for your own gigs'}, status=status.HTTP_403_FORBIDDEN)
            
            if application.status != 'pending':
                return Response({'error': 'This application is not pending'}, status=status.HTTP_400_BAD_REQUEST)
            
            application.status = 'rejected'
            application.save()
            
            # Create notification
            Notification.objects.create(
                recipient=application.freelancer,
                sender=request.user,
                notification_type='gig_application',
                message=f"Your application for '{gig.title}' was not selected.",
                url=f"/gigs/{gig.id}/",
                metadata={'gig_id': gig.id, 'application_id': application.id}
            )
            
            return Response({'message': 'Application rejected'}, status=status.HTTP_200_OK)
            
        except GigApplication.DoesNotExist:
            return Response({'error': 'Application not found'}, status=status.HTTP_404_NOT_FOUND)


class GigMarkCompletedView(APIView):
    """Mark a gig as completed (client or freelancer)"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, pk):
        try:
            # Use select_for_update to lock the row and prevent race conditions
            # Note: Only select_related non-nullable relationships to avoid PostgreSQL outer join issues
            from django.db import transaction
            with transaction.atomic():
                # Only select_related 'client' (non-nullable), fetch nullable relationships separately
                gig = Gig.objects.select_related('client').select_for_update().get(pk=pk)
                # Access nullable relationships - they'll be fetched when needed
                # This avoids the "for update cannot be applied to nullable side of outer join" error
                
                # Verify user is either the client or the freelancer
                is_client = gig.client == request.user
                is_freelancer = gig.selected_freelancer == request.user if gig.selected_freelancer else False
                
                if not (is_client or is_freelancer):
                    return Response({'error': 'Only the gig client or freelancer can mark the gig as completed'}, status=status.HTTP_403_FORBIDDEN)
                
                if gig.status != 'in_progress':
                    return Response({'error': 'Only gigs in progress can be marked as completed'}, status=status.HTTP_400_BAD_REQUEST)
                
                # Validate that gig is funded
                if not gig.is_funded:
                    return Response({
                        'error': 'Gig must be funded before it can be marked as completed'
                    }, status=status.HTTP_400_BAD_REQUEST)
                
                # Update gig status to completed_pending_admin
                gig.status = 'completed_pending_admin'
                gig.save()
                
                # Create notification for the other party
                if is_client and gig.selected_freelancer:
                    Notification.objects.create(
                        recipient=gig.selected_freelancer,
                        sender=request.user,
                        notification_type='gig_completed',
                        message=f"Gig '{gig.title}' has been marked as completed by the client. Awaiting admin review for payout.",
                        url=f"/gigs/{gig.id}/",
                        metadata={'gig_id': gig.id}
                    )
                elif is_freelancer:
                    Notification.objects.create(
                        recipient=gig.client,
                        sender=request.user,
                        notification_type='gig_completed',
                        message=f"Gig '{gig.title}' has been marked as completed by the freelancer. Awaiting admin review for payout.",
                        url=f"/gigs/{gig.id}/",
                        metadata={'gig_id': gig.id}
                    )
                
                # Check if client completed and if review already exists
                from network.models import ServiceReview
                review_exists = False
                if is_client and gig.selected_freelancer:
                    review_exists = ServiceReview.objects.filter(
                        reviewed_user=gig.selected_freelancer,
                        reviewer=request.user,
                        related_gig=gig
                    ).exists()
                
                # Prepare response data
                response_data = {
                    'message': 'Gig marked as completed and awaiting admin review',
                    'gig': GigSerializer(gig, context={'request': request}).data,
                    'needs_review': is_client and gig.selected_freelancer and not review_exists,
                    'freelancer_id': gig.selected_freelancer.id if gig.selected_freelancer else None,
                }
            
            # Send email notification after response (async to not block response)
            # Use threading to send email in background
            import threading
            from network.email_service import EmailService
            def send_email_async():
                try:
                    EmailService.send_gig_completion_admin_notification(gig)
                except Exception as e:
                    print(f"Error sending gig completion email: {e}")
            
            email_thread = threading.Thread(target=send_email_async)
            email_thread.daemon = True
            email_thread.start()
            
            return Response(response_data, status=status.HTTP_200_OK)
            
        except Gig.DoesNotExist:
            return Response({'error': 'Gig not found'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            print(f"Error marking gig as completed: {e}")
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class GigReportView(APIView):
    """Report a gig - sends email to support@suqsphere.com"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, pk):
        try:
            gig = Gig.objects.select_related('client').get(pk=pk)
            report_message = request.data.get('message', '').strip()
            
            if not report_message:
                return Response({'error': 'Report message is required'}, status=status.HTTP_400_BAD_REQUEST)
            
            # Send email to support
            from network.email_service import EmailService
            from django.conf import settings
            
            reporter = request.user
            support_email = getattr(settings, 'SUPPORT_EMAIL', 'support@suqsphere.com')
            
            EmailService.send_gig_report_email(
                gig=gig,
                reporter=reporter,
                report_message=report_message,
                recipient_email=support_email
            )
            
            return Response({
                'message': 'Gig report submitted successfully. Our support team will review it.'
            }, status=status.HTTP_200_OK)
            
        except Gig.DoesNotExist:
            return Response({'error': 'Gig not found'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            print(f"Error reporting gig: {e}")
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class GigDisputeCreateView(APIView):
    """Create a dispute/mediation ticket for a gig"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, pk):
        try:
            gig = Gig.objects.select_related('client', 'selected_freelancer').get(pk=pk)
            
            # Verify user is either the client or the freelancer
            is_client = gig.client == request.user
            is_freelancer = gig.selected_freelancer == request.user if gig.selected_freelancer else False
            
            if not (is_client or is_freelancer):
                return Response({
                    'error': 'Only the gig client or freelancer can file a dispute'
                }, status=status.HTTP_403_FORBIDDEN)
            
            # Check if gig is funded or completed (can only dispute funded gigs)
            if not gig.is_funded and gig.status != 'completed_pending_admin':
                return Response({
                    'error': 'Disputes can only be filed for funded or completed gigs'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            complaint_message = request.data.get('complaint_message', '').strip()
            if not complaint_message:
                return Response({'error': 'Complaint message is required'}, status=status.HTTP_400_BAD_REQUEST)
            
            # Determine complainant role
            complainant_role = 'client' if is_client else 'freelancer'
            
            # Create dispute record
            from network.models import GigDispute
            dispute = GigDispute.objects.create(
                gig=gig,
                complainant=request.user,
                complainant_role=complainant_role,
                complaint_message=complaint_message,
                status='open'
            )
            
            # Send email to support
            from network.email_service import EmailService
            from django.conf import settings
            
            support_email = getattr(settings, 'SUPPORT_EMAIL', 'support@suqsphere.com')
            
            EmailService.send_gig_dispute_email(
                dispute=dispute,
                gig=gig,
                recipient_email=support_email
            )
            
            return Response({
                'message': 'Dispute filed successfully. Our support team will review it.',
                'dispute_id': dispute.id
            }, status=status.HTTP_201_CREATED)
            
        except Gig.DoesNotExist:
            return Response({'error': 'Gig not found'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            print(f"Error creating gig dispute: {e}")
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# ============================================================================
# GIG MESSAGING (Client-Freelancer Communication — dedicated gig chat)
# ============================================================================

class GigChatMessagesView(APIView):
    """Per-gig chat thread between client and freelancer/provider."""
    permission_classes = [IsAuthenticated]

    def get(self, request, gig_id, other_user_id):
        try:
            gig = Gig.objects.select_related('client', 'selected_freelancer').get(pk=gig_id)
        except Gig.DoesNotExist:
            return Response({'error': 'Gig not found'}, status=status.HTTP_404_NOT_FOUND)

        from network.api.gig_chat import resolve_gig_chat_users, list_gig_chat_messages
        gig, other_user, err = resolve_gig_chat_users(gig, request.user, other_user_id)
        if err:
            return err
        return Response(list_gig_chat_messages(gig, request.user, other_user))

    def post(self, request, gig_id, other_user_id):
        try:
            gig = Gig.objects.select_related('client', 'selected_freelancer').get(pk=gig_id)
        except Gig.DoesNotExist:
            return Response({'error': 'Gig not found'}, status=status.HTTP_404_NOT_FOUND)

        content = (request.data.get('content') or '').strip()
        if not content:
            return Response({'content': 'Message cannot be empty.'}, status=status.HTTP_400_BAD_REQUEST)

        from network.api.gig_chat import (
            resolve_gig_chat_users,
            create_gig_chat_message,
            _serialize_message,
        )
        gig, other_user, err = resolve_gig_chat_users(gig, request.user, other_user_id)
        if err:
            return err
        msg = create_gig_chat_message(gig, request.user, other_user, content)
        return Response(_serialize_message(msg, gig, request.user), status=status.HTTP_201_CREATED)


class GigConversationView(APIView):
    """Legacy alias — returns gig chat thread metadata (no social conversation)."""
    permission_classes = [IsAuthenticated]

    def get(self, request, gig_id, freelancer_id):
        try:
            gig = Gig.objects.get(pk=gig_id)
            other = User.objects.get(pk=freelancer_id)
        except Gig.DoesNotExist:
            return Response({'error': 'Gig not found'}, status=status.HTTP_404_NOT_FOUND)
        except User.DoesNotExist:
            return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)

        from network.api.gig_chat import assert_gig_chat_allowed
        err = assert_gig_chat_allowed(gig, request.user, other)
        if err:
            return Response({'error': err}, status=status.HTTP_403_FORBIDDEN)

        return Response({
            'gig_id': gig.id,
            'gig_title': gig.title,
            'other_user': {
                'id': other.id,
                'username': other.username,
                'profile_pics': str(other.profile_pics) if other.profile_pics else None,
            },
            'messages_url': f'/api/gigs/{gig.id}/messages/{other.id}/',
        }, status=status.HTTP_200_OK)


# ============================================================================
# GIG RECOMMENDATIONS & PROFILE
# ============================================================================

def calculate_gig_relevance_score(gig, user):
    """Calculate relevance score for a gig based on user's interests and skills"""
    score = 0.0
    
    if not user.is_authenticated:
        return score
    
    # Base score from recency (newer gigs get higher score)
    days_old = (timezone.now() - gig.created_at).days
    score += max(0, 100 - days_old) * 0.3  # Decay over time
    
    # Match based on user's profile/about section
    if user.about:
        about_lower = user.about.lower()
        required_skills_lower = gig.required_skills.lower() if gig.required_skills else ''
        
        # Count matching keywords
        skill_matches = sum(1 for skill in required_skills_lower.split(',') if skill.strip() in about_lower)
        if skill_matches > 0:
            score += skill_matches * 20
    
    # Match based on category preferences (if user has applied to similar categories)
    if gig.category:
        user_applications = GigApplication.objects.filter(freelancer=user)
        user_applied_categories = set(user_applications.values_list('gig__category_id', flat=True))
        if gig.category.id in user_applied_categories:
            score += 30
    
    # Match based on location (if available)
    if user.state and gig.client.state and user.state == gig.client.state:
        score += 15
    
    # Budget relevance (if user has worked on similar budget ranges)
    user_applications = GigApplication.objects.filter(freelancer=user)
    if user_applications.exists():
        avg_proposed = user_applications.aggregate(avg=Avg('proposed_price'))['avg']
        if avg_proposed and abs(float(gig.budget - avg_proposed)) / float(avg_proposed) < 0.5:
            score += 10
    
    return score


class RecommendedGigsView(APIView):
    """Get recommended gigs for the authenticated user"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        # Open hire listings only (job board); exclude artisan direct-booking jobs.
        queryset = _marketplace_gigs_queryset(
            Gig.objects.filter(status='open', listing_type='hire')
        ).select_related(
            'client', 'category', 'currency'
        ).annotate(
            applications_count=Count('applications')
        )
        
        # Calculate relevance scores
        gigs_with_scores = []
        for gig in queryset:
            score = calculate_gig_relevance_score(gig, request.user)
            gigs_with_scores.append((gig, score))
        
        # Sort by score (descending), then by created_at (newest first)
        gigs_with_scores.sort(key=lambda x: (x[1], x[0].created_at), reverse=True)
        
        # Limit to top 50
        recommended_gigs = [gig for gig, score in gigs_with_scores[:50]]
        
        payload = [_serialize_gig(gig, request) for gig in recommended_gigs]
        return Response(payload, status=status.HTTP_200_OK)


class GigProfileView(APIView):
    """Get gig profile statistics and information for a user"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, user_id=None):
        """Get gig profile for a user (defaults to current user)"""
        target_user_id = user_id if user_id else request.user.id
        
        try:
            target_user = User.objects.get(pk=target_user_id)
        except User.DoesNotExist:
            return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)
        
        # Posted gigs statistics (marketplace only — exclude artisan direct/open hire)
        posted_gigs = _marketplace_gigs_queryset(Gig.objects.filter(client=target_user))
        posted_stats = {
            'total': posted_gigs.count(),
            'open': posted_gigs.filter(status='open').count(),
            'in_progress': posted_gigs.filter(status='in_progress').count(),
            'completed': posted_gigs.filter(status='completed').count(),
            'cancelled': posted_gigs.filter(status='cancelled').count(),
        }
        
        # Applications statistics (marketplace gigs only)
        applications = _marketplace_applications_queryset(
            GigApplication.objects.filter(freelancer=target_user)
        )
        application_stats = {
            'total': applications.count(),
            'pending': applications.filter(status='pending').count(),
            'accepted': applications.filter(status='accepted').count(),
            'rejected': applications.filter(status='rejected').count(),
        }
        
        # Recent gigs (last 5 posted)
        recent_posted = [
            _serialize_gig(g, request) for g in posted_gigs.order_by('-created_at')[:5]
        ]
        
        # Recent applications (last 5)
        recent_applications = GigApplicationSerializer(
            applications.order_by('-created_at')[:5],
            many=True,
            context={'request': request}
        ).data
        
        # Top categories user works in
        category_counts = _marketplace_applications_queryset(
            GigApplication.objects.filter(freelancer=target_user)
        ).values('gig__category__name').annotate(
            count=Count('id')
        ).order_by('-count')[:5]
        
        return Response({
            'user': {
                'id': target_user.id,
                'username': target_user.username,
                'profile_pics': str(target_user.profile_pics) if target_user.profile_pics else None,
            },
            'posted_gigs': posted_stats,
            'applications': application_stats,
            'recent_posted_gigs': recent_posted,
            'recent_applications': recent_applications,
            'top_categories': [cat['gig__category__name'] for cat in category_counts if cat['gig__category__name']],
        }, status=status.HTTP_200_OK)


# ============================================================================
# SERVICE PROFILE VIEWS
# ============================================================================

class ServiceProfileView(APIView):
    """Get or update service profile for a user"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, user_id=None):
        """Get service profile for a user (defaults to current user)"""
        target_user_id = user_id if user_id else request.user.id
        
        try:
            target_user = User.objects.get(pk=target_user_id)
            profile, created = ServiceProfile.objects.get_or_create(user=target_user)
            
            # Calculate completed jobs count (gigs with status completed_pending_admin or completed)
            completed_gigs = Gig.objects.filter(
                selected_freelancer=target_user,
                status__in=['completed_pending_admin', 'completed']
            ).count()
            
            # Update completed jobs count if different
            if profile.completed_jobs_count != completed_gigs:
                profile.completed_jobs_count = completed_gigs
                profile.save(update_fields=['completed_jobs_count'])
            
            serializer = ServiceProfileSerializer(profile, context={'request': request})
            return Response(serializer.data, status=status.HTTP_200_OK)
        except User.DoesNotExist:
            return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)
    
    def put(self, request, user_id=None):
        """Update service profile (only own profile)"""
        target_user_id = user_id if user_id else request.user.id
        
        if target_user_id != request.user.id:
            return Response({'error': 'You can only update your own profile'}, status=status.HTTP_403_FORBIDDEN)
        
        try:
            profile, created = ServiceProfile.objects.get_or_create(user=request.user)
            serializer = ServiceProfileCreateUpdateSerializer(profile, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(
                    ServiceProfileSerializer(profile, context={'request': request}).data,
                    status=status.HTTP_200_OK
                )
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class ServiceSkillListView(APIView):
    """List or create skills for a user"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get skills for a user (defaults to current user)"""
        user_id = request.query_params.get('user_id')
        target_user_id = int(user_id) if user_id else request.user.id
        skills = ServiceSkill.objects.filter(user_id=target_user_id)
        serializer = ServiceSkillSerializer(skills, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
    
    def post(self, request):
        """Create a new skill for current user"""
        serializer = ServiceSkillSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(user=request.user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ServiceSkillDetailView(APIView):
    """Update or delete a skill"""
    permission_classes = [IsAuthenticated]
    
    def put(self, request, pk):
        try:
            skill = ServiceSkill.objects.get(pk=pk)
            if skill.user != request.user:
                return Response({'error': 'You can only edit your own skills'}, status=status.HTTP_403_FORBIDDEN)
            serializer = ServiceSkillSerializer(skill, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(serializer.data, status=status.HTTP_200_OK)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        except ServiceSkill.DoesNotExist:
            return Response({'error': 'Skill not found'}, status=status.HTTP_404_NOT_FOUND)
    
    def delete(self, request, pk):
        try:
            skill = ServiceSkill.objects.get(pk=pk)
            if skill.user != request.user:
                return Response({'error': 'You can only delete your own skills'}, status=status.HTTP_403_FORBIDDEN)
            skill.delete()
            return Response({'message': 'Skill deleted'}, status=status.HTTP_204_NO_CONTENT)
        except ServiceSkill.DoesNotExist:
            return Response({'error': 'Skill not found'}, status=status.HTTP_404_NOT_FOUND)


class ServicePortfolioListView(APIView):
    """List or create portfolio items for a user"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get portfolio items for a user (defaults to current user)"""
        user_id = request.query_params.get('user_id')
        target_user_id = int(user_id) if user_id else request.user.id
        portfolio = ServicePortfolio.objects.filter(user_id=target_user_id)
        serializer = ServicePortfolioSerializer(portfolio, many=True, context={'request': request})
        return Response(serializer.data, status=status.HTTP_200_OK)
    
    def post(self, request):
        """Create a new portfolio item for current user"""
        serializer = ServicePortfolioSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            serializer.save(user=request.user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ServicePortfolioDetailView(APIView):
    """Get, update, or delete a portfolio item"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, pk):
        try:
            portfolio = ServicePortfolio.objects.get(pk=pk)
            serializer = ServicePortfolioSerializer(portfolio, context={'request': request})
            return Response(serializer.data, status=status.HTTP_200_OK)
        except ServicePortfolio.DoesNotExist:
            return Response({'error': 'Portfolio item not found'}, status=status.HTTP_404_NOT_FOUND)
    
    def put(self, request, pk):
        try:
            portfolio = ServicePortfolio.objects.get(pk=pk)
            if portfolio.user != request.user:
                return Response({'error': 'You can only edit your own portfolio items'}, status=status.HTTP_403_FORBIDDEN)
            serializer = ServicePortfolioSerializer(portfolio, data=request.data, partial=True, context={'request': request})
            if serializer.is_valid():
                serializer.save()
                return Response(serializer.data, status=status.HTTP_200_OK)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        except ServicePortfolio.DoesNotExist:
            return Response({'error': 'Portfolio item not found'}, status=status.HTTP_404_NOT_FOUND)
    
    def delete(self, request, pk):
        try:
            portfolio = ServicePortfolio.objects.get(pk=pk)
            if portfolio.user != request.user:
                return Response({'error': 'You can only delete your own portfolio items'}, status=status.HTTP_403_FORBIDDEN)
            portfolio.delete()
            return Response({'message': 'Portfolio item deleted'}, status=status.HTTP_204_NO_CONTENT)
        except ServicePortfolio.DoesNotExist:
            return Response({'error': 'Portfolio item not found'}, status=status.HTTP_404_NOT_FOUND)


class ServicePortfolioImageCreateView(APIView):
    """Add image to a portfolio item"""
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]
    
    def post(self, request, portfolio_id):
        try:
            portfolio = ServicePortfolio.objects.get(pk=portfolio_id)
            if portfolio.user != request.user:
                return Response({'error': 'You can only add images to your own portfolio items'}, status=status.HTTP_403_FORBIDDEN)
            
            image_file = request.FILES.get('image')
            from network.utils.upload_validation import validate_uploaded_image
            img_err = validate_uploaded_image(image_file)
            if img_err:
                return Response({'error': img_err}, status=status.HTTP_400_BAD_REQUEST)

            image = ServicePortfolioImage.objects.create(
                portfolio=portfolio,
                image=request.FILES.get('image'),
                caption=request.data.get('caption', ''),
                order=request.data.get('order', 0)
            )
            serializer = ServicePortfolioImageSerializer(image, context={'request': request})
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        except ServicePortfolio.DoesNotExist:
            return Response({'error': 'Portfolio item not found'}, status=status.HTTP_404_NOT_FOUND)


class ServicePortfolioImageDeleteView(APIView):
    """Delete an image from a portfolio item"""
    permission_classes = [IsAuthenticated]
    
    def delete(self, request, pk):
        try:
            image = ServicePortfolioImage.objects.get(pk=pk)
            if image.portfolio.user != request.user:
                return Response({'error': 'You can only delete images from your own portfolio items'}, status=status.HTTP_403_FORBIDDEN)
            image.delete()
            return Response({'message': 'Image deleted'}, status=status.HTTP_204_NO_CONTENT)
        except ServicePortfolioImage.DoesNotExist:
            return Response({'error': 'Image not found'}, status=status.HTTP_404_NOT_FOUND)


class ServiceReviewListView(APIView):
    """List or create reviews for a user"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, user_id=None):
        """Get reviews for a user (defaults to current user)"""
        target_user_id = user_id if user_id else request.user.id
        reviews = filter_service_reviews_for_viewer(
            ServiceReview.objects.filter(reviewed_user_id=target_user_id),
            request.user,
        )
        serializer = ServiceReviewSerializer(reviews, many=True, context={'request': request})
        return Response(serializer.data, status=status.HTTP_200_OK)
    
    def post(self, request):
        """Create a new review"""
        serializer = ServiceReviewCreateSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            serializer.save()
            # Update reviewed user's completed jobs count if needed
            reviewed_user = serializer.validated_data['reviewed_user']
            if hasattr(reviewed_user, 'service_profile'):
                reviewed_user.service_profile.update_completed_jobs_count()
            return Response(
                ServiceReviewSerializer(serializer.instance, context={'request': request}).data,
                status=status.HTTP_201_CREATED
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

