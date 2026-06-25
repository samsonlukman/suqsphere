"""Artisan quote API — expert proposes price with milestones, client accepts."""
from datetime import timedelta

from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from network.models import ArtisanQuote, Gig
from network.notifications.service import NotificationService

from network.api.hire_shared import (
    _create_quote_milestones,
    _get_hire_gig_for_user,
    _parse_milestones_payload,
    _serialize_quote,
    _user_can_quote_on_gig,
)
from network.api.hire_views import _serialize_hire_job


def _expire_stale_quotes(gig):
    now = timezone.now()
    gig.artisan_quotes.filter(status='pending', expires_at__lt=now).update(status='expired')


class HireJobQuotesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        gig, err = _get_hire_gig_for_user(pk, request.user)
        if err:
            return err
        _expire_stale_quotes(gig)
        include_expert = request.user.id == gig.client_id or gig.is_open_job
        quotes = gig.artisan_quotes.select_related('expert').prefetch_related('milestones').order_by('-created_at')
        return Response([_serialize_quote(q, include_expert=include_expert) for q in quotes])

    def post(self, request, pk):
        """Expert sends a proposal with milestones."""
        gig, err = _get_hire_gig_for_user(pk, request.user)
        if err:
            return err

        if not _user_can_quote_on_gig(gig, request.user):
            return Response({'error': 'You cannot send a proposal on this job.'},
                            status=status.HTTP_403_FORBIDDEN)

        if gig.accepted_quote_id and gig.accepted_quote.status == 'accepted':
            return Response({'error': 'A proposal has already been accepted.'},
                            status=status.HTTP_400_BAD_REQUEST)

        quote_type = request.data.get('quote_type', 'job')
        if quote_type not in ('job', 'inspection'):
            return Response({'quote_type': 'Must be job or inspection.'},
                            status=status.HTTP_400_BAD_REQUEST)

        milestones_data, parse_err = _parse_milestones_payload(request.data)
        if parse_err:
            return parse_err

        message = (request.data.get('message') or '').strip()

        # Supersede this expert's prior pending quotes on the same job
        gig.artisan_quotes.filter(expert=request.user, status='pending').update(status='superseded')

        quote = ArtisanQuote.objects.create(
            gig=gig,
            expert=request.user,
            quote_type=quote_type,
            amount=0,
            message=message,
            status='pending',
            expires_at=timezone.now() + timedelta(days=7),
        )
        _create_quote_milestones(quote, milestones_data)

        NotificationService.create(
            recipient=gig.client,
            sender=request.user,
            notification_type='gig_application',
            message=f"{request.user.username} sent a proposal of ₦{quote.amount:,.0f} for: {gig.title}",
            metadata={'gig_id': gig.id, 'quote_id': quote.id},
        )

        return Response(_serialize_quote(quote, include_expert=True), status=status.HTTP_201_CREATED)


class HireJobQuoteActionView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk, quote_id):
        action = (request.data.get('action') or '').lower()
        if action not in ('accept', 'reject'):
            return Response({'action': "Must be 'accept' or 'reject'."}, status=status.HTTP_400_BAD_REQUEST)

        gig, err = _get_hire_gig_for_user(pk, request.user)
        if err:
            return err

        if request.user.id != gig.client_id:
            return Response({'error': 'Only the client can accept or reject proposals.'},
                            status=status.HTTP_403_FORBIDDEN)

        _expire_stale_quotes(gig)

        try:
            quote = gig.artisan_quotes.select_related('expert').prefetch_related('milestones').get(pk=quote_id)
        except ArtisanQuote.DoesNotExist:
            return Response({'error': 'Proposal not found.'}, status=status.HTTP_404_NOT_FOUND)

        if quote.status != 'pending':
            return Response({'error': f'Proposal is {quote.status}, not pending.'},
                            status=status.HTTP_400_BAD_REQUEST)

        if action == 'reject':
            quote.status = 'rejected'
            quote.save(update_fields=['status', 'updated_at'])
            NotificationService.create(
                recipient=quote.expert,
                sender=request.user,
                notification_type='gig_application',
                message=f"{request.user.username} declined your proposal for: {gig.title}",
                metadata={'gig_id': gig.id, 'quote_id': quote.id},
            )
            return Response({'quote': _serialize_quote(quote, include_expert=True),
                             'job': _serialize_hire_job(gig, request)})

        gig.artisan_quotes.filter(status='pending').exclude(pk=quote.pk).update(status='superseded')
        quote.status = 'accepted'
        quote.accepted_at = timezone.now()
        quote.save(update_fields=['status', 'accepted_at', 'updated_at'])
        gig.accepted_quote = quote
        gig.agreed_price = quote.amount
        gig.selected_freelancer = quote.expert
        gig.save(update_fields=['accepted_quote', 'agreed_price', 'selected_freelancer', 'updated_at'])

        NotificationService.create(
            recipient=quote.expert,
            sender=request.user,
            notification_type='gig_application',
            message=f"{request.user.username} accepted your proposal of ₦{quote.amount:,.0f}",
            metadata={'gig_id': gig.id, 'quote_id': quote.id},
        )

        return Response({
            'quote': _serialize_quote(quote, include_expert=True),
            'job': _serialize_hire_job(gig, request),
            'message': 'Proposal accepted. Fund the first milestone from your wallet to begin.',
        })
