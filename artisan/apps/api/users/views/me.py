from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from users.bridge import serialize_profile, update_profile
from users.serializers import FCMTokenDeleteSerializer, FCMTokenSerializer, ProfileSerializer
from users.services.fcm import delete_push_token, push_token_response, save_push_token


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(serialize_profile(request.user, request))

    def patch(self, request):
        serializer = ProfileSerializer(
            request.user,
            data=request.data,
            partial=True,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        profile = serializer.save()
        return Response(profile)


class FCMTokenView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = FCMTokenSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        token_value = serializer.validated_data["token"]
        platform = serializer.validated_data["platform"]
        obj, created = save_push_token(request.user, token_value, platform)
        return Response(
            push_token_response(obj, created, platform),
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )

    def delete(self, request):
        serializer = FCMTokenDeleteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if not delete_push_token(request.user, serializer.validated_data["token"]):
            return Response(
                {"detail": "Token not found.", "errors": {"token": ["Not found."]}},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)
