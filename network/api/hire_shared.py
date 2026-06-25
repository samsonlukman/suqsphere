"""Shared helpers for SuqSphere artisan hire layer."""
from decimal import Decimal

from django.db.models import Q
from rest_framework import status
from rest_framework.response import Response

from network.models import ArtisanProfile, ArtisanQuote, ArtisanQuoteMilestone, Gig

PLATFORM_FEE_RATE = Decimal('0.05')


def compute_payment_totals(quote_amount):
    quote = Decimal(str(quote_amount)).quantize(Decimal('0.01'))
    fee = (quote * PLATFORM_FEE_RATE).quantize(Decimal('0.01'))
    total = quote + fee
    return quote, fee, total


def _serialize_milestone(milestone):
    quote_amount = Decimal(str(milestone.amount))
    _, platform_fee, total = compute_payment_totals(quote_amount)
    escrow = getattr(milestone, 'escrow_payment', None)
    return {
        'id': str(milestone.id),
        'title': milestone.title,
        'description': milestone.description,
        'amount': float(quote_amount),
        'platform_fee': float(platform_fee),
        'total_with_fee': float(total),
        'sort_order': milestone.sort_order,
        'status': milestone.status,
        'completed_at': milestone.completed_at.isoformat() if milestone.completed_at else None,
        'funded_at': milestone.funded_at.isoformat() if milestone.funded_at else None,
        'paid_out_at': milestone.paid_out_at.isoformat() if milestone.paid_out_at else None,
        'escrow_status': escrow.status if escrow else None,
    }


def _serialize_quote(quote, include_expert=False):
    quote_amount = Decimal(str(quote.amount))
    _, platform_fee, total = compute_payment_totals(quote_amount)
    milestones = list(quote.milestones.order_by('sort_order', 'id'))
    expert = quote.expert
    data = {
        'id': str(quote.id),
        'gig_id': str(quote.gig_id),
        'expert_id': str(quote.expert_id),
        'quote_type': quote.quote_type,
        'amount': float(quote_amount),
        'platform_fee': float(platform_fee),
        'total_with_fee': float(total),
        'message': quote.message,
        'status': quote.status,
        'parent_quote_id': str(quote.parent_quote_id) if quote.parent_quote_id else None,
        'expires_at': quote.expires_at.isoformat() if quote.expires_at else None,
        'accepted_at': quote.accepted_at.isoformat() if quote.accepted_at else None,
        'created_at': quote.created_at.isoformat(),
        'milestones': [_serialize_milestone(m) for m in milestones],
    }
    if include_expert and expert:
        data['expert_name'] = expert.get_full_name() or expert.username
        data['expert_username'] = expert.username
    return data


def _expert_has_skill_for_gig(user, gig):
    if not gig.artisan_skill_id:
        return ArtisanProfile.objects.filter(user=user, is_active=True).exists()
    return ArtisanProfile.objects.filter(
        user=user, is_active=True, skills=gig.artisan_skill_id
    ).exists()


def _user_can_access_hire_gig(gig, user):
    if user.id == gig.client_id:
        return True
    if gig.selected_freelancer_id and user.id == gig.selected_freelancer_id:
        return True
    if gig.artisan_quotes.filter(expert_id=user.id).exists():
        return True
    # Open jobs are visible to any logged-in user (proposals/chat remain gated elsewhere).
    if gig.is_open_job:
        return True
    return False


def _user_can_quote_on_gig(gig, user):
    if gig.status in ('cancelled', 'completed', 'completed_pending_admin'):
        return False
    if gig.is_funded and not gig.accepted_quote_id:
        return False
    if gig.is_open_job:
        return user.id != gig.client_id and _expert_has_skill_for_gig(user, gig)
    return gig.selected_freelancer_id == user.id


def _get_hire_gig_for_user(gig_id, user):
    try:
        gig = Gig.objects.select_related(
            'client', 'selected_freelancer', 'accepted_quote', 'artisan_skill'
        ).prefetch_related(
            'artisan_quotes__milestones',
            'artisan_quotes__expert',
        ).get(pk=gig_id, is_direct_booking=True)
    except Gig.DoesNotExist:
        return None, Response({'error': 'Job not found'}, status=status.HTTP_404_NOT_FOUND)
    if not _user_can_access_hire_gig(gig, user):
        return None, Response({'error': 'Not authorized'}, status=status.HTTP_403_FORBIDDEN)
    return gig, None


def _parse_milestones_payload(data):
    """Return list of {title, amount, description, sort_order} or error Response."""
    raw = data.get('milestones')
    if not raw:
        amount = data.get('amount')
        if amount is None:
            return None, Response(
                {'milestones': 'Provide milestones[] or a single amount.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            amt = Decimal(str(amount))
        except Exception:
            return None, Response({'amount': 'Valid amount is required.'}, status=status.HTTP_400_BAD_REQUEST)
        if amt < Decimal('100'):
            return None, Response({'amount': 'Minimum quote amount is ₦100.'}, status=status.HTTP_400_BAD_REQUEST)
        return [{'title': 'Full job', 'amount': amt, 'description': '', 'sort_order': 0}], None

    if not isinstance(raw, list) or len(raw) < 1:
        return None, Response({'milestones': 'At least one milestone is required.'},
                              status=status.HTTP_400_BAD_REQUEST)

    parsed = []
    total = Decimal('0')
    for idx, item in enumerate(raw):
        if not isinstance(item, dict):
            return None, Response({'milestones': 'Each milestone must be an object.'},
                                  status=status.HTTP_400_BAD_REQUEST)
        title = (item.get('title') or '').strip()
        if not title:
            return None, Response({'milestones': f'Milestone {idx + 1} needs a title.'},
                                  status=status.HTTP_400_BAD_REQUEST)
        try:
            amt = Decimal(str(item.get('amount')))
        except Exception:
            return None, Response({'milestones': f'Milestone {idx + 1} needs a valid amount.'},
                                  status=status.HTTP_400_BAD_REQUEST)
        if amt < Decimal('100'):
            return None, Response({'milestones': f'Milestone {idx + 1} minimum is ₦100.'},
                                  status=status.HTTP_400_BAD_REQUEST)
        total += amt
        parsed.append({
            'title': title[:200],
            'description': (item.get('description') or '').strip()[:2000],
            'amount': amt,
            'sort_order': int(item.get('sort_order', idx)),
        })

    if total < Decimal('100'):
        return None, Response({'milestones': 'Total quote must be at least ₦100.'},
                              status=status.HTTP_400_BAD_REQUEST)
    return parsed, None


def _create_quote_milestones(quote, milestones_data):
    total = Decimal('0')
    for item in milestones_data:
        ArtisanQuoteMilestone.objects.create(
            quote=quote,
            title=item['title'],
            description=item.get('description', ''),
            amount=item['amount'],
            sort_order=item.get('sort_order', 0),
        )
        total += item['amount']
    quote.amount = total
    quote.save(update_fields=['amount', 'updated_at'])
    return total
