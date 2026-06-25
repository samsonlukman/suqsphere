"""SuqSphere Hire APIs: expert directory and direct expert booking."""
from datetime import datetime, timedelta, time as time_type
from decimal import Decimal

from django.db.models import Q, Avg, Count
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from network.models import (
    ArtisanProfile,
    ArtisanSkill,
    Currency,
    Gig,
    GigApplication,
    User,
)
from network.api.serializers import (
    ExpertListSerializer,
    GigDirectBookSerializer,
    GigOpenJobSerializer,
    GigSerializer,
    ArtisanProfileSerializer,
)
from network.api.services_views import PLATFORM_POLICY_WARNING
from network.models import PlatformPolicyAcceptance
from network.notifications.service import NotificationService
from network.api.geo_utils import (
    distance_to_expert_km,
    parse_coords,
)


class ExpertListView(APIView):
    """Browse vocational experts (SuqSphere Hire directory)."""
    permission_classes = [AllowAny]

    def get(self, request):
        qs = (
            ArtisanProfile.objects.filter(is_active=True)
            .select_related('user')
            .prefetch_related('skills', 'work_photos')
        )

        skill_id = request.query_params.get('skill')
        state = request.query_params.get('state', '').strip()
        city = request.query_params.get('city', '').strip()
        search = request.query_params.get('search', '').strip()
        verified = request.query_params.get('verified', '').lower() in ('1', 'true', 'yes')
        available = request.query_params.get('available', '').lower() in ('1', 'true', 'yes')
        min_rate = request.query_params.get('min_rate')
        max_rate = request.query_params.get('max_rate')
        sort = request.query_params.get('sort', 'rating')
        user_id = request.query_params.get('user_id')
        user_coords = parse_coords(
            request.query_params.get('lat'),
            request.query_params.get('lng'),
        )
        radius_km_raw = request.query_params.get('radius_km')
        radius_km = None
        if radius_km_raw:
            try:
                radius_km = float(radius_km_raw)
            except ValueError:
                pass

        if user_id:
            qs = qs.filter(user_id=user_id)

        if skill_id:
            qs = qs.filter(skills__id=skill_id)
        if state and state.lower() != 'all':
            qs = qs.filter(state__iexact=state)
        if city:
            qs = qs.filter(city__icontains=city)
        if verified:
            qs = qs.filter(user__verified=True)
        if search:
            qs = qs.filter(
                Q(user__username__icontains=search)
                | Q(user__first_name__icontains=search)
                | Q(user__last_name__icontains=search)
                | Q(skills_description__icontains=search)
                | Q(skills__name__icontains=search)
            )
        if available:
            qs = qs.filter(user__service_profile__availability='available')
        if min_rate:
            try:
                qs = qs.filter(user__service_profile__hourly_rate__gte=float(min_rate))
            except ValueError:
                pass
        if max_rate:
            try:
                qs = qs.filter(user__service_profile__hourly_rate__lte=float(max_rate))
            except ValueError:
                pass

        qs = qs.annotate(
            _avg_rating=Avg('user__service_reviews__rating'),
            _review_count=Count('user__service_reviews', distinct=True),
        ).distinct()

        if sort == 'distance' and user_coords:
            profiles = list(qs)
            user_lat, user_lng = user_coords
            scored = []
            for profile in profiles:
                dist = distance_to_expert_km(user_lat, user_lng, profile)
                if dist is None:
                    continue
                if radius_km is not None and dist > radius_km:
                    continue
                scored.append((profile, dist))
            scored.sort(key=lambda item: item[1])
            profiles = [p for p, _ in scored[:100]]
            distance_map = {p.id: d for p, d in scored[:100]}
            serializer = ExpertListSerializer(
                profiles,
                many=True,
                context={'request': request, 'distance_map': distance_map},
            )
            return Response(serializer.data)

        if sort == 'reviews':
            qs = qs.order_by('-_review_count', '-_avg_rating')
        elif sort == 'experience':
            qs = qs.order_by('-user__service_profile__completed_jobs_count', '-_avg_rating')
        elif sort == 'price_low':
            qs = qs.order_by('user__service_profile__hourly_rate')
        elif sort == 'price_high':
            qs = qs.order_by('-user__service_profile__hourly_rate')
        elif sort == 'jobs':
            qs = qs.order_by('-user__service_profile__completed_jobs_count')
        else:
            qs = qs.order_by('-_avg_rating', '-_review_count')

        qs = qs[:100]
        distance_map = {}
        if user_coords:
            user_lat, user_lng = user_coords
            for profile in qs:
                dist = distance_to_expert_km(user_lat, user_lng, profile)
                if dist is not None:
                    distance_map[profile.id] = dist
        serializer = ExpertListSerializer(
            qs,
            many=True,
            context={'request': request, 'distance_map': distance_map},
        )
        return Response(serializer.data)


class ExpertDetailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, user_id):
        try:
            profile = (
                ArtisanProfile.objects.select_related('user')
                .prefetch_related('skills', 'work_photos', 'work_videos')
                .get(user_id=user_id, is_active=True)
            )
        except ArtisanProfile.DoesNotExist:
            return Response({'detail': 'Expert not found.'}, status=status.HTTP_404_NOT_FOUND)
        data = ExpertListSerializer(profile, context={'request': request}).data
        data['profile'] = ArtisanProfileSerializer(profile, context={'request': request}).data
        return Response(data)


class GigDirectBookView(APIView):
    """Client books a specific expert (creates a direct-booking gig)."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = GigDirectBookSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        if not data.get('policy_accepted'):
            return Response(
                {'error': 'You must accept the platform policy', 'policy_warning': PLATFORM_POLICY_WARNING},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            expert = User.objects.get(pk=data['expert_user_id'])
        except User.DoesNotExist:
            return Response({'expert_user_id': 'Expert not found.'}, status=status.HTTP_400_BAD_REQUEST)

        if expert.id == request.user.id:
            return Response({'expert_user_id': 'You cannot book yourself.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            skill = ArtisanSkill.objects.get(pk=data['skill_id'])
        except ArtisanSkill.DoesNotExist:
            return Response({'skill_id': 'Invalid skill.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            ArtisanProfile.objects.get(user=expert, is_active=True, skills=skill)
        except ArtisanProfile.DoesNotExist:
            return Response(
                {'expert_user_id': 'Expert does not offer this skill.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        currency = None
        if data.get('currency_id'):
            currency = Currency.objects.filter(pk=data['currency_id']).first()
        if not currency:
            currency = Currency.objects.filter(currencyName='NGN').first()

        scheduled_date = data.get('scheduled_date')
        scheduled_time = data.get('scheduled_time')
        if scheduled_date and scheduled_time:
            deadline = timezone.make_aware(datetime.combine(scheduled_date, scheduled_time))
        elif scheduled_date:
            deadline = timezone.make_aware(datetime.combine(scheduled_date, time_type(17, 0)))
        else:
            deadline = timezone.now() + timedelta(days=7)

        gig = Gig.objects.create(
            listing_type='hire',
            title=data['title'],
            description=data['description'],
            required_skills=skill.name,
            client=request.user,
            budget=Decimal('0'),
            currency=currency,
            deadline=deadline,
            status='open',
            is_direct_booking=True,
            artisan_skill=skill,
            selected_freelancer=expert,
            location_state=data['state'],
            location_city=data.get('city', ''),
            location_area=data.get('area', ''),
            location_address=data.get('address', ''),
            scheduled_date=scheduled_date,
            scheduled_time=scheduled_time,
        )

        application = GigApplication.objects.create(
            gig=gig,
            freelancer=expert,
            proposal_message='Direct booking request from client.',
            proposed_price=Decimal('0'),
            estimated_delivery_time='As scheduled',
            status='pending',
        )
        gig.selected_application = application
        gig.save(update_fields=['selected_application'])

        PlatformPolicyAcceptance.objects.create(
            user=request.user,
            policy_type='gig_application',
            related_gig=gig,
            ip_address=request.META.get('REMOTE_ADDR', ''),
            user_agent=request.META.get('HTTP_USER_AGENT', ''),
            warning_message_shown=PLATFORM_POLICY_WARNING,
        )

        NotificationService.create(
            recipient=expert,
            sender=request.user,
            notification_type='gig_application',
            message=f"{request.user.username} booked you for: {gig.title}",
            metadata={'gig_id': gig.id, 'application_id': application.id, 'direct_booking': True},
        )

        return Response(
            GigSerializer(gig, context={'request': request}).data,
            status=status.HTTP_201_CREATED,
        )


class GigOpenJobCreateView(APIView):
    """Client posts a job open to proposals from multiple experts."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = GigOpenJobSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        if not data.get('policy_accepted'):
            return Response(
                {'error': 'You must accept the platform policy', 'policy_warning': PLATFORM_POLICY_WARNING},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            skill = ArtisanSkill.objects.get(pk=data['skill_id'])
        except ArtisanSkill.DoesNotExist:
            return Response({'skill_id': 'Invalid skill.'}, status=status.HTTP_400_BAD_REQUEST)

        currency = Currency.objects.filter(currencyName='NGN').first()
        scheduled_date = data.get('scheduled_date')
        scheduled_time = data.get('scheduled_time')
        if scheduled_date and scheduled_time:
            deadline = timezone.make_aware(datetime.combine(scheduled_date, scheduled_time))
        elif scheduled_date:
            deadline = timezone.make_aware(datetime.combine(scheduled_date, time_type(17, 0)))
        else:
            deadline = timezone.now() + timedelta(days=14)

        gig = Gig.objects.create(
            listing_type='hire',
            title=data['title'],
            description=data['description'],
            required_skills=skill.name,
            client=request.user,
            budget=Decimal('0'),
            currency=currency,
            deadline=deadline,
            status='open',
            is_direct_booking=True,
            is_open_job=True,
            artisan_skill=skill,
            selected_freelancer=None,
            location_state=data['state'],
            location_city=data.get('city', ''),
            location_area=data.get('area', ''),
            location_address=data.get('address', ''),
            scheduled_date=scheduled_date,
            scheduled_time=scheduled_time,
        )

        PlatformPolicyAcceptance.objects.create(
            user=request.user,
            policy_type='gig_application',
            related_gig=gig,
            ip_address=request.META.get('REMOTE_ADDR', ''),
            user_agent=request.META.get('HTTP_USER_AGENT', ''),
            warning_message_shown=PLATFORM_POLICY_WARNING,
        )

        from network.api.hire_views import _serialize_hire_job
        return Response(_serialize_hire_job(gig, request), status=status.HTTP_201_CREATED)


class GigDirectRespondView(APIView):
    """Expert accepts or declines a direct booking."""
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        action = (request.data.get('action') or '').lower()
        if action not in ('accept', 'decline'):
            return Response({'action': "Must be 'accept' or 'decline'."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            gig = Gig.objects.select_related('client', 'selected_freelancer').get(pk=pk)
        except Gig.DoesNotExist:
            return Response({'error': 'Gig not found'}, status=status.HTTP_404_NOT_FOUND)

        if not gig.is_direct_booking:
            return Response({'error': 'Not a direct booking gig.'}, status=status.HTTP_400_BAD_REQUEST)

        if gig.selected_freelancer_id != request.user.id:
            return Response({'error': 'Only the booked expert can respond.'}, status=status.HTTP_403_FORBIDDEN)

        if gig.status != 'open':
            return Response({'error': 'This booking is no longer pending.'}, status=status.HTTP_400_BAD_REQUEST)

        application = GigApplication.objects.filter(gig=gig, freelancer=request.user).first()
        if not application or application.status != 'pending':
            return Response({'error': 'No pending application found.'}, status=status.HTTP_400_BAD_REQUEST)

        if action == 'accept':
            if not gig.is_funded:
                return Response(
                    {'error': 'Client must pay after accepting your quote before you can start.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            gig.status = 'in_progress'
            gig.selected_freelancer = request.user
            gig.selected_application = application
            gig.save()
            application.status = 'accepted'
            application.save()
            GigApplication.objects.filter(gig=gig, status='pending').exclude(pk=application.pk).update(
                status='rejected'
            )
            NotificationService.create(
                recipient=gig.client,
                sender=request.user,
                notification_type='gig_accepted',
                message=f"{request.user.username} accepted your booking: {gig.title}",
                metadata={'gig_id': gig.id, 'application_id': application.id},
            )
            return Response({
                'message': 'Booking accepted.',
                'gig': GigSerializer(gig, context={'request': request}).data,
            })

        gig.status = 'cancelled'
        gig.save()
        application.status = 'rejected'
        application.save()
        NotificationService.create(
            recipient=gig.client,
            sender=request.user,
            notification_type='gig_application',
            message=f"{request.user.username} declined your booking: {gig.title}",
            metadata={'gig_id': gig.id},
        )
        return Response({'message': 'Booking declined.', 'gig': GigSerializer(gig, context={'request': request}).data})
