from django.urls import path, include
from . import views
from network.api import account_views
from network.api import moderation_views
from network.api.views import *
from network.api.market_views import *
from network.api import market_views
from network.api import services_views, jobs_views, safety_views, escrow_views, crowdfunding_views, bug_report_views
from network.api import location_views
from network.api import artisan_views
from network.api import gigs_hire_views
from network.api import embedly_wallet_views
from network.api import group_views
from network.api import story_views
from network.auction import api_views as auction_api
from network.ops.client_views import OpsClientErrorView
from network.api.e2ee_views import ConversationE2EEView, MyE2EEKeyView, UserE2EEKeyView
from network.api.captcha_views import CaptchaConfigAPIView
from rest_framework.routers import DefaultRouter
from rest_framework.permissions import IsAuthenticated
from rest_framework.routers import APIRootView


class AuthenticatedAPIRootView(APIRootView):
    permission_classes = [IsAuthenticated]


class AuthenticatedDefaultRouter(DefaultRouter):
    APIRootView = AuthenticatedAPIRootView


router = AuthenticatedDefaultRouter()

# Register the ReviewViewSet with the router
router.register(r'reviews', ReviewViewSet, basename='review')


from network.api.captcha_views import CaptchaConfigAPIView

urlpatterns = [
    path('index', IndexView.as_view(), name='api_index'),
    path('captcha-config/', CaptchaConfigAPIView.as_view(), name='api_captcha_config'),
    path('random-posts', RandomPostsView.as_view(), name='api_random-posts'),
    path('post/<int:pk>/', PostDetailView.as_view(), name='api_post-detail'),
    path('posts/<int:post_id>/', PostUpdateDeleteView.as_view(), name='api_post-update-delete'),
    path('posts/<int:post_id>/reactions/', PostReactionsListView.as_view(), name='api_post-reactions-list'),
    path('posts/<int:post_id>/add-remove-reaction/<str:reaction_type>/', PostReactionCreateView.as_view(), name='api_add-or-remove-reaction'),
    
    path('user/', views.get_user_details, name='api_get_user_details'),
    path('users_by_ids/', get_users_by_ids, name='users-by-ids'),
    path('user_by_username/', get_user_by_username, name='user-by-username'),
    
    path('comments/', CommentListCreateView.as_view(), name='api_comment-list-create'),
    path('comments/<int:pk>/', CommentDetailView.as_view(), name='api_comment-detail'),
    path('comments/<int:pk>/like_toggle/', CommentLikeToggleView.as_view(), name='api_comment-like-toggle'),
    
    path('get-csrf-token/', views.get_csrf_token, name="api_get-csrf-token"),
    path('save-token/', SavePushTokenView.as_view(), name='save_token'),
 

    path('notifications', NotificationListView.as_view(), name='notifications'),
    path('notifications/<int:notification_id>/mark-read/', mark_notification_read, name='api_notification-mark-read'),

    path('feedback/', views.FeedbackListCreateView.as_view(), name='feedback-list'),
    path('feedback-submit/', views.submit_feedback, name='submit-feedback'),
    path('bug-reports/', bug_report_views.BugReportCreateView.as_view(), name='bug-report-create'),
    
    # Template view
    path('ai-feedback/', views.feedback_template_view, name='ai-feedback-list'),
    path('login/', LoginView.as_view(), name='api_login'),
    path('logout/', LogoutView.as_view(), name='logout_functional_api'),
    path('password-reset/', CustomPasswordResetView.as_view(), name='password_reset'),
    path('password-reset/done/', CustomPasswordResetDoneView.as_view(), name='password_reset_done'),
    path('password-reset/complete/', CustomPasswordResetCompleteView.as_view(), name='password_reset_complete'),
    path('register/', RegisterAPIView.as_view(), name='api_register'),
    path('captcha-config/', CaptchaConfigAPIView.as_view(), name='api_captcha_config'),
    path("verify-email/<uidb64>/<token>/", VerifyEmailAPIView.as_view(), name="verify-email"),
    
    path('profile/<int:user_id>/', ProfileView.as_view(), name='api_profile'),
    path('profile/edit/', UserProfileUpdateView.as_view(), name='profile-edit'),
    path('change-password/', ChangePasswordView.as_view(), name='change-password'),
    path('account/export/', account_views.AccountDataExportView.as_view(), name='account-export'),
    path('account/export-zip/', account_views.AccountDataExportZipView.as_view(), name='account-export-zip'),
    path(
        'account/export-zip/browser-token/',
        account_views.AccountExportZipBrowserTokenView.as_view(),
        name='account-export-zip-browser-token',
    ),
    path('account/pause/', account_views.AccountPauseView.as_view(), name='account-pause'),
    path('account/resume/', account_views.AccountResumeView.as_view(), name='account-resume'),
    path('account/delete/', account_views.AccountPermanentDeleteView.as_view(), name='account-delete'),
    path('moderation/blocks/', moderation_views.UserBlockView.as_view(), name='moderation-blocks'),
    path('moderation/blocks/<int:user_id>/', moderation_views.UserBlockDestroyView.as_view(), name='moderation-blocks-delete'),
    path('moderation/reports/', moderation_views.ContentReportCreateView.as_view(), name='moderation-reports-create'),
    path('moderation/my-reports/', moderation_views.ContentReportListView.as_view(), name='moderation-my-reports'),
    path('follow/<int:user_id>/', FollowUnfollowView.as_view(), name='api_follow-unfollow'),
    path('posts/create/', CreatePostAPIView.as_view(), name='api_create-post'),

    # Community groups
    path('group-categories/', group_views.GroupCategoryListView.as_view(), name='api_group-categories'),
    path('groups/search/', group_views.GroupSearchListView.as_view(), name='api_groups-search'),
    path('groups/mine/', group_views.MyGroupsListView.as_view(), name='api_groups-mine'),
    path('groups/create/', group_views.GroupCreateAPIView.as_view(), name='api_groups-create'),
    path('groups/<int:pk>/update/', group_views.GroupUpdateAPIView.as_view(), name='api_groups-update'),
    path('groups/<int:pk>/', group_views.GroupDetailAPIView.as_view(), name='api_groups-detail'),
    path('groups/<int:pk>/join/', group_views.GroupJoinAPIView.as_view(), name='api_groups-join'),
    path('groups/<int:pk>/leave/', group_views.GroupLeaveAPIView.as_view(), name='api_groups-leave'),
    path('groups/<int:pk>/members/', group_views.GroupMembersListAPIView.as_view(), name='api_groups-members'),
    path('groups/<int:pk>/members/<int:user_id>/', group_views.GroupRemoveMemberAPIView.as_view(), name='api_groups-remove-member'),
    path('groups/<int:group_id>/posts/', group_views.GroupPostListAPIView.as_view(), name='api_groups-posts-list'),
    path('groups/<int:group_id>/posts/create/', group_views.GroupPostCreateAPIView.as_view(), name='api_groups-posts-create'),
    path('group-posts/<int:pk>/', group_views.GroupPostDetailAPIView.as_view(), name='api_group-post-detail'),
    path('group-posts/<int:post_id>/add-remove-reaction/<str:reaction_type>/', group_views.GroupReactionCreateAPIView.as_view(), name='api_group-post-reaction'),
    path('group-comments/', group_views.GroupCommentListCreateAPIView.as_view(), name='api_group-comments'),
    
    # Reels URLs
    path('reels/', ReelListCreateView.as_view(), name='api_reels-list-create'),
    path('reels/<int:pk>/', ReelDetailView.as_view(), name='api_reel-detail'),
    path('reels/<int:reel_id>/like/', ReelLikeToggleView.as_view(), name='api_reel-like-toggle'),
    path('reels/<int:reel_id>/record-view/', ReelRecordViewView.as_view(), name='api_reel-record-view'),
    path('reels/<int:reel_id>/record-share/', ReelRecordShareView.as_view(), name='api_reel-record-share'),
    path('reels/comments/', ReelCommentListCreateView.as_view(), name='api_reel-comments-list-create'),
    path('reels/comments/<int:pk>/', ReelCommentDetailView.as_view(), name='api_reel-comment-detail'),
    path('users/<int:user_id>/reels/', UserReelsView.as_view(), name='api_user-reels'),

    path('stories/', story_views.StoryTrayListView.as_view(), name='api_stories-tray'),
    path('stories/create/', story_views.StoryCreateView.as_view(), name='api_stories-create'),
    path('stories/<int:pk>/', story_views.StoryDetailView.as_view(), name='api_stories-detail'),
    path('stories/<int:pk>/reply/', story_views.StoryReplyView.as_view(), name='api_stories-reply'),
    path('stories/<int:pk>/add-remove-reaction/<str:reaction_type>/', story_views.StoryReactionView.as_view(), name='api_stories-reaction'),
    path('stories/<int:pk>/reactions/', story_views.StoryReactionView.as_view(), name='api_stories-reactions'),
    path('stories/<int:pk>/record-view/', story_views.StoryRecordViewView.as_view(), name='api_stories-record-view'),

    path('friends/', FriendsListView.as_view(), name='api_friends-list'),
    path('friend-requests/send/<int:user_id>/', FriendRequestSendView.as_view(), name='api_friend-request-send'),
    path('friend-requests/', FriendRequestListView.as_view(), name='api_friend-requests-list'),
    path('friend-requests/<int:request_id>/accept/', FriendRequestAcceptView.as_view(), name='api_friend-request-accept'),
    path('friend-requests/<int:request_id>/decline/', FriendRequestDeclineView.as_view(), name='api_friend-request-decline'),
    path('friend-requests/count/', FriendRequestCountView.as_view(), name='api_friend-requests-count'),
    path('unfriend/<int:user_id>/', UnfriendView.as_view(), name='api_unfriend'),
    path('friends/search/', SearchFriendsView.as_view(), name='api_friends-search'),
    path('e2ee/me/', MyE2EEKeyView.as_view(), name='api_e2ee-me'),
    path('e2ee/users/<int:user_id>/', UserE2EEKeyView.as_view(), name='api_e2ee-user'),
    path('conversations/<int:conversation_id>/e2ee/', ConversationE2EEView.as_view(), name='api_conversation-e2ee'),
    path('conversations/', ConversationsListView.as_view(), name='api_conversations-list'),
    path('conversations/<int:other_user_id>/', ConversationView.as_view(), name='api_conversation-detail'),
    path('conversations/<int:conversation_id>/accept-request/', MessageRequestAcceptView.as_view(), name='api_message-request-accept'),
    path('conversations/<int:conversation_id>/reject-request/', MessageRequestRejectView.as_view(), name='api_message-request-reject'),
    path('messages/<int:message_id>/', MessageDetailView.as_view(), name='api_message-detail'),
    path('messages/<int:message_id>/react/', MessageReactView.as_view(), name='api_message-react'),

    #Marketplace URLs

    path('products/', ProductListView.as_view(), name='product-list'),
    path('products/friends/', FriendsProductListView.as_view(), name='friends-products'),
    path('products/<int:pk>/', ProductDetailView.as_view(), name='product-detail'),
    path('products/add/', AddProductView.as_view(), name='add-product'),
    path('currencies/', CurrencyListView.as_view(), name='currency-list'),
    path('categories/', CategoryListView.as_view(), name='category-list'),
    
    path('cart/', CartView.as_view(), name='cart'),
    path('cart/update-item/', CartItemUpdateView.as_view(), name='cart-item-update'),

    # Location endpoints for countries, states, cities
    path('locations/countries/', location_views.get_countries, name='get-countries'),
    path('locations/states/', location_views.get_states, name='get-states'),
    path('locations/cities/', location_views.get_cities, name='get-cities'),

    path('search/', GlobalSearchAPIView.as_view(), name='global-search'),

    path('my-products/', MyProductsListView.as_view(), name='my-products'),
    path('products/delete/<int:pk>/', ProductDeleteView.as_view(), name='product-delete'),
    path('products/update-status/<int:pk>/', ProductStatusUpdateView.as_view(), name='product-status-update'),
    
    path('checkout/', CheckoutView.as_view(), name='checkout'),
    path('checkout/complete/', market_views.complete_checkout, name='complete-checkout'),
    path('initialize-payment/', market_views.initialize_payment, name='initialize-payment'),
    path(
        'market/checkout-wallet/',
        market_views.market_wallet_checkout,
        name='api-market-wallet-checkout',
    ),
    path('flutterwave/webhook/', market_views.flutterwave_webhook, name='flutterwave-webhook'),
    path('mark-order-paid/', market_views.mark_order_paid, name='mark-order-paid'),
    path('manual-checkout/', manual_checkout, name='manual-checkout'),

    # Embedly wallet (virtual account) — see EMBEDLY_USE_STAGING / EMBEDLY_WAAS_API_HOST
    path('wallet/embedly/', embedly_wallet_views.EmbedlyWalletStatusView.as_view(), name='api-embedly-wallet-status'),
    path(
        'wallet/embedly/history/',
        embedly_wallet_views.EmbedlyWalletHistoryView.as_view(),
        name='api-embedly-wallet-history',
    ),
    path(
        'wallet/embedly/prefill/',
        embedly_wallet_views.EmbedlyWalletPrefillView.as_view(),
        name='api-embedly-wallet-prefill',
    ),
    path(
        'wallet/embedly/consent/',
        embedly_wallet_views.EmbedlyWalletConsentView.as_view(),
        name='api-embedly-wallet-consent',
    ),
    path(
        'wallet/embedly/provision/',
        embedly_wallet_views.EmbedlyWalletProvisionView.as_view(),
        name='api-embedly-wallet-provision',
    ),
    path(
        'wallet/embedly/operator/meta/',
        embedly_wallet_views.EmbedlyWalletOperatorMetaView.as_view(),
        name='api-embedly-wallet-operator-meta',
    ),
    path(
        'wallet/embedly/operator/auth/',
        embedly_wallet_views.EmbedlyWalletOperatorAuthView.as_view(),
        name='api-embedly-wallet-operator-auth',
    ),
    path(
        'wallet/embedly/operator/users/',
        embedly_wallet_views.EmbedlyWalletPayoutUsersView.as_view(),
        name='api-embedly-wallet-payout-users',
    ),
    path(
        'wallet/embedly/operator/user-history/',
        embedly_wallet_views.EmbedlyWalletOperatorHistoryView.as_view(),
        name='api-embedly-wallet-operator-user-history',
    ),
    path(
        'wallet/embedly/operator/banks/',
        embedly_wallet_views.EmbedlyWalletOperatorBanksView.as_view(),
        name='api-embedly-wallet-operator-banks',
    ),
    path(
        'wallet/embedly/operator/org-wallets/',
        embedly_wallet_views.EmbedlyWalletOperatorOrgWalletsView.as_view(),
        name='api-embedly-wallet-operator-org-wallets',
    ),
    path(
        'wallet/embedly/operator/wallet-to-wallet/',
        embedly_wallet_views.EmbedlyWalletOperatorWalletToWalletView.as_view(),
        name='api-embedly-wallet-operator-w2w',
    ),
    path(
        'wallet/embedly/operator/resolve-account/',
        embedly_wallet_views.EmbedlyWalletResolveAccountView.as_view(),
        name='api-embedly-wallet-operator-resolve-account',
    ),
    path(
        'wallet/embedly/operator/verify-account/',
        embedly_wallet_views.EmbedlyWalletVerifyAccountView.as_view(),
        name='api-embedly-wallet-operator-verify-account',
    ),
    path(
        'wallet/embedly/operator/payout/',
        embedly_wallet_views.EmbedlyWalletPayoutView.as_view(),
        name='api-embedly-wallet-operator-payout',
    ),
    path(
        'wallet/embedly/operator/payout-transfer-status/',
        embedly_wallet_views.EmbedlyWalletPayoutTransferStatusView.as_view(),
        name='api-embedly-wallet-operator-payout-transfer-status',
    ),
    path(
        'wallet/embedly/payout-webhook/',
        embedly_wallet_views.EmbedlyPayoutWebhookView.as_view(),
        name='api-embedly-payout-webhook',
    ),

    path('orders/', UserOrdersView.as_view(), name='user-orders'),
    path('purchases/', PurchaseHistoryView.as_view(), name='purchase-history'),
    path('sales/', market_views.my_sales, name='sales-history'),
    path('record-purchase/', CreateCompletedPurchaseView.as_view(), name='record-purchase'),
    
    # Artisan consolidated namespace (mobile + web)
    path('artisan/', include('network.api.artisan_urls')),

    # Services Marketplace (Gigs) URLs
    path('service-categories/', services_views.ServiceCategoryListView.as_view(), name='service-categories'),
    path('experts/', gigs_hire_views.ExpertListView.as_view(), name='experts-list'),
    path('experts/<int:user_id>/', gigs_hire_views.ExpertDetailView.as_view(), name='experts-detail'),
    path('gigs/', services_views.GigListView.as_view(), name='gig-list'),
    path('gigs/create/', services_views.GigCreateView.as_view(), name='gig-create'),
    path('gigs/book/', gigs_hire_views.GigDirectBookView.as_view(), name='gig-book'),
    path('gigs/my-gigs/', services_views.MyGigsView.as_view(), name='my-gigs'),
    path('gigs/<int:pk>/respond/', gigs_hire_views.GigDirectRespondView.as_view(), name='gig-respond'),
    path('gigs/<int:pk>/', services_views.GigDetailView.as_view(), name='gig-detail'),
    path('gigs/<int:pk>/fund/', services_views.GigFundingInitializeView.as_view(), name='gig-fund'),
    path('gigs/<int:pk>/fund/callback/', services_views.GigFundingCallbackView.as_view(), name='gig-fund-callback'),
    path('gigs/<int:pk>/fund/verify/', services_views.GigFundingVerifyView.as_view(), name='gig-fund-verify'),
    path('gigs/<int:pk>/complete/', services_views.GigMarkCompletedView.as_view(), name='gig-complete'),
    path('gigs/<int:pk>/report/', services_views.GigReportView.as_view(), name='gig-report'),
    path('gigs/<int:pk>/dispute/', services_views.GigDisputeCreateView.as_view(), name='gig-dispute-create'),
    path('gigs/recommended/', services_views.RecommendedGigsView.as_view(), name='recommended-gigs'),
    path('gigs/<int:gig_id>/conversation/<int:freelancer_id>/', services_views.GigConversationView.as_view(), name='gig-conversation'),
    path('gigs/<int:gig_id>/messages/<int:other_user_id>/', services_views.GigChatMessagesView.as_view(), name='gig-chat-messages'),
    path('gig-profile/', services_views.GigProfileView.as_view(), name='gig-profile'),
    path('gig-profile/<int:user_id>/', services_views.GigProfileView.as_view(), name='gig-profile-user'),
    path('gig-applications/', services_views.GigApplicationListView.as_view(), name='gig-application-list'),
    path('gig-applications/create/', services_views.GigApplicationCreateView.as_view(), name='gig-application-create'),
    path('gig-applications/<int:application_id>/accept/', services_views.GigApplicationAcceptView.as_view(), name='gig-application-accept'),
    path('gig-applications/<int:application_id>/reject/', services_views.GigApplicationRejectView.as_view(), name='gig-application-reject'),
    
    # Service Profile URLs
    path('service-profile/', services_views.ServiceProfileView.as_view(), name='service-profile'),
    path('service-profile/<int:user_id>/', services_views.ServiceProfileView.as_view(), name='service-profile-user'),
    path('service-skills/', services_views.ServiceSkillListView.as_view(), name='service-skills'),
    path('service-skills/<int:pk>/', services_views.ServiceSkillDetailView.as_view(), name='service-skill-detail'),
    path('service-portfolio/', services_views.ServicePortfolioListView.as_view(), name='service-portfolio'),
    path('service-portfolio/<int:pk>/', services_views.ServicePortfolioDetailView.as_view(), name='service-portfolio-detail'),
    path('service-portfolio/<int:portfolio_id>/images/', services_views.ServicePortfolioImageCreateView.as_view(), name='service-portfolio-image-create'),
    path('service-portfolio-images/<int:pk>/', services_views.ServicePortfolioImageDeleteView.as_view(), name='service-portfolio-image-delete'),
    path('service-reviews/', services_views.ServiceReviewListView.as_view(), name='service-reviews'),
    path('service-reviews/<int:user_id>/', services_views.ServiceReviewListView.as_view(), name='service-reviews-user'),
    path('service-reviews/create/', services_views.ServiceReviewListView.as_view(), name='service-reviews-create'),
    
    # Artisans URLs (legacy aliases — prefer /api/artisan/)
    path('artisans/', artisan_views.ArtisanDirectoryListView.as_view(), name='artisan-directory-legacy'),
    path('artisan-skills/', artisan_views.ArtisanSkillListView.as_view(), name='artisan-skills'),
    path('artisan-custom-skills/', artisan_views.ArtisanCustomSkillView.as_view(), name='artisan-custom-skills'),
    path('artisan-custom-skills/<int:pk>/', artisan_views.ArtisanCustomSkillView.as_view(), name='artisan-custom-skill-delete'),
    path('artisan-profile/', artisan_views.ArtisanProfileView.as_view(), name='artisan-profile'),
    path('artisan-profile/<int:user_id>/', artisan_views.ArtisanProfileView.as_view(), name='artisan-profile-user'),
    path('artisan-work-photos/', artisan_views.ArtisanWorkPhotoListCreateView.as_view(), name='artisan-work-photos'),
    path('artisan-work-photos/<int:pk>/', artisan_views.ArtisanWorkPhotoDeleteView.as_view(), name='artisan-work-photo-delete'),
    path('artisan-work-videos/', artisan_views.ArtisanWorkVideoListCreateView.as_view(), name='artisan-work-videos'),
    path('artisan-work-videos/<int:pk>/', artisan_views.ArtisanWorkVideoDeleteView.as_view(), name='artisan-work-video-delete'),
    path('client-requests/', artisan_views.ClientRequestListView.as_view(), name='client-requests'),
    path('client-requests/create/', artisan_views.ClientRequestCreateView.as_view(), name='client-request-create'),
    path('client-requests/<int:pk>/', artisan_views.ClientRequestDetailView.as_view(), name='client-request-detail'),
    path('client-requests/<int:pk>/apply/', artisan_views.ClientRequestApplyView.as_view(), name='client-request-apply'),
    path('artisan-match/', artisan_views.MatchArtisansView.as_view(), name='artisan-match'),
    
    # Job Board URLs
    path('job-categories/', jobs_views.JobCategoryListView.as_view(), name='job-categories'),
    path('jobs/', jobs_views.JobListingListView.as_view(), name='job-list'),
    path('jobs/create/', jobs_views.JobListingCreateView.as_view(), name='job-create'),
    path('jobs/my-jobs/', jobs_views.MyJobListingsView.as_view(), name='my-job-listings'),
    path('jobs/<int:pk>/', jobs_views.JobListingDetailView.as_view(), name='job-detail'),
    path('jobs/<int:pk>/close/', jobs_views.JobListingCloseView.as_view(), name='job-close'),
    path('job-applications/', jobs_views.JobApplicationListView.as_view(), name='job-application-list'),
    path('job-applications/create/', jobs_views.JobApplicationCreateView.as_view(), name='job-application-create'),
    path('job-applications/<int:application_id>/update-status/', jobs_views.JobApplicationUpdateStatusView.as_view(), name='job-application-update-status'),
    
    # Platform Safety URLs
    path('policy-warning/', safety_views.GetPolicyWarningView.as_view(), name='policy-warning'),
    path('policy-acceptances/', safety_views.PolicyAcceptanceListView.as_view(), name='policy-acceptances'),
    path('fraud-reports/', safety_views.FraudReportListView.as_view(), name='fraud-reports'),
    path('fraud-reports/create/', safety_views.FraudReportCreateView.as_view(), name='fraud-report-create'),
    
    # Escrow Payment URLs
    path('escrow/initialize/<int:gig_id>/', escrow_views.InitializeEscrowPaymentView.as_view(), name='escrow-initialize'),
    path('escrow/verify/', escrow_views.VerifyEscrowPaymentView.as_view(), name='escrow-verify'),
    path('escrow/<int:escrow_id>/', escrow_views.EscrowDetailView.as_view(), name='escrow-detail'),
    path('escrow/<int:escrow_id>/release/', escrow_views.ReleaseEscrowView.as_view(), name='escrow-release'),
    path('escrow/<int:escrow_id>/refund/', escrow_views.RefundEscrowView.as_view(), name='escrow-refund'),
    
    # Crowdfunding URLs
    path('campaign-categories/', crowdfunding_views.CampaignCategoryListView.as_view(), name='campaign-categories'),
    path('campaigns/', crowdfunding_views.CampaignListView.as_view(), name='campaign-list'),
    path('campaigns/create/', crowdfunding_views.CampaignCreateView.as_view(), name='campaign-create'),
    path('campaigns/my-campaigns/', crowdfunding_views.MyCampaignsView.as_view(), name='my-campaigns'),
    path('campaigns/<int:pk>/', crowdfunding_views.CampaignDetailView.as_view(), name='campaign-detail'),
    path('campaigns/<int:pk>/update/', crowdfunding_views.CampaignUpdateView.as_view(), name='campaign-update'),
    path('campaigns/<int:pk>/submit/', crowdfunding_views.CampaignSubmitForReviewView.as_view(), name='campaign-submit'),
    path('campaigns/<int:campaign_id>/evidence/', crowdfunding_views.CampaignEvidenceCreateView.as_view(), name='campaign-evidence-create'),
    path('campaign-evidence/<int:pk>/', crowdfunding_views.CampaignEvidenceDeleteView.as_view(), name='campaign-evidence-delete'),
    path('donations/', crowdfunding_views.DonationListView.as_view(), name='donation-list'),
    path('donations/create/', crowdfunding_views.DonationCreateView.as_view(), name='donation-create'),
    path('donations/<int:donation_id>/verify/', crowdfunding_views.DonationVerifyView.as_view(), name='donation-verify'),
    path('campaign-updates/', crowdfunding_views.CampaignUpdateListView.as_view(), name='campaign-update-list'),
    path('campaign-updates/create/', crowdfunding_views.CampaignUpdateCreateView.as_view(), name='campaign-update-create'),
    path('campaign-comments/', crowdfunding_views.CampaignCommentListView.as_view(), name='campaign-comment-list'),
    path('campaign-comments/create/', crowdfunding_views.CampaignCommentCreateView.as_view(), name='campaign-comment-create'),
    path('withdrawal-requests/', crowdfunding_views.WithdrawalRequestListView.as_view(), name='withdrawal-request-list'),
    path('withdrawal-requests/create/', crowdfunding_views.WithdrawalRequestCreateView.as_view(), name='withdrawal-request-create'),
    path('campaign-reports/create/', crowdfunding_views.CampaignReportCreateView.as_view(), name='campaign-report-create'),
    
    # Admin URLs
    path('admin/campaigns/', crowdfunding_views.CampaignAdminListView.as_view(), name='admin-campaign-list'),
    path('admin/campaigns/<int:pk>/approve/', crowdfunding_views.CampaignAdminApproveView.as_view(), name='admin-campaign-approve'),
    path('admin/campaigns/<int:pk>/reject/', crowdfunding_views.CampaignAdminRejectView.as_view(), name='admin-campaign-reject'),
    path('admin/campaigns/<int:pk>/suspend/', crowdfunding_views.CampaignAdminSuspendView.as_view(), name='admin-campaign-suspend'),
    path('admin/withdrawals/', crowdfunding_views.WithdrawalRequestAdminListView.as_view(), name='admin-withdrawal-list'),
    path('admin/withdrawals/<int:pk>/approve/', crowdfunding_views.WithdrawalRequestAdminApproveView.as_view(), name='admin-withdrawal-approve'),
    path('admin/withdrawals/<int:pk>/reject/', crowdfunding_views.WithdrawalRequestAdminRejectView.as_view(), name='admin-withdrawal-reject'),
    
    path('auction/floor/', auction_api.AuctionFloorView.as_view(), name='api-auction-floor'),
    path('auction/lots/<int:pk>/bid/', auction_api.AuctionLotBidView.as_view(), name='api-auction-bid'),
    path('auction/lots/<int:pk>/state/', auction_api.AuctionLotStateView.as_view(), name='api-auction-state'),
    path('auction/lots/<int:pk>/watch/', auction_api.AuctionWatchView.as_view(), name='api-auction-watch'),
    path('auction/lots/<int:pk>/pay-wallet/', auction_api.AuctionPayWalletView.as_view(), name='api-auction-pay-wallet'),
    path('ops/client-error/', OpsClientErrorView.as_view(), name='api-ops-client-error'),

    path('app-version/', views.get_app_version, name='app-version'),
    
    path('', include(router.urls)),
]