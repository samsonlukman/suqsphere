"""
API Views for Platform Safety: Policy Acceptance and Fraud Reporting
"""
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.utils import timezone

from network.models import PlatformPolicyAcceptance, FraudReport
from network.api.serializers import (
    PlatformPolicyAcceptanceSerializer,
    FraudReportSerializer,
    FraudReportCreateSerializer
)

# Policy warning message
PLATFORM_POLICY_WARNING = (
    "⚠️ IMPORTANT WARNING: Do not take this job or payment outside of Suqsphere. "
    "Suqsphere is not liable for disputes, fraud, or losses that occur outside the platform. "
    "All communication and payments must remain within the Suqsphere platform for your protection."
)


class GetPolicyWarningView(APIView):
    """Get the platform policy warning message"""
    permission_classes = [AllowAny]
    
    def get(self, request):
        policy_type = request.query_params.get('policy_type', 'general')
        return Response({
            'warning': PLATFORM_POLICY_WARNING,
            'policy_type': policy_type
        }, status=status.HTTP_200_OK)


class PolicyAcceptanceListView(APIView):
    """List policy acceptances for the current user"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        acceptances = PlatformPolicyAcceptance.objects.filter(user=request.user).order_by('-accepted_at')
        serializer = PlatformPolicyAcceptanceSerializer(acceptances, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class FraudReportCreateView(APIView):
    """Create a fraud report"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        serializer = FraudReportCreateSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            fraud_report = serializer.save()
            
            # TODO: Send notification to admins
            # TODO: Auto-flag reported user if multiple reports
            
            return Response(
                FraudReportSerializer(fraud_report).data,
                status=status.HTTP_201_CREATED
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class FraudReportListView(APIView):
    """List fraud reports filed by the current user"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        reports = FraudReport.objects.filter(reporter=request.user).order_by('-created_at')
        serializer = FraudReportSerializer(reports, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

