"""Consolidated Artisan API namespace — /api/artisan/"""
from django.urls import path

from network.api import artisan_views, gigs_hire_views, hire_views, hire_quotes
from network.api import services_views

urlpatterns = [
    # Directory & skills
    path('', artisan_views.ArtisanDirectoryListView.as_view(), name='artisan-directory'),
    path('skills/', artisan_views.ArtisanSkillListView.as_view(), name='artisan-skills'),

    # Profiles & portfolio
    path('profile/', artisan_views.ArtisanProfileView.as_view(), name='artisan-profile'),
    path('profile/<int:user_id>/', artisan_views.ArtisanProfileView.as_view(), name='artisan-profile-user'),
    path('work-photos/', artisan_views.ArtisanWorkPhotoListCreateView.as_view(), name='artisan-work-photos'),
    path('work-photos/<int:pk>/', artisan_views.ArtisanWorkPhotoDeleteView.as_view(), name='artisan-work-photo-delete'),
    path('work-videos/', artisan_views.ArtisanWorkVideoListCreateView.as_view(), name='artisan-work-videos'),
    path('work-videos/<int:pk>/', artisan_views.ArtisanWorkVideoDeleteView.as_view(), name='artisan-work-video-delete'),

    # Expert directory & direct booking (handy-pros style)
    path('experts/', gigs_hire_views.ExpertListView.as_view(), name='artisan-experts'),
    path('experts/<int:user_id>/', gigs_hire_views.ExpertDetailView.as_view(), name='artisan-expert-detail'),
    path('book/', gigs_hire_views.GigDirectBookView.as_view(), name='artisan-book'),
    path('jobs/post/', gigs_hire_views.GigOpenJobCreateView.as_view(), name='artisan-job-post'),
    path('jobs/open/', hire_views.HireOpenJobListView.as_view(), name='artisan-jobs-open'),
    path('bookings/', services_views.MyGigsView.as_view(), name='artisan-bookings'),
    path('bookings/<int:pk>/respond/', gigs_hire_views.GigDirectRespondView.as_view(), name='artisan-booking-respond'),

    # Handy-pros hire layer (jobs, payments, chat, reviews)
    path('me/', hire_views.HireMeView.as_view(), name='artisan-me'),
    path('expert-profile/', hire_views.HireExpertProfileUpdateView.as_view(), name='artisan-expert-profile-update'),
    path('jobs/', hire_views.HireJobListView.as_view(), name='artisan-jobs'),
    path('jobs/<int:pk>/', hire_views.HireJobDetailView.as_view(), name='artisan-job-detail'),
    path('jobs/<int:pk>/status/', hire_views.HireJobStatusView.as_view(), name='artisan-job-status'),
    path('jobs/<int:pk>/quotes/', hire_quotes.HireJobQuotesView.as_view(), name='artisan-job-quotes'),
    path('jobs/<int:pk>/quotes/<int:quote_id>/action/', hire_quotes.HireJobQuoteActionView.as_view(), name='artisan-job-quote-action'),
    path('jobs/<int:pk>/milestones/<int:milestone_id>/', hire_views.HireMilestoneCompleteView.as_view(), name='artisan-milestone-complete'),
    path('transactions/', hire_views.HireTransactionListView.as_view(), name='artisan-transactions'),
    path('payments/initialize/', hire_views.HirePaystackInitializeView.as_view(), name='artisan-paystack-init'),
    path('payments/verify/', hire_views.HirePaystackVerifyView.as_view(), name='artisan-paystack-verify'),
    path('payments/milestone-release/', hire_views.HireMilestoneReleaseView.as_view(), name='artisan-milestone-release'),
    path('payments/release/', hire_views.HirePaystackReleaseView.as_view(), name='artisan-paystack-release'),
    path('jobs/<int:pk>/messages/', hire_views.HireJobMessagesView.as_view(), name='artisan-job-messages'),
    path('reviews/create/', hire_views.HireReviewCreateView.as_view(), name='artisan-review-create'),
    path('admin/overview/', hire_views.HireAdminOverviewView.as_view(), name='artisan-admin-overview'),

    # Client job requests (broadcast)
    path('requests/', artisan_views.ClientRequestListView.as_view(), name='artisan-requests'),
    path('requests/create/', artisan_views.ClientRequestCreateView.as_view(), name='artisan-request-create'),
    path('requests/<int:pk>/', artisan_views.ClientRequestDetailView.as_view(), name='artisan-request-detail'),
    path('requests/<int:pk>/apply/', artisan_views.ClientRequestApplyView.as_view(), name='artisan-request-apply'),
    path('match/', artisan_views.MatchArtisansView.as_view(), name='artisan-match'),
]
