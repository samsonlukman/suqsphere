"""
API Views for Job Board
"""
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.utils import timezone
from django.db.models import Q, Count
from django.conf import settings

from network.models import (
    JobCategory, JobListing, JobApplication, PlatformPolicyAcceptance,
    FraudReport, Notification
)
from network.api.serializers import (
    JobCategorySerializer, JobListingSerializer, JobListingCreateSerializer,
    JobApplicationSerializer, JobApplicationCreateSerializer
)

# Policy warning message
PLATFORM_POLICY_WARNING = (
    "⚠️ IMPORTANT WARNING: Do not take this job or payment outside of Suqsphere. "
    "Suqsphere is not liable for disputes, fraud, or losses that occur outside the platform. "
    "All communication and payments must remain within the Suqsphere platform for your protection."
)


# ============================================================================
# JOB CATEGORIES
# ============================================================================

class JobCategoryListView(APIView):
    """List all job categories"""
    permission_classes = [AllowAny]
    
    def get(self, request):
        categories = JobCategory.objects.all()
        serializer = JobCategorySerializer(categories, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


# ============================================================================
# JOB LISTINGS
# ============================================================================

class JobListingListView(APIView):
    """List all job listings with filtering options"""
    permission_classes = [AllowAny]
    
    def get(self, request):
        queryset = JobListing.objects.filter(is_active=True, is_closed=False).select_related(
            'employer', 'category', 'salary_currency'
        ).annotate(applications_count=Count('applications'))
        
        # Filters
        category_id = request.query_params.get('category')
        job_type = request.query_params.get('job_type')
        location = request.query_params.get('location')
        employer_id = request.query_params.get('employer')
        search = request.query_params.get('search')
        
        if category_id:
            queryset = queryset.filter(category_id=category_id)
        if job_type:
            queryset = queryset.filter(job_type=job_type)
        if location:
            queryset = queryset.filter(location__icontains=location)
        if employer_id:
            queryset = queryset.filter(employer_id=employer_id)
        if search:
            queryset = queryset.filter(
                Q(job_title__icontains=search) | 
                Q(company_name__icontains=search) | 
                Q(description__icontains=search) |
                Q(requirements__icontains=search)
            )
        
        serializer = JobListingSerializer(queryset.order_by('-created_at'), many=True, context={'request': request})
        return Response(serializer.data, status=status.HTTP_200_OK)


class JobListingCreateView(APIView):
    """Create a new job listing"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        serializer = JobListingCreateSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            job = serializer.save()
            return Response(
                JobListingSerializer(job, context={'request': request}).data,
                status=status.HTTP_201_CREATED
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class JobListingDetailView(APIView):
    """Get, update, or delete a specific job listing"""
    permission_classes = [AllowAny]
    
    def get(self, request, pk):
        try:
            job = JobListing.objects.select_related('employer', 'category', 'salary_currency').prefetch_related('applications').get(pk=pk)
            serializer = JobListingSerializer(job, context={'request': request})
            data = serializer.data
            # Add policy warning
            data['policy_warning'] = PLATFORM_POLICY_WARNING
            return Response(data, status=status.HTTP_200_OK)
        except JobListing.DoesNotExist:
            return Response({'error': 'Job listing not found'}, status=status.HTTP_404_NOT_FOUND)
    
    def put(self, request, pk):
        try:
            job = JobListing.objects.get(pk=pk)
            if job.employer != request.user:
                return Response({'error': 'You can only edit your own job listings'}, status=status.HTTP_403_FORBIDDEN)
            
            serializer = JobListingCreateSerializer(job, data=request.data, partial=True, context={'request': request})
            if serializer.is_valid():
                serializer.save()
                return Response(
                    JobListingSerializer(job, context={'request': request}).data,
                    status=status.HTTP_200_OK
                )
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        except JobListing.DoesNotExist:
            return Response({'error': 'Job listing not found'}, status=status.HTTP_404_NOT_FOUND)
    
    def delete(self, request, pk):
        try:
            job = JobListing.objects.get(pk=pk)
            if job.employer != request.user:
                return Response({'error': 'You can only delete your own job listings'}, status=status.HTTP_403_FORBIDDEN)
            
            job.delete()
            return Response({'message': 'Job listing deleted successfully'}, status=status.HTTP_204_NO_CONTENT)
        except JobListing.DoesNotExist:
            return Response({'error': 'Job listing not found'}, status=status.HTTP_404_NOT_FOUND)


class MyJobListingsView(APIView):
    """Get job listings posted by the current user"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        jobs = JobListing.objects.filter(employer=request.user).select_related('category', 'salary_currency')
        serializer = JobListingSerializer(jobs, many=True, context={'request': request})
        return Response(serializer.data, status=status.HTTP_200_OK)


class JobListingCloseView(APIView):
    """Close a job listing (employer only)"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, pk):
        try:
            job = JobListing.objects.get(pk=pk)
            
            if job.employer != request.user:
                return Response({'error': 'You can only close your own job listings'}, status=status.HTTP_403_FORBIDDEN)
            
            job.is_closed = True
            job.closed_at = timezone.now()
            job.save()
            
            return Response({
                'message': 'Job listing closed successfully',
                'job': JobListingSerializer(job, context={'request': request}).data
            }, status=status.HTTP_200_OK)
            
        except JobListing.DoesNotExist:
            return Response({'error': 'Job listing not found'}, status=status.HTTP_404_NOT_FOUND)


# ============================================================================
# JOB APPLICATIONS
# ============================================================================

class JobApplicationListView(APIView):
    """List applications for a job (employer only) or applications by user"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        job_id = request.query_params.get('job_id')
        my_applications = request.query_params.get('my_applications', 'false').lower() == 'true'
        
        if my_applications:
            applications = JobApplication.objects.filter(applicant=request.user).select_related('job', 'applicant')
        elif job_id:
            try:
                job = JobListing.objects.get(pk=job_id)
                if job.employer != request.user:
                    return Response({'error': 'You can only view applications for your own job listings'}, status=status.HTTP_403_FORBIDDEN)
                applications = JobApplication.objects.filter(job_id=job_id).select_related('applicant', 'job')
            except JobListing.DoesNotExist:
                return Response({'error': 'Job listing not found'}, status=status.HTTP_404_NOT_FOUND)
        else:
            return Response({'error': 'Provide either job_id or my_applications=true'}, status=status.HTTP_400_BAD_REQUEST)
        
        serializer = JobApplicationSerializer(applications.order_by('-created_at'), many=True, context={'request': request})
        return Response(serializer.data, status=status.HTTP_200_OK)


class JobApplicationCreateView(APIView):
    """Apply for a job"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        # Check if policy is accepted
        if not request.data.get('policy_accepted'):
            return Response({
                'error': 'You must accept the platform policy',
                'policy_warning': PLATFORM_POLICY_WARNING
            }, status=status.HTTP_400_BAD_REQUEST)
        
        serializer = JobApplicationCreateSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            job = serializer.validated_data['job']
            
            # Check if user already applied
            if JobApplication.objects.filter(job=job, applicant=request.user).exists():
                return Response({'error': 'You have already applied for this job'}, status=status.HTTP_400_BAD_REQUEST)
            
            # Check if job is still active
            if not job.is_active or job.is_closed:
                return Response({'error': 'This job is no longer accepting applications'}, status=status.HTTP_400_BAD_REQUEST)
            
            # Don't allow employer to apply for their own job
            if job.employer == request.user:
                return Response({'error': 'You cannot apply for your own job listing'}, status=status.HTTP_400_BAD_REQUEST)
            
            application = serializer.save()
            
            # Record policy acceptance
            PlatformPolicyAcceptance.objects.create(
                user=request.user,
                policy_type='job_application',
                related_job=job,
                ip_address=self._get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', ''),
                warning_message_shown=PLATFORM_POLICY_WARNING
            )
            
            # Create notification for employer
            Notification.objects.create(
                recipient=job.employer,
                sender=request.user,
                notification_type='job_application',
                message=f"{request.user.username} applied for your job: {job.job_title}",
                url=f"/jobs/{job.id}/",
                metadata={'job_id': job.id, 'application_id': application.id}
            )
            
            return Response(
                JobApplicationSerializer(application, context={'request': request}).data,
                status=status.HTTP_201_CREATED
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    def _get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip


class JobApplicationUpdateStatusView(APIView):
    """Update application status (employer only)"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, application_id):
        try:
            application = JobApplication.objects.select_related('job', 'applicant').get(pk=application_id)
            job = application.job
            
            if job.employer != request.user:
                return Response({'error': 'You can only update applications for your own job listings'}, status=status.HTTP_403_FORBIDDEN)
            
            new_status = request.data.get('status')
            if new_status not in ['reviewing', 'shortlisted', 'rejected']:
                return Response({'error': 'Invalid status'}, status=status.HTTP_400_BAD_REQUEST)
            
            application.status = new_status
            application.save()
            
            # Create notification
            Notification.objects.create(
                recipient=application.applicant,
                sender=request.user,
                notification_type='job_application',
                message=f"Your application for '{job.job_title}' status updated to: {application.get_status_display()}",
                url=f"/jobs/{job.id}/",
                metadata={'job_id': job.id, 'application_id': application.id}
            )
            
            return Response({
                'message': 'Application status updated',
                'application': JobApplicationSerializer(application, context={'request': request}).data
            }, status=status.HTTP_200_OK)
            
        except JobApplication.DoesNotExist:
            return Response({'error': 'Application not found'}, status=status.HTTP_404_NOT_FOUND)

