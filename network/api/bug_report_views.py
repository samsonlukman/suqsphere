from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser
from django.conf import settings
from network.email_service import EmailService
import json


class BugReportCreateView(APIView):
    """
    Create a bug report
    Sends an email to support@suqsphere.com with bug details
    """
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]
    
    def post(self, request):
        try:
            description = request.data.get('description', '').strip()
            if not description:
                return Response(
                    {'error': 'Description is required'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Get device info (JSON string)
            device_info_str = request.data.get('device_info', '{}')
            try:
                device_info = json.loads(device_info_str) if device_info_str else {}
            except json.JSONDecodeError:
                device_info = {}
            
            # Get user info
            user = request.user
            user_id = request.data.get('user_id', user.id)
            user_email = request.data.get('user_email', user.email or '')
            user_username = request.data.get('user_username', user.username or '')
            
            # Get screen name
            screen_name = request.data.get('screen_name', 'Unknown')
            
            # Get screenshot if provided
            screenshot = request.FILES.get('screenshot', None)
            
            # Send email to support
            support_email = getattr(settings, 'SUPPORT_EMAIL', 'support@suqsphere.com')
            
            EmailService.send_bug_report_email(
                description=description,
                reporter=user,
                reporter_email=user_email,
                reporter_username=user_username,
                screen_name=screen_name,
                device_info=device_info,
                screenshot=screenshot,
                recipient_email=support_email,
            )
            
            return Response(
                {'message': 'Bug report submitted successfully. Thank you for helping us improve!'},
                status=status.HTTP_201_CREATED
            )
            
        except Exception as e:
            print(f"Error submitting bug report: {e}")
            return Response(
                {'error': 'Failed to submit bug report. Please try again.'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


