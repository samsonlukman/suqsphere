"""Production-safe DRF exception handling."""
import logging

from django.conf import settings
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger(__name__)


def api_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is not None:
        if not settings.DEBUG and response.status_code >= 500:
            logger.exception("API error: %s", exc)
            response.data = {"detail": "An error occurred processing your request."}
        return response

    if not settings.DEBUG:
        logger.exception("Unhandled API exception: %s", exc)
        return Response(
            {"detail": "An error occurred processing your request."},
            status=500,
        )
    return None
