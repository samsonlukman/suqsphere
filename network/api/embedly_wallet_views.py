from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from network.embedly_client import EmbedlyAPIError
from network.embedly_service import provision_embedly_wallet, wallet_status_for_user


def _persist_embedly_error(user, exc: EmbedlyAPIError) -> None:
    msg = str(exc)[:2000]
    type(user).objects.filter(pk=user.pk).update(embedly_last_error=msg)


class EmbedlyWalletStatusView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(wallet_status_for_user(request.user))


class EmbedlyWalletProvisionView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            data = provision_embedly_wallet(request.user)
        except EmbedlyAPIError as e:
            _persist_embedly_error(request.user, e)
            code = e.status_code or 502
            if code < 400:
                code = 502
            return Response(
                {"detail": str(e), "payload": e.payload},
                status=code,
            )
        return Response({"ok": True, **data})
