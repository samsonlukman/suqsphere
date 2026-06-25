"""
SuqSphere Hire API — handy-pros-africa logic on Django (Gig = Job, EscrowTransaction = payment).

Maps direct-booking gigs to handy-pros job/transaction shapes for web + mobile clients.
"""
import uuid
from decimal import Decimal, ROUND_HALF_UP

from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from network.embedly_client import EmbedlyAPIError, EmbedlyClient
from network.embedly_service import _org_hub_account_digits, wallet_status_for_user
from network.models import (
    ArtisanMilestoneEscrow,
    ArtisanProfile,
    ArtisanQuote,
    ArtisanQuoteMilestone,
    EscrowTransaction,
    Gig,
    GigApplication,
    ServiceProfile,
    ServiceReview,
    User,
    WalletHistoryEvent,
)
from network.api.hire_shared import (
    PLATFORM_FEE_RATE,
    _expert_has_skill_for_gig,
    _get_hire_gig_for_user,
    _serialize_milestone,
    _serialize_quote,
    compute_payment_totals,
)
from network.api.gig_chat import (
    create_gig_chat_message,
    list_gig_chat_messages,
)
from network.api.serializers import GigSerializer, ServiceReviewCreateSerializer, ServiceReviewSerializer

QUOTE_EXPIRY_DAYS = 7


def _accepted_milestones(gig):
    quote = gig.accepted_quote
    if not quote:
        return ArtisanQuoteMilestone.objects.none()
    return quote.milestones.order_by('sort_order', 'id')


def _client_should_fund_next_milestone(milestones):
    """True when the client must fund the next pending milestone before work continues."""
    if not milestones.exists():
        return False
    if milestones.filter(status__in=('funded', 'in_progress', 'completed_pending_payout')).exists():
        return False
    next_pending = milestones.filter(status='pending').order_by('sort_order', 'id').first()
    if not next_pending:
        return False
    earlier = milestones.filter(sort_order__lt=next_pending.sort_order)
    if not earlier.exists():
        return True
    return not earlier.exclude(status='paid_out').exists()


def _all_milestones_paid_out(milestones):
    return milestones.exists() and milestones.filter(status='paid_out').count() == milestones.count()


def _hire_status(gig):
    if gig.status == 'cancelled':
        return 'cancelled'
    if gig.status == 'completed':
        return 'completed'
    milestones = _accepted_milestones(gig)
    if milestones.exists():
        if milestones.filter(status='completed_pending_payout').exists():
            return 'pending_payout'
        if _client_should_fund_next_milestone(milestones):
            return 'awaiting_payment'
        if _all_milestones_paid_out(milestones):
            return 'in_progress'
        if milestones.filter(status__in=('funded', 'in_progress')).exists():
            return 'in_progress' if gig.status == 'in_progress' else 'confirmed'
        if gig.accepted_quote_id:
            return 'awaiting_payment'
    if gig.status == 'completed_pending_admin':
        return 'pending_payout'
    if gig.status == 'completed':
        return 'completed'
    if gig.status == 'in_progress':
        return 'in_progress'
    if gig.is_direct_booking and gig.is_funded and gig.status == 'open':
        return 'confirmed'
    if gig.accepted_quote_id and not gig.is_funded:
        return 'awaiting_payment'
    pending = gig.artisan_quotes.filter(status='pending').exists()
    if pending:
        return 'quoted'
    return 'requested'


def _wallet_available_decimal(wallet_status):
    balances = wallet_status.get('balances') if isinstance(wallet_status, dict) else None
    if not isinstance(balances, dict):
        return None
    av = balances.get('available')
    if av is None:
        return None
    try:
        return Decimal(str(av))
    except Exception:
        return None


def _user_wallet_account(user):
    return ''.join(c for c in str(getattr(user, 'embedly_virtual_account_number', '') or '') if c.isdigit())[:10]


def _naira_int(amount_dec):
    return int(Decimal(str(amount_dec)).quantize(Decimal('1'), rounding=ROUND_HALF_UP))


def _wallet_transfer(from_acct, to_acct, amount_naira, tx_ref, remarks):
    body = {
        'fromAccount': from_acct,
        'toAccount': to_acct,
        'amount': amount_naira,
        'transactionReference': tx_ref[:120],
        'remarks': (remarks or 'Artisan payment')[:240],
    }
    return EmbedlyClient().wallet_to_wallet_transfer_v2(body)


def _resolve_accepted_quote(gig, quote_id=None):
    if quote_id:
        return gig.artisan_quotes.get(pk=quote_id, status='accepted')
    if gig.accepted_quote_id:
        return gig.accepted_quote
    raise ArtisanQuote.DoesNotExist




def _serialize_quote_brief(quote):
    if not quote:
        return None
    return _serialize_quote(quote, include_expert=False)


def _serialize_hire_job(gig, request=None):
    client = gig.client
    expert = gig.selected_freelancer
    client_name = client.get_full_name() or client.username if client else ''
    if client and client.profile_pics and request:
        client_avatar = request.build_absolute_uri(client.profile_pics.url)
    elif client and client.profile_pics:
        client_avatar = client.profile_pics.url
    else:
        client_avatar = None
    expert_name = expert.get_full_name() or expert.username if expert else ''
    accepted = gig.accepted_quote if getattr(gig, 'accepted_quote_id', None) else None
    if accepted is None and gig.accepted_quote_id:
        accepted = ArtisanQuote.objects.filter(pk=gig.accepted_quote_id).first()
    pending_quote = None
    viewer_quote = None
    hire_st = _hire_status(gig)
    agreed = float(gig.agreed_price) if gig.agreed_price else None
    payment = None
    milestones = []
    next_milestone = None
    if accepted:
        ms_qs = accepted.milestones.order_by('sort_order', 'id')
        milestones = [_serialize_milestone(m) for m in ms_qs]
        next_milestone = ms_qs.filter(status='pending').first()
        if next_milestone:
            _, fee, total = compute_payment_totals(next_milestone.amount)
            payment = {
                'quote_amount': float(next_milestone.amount),
                'platform_fee': float(fee),
                'total_due': float(total),
                'fee_rate': float(PLATFORM_FEE_RATE),
                'milestone_id': str(next_milestone.id),
                'milestone_title': next_milestone.title,
            }
        elif agreed:
            _, fee, total = compute_payment_totals(gig.agreed_price)
            payment = {
                'quote_amount': agreed,
                'platform_fee': float(fee),
                'total_due': float(total),
                'fee_rate': float(PLATFORM_FEE_RATE),
            }
    elif agreed:
        _, fee, total = compute_payment_totals(gig.agreed_price)
        payment = {
            'quote_amount': agreed,
            'platform_fee': float(fee),
            'total_due': float(total),
            'fee_rate': float(PLATFORM_FEE_RATE),
        }
    pending_quotes = []
    viewer_is_client = False
    viewer_is_expert = False
    viewer_can_quote = False
    viewer_role = 'visitor'
    if request and getattr(request, 'user', None) and request.user.is_authenticated:
        uid = request.user.id
        viewer_is_client = uid == gig.client_id
        has_artisan_profile = ArtisanProfile.objects.filter(user=request.user, is_active=True).exists()
        my_quote = gig.artisan_quotes.filter(expert_id=uid).order_by('-created_at').first()
        viewer_is_expert = (
            uid == gig.selected_freelancer_id
            or (
                gig.artisan_quotes.filter(expert_id=uid).exists()
                and uid != gig.client_id
            )
            or (gig.is_open_job and has_artisan_profile and uid != gig.client_id)
        )
        if my_quote and not viewer_is_client:
            viewer_quote = _serialize_quote(my_quote, include_expert=False)

        if viewer_is_client:
            if gig.is_open_job:
                pending_quotes = [
                    _serialize_quote(q, include_expert=True)
                    for q in gig.artisan_quotes.filter(status='pending').order_by('-created_at')
                ]
            else:
                pq = gig.artisan_quotes.filter(
                    expert_id=gig.selected_freelancer_id, status='pending'
                ).first()
                pending_quote = _serialize_quote_brief(pq)
        elif uid == gig.selected_freelancer_id and not gig.is_open_job:
            pending_quote = _serialize_quote_brief(
                my_quote if my_quote and my_quote.status == 'pending' else None
            )

        quote_window = hire_st in ('requested', 'quoted', 'awaiting_payment') and not accepted
        if quote_window:
            if gig.is_open_job:
                viewer_can_quote = (
                    uid != gig.client_id
                    and _expert_has_skill_for_gig(request.user, gig)
                    and not gig.artisan_quotes.filter(expert_id=uid, status='pending').exists()
                )
            elif uid == gig.selected_freelancer_id:
                viewer_can_quote = not gig.artisan_quotes.filter(
                    expert_id=uid, status='pending'
                ).exists()
        if viewer_is_client:
            viewer_role = 'client'
        elif viewer_is_expert:
            viewer_role = 'expert'
    return {
        'id': str(gig.id),
        'client_id': str(gig.client_id),
        'client_name': client_name,
        'client_avatar_url': client_avatar,
        'expert_id': str(gig.selected_freelancer_id or ''),
        'expert_name': expert_name,
        'category_id': str(gig.artisan_skill_id or ''),
        'required_skill_name': gig.artisan_skill.name if gig.artisan_skill_id else None,
        'title': gig.title,
        'description': gig.description,
        'status': hire_st,
        'is_open_job': bool(gig.is_open_job),
        'scheduled_date': gig.scheduled_date.isoformat() if gig.scheduled_date else None,
        'scheduled_time': gig.scheduled_time.strftime('%H:%M') if gig.scheduled_time else None,
        'location_state': gig.location_state or None,
        'location_city': gig.location_city or None,
        'location_area': gig.location_area or None,
        'location_address': gig.location_address or None,
        'estimated_budget': float(gig.budget) if gig.budget else 0,
        'agreed_price': agreed,
        'price': agreed or (float(gig.budget) if gig.budget else 0),
        'is_funded': gig.is_funded,
        'escrow_status': gig.escrow_status,
        'accepted_quote': _serialize_quote_brief(accepted),
        'pending_quote': pending_quote,
        'viewer_quote': viewer_quote,
        'pending_quotes': pending_quotes,
        'milestones': milestones,
        'next_milestone': _serialize_milestone(next_milestone) if next_milestone else None,
        'payment_summary': payment,
        'viewer_is_client': viewer_is_client,
        'viewer_is_expert': viewer_is_expert,
        'viewer_can_quote': viewer_can_quote,
        'viewer_role': viewer_role,
        'created_at': gig.created_at.isoformat(),
        'updated_at': gig.updated_at.isoformat(),
        'gig': GigSerializer(gig, context={'request': request}).data if request else None,
    }


def _serialize_transaction(tx):
    amount = Decimal(str(tx.amount))
    quote_amount = Decimal(str(tx.quote_amount)) if tx.quote_amount else amount
    if tx.platform_fee is not None:
        platform_fee = Decimal(str(tx.platform_fee))
    else:
        platform_fee = (quote_amount * PLATFORM_FEE_RATE).quantize(Decimal('0.01'))
    expert_amount = quote_amount
    status_map = {
        'pending': 'pending',
        'held': 'held',
        'released_to_freelancer': 'released',
        'refunded_to_client': 'refunded',
        'failed': 'failed',
    }
    return {
        'id': str(tx.id),
        'job_id': str(tx.gig_id),
        'client_id': str(tx.client_id),
        'expert_id': str(tx.freelancer_id),
        'amount': float(amount),
        'quote_amount': float(quote_amount),
        'platform_fee': float(platform_fee),
        'expert_amount': float(expert_amount),
        'paystack_reference': tx.flutterwave_tx_ref,
        'status': status_map.get(tx.status, tx.status),
        'created_at': tx.created_at.isoformat(),
        'type': 'legacy',
    }


def _serialize_pending_milestone_payout(escrow):
    return {
        'id': str(escrow.id),
        'milestone_id': str(escrow.milestone_id),
        'milestone_title': escrow.milestone.title,
        'job_id': str(escrow.gig_id),
        'job_title': escrow.gig.title,
        'client_id': str(escrow.client_id),
        'expert_id': str(escrow.expert_id),
        'amount': float(escrow.amount),
        'quote_amount': float(escrow.quote_amount),
        'platform_fee': float(escrow.platform_fee),
        'expert_amount': float(escrow.quote_amount),
        'paystack_reference': escrow.flutterwave_tx_ref,
        'status': 'held',
        'created_at': escrow.created_at.isoformat(),
        'type': 'milestone',
    }


def _hire_user_type(user):
    if user.is_staff or user.is_superuser:
        return 'admin'
    if ArtisanProfile.objects.filter(user=user, is_active=True).exists():
        return 'expert'
    return 'client'


def _user_jobs_qs(user, role=None):
    qs = Gig.objects.filter(is_direct_booking=True).select_related(
        'client', 'selected_freelancer', 'artisan_skill', 'currency', 'accepted_quote'
    ).prefetch_related('artisan_quotes__milestones', 'artisan_quotes__expert')
    if role == 'client':
        return qs.filter(client=user)
    if role == 'expert':
        return qs.filter(
            Q(selected_freelancer=user) | Q(artisan_quotes__expert=user, is_open_job=True)
        ).distinct()
    return qs.filter(
        Q(client=user) | Q(selected_freelancer=user) | Q(artisan_quotes__expert=user)
    ).distinct()


def _resolve_chat_other_user(gig, user, other_user_id=None):
    if other_user_id:
        try:
            other = User.objects.get(pk=other_user_id)
        except User.DoesNotExist:
            return None, Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)
        from network.api.gig_chat import assert_gig_chat_allowed
        err = assert_gig_chat_allowed(gig, user, other)
        if err:
            return None, Response({'error': err}, status=status.HTTP_403_FORBIDDEN)
        return other, None
    if gig.selected_freelancer_id:
        if user.id == gig.client_id:
            return gig.selected_freelancer, None
        return gig.client, None
    if user.id == gig.client_id:
        return None, Response({'error': 'other_user_id is required for open job chat.'},
                              status=status.HTTP_400_BAD_REQUEST)
    return gig.client, None


class HireJobMessagesView(APIView):
    """Per-job artisan chat (dedicated GigChatMessage, not social messaging)."""
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        gig, err = _get_hire_gig_for_user(pk, request.user)
        if err:
            return err
        other_user_id = request.query_params.get('other_user_id')
        other, other_err = _resolve_chat_other_user(gig, request.user, other_user_id)
        if other_err:
            return other_err
        if not other:
            return Response([])
        return Response(list_gig_chat_messages(gig, request.user, other))

    def post(self, request, pk):
        gig, err = _get_hire_gig_for_user(pk, request.user)
        if err:
            return err
        content = (request.data.get('content') or '').strip()
        if not content:
            return Response({'content': 'Message cannot be empty.'}, status=status.HTTP_400_BAD_REQUEST)
        other_user_id = request.data.get('other_user_id')
        other, other_err = _resolve_chat_other_user(gig, request.user, other_user_id)
        if other_err:
            return other_err
        if not other:
            return Response({'error': 'No chat participant specified.'}, status=status.HTTP_400_BAD_REQUEST)
        msg = create_gig_chat_message(gig, request.user, other, content)
        from network.api.gig_chat import _serialize_message
        return Response(_serialize_message(msg, gig, request.user), status=status.HTTP_201_CREATED)


class HireJobListView(APIView):
    """List direct-booking jobs for the current user (handy-pros dashboard)."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        role = request.query_params.get('role')
        qs = _user_jobs_qs(request.user, role).order_by('-created_at')[:100]
        return Response([_serialize_hire_job(g, request) for g in qs])


class HireJobDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        gig, err = _get_hire_gig_for_user(pk, request.user)
        if err:
            return err
        return Response(_serialize_hire_job(gig, request))


class HireJobStatusView(APIView):
    """Update job status — handy-pros lifecycle on Gig records."""
    permission_classes = [IsAuthenticated]

    def patch(self, request, pk):
        gig, err = _get_hire_gig_for_user(pk, request.user)
        if err:
            return err

        new_status = (request.data.get('status') or '').lower()
        allowed = {'requested', 'quoted', 'awaiting_payment', 'confirmed', 'in_progress', 'completed', 'cancelled'}
        if new_status not in allowed:
            return Response({'status': f'Must be one of: {", ".join(sorted(allowed))}'},
                            status=status.HTTP_400_BAD_REQUEST)

        user = request.user
        is_client = user.id == gig.client_id
        is_expert = user.id == gig.selected_freelancer_id
        current = _hire_status(gig)

        if new_status == 'cancelled':
            if not is_client:
                return Response({'error': 'Only the client can cancel.'}, status=status.HTTP_403_FORBIDDEN)
            if gig.status in ('completed', 'completed_pending_admin', 'cancelled'):
                return Response({'error': 'Cannot cancel this job.'}, status=status.HTTP_400_BAD_REQUEST)
            gig.status = 'cancelled'
            gig.save(update_fields=['status', 'updated_at'])
            GigApplication.objects.filter(gig=gig, status='pending').update(status='rejected')
            gig.artisan_quotes.filter(status='pending').update(status='superseded')
            return Response(_serialize_hire_job(gig, request))

        if new_status == 'in_progress':
            if not is_expert:
                return Response({'error': 'Only the expert can start the job.'}, status=status.HTTP_403_FORBIDDEN)
            milestones = _accepted_milestones(gig)
            has_funded = milestones.filter(status__in=('funded', 'in_progress', 'completed_pending_payout', 'paid_out')).exists()
            if not has_funded and not gig.is_funded:
                return Response({'error': 'Client must fund at least one milestone before work starts.'},
                                status=status.HTTP_400_BAD_REQUEST)
            if current not in ('confirmed', 'awaiting_payment') and not has_funded:
                return Response({'error': 'Fund a milestone before starting work.'},
                                status=status.HTTP_400_BAD_REQUEST)
            gig.status = 'in_progress'
            gig.save(update_fields=['status', 'updated_at'])
            first_funded = milestones.filter(status='funded').order_by('sort_order', 'id').first()
            if first_funded:
                first_funded.status = 'in_progress'
                first_funded.save(update_fields=['status', 'updated_at'])
            return Response(_serialize_hire_job(gig, request))

        if new_status == 'completed':
            if not is_expert:
                return Response({'error': 'Only the expert can mark milestones complete.'},
                                status=status.HTTP_403_FORBIDDEN)
            milestones = _accepted_milestones(gig)
            active = milestones.filter(status='in_progress').order_by('sort_order', 'id').first()
            if not active:
                active = milestones.filter(status='funded').order_by('sort_order', 'id').first()
            if active:
                active.status = 'completed_pending_payout'
                active.completed_at = timezone.now()
                active.save(update_fields=['status', 'completed_at', 'updated_at'])
                try:
                    from network.email_service import EmailService
                    EmailService.send_milestone_completion_admin_notification(gig, active)
                except Exception as e:
                    print(f'Milestone completion email failed for gig {gig.id}: {e}')
                return Response(_serialize_hire_job(gig, request))
            if milestones.exists() and _all_milestones_paid_out(milestones):
                gig.status = 'completed'
                gig.is_completed = True
                gig.completed_at = timezone.now()
                gig.escrow_status = 'released'
                gig.save(update_fields=[
                    'status', 'is_completed', 'completed_at', 'escrow_status', 'updated_at',
                ])
                expert = gig.selected_freelancer
                if expert:
                    sp, _ = ServiceProfile.objects.get_or_create(user=expert)
                    sp.completed_jobs_count = (sp.completed_jobs_count or 0) + 1
                    sp.save(update_fields=['completed_jobs_count'])
                return Response(_serialize_hire_job(gig, request))
            if gig.status != 'in_progress':
                return Response({'error': 'Job must be in progress to complete.'}, status=status.HTTP_400_BAD_REQUEST)
            gig.status = 'completed_pending_admin'
            gig.save(update_fields=['status', 'updated_at'])
            try:
                from network.email_service import EmailService
                EmailService.send_gig_completion_admin_notification(gig)
            except Exception as e:
                print(f'Artisan completion email failed for gig {gig.id}: {e}')
            return Response(_serialize_hire_job(gig, request))

        return Response({'error': 'Status transition not supported via this endpoint.'},
                        status=status.HTTP_400_BAD_REQUEST)


class HireTransactionListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = EscrowTransaction.objects.filter(
            Q(client=request.user) | Q(freelancer=request.user),
            gig__is_direct_booking=True,
        ).select_related('gig').order_by('-created_at')[:100]
        return Response([_serialize_transaction(tx) for tx in qs])


class HirePaystackInitializeView(APIView):
    """Pay for an artisan job from the client's SuqSphere wallet (Embedly VA → org escrow hub)."""
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):
        job_id = request.data.get('jobId') or request.data.get('job_id')
        quote_id = request.data.get('quoteId') or request.data.get('quote_id')
        milestone_id = request.data.get('milestoneId') or request.data.get('milestone_id')
        amount = request.data.get('amount')

        if not job_id:
            return Response({'error': 'jobId is required.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            gig = Gig.objects.select_for_update().get(
                pk=job_id, is_direct_booking=True, client=request.user
            )
        except Gig.DoesNotExist:
            return Response({'error': 'Job not found.'}, status=status.HTTP_404_NOT_FOUND)

        try:
            quote = _resolve_accepted_quote(gig, quote_id)
        except ArtisanQuote.DoesNotExist:
            return Response({'error': 'Accept an expert proposal before paying.'},
                            status=status.HTTP_400_BAD_REQUEST)

        milestone = None
        if milestone_id:
            try:
                milestone = quote.milestones.get(pk=milestone_id)
            except ArtisanQuoteMilestone.DoesNotExist:
                return Response({'error': 'Milestone not found.'}, status=status.HTTP_404_NOT_FOUND)
            if milestone.status != 'pending':
                return Response({'error': f'Milestone is already {milestone.status}.'},
                                status=status.HTTP_400_BAD_REQUEST)
            quote_amount, platform_fee, total_due = compute_payment_totals(milestone.amount)
        else:
            next_ms = quote.milestones.filter(status='pending').order_by('sort_order', 'id').first()
            if next_ms:
                milestone = next_ms
                quote_amount, platform_fee, total_due = compute_payment_totals(next_ms.amount)
            elif gig.is_funded:
                return Response({'error': 'All milestones are already funded.'},
                                status=status.HTTP_400_BAD_REQUEST)
            else:
                quote_amount, platform_fee, total_due = compute_payment_totals(quote.amount)

        if amount is not None:
            amount_dec = Decimal(str(amount)).quantize(Decimal('0.01'))
            if amount_dec != total_due:
                return Response({
                    'error': 'Payment amount must match milestone amount plus platform fee.',
                    'expected_total': float(total_due),
                    'quote_amount': float(quote_amount),
                    'platform_fee': float(platform_fee),
                    'milestone_id': str(milestone.id) if milestone else None,
                }, status=status.HTTP_400_BAD_REQUEST)
        else:
            amount_dec = total_due

        from_acct = _user_wallet_account(request.user)
        if len(from_acct) != 10:
            return Response({
                'error': 'Your SuqSphere wallet is not set up. Open Wallet and complete provisioning first.',
                'code': 'wallet_not_provisioned',
            }, status=status.HTTP_400_BAD_REQUEST)

        to_acct = _org_hub_account_digits()
        if len(to_acct) != 10:
            return Response({
                'error': 'Artisan wallet payments are not configured on the server.',
                'code': 'escrow_hub_unavailable',
            }, status=status.HTTP_503_SERVICE_UNAVAILABLE)

        if from_acct == to_acct:
            return Response({'error': 'Invalid wallet configuration.'}, status=status.HTTP_400_BAD_REQUEST)

        ws = wallet_status_for_user(request.user)
        available = _wallet_available_decimal(ws)
        if available is None:
            return Response({
                'error': 'Could not read your wallet balance. Open Wallet to refresh and try again.',
                'code': 'wallet_balance_unavailable',
            }, status=status.HTTP_503_SERVICE_UNAVAILABLE)

        available = available.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        if available < amount_dec:
            return Response({
                'error': 'Insufficient wallet balance for this job.',
                'code': 'insufficient_balance',
                'available_balance': float(available),
                'required_total': float(amount_dec),
            }, status=status.HTTP_400_BAD_REQUEST)

        amount_naira = _naira_int(amount_dec)
        if amount_naira < 1:
            return Response({'error': 'Invalid payment amount.'}, status=status.HTTP_400_BAD_REQUEST)

        reference = f'SQ-ART-{gig.id}-{uuid.uuid4().hex[:10]}'[:120]
        if milestone:
            reference = f'SQ-MS-{milestone.id}-{uuid.uuid4().hex[:8]}'[:120]

        try:
            _wallet_transfer(
                from_acct, to_acct, amount_naira, reference,
                f'Artisan escrow: {gig.title}'[:240],
            )
        except EmbedlyAPIError as e:
            code = e.status_code or 502
            if code < 400:
                code = 502
            return Response({'error': str(e), 'code': 'wallet_transfer_failed'}, status=code)

        if milestone:
            ArtisanMilestoneEscrow.objects.create(
                milestone=milestone,
                gig=gig,
                client=request.user,
                expert=gig.selected_freelancer,
                quote_amount=quote_amount,
                platform_fee=platform_fee,
                amount=amount_dec,
                flutterwave_tx_ref=reference,
                status='held',
            )
            milestone.status = 'funded'
            milestone.funded_at = timezone.now()
            milestone.save(update_fields=['status', 'funded_at', 'updated_at'])
            gig.is_funded = True
            gig.funded_at = timezone.now()
            gig.funded_amount = (gig.funded_amount or Decimal('0')) + amount_dec
            gig.escrow_amount = (gig.escrow_amount or Decimal('0')) + quote_amount
            gig.escrow_status = 'held'
            gig.agreed_price = quote.amount
            gig.save(update_fields=[
                'is_funded', 'funded_at', 'funded_amount', 'escrow_amount', 'agreed_price',
                'escrow_status', 'updated_at',
            ])
            WalletHistoryEvent.objects.create(
                user=request.user,
                direction=WalletHistoryEvent.Direction.DEBIT,
                amount=amount_dec,
                currency='NGN',
                source='artisan_wallet_pay',
                reference=reference,
                note=f'Milestone escrow: {milestone.title} — {gig.title}',
                metadata={'gig_id': gig.id, 'quote_id': quote.id, 'milestone_id': milestone.id},
            )
            expert = gig.selected_freelancer
            if expert:
                from network.notifications.service import NotificationService
                NotificationService.create(
                    recipient=expert,
                    sender=request.user,
                    notification_type='gig_application',
                    message=(
                        f'Client funded milestone "{milestone.title}" (₦{quote_amount:,.0f}) '
                        f'for {gig.title}. You can start work.'
                    ),
                    metadata={'gig_id': gig.id, 'milestone_id': milestone.id},
                )
            try:
                from network.email_service import EmailService
                EmailService.send_milestone_funded_notifications(gig, milestone, quote_amount, platform_fee)
            except Exception as e:
                print(f'Milestone funded email failed for gig {gig.id}: {e}')
            return Response({
                'success': True,
                'payment_method': 'wallet',
                'reference': reference,
                'quote_amount': float(quote_amount),
                'platform_fee': float(platform_fee),
                'total_due': float(amount_dec),
                'milestone': _serialize_milestone(milestone),
                'job': _serialize_hire_job(gig, request),
                'message': f'Payment for "{milestone.title}" held in escrow.',
            })

        tx, _ = EscrowTransaction.objects.update_or_create(
            gig=gig,
            defaults={
                'client': request.user,
                'freelancer': gig.selected_freelancer,
                'amount': amount_dec,
                'quote_amount': quote_amount,
                'platform_fee': platform_fee,
                'artisan_quote': quote,
                'currency': gig.currency,
                'flutterwave_tx_ref': reference,
                'status': 'held',
            },
        )

        gig.is_funded = True
        gig.funded_at = timezone.now()
        gig.funded_amount = amount_dec
        gig.escrow_amount = amount_dec
        gig.escrow_status = 'held'
        gig.escrow_transaction_ref = reference
        gig.flutterwave_payment_ref = reference
        gig.agreed_price = quote_amount
        gig.save(update_fields=[
            'is_funded', 'funded_at', 'funded_amount', 'escrow_amount', 'agreed_price',
            'escrow_status', 'escrow_transaction_ref', 'flutterwave_payment_ref', 'updated_at',
        ])

        WalletHistoryEvent.objects.create(
            user=request.user,
            direction=WalletHistoryEvent.Direction.DEBIT,
            amount=amount_dec,
            currency='NGN',
            source='artisan_wallet_pay',
            reference=reference,
            note=f'Artisan booking escrow: {gig.title}',
            metadata={'gig_id': gig.id, 'quote_id': quote.id},
        )

        return Response({
            'success': True,
            'payment_method': 'wallet',
            'reference': reference,
            'quote_amount': float(quote_amount),
            'platform_fee': float(platform_fee),
            'total_due': float(amount_dec),
            'transaction': _serialize_transaction(tx),
            'job': _serialize_hire_job(gig, request),
            'message': 'Payment successful. Funds held in escrow.',
        })


class HirePaystackVerifyView(APIView):
    """Wallet payments complete immediately; this endpoint returns status for a reference."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        reference = request.data.get('reference')
        if not reference:
            return Response({'error': 'reference is required.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            tx = EscrowTransaction.objects.select_related('gig').get(flutterwave_tx_ref=reference)
        except EscrowTransaction.DoesNotExist:
            return Response({'error': 'Transaction not found.'}, status=status.HTTP_404_NOT_FOUND)

        if tx.client_id != request.user.id:
            return Response({'error': 'Not authorized.'}, status=status.HTTP_403_FORBIDDEN)

        gig = tx.gig
        if tx.status == 'held' and gig.is_funded:
            return Response({
                'success': True,
                'payment_method': 'wallet',
                'transaction': _serialize_transaction(tx),
                'job': _serialize_hire_job(gig, request),
                'message': 'Payment held in escrow',
            })

        return Response({'error': 'Payment not completed.', 'status': tx.status},
                        status=status.HTTP_400_BAD_REQUEST)


class HirePaystackReleaseView(APIView):
    """Release escrow to expert wallet, or refund client wallet."""
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):
        job_id = request.data.get('jobId') or request.data.get('job_id')
        action = (request.data.get('action') or 'release').lower()

        if not job_id:
            return Response({'error': 'jobId is required.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            gig = Gig.objects.select_for_update().get(pk=job_id, is_direct_booking=True)
            tx = EscrowTransaction.objects.select_for_update().get(gig=gig, status='held')
        except (Gig.DoesNotExist, EscrowTransaction.DoesNotExist):
            return Response({'error': 'Held transaction not found.'}, status=status.HTTP_404_NOT_FOUND)

        user = request.user
        is_admin = user.is_staff or user.is_superuser
        if not is_admin:
            return Response({'error': 'Only platform admin can release or refund escrow payments.'},
                            status=status.HTTP_403_FORBIDDEN)

        hub = _org_hub_account_digits()
        if len(hub) != 10:
            return Response({'error': 'Escrow hub wallet is not configured.'},
                            status=status.HTTP_503_SERVICE_UNAVAILABLE)

        if action == 'release':
            expert = gig.selected_freelancer
            expert_acct = _user_wallet_account(expert) if expert else ''
            if len(expert_acct) != 10:
                return Response({
                    'error': 'Expert has no SuqSphere wallet. They must set up Wallet before you can release payment.',
                    'code': 'expert_wallet_missing',
                }, status=status.HTTP_400_BAD_REQUEST)

            payout = tx.quote_amount or (tx.amount - (tx.platform_fee or Decimal('0')))
            payout = Decimal(str(payout)).quantize(Decimal('0.01'))
            payout_naira = _naira_int(payout)
            if payout_naira < 1:
                return Response({'error': 'Invalid payout amount.'}, status=status.HTTP_400_BAD_REQUEST)

            release_ref = f'SQ-ART-R-{gig.id}-{uuid.uuid4().hex[:8]}'[:120]
            try:
                _wallet_transfer(
                    hub, expert_acct, payout_naira, release_ref,
                    f'Artisan payout: {gig.title}'[:240],
                )
            except EmbedlyAPIError as e:
                code = e.status_code or 502
                if code < 400:
                    code = 502
                return Response({'error': str(e), 'code': 'wallet_release_failed'}, status=code)

            tx.status = 'released_to_freelancer'
            tx.released_at = timezone.now()
            tx.release_reason = request.data.get('reason', 'Client released payment')
            tx.save(update_fields=['status', 'released_at', 'release_reason', 'updated_at'])
            gig.escrow_status = 'released'
            gig.status = 'completed'
            gig.is_completed = True
            gig.completed_at = timezone.now()
            gig.save(update_fields=['escrow_status', 'status', 'is_completed', 'completed_at', 'updated_at'])
            sp, _ = ServiceProfile.objects.get_or_create(user=expert)
            sp.completed_jobs_count = (sp.completed_jobs_count or 0) + 1
            sp.save(update_fields=['completed_jobs_count'])

            WalletHistoryEvent.objects.create(
                user=expert,
                direction=WalletHistoryEvent.Direction.CREDIT,
                amount=payout,
                currency='NGN',
                source='artisan_wallet_release',
                reference=release_ref,
                note=f'Artisan job payout: {gig.title}',
                metadata={'gig_id': gig.id, 'escrow_ref': tx.flutterwave_tx_ref},
            )

            return Response({
                'success': True,
                'payment_method': 'wallet',
                'transaction': _serialize_transaction(tx),
                'job': _serialize_hire_job(gig, request),
            })

        if action == 'refund':
            client_acct = _user_wallet_account(gig.client)
            if len(client_acct) != 10:
                return Response({
                    'error': 'Client wallet not available for refund.',
                    'code': 'client_wallet_missing',
                }, status=status.HTTP_400_BAD_REQUEST)

            refund_amount = Decimal(str(tx.amount)).quantize(Decimal('0.01'))
            refund_naira = _naira_int(refund_amount)
            refund_ref = f'SQ-ART-F-{gig.id}-{uuid.uuid4().hex[:8]}'[:120]
            try:
                _wallet_transfer(
                    hub, client_acct, refund_naira, refund_ref,
                    f'Artisan refund: {gig.title}'[:240],
                )
            except EmbedlyAPIError as e:
                code = e.status_code or 502
                if code < 400:
                    code = 502
                return Response({'error': str(e), 'code': 'wallet_refund_failed'}, status=code)

            tx.status = 'refunded_to_client'
            tx.refunded_at = timezone.now()
            tx.save(update_fields=['status', 'refunded_at', 'updated_at'])
            gig.escrow_status = 'refunded'
            gig.status = 'cancelled'
            gig.save(update_fields=['escrow_status', 'status', 'updated_at'])

            WalletHistoryEvent.objects.create(
                user=gig.client,
                direction=WalletHistoryEvent.Direction.CREDIT,
                amount=refund_amount,
                currency='NGN',
                source='artisan_wallet_refund',
                reference=refund_ref,
                note=f'Artisan booking refund: {gig.title}',
                metadata={'gig_id': gig.id, 'escrow_ref': tx.flutterwave_tx_ref},
            )

            return Response({
                'success': True,
                'payment_method': 'wallet',
                'transaction': _serialize_transaction(tx),
                'job': _serialize_hire_job(gig, request),
            })

        return Response({'error': "action must be 'release' or 'refund'."}, status=status.HTTP_400_BAD_REQUEST)


class HireMilestoneCompleteView(APIView):
    """Expert marks a funded milestone as complete — notifies admin for payout."""
    permission_classes = [IsAuthenticated]

    def patch(self, request, pk, milestone_id):
        gig, err = _get_hire_gig_for_user(pk, request.user)
        if err:
            return err
        if request.user.id != gig.selected_freelancer_id:
            return Response({'error': 'Only the assigned expert can complete milestones.'},
                            status=status.HTTP_403_FORBIDDEN)
        try:
            milestone = _accepted_milestones(gig).get(pk=milestone_id)
        except ArtisanQuoteMilestone.DoesNotExist:
            return Response({'error': 'Milestone not found.'}, status=status.HTTP_404_NOT_FOUND)
        if milestone.status not in ('funded', 'in_progress'):
            return Response({'error': f'Cannot complete milestone in status {milestone.status}.'},
                            status=status.HTTP_400_BAD_REQUEST)
        milestone.status = 'completed_pending_payout'
        milestone.completed_at = timezone.now()
        milestone.save(update_fields=['status', 'completed_at', 'updated_at'])
        if gig.status == 'open':
            gig.status = 'in_progress'
            gig.save(update_fields=['status', 'updated_at'])
        try:
            from network.email_service import EmailService
            EmailService.send_milestone_completion_admin_notification(gig, milestone)
        except Exception as e:
            print(f'Milestone completion email failed: {e}')
        return Response({
            'milestone': _serialize_milestone(milestone),
            'job': _serialize_hire_job(gig, request),
        })


class HireMilestoneReleaseView(APIView):
    """Admin releases escrow for a completed milestone to the expert wallet."""
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):
        milestone_id = request.data.get('milestoneId') or request.data.get('milestone_id')
        if not milestone_id:
            return Response({'error': 'milestoneId is required.'}, status=status.HTTP_400_BAD_REQUEST)

        user = request.user
        if not (user.is_staff or user.is_superuser):
            return Response({'error': 'Only platform admin can release milestone payments.'},
                            status=status.HTTP_403_FORBIDDEN)

        try:
            milestone = ArtisanQuoteMilestone.objects.select_for_update().select_related(
                'quote__gig', 'quote__expert'
            ).get(pk=milestone_id)
            escrow = ArtisanMilestoneEscrow.objects.select_for_update().get(
                milestone=milestone, status='held'
            )
        except (ArtisanQuoteMilestone.DoesNotExist, ArtisanMilestoneEscrow.DoesNotExist):
            return Response({'error': 'Held milestone escrow not found.'}, status=status.HTTP_404_NOT_FOUND)

        if milestone.status != 'completed_pending_payout':
            return Response({'error': 'Milestone must be marked complete before release.'},
                            status=status.HTTP_400_BAD_REQUEST)

        gig = milestone.quote.gig
        expert = gig.selected_freelancer or milestone.quote.expert
        hub = _org_hub_account_digits()
        if len(hub) != 10:
            return Response({'error': 'Escrow hub wallet is not configured.'},
                            status=status.HTTP_503_SERVICE_UNAVAILABLE)

        expert_acct = _user_wallet_account(expert) if expert else ''
        if len(expert_acct) != 10:
            return Response({
                'error': 'Expert has no SuqSphere wallet set up.',
                'code': 'expert_wallet_missing',
            }, status=status.HTTP_400_BAD_REQUEST)

        payout = Decimal(str(escrow.quote_amount)).quantize(Decimal('0.01'))
        payout_naira = _naira_int(payout)
        release_ref = f'SQ-MS-R-{milestone.id}-{uuid.uuid4().hex[:8]}'[:120]
        try:
            _wallet_transfer(
                hub, expert_acct, payout_naira, release_ref,
                f'Milestone payout: {milestone.title}'[:240],
            )
        except EmbedlyAPIError as e:
            code = e.status_code or 502
            if code < 400:
                code = 502
            return Response({'error': str(e), 'code': 'wallet_release_failed'}, status=code)

        escrow.status = 'released_to_freelancer'
        escrow.released_at = timezone.now()
        escrow.save(update_fields=['status', 'released_at', 'updated_at'])
        milestone.status = 'paid_out'
        milestone.paid_out_at = timezone.now()
        milestone.save(update_fields=['status', 'paid_out_at', 'updated_at'])

        all_ms = _accepted_milestones(gig)
        if all_ms.exists() and all_ms.filter(status='paid_out').count() == all_ms.count():
            gig.status = 'in_progress'
            gig.save(update_fields=['status', 'updated_at'])
        elif _client_should_fund_next_milestone(all_ms):
            gig.status = 'open'
            gig.save(update_fields=['status', 'updated_at'])

        WalletHistoryEvent.objects.create(
            user=expert,
            direction=WalletHistoryEvent.Direction.CREDIT,
            amount=payout,
            currency='NGN',
            source='artisan_wallet_release',
            reference=release_ref,
            note=f'Milestone payout: {milestone.title} — {gig.title}',
            metadata={'gig_id': gig.id, 'milestone_id': milestone.id},
        )

        return Response({
            'success': True,
            'milestone': _serialize_milestone(milestone),
            'job': _serialize_hire_job(gig, request),
        })


class HireOpenJobListView(APIView):
    """Browse open jobs posted by clients (for experts to propose)."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = Gig.objects.filter(
            is_direct_booking=True, is_open_job=True, status='open',
            selected_freelancer__isnull=True,
        ).select_related('client', 'artisan_skill')
        skill_id = request.query_params.get('skill_id')
        if skill_id:
            qs = qs.filter(artisan_skill_id=skill_id)
        qs = qs.order_by('-created_at')[:50]
        return Response([_serialize_hire_job(g, request) for g in qs])


class HireReviewCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        data = {
            'reviewed_user': request.data.get('expert_id') or request.data.get('reviewed_user'),
            'rating': request.data.get('rating'),
            'comment': request.data.get('comment', ''),
            'gig': request.data.get('job_id') or request.data.get('gig'),
        }
        serializer = ServiceReviewCreateSerializer(data=data, context={'request': request})
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        review = serializer.save()
        return Response(ServiceReviewSerializer(review, context={'request': request}).data,
                        status=status.HTTP_201_CREATED)


class HireMeView(APIView):
    """Current user profile in handy-pros shape (client / expert / admin)."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        artisan = ArtisanProfile.objects.filter(user=user).first()
        service = getattr(user, 'service_profile', None)
        try:
            service = user.service_profile
        except ServiceProfile.DoesNotExist:
            service = None

        user_type = 'admin' if (user.is_staff or user.is_superuser) else (
            'expert' if artisan and artisan.is_active else 'client'
        )
        full_name = user.get_full_name() or user.username
        avatar = None
        if user.profile_pics:
            avatar = request.build_absolute_uri(user.profile_pics.url)

        profile = {
            'id': str(user.id),
            'user_type': user_type,
            'full_name': full_name,
            'phone': artisan.phone if artisan else '',
            'email': user.email,
            'avatar_url': avatar,
            'state': artisan.state if artisan else getattr(user, 'state', '') or '',
            'city': artisan.city if artisan else getattr(user, 'city', '') or '',
            'country': (
                artisan.country if artisan else getattr(user, 'country', '') or ''
            ),
            'area': '',
        }
        expert_profile = None
        if artisan and artisan.is_active:
            primary_skill = artisan.skills.first()
            expert_profile = {
                'id': str(user.id),
                'category_id': str(primary_skill.id) if primary_skill else None,
                'bio': (artisan.skills_description or '').strip(),
                'years_experience': 0,
                'hourly_rate': float(service.hourly_rate) if service and service.hourly_rate else None,
                'availability': service.availability if service else 'available',
                'is_verified': bool(user.verified),
                'is_top_rated': False,
                'avg_rating': 0,
                'review_count': user.service_reviews.count(),
                'completed_jobs': service.completed_jobs_count if service else 0,
            }
            from django.db.models import Avg
            agg = user.service_reviews.aggregate(avg=Avg('rating'))
            if agg['avg']:
                expert_profile['avg_rating'] = round(float(agg['avg']), 2)
                expert_profile['is_top_rated'] = expert_profile['avg_rating'] >= 4.5

        return Response({'profile': profile, 'expert_profile': expert_profile})


class HireExpertProfileUpdateView(APIView):
    """Update artisan + service profile (handy-pros expert onboarding/editor)."""
    permission_classes = [IsAuthenticated]

    def put(self, request):
        user = request.user
        artisan, _ = ArtisanProfile.objects.get_or_create(user=user, defaults={'is_active': True})
        service, _ = ServiceProfile.objects.get_or_create(user=user)

        for field, attr in [('state', 'state'), ('city', 'city'), ('phone', 'phone')]:
            val = request.data.get(field)
            if val is not None:
                setattr(artisan, attr, val)
        if request.data.get('email'):
            artisan.email = request.data['email']
        if request.data.get('skills_description') is not None:
            artisan.skills_description = request.data['skills_description']
        if request.data.get('is_active') is not None:
            artisan.is_active = bool(request.data['is_active'])
        from network.api.geo_utils import save_profile_coords
        if 'latitude' in request.data and 'longitude' in request.data:
            save_profile_coords(artisan, request.data.get('latitude'), request.data.get('longitude'))
        skill_ids = request.data.get('skill_ids') or request.data.get('category_id')
        if skill_ids:
            if not isinstance(skill_ids, list):
                skill_ids = [skill_ids]
            artisan.skills.set(skill_ids)
        artisan.save()

        if request.data.get('bio') is not None:
            service.bio = request.data['bio']
        if request.data.get('hourly_rate') is not None:
            service.hourly_rate = request.data['hourly_rate']
        if request.data.get('years_experience') is not None:
            pass  # stored on service profile completed_jobs as proxy if needed
        if request.data.get('availability') in ('available', 'busy', 'unavailable'):
            service.availability = request.data['availability']
        service.save()

        if request.data.get('full_name'):
            parts = str(request.data['full_name']).strip().split(' ', 1)
            user.first_name = parts[0]
            user.last_name = parts[1] if len(parts) > 1 else ''
            user.save(update_fields=['first_name', 'last_name'])

        me = HireMeView()
        return me.get(request)


class HireAdminOverviewView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not (request.user.is_staff or request.user.is_superuser):
            return Response({'error': 'Admin only.'}, status=status.HTTP_403_FORBIDDEN)
        txs = EscrowTransaction.objects.filter(gig__is_direct_booking=True).select_related(
            'gig', 'client', 'freelancer'
        ).order_by('-created_at')[:200]
        pending_milestone_payouts = ArtisanMilestoneEscrow.objects.filter(
            status='held',
            milestone__status='completed_pending_payout',
            gig__is_direct_booking=True,
        ).select_related('milestone', 'gig', 'client', 'expert').order_by('-created_at')[:200]
        jobs = Gig.objects.filter(is_direct_booking=True).order_by('-created_at')[:100]
        user_ids = set()
        for t in txs:
            user_ids.add(t.client_id)
            user_ids.add(t.freelancer_id)
        for escrow in pending_milestone_payouts:
            user_ids.add(escrow.client_id)
            user_ids.add(escrow.expert_id)
        for g in jobs:
            user_ids.add(g.client_id)
            if g.selected_freelancer_id:
                user_ids.add(g.selected_freelancer_id)
        users = User.objects.filter(id__in=user_ids).order_by('-date_joined')[:200]
        return Response({
            'transactions': [_serialize_transaction(t) for t in txs],
            'pending_milestone_payouts': [
                _serialize_pending_milestone_payout(e) for e in pending_milestone_payouts
            ],
            'jobs': [_serialize_hire_job(g, request) for g in jobs],
            'users': [
                {
                    'id': str(u.id),
                    'full_name': u.get_full_name() or u.username,
                    'email': u.email,
                    'user_type': _hire_user_type(u),
                }
                for u in users
            ],
        })
