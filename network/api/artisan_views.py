# network/api/artisan_views.py – Artisan profiles, client requests, match & notify
from datetime import datetime, timedelta, time as dt_time
from decimal import Decimal, InvalidOperation

from django.db.models import Q, Count, Avg
from django.utils import timezone
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser

from network.models import (
    ArtisanSkill,
    ArtisanProfile,
    ArtisanWorkPhoto,
    ArtisanWorkVideo,
    ClientRequest,
    ClientRequestApplication,
    Gig,
    GigApplication,
    Currency,
    User,
)
from network.api.serializers import (
    ArtisanSkillSerializer,
    ArtisanListItemSerializer,
    ArtisanProfileSerializer,
    ArtisanProfileCreateUpdateSerializer,
    ArtisanWorkPhotoSerializer,
    ArtisanWorkVideoSerializer,
    ClientRequestSerializer,
    ClientRequestCreateSerializer,
)
from network.email_service import send_artisan_request_email, send_artisan_application_email
from network.notifications.service import NotificationService


class ArtisanSkillListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        skills = ArtisanSkill.objects.all().order_by('name')
        serializer = ArtisanSkillSerializer(skills, many=True)
        return Response(serializer.data)


class ArtisanDirectoryListView(APIView):
    """Public browse of active artisan profiles."""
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

        if skill_id:
            qs = qs.filter(skills__id=skill_id)
        if state and state.lower() != 'all':
            qs = qs.filter(state__iexact=state)
        if city:
            qs = qs.filter(city__icontains=city)
        if search:
            qs = qs.filter(
                Q(user__username__icontains=search)
                | Q(user__first_name__icontains=search)
                | Q(user__last_name__icontains=search)
                | Q(skills_description__icontains=search)
                | Q(skills__name__icontains=search)
            )
        qs = qs.distinct().order_by('-updated_at')[:100]
        serializer = ArtisanListItemSerializer(qs, many=True, context={'request': request})
        return Response(serializer.data)


class ArtisanProfileView(APIView):
    def get_permissions(self):
        if self.request.method == 'GET':
            return [AllowAny()]
        return [IsAuthenticated()]

    def get(self, request, user_id=None):
        if user_id is None:
            if not request.user.is_authenticated:
                return Response({'detail': 'Authentication required.'}, status=status.HTTP_401_UNAUTHORIZED)
            user_id = request.user.id
        try:
            profile = ArtisanProfile.objects.select_related('user').prefetch_related(
                'skills', 'work_photos', 'work_videos'
            ).get(user_id=user_id, is_active=True)
        except ArtisanProfile.DoesNotExist:
            if not request.user.is_authenticated or user_id != request.user.id:
                return Response({'detail': 'Artisan profile not found.'}, status=status.HTTP_404_NOT_FOUND)
            profile = ArtisanProfile.objects.create(user=request.user)
        serializer = ArtisanProfileSerializer(profile, context={'request': request})
        return Response(serializer.data)

    def put(self, request, user_id=None):
        return self._update_profile(request, user_id)

    def patch(self, request, user_id=None):
        return self._update_profile(request, user_id)

    def post(self, request, user_id=None):
        return self._update_profile(request, user_id)

    def _update_profile(self, request, user_id=None):
        if user_id and user_id != request.user.id:
            return Response({'detail': 'You can only edit your own profile.'}, status=status.HTTP_403_FORBIDDEN)
        profile, _ = ArtisanProfile.objects.get_or_create(user=request.user)
        serializer = ArtisanProfileCreateUpdateSerializer(
            profile, data=request.data, partial=True, context={'request': request}
        )
        if serializer.is_valid():
            serializer.save()
            profile.refresh_from_db()
            out = ArtisanProfileSerializer(profile, context={'request': request})
            return Response(out.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ArtisanWorkPhotoListCreateView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get(self, request):
        profile = ArtisanProfile.objects.filter(user=request.user).first()
        if not profile:
            return Response([])
        photos = profile.work_photos.all().order_by('order', 'created_at')
        serializer = ArtisanWorkPhotoSerializer(photos, many=True, context={'request': request})
        return Response(serializer.data)

    def post(self, request):
        profile = ArtisanProfile.objects.filter(user=request.user).first()
        if not profile:
            profile = ArtisanProfile.objects.create(user=request.user)
        if profile.work_photos.count() >= 10:
            return Response({'detail': 'Maximum 10 work photos allowed.'}, status=status.HTTP_400_BAD_REQUEST)
        serializer = ArtisanWorkPhotoSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            serializer.save(artisan=profile)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ArtisanWorkPhotoDeleteView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):
        try:
            photo = ArtisanWorkPhoto.objects.select_related('artisan').get(pk=pk)
        except ArtisanWorkPhoto.DoesNotExist:
            return Response({'detail': 'Not found.'}, status=status.HTTP_404_NOT_FOUND)
        if photo.artisan.user_id != request.user.id:
            return Response({'detail': 'Forbidden.'}, status=status.HTTP_403_FORBIDDEN)
        photo.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ArtisanWorkVideoListCreateView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get(self, request):
        profile = ArtisanProfile.objects.filter(user=request.user).first()
        if not profile:
            return Response([])
        videos = profile.work_videos.all().order_by('order', 'created_at')
        serializer = ArtisanWorkVideoSerializer(videos, many=True, context={'request': request})
        return Response(serializer.data)

    def post(self, request):
        profile = ArtisanProfile.objects.filter(user=request.user).first()
        if not profile:
            profile = ArtisanProfile.objects.create(user=request.user)
        if profile.work_videos.count() >= 2:
            return Response({'detail': 'Maximum 2 work videos allowed.'}, status=status.HTTP_400_BAD_REQUEST)
        serializer = ArtisanWorkVideoSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            serializer.save(artisan=profile)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ArtisanWorkVideoDeleteView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):
        try:
            video = ArtisanWorkVideo.objects.select_related('artisan').get(pk=pk)
        except ArtisanWorkVideo.DoesNotExist:
            return Response({'detail': 'Not found.'}, status=status.HTTP_404_NOT_FOUND)
        if video.artisan.user_id != request.user.id:
            return Response({'detail': 'Forbidden.'}, status=status.HTTP_403_FORBIDDEN)
        video.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ClientRequestListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        skill_id = request.query_params.get('skill')
        country = request.query_params.get('country', '')
        state = request.query_params.get('state', '')
        my_requests = request.query_params.get('my_requests', '').lower() in ('1', 'true', 'yes')
        my_applications = request.query_params.get('my_applications', '').lower() in ('1', 'true', 'yes')

        qs = ClientRequest.objects.select_related('client', 'skill').prefetch_related('applications').all()
        if my_requests:
            qs = qs.filter(client=request.user)
        elif my_applications:
            qs = qs.filter(applications__artisan=request.user).distinct()
        if skill_id:
            qs = qs.filter(skill_id=skill_id)
        if country:
            qs = qs.filter(country__iexact=country)
        if state:
            qs = qs.filter(state__iexact=state)
        qs = qs.annotate(_applications_count=Count('applications'))
        serializer = ClientRequestSerializer(qs[:100], many=True, context={'request': request})
        return Response(serializer.data)


class ClientRequestCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ClientRequestCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        data = serializer.validated_data
        skill_id = data.pop('skill_id')
        try:
            skill = ArtisanSkill.objects.get(pk=skill_id)
        except ArtisanSkill.DoesNotExist:
            return Response({'skill_id': 'Invalid skill.'}, status=status.HTTP_400_BAD_REQUEST)
        client_request = ClientRequest.objects.create(
            client=request.user,
            skill=skill,
            country=data['country'],
            state=data['state'],
            city=data['city'],
            client_name=data['client_name'],
            client_email=data['client_email'],
            client_phone=data['client_phone'],
            message=data.get('message', ''),
        )
        # Match artisans (same state or country), notify + email
        suggested = list(
            ArtisanProfile.objects.filter(skills=skill, is_active=True)
            .filter(
                Q(state__iexact=client_request.state)
                | Q(country__iexact=client_request.country)
            )
            .exclude(user=request.user)
            .select_related('user')
            .prefetch_related('skills')[:15]
        )
        for art in suggested:
            if art.user.email:
                send_artisan_request_email(
                    art.user.email,
                    client_request.client_name,
                    client_request.client_phone,
                    client_request.client_email,
                    skill.name,
                    client_request.state,
                    client_request.city,
                    client_request.id,
                )
        out = ClientRequestSerializer(client_request, context={'request': request})
        return Response(
            {
                'request': out.data,
                'suggested_artisans': ArtisanProfileSerializer(suggested, many=True, context={'request': request}).data,
                'matched_artisans_count': len(suggested),
            },
            status=status.HTTP_201_CREATED,
        )


class ClientRequestDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            obj = ClientRequest.objects.select_related('client', 'skill').prefetch_related('applications').get(pk=pk)
        except ClientRequest.DoesNotExist:
            return Response({'detail': 'Not found.'}, status=status.HTTP_404_NOT_FOUND)
        serializer = ClientRequestSerializer(obj, context={'request': request})
        return Response(serializer.data)

    def delete(self, request, pk):
        try:
            obj = ClientRequest.objects.get(pk=pk)
        except ClientRequest.DoesNotExist:
            return Response({'detail': 'Not found.'}, status=status.HTTP_404_NOT_FOUND)
        if obj.client_id != request.user.id:
            return Response({'detail': 'You can only delete your own request.'}, status=status.HTTP_403_FORBIDDEN)
        obj.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ClientRequestApplyView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        try:
            client_request = ClientRequest.objects.select_related('client', 'skill').get(pk=pk)
        except ClientRequest.DoesNotExist:
            return Response({'detail': 'Request not found.'}, status=status.HTTP_404_NOT_FOUND)
        try:
            artisan_profile = ArtisanProfile.objects.get(user=request.user)
        except ArtisanProfile.DoesNotExist:
            return Response({'detail': 'You need an artisan profile to apply.'}, status=status.HTTP_400_BAD_REQUEST)
        if not artisan_profile.skills.filter(pk=client_request.skill_id).exists():
            return Response({'detail': 'Your profile does not include this skill.'}, status=status.HTTP_400_BAD_REQUEST)
        # State check: same state as request preferred
        if artisan_profile.state and client_request.state and artisan_profile.state.lower() != client_request.state.lower():
            return Response(
                {'detail': 'You can only apply to requests in your state.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if ClientRequestApplication.objects.filter(client_request=client_request, artisan=request.user).exists():
            return Response({'detail': 'You have already applied.'}, status=status.HTTP_400_BAD_REQUEST)
        application = ClientRequestApplication.objects.create(client_request=client_request, artisan=request.user)
        # Notify client + push + email
        client = client_request.client
        msg = f"{request.user.username} applied to your {client_request.skill.name} request in {client_request.city}, {client_request.state}"
        notification = NotificationService.create(
            client,
            sender=request.user,
            notification_type='artisan_application',
            message=msg,
            metadata={'request_id': pk},
            push_extra={'request_id': pk},
        )
        if notification:
            notification.url = f'artisan-job/{pk}'
            notification.save(update_fields=['url'])
        send_artisan_application_email(
            client_request.client_email,
            client_request.client_name,
            request.user.username,
            client_request.skill.name,
            client_request.state,
            client_request.city,
            client_request.id,
        )
        return Response({'detail': 'Application submitted.', 'application_id': application.id}, status=status.HTTP_201_CREATED)


class MatchArtisansView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        request_id = request.query_params.get('request_id')
        if request_id:
            try:
                client_request = ClientRequest.objects.select_related('skill').get(pk=request_id)
            except ClientRequest.DoesNotExist:
                return Response({'detail': 'Request not found.'}, status=status.HTTP_404_NOT_FOUND)
            skill = client_request.skill
            state = client_request.state
            country = client_request.country
            city = client_request.city
        else:
            skill_id = request.query_params.get('skill') or request.query_params.get('skill_id')
            state = request.query_params.get('state', '')
            country = request.query_params.get('country', '')
            city = request.query_params.get('city', '')
            if not skill_id:
                return Response({'detail': 'Provide request_id or skill.'}, status=status.HTTP_400_BAD_REQUEST)
            try:
                skill = ArtisanSkill.objects.get(pk=skill_id)
            except ArtisanSkill.DoesNotExist:
                return Response({'detail': 'Invalid skill.'}, status=status.HTTP_400_BAD_REQUEST)

        base_qs = ArtisanProfile.objects.filter(skills=skill, is_active=True).exclude(
            user=request.user
        ).select_related('user').prefetch_related('skills', 'work_photos')

        matched_qs = base_qs
        if state:
            matched_qs = matched_qs.filter(state__iexact=state)
        if country:
            matched_qs = matched_qs.filter(country__iexact=country)
        if city:
            matched_qs = matched_qs.filter(city__iexact=city)

        matched = list(matched_qs[:20])
        matched_ids = {p.id for p in matched}
        suggested = []
        if state or country:
            suggested_qs = base_qs
            if country and not state:
                suggested_qs = suggested_qs.filter(country__iexact=country)
            elif state:
                suggested_qs = suggested_qs.filter(country__iexact=country or 'Nigeria').exclude(
                    state__iexact=state
                )
            suggested = [p for p in suggested_qs[:15] if p.id not in matched_ids]

        serializer = ArtisanProfileSerializer
        return Response({
            'matched': serializer(matched, many=True, context={'request': request}).data,
            'suggested': serializer(suggested, many=True, context={'request': request}).data,
            'matched_artisans_count': len(matched),
        })
