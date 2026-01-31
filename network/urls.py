from django.contrib.auth import views as auth_views
from django.urls import path, include
from . import views, custom_context_processors, web_views, landing_views, seo_views

urlpatterns = [
    # Marketing landing page (web app disabled for now)
    path("", landing_views.landing, name="landing"),
    # SEO endpoints (homepage only)
    path("robots.txt", seo_views.robots_txt, name="robots_txt"),
    path("sitemap.xml", seo_views.sitemap_xml, name="sitemap_xml"),
    # Google Search Console HTML verification
    path("google8204e97edd9de40d.html", seo_views.google_html_verification, name="google_html_verification"),
    # Old web homepage retained for later (blocked by lockdown middleware)
    path("app/", views.index, name="index"),
    path(".well-known/assetlinks.json", views.assetlinks, name="assetlinks"),
    path("friends", views.friends_list, name="friends_list"),
    path("myfollowing", views.myfollowing, name='myfollowing'),
    path('user_connections', custom_context_processors.user_connections, name='user_connections'),
    path("load_posts/", views.load_posts, name="load_posts"), 
    path("group_load_posts/", views.group_load_posts, name="group_load_posts"), 
    path("terms", views.terms, name="terms"),
    path("privacy-policy", views.privacy_policy, name="privacy_policy"),
    path("delete-account", views.delete_account, name="delete_account"),
    path("csae-policy", views.csae, name="csae"),
    path("newpost", views.newPost, name="newPost"),
    path('post/<int:post_id>/delete/', views.delete_post, name="delete_post"),
    path('post_comment/<int:comment_id>/delete/', views.delete_comment, name="delete_comment"),
    path('group_post_comment/<int:group_comment_id>/delete/', views.delete_group_post_comment, name="delete_group_post_comment"),
    path('group_post/<int:group_post_id>/delete/', views.delete_group_post, name="delete_group_post"),
    path('groups/create/', views.create_group, name='create_group'),
    path('groups/<int:group_id>/join/', views.join_group, name='join_group'),
    path('groups/<int:group_id>/', views.group_detail, name='group_detail'),
    path('group_post/<int:group_id>/', views.group_newPost, name='group_newPost'),
    path('group_addComment/<int:post_id>/', views.group_addComment, name='group_addComment'),
    path('my_groups/', views.my_groups_view, name='my_groups'),
    path('joined_groups/', views.joined_groups_view, name='joined_groups'),
    path('group/<int:group_id>/delete/', views.delete_group_view, name='delete_group'),
    path('search/', views.search, name='search'),
    path('group/<int:group_id>/exit/', views.exit_group_view, name='exit_group'),
    path("post_content/<int:post_id>", views.post_content, name="post_content"),
    path("group_post_content/<int:post_id>", views.group_post_content, name="group_post_content"),
    # Public deep-link entrypoints (open in app)
    path("product/<int:product_id>", views.product_link, name="product_link"),
    # Support both /reel/<id> and /reels/<id> (Play Console commonly tests /reels/<id>)
    path("reel/<int:reel_id>", views.reel_link, name="reel_link"),
    path("reels/<int:reel_id>/", views.reel_link, name="reels_link"),
    path("post/<int:post_id>", views.post_link, name="post_link"),
    path("post_image/<int:post_id>", views.post_image, name="post_image"),
    path('profile_pic/<int:user_id>/', views.profile_pic, name="profile_pic"),
    path('profile/<int:user_id>/', views.profile, name="profile"),
    path('edit_profile/<int:user_id>/', views.edit_profile, name="edit_profile"),
    path('chat/', views.chat, name="chat"),
    path('chat/<int:user_id>/', views.chat, name="chat_user"),
    path('addComment/<int:post_id>', views.addComment, name='addComment'),
    path("follow", views.follow, name="follow"),
    path("unfollow", views.unfollow, name="unfollow"),
    path("following", views.following, name="following"),
    path("like_count", views.like_count, name="like_count"),
    path('share_post', views.share_post, name='share_post'),
    path('group_share', views.group_share, name="group_share"),
    path("edit/<int:post_id>", views.edit, name="edit"),
    path("post_add_or_remove_reaction/<int:post_id>/<str:reaction_type>/", views.post_add_or_remove_reaction, name="post_add_or_remove_reaction"),
    path("group_add_or_remove_reaction/<int:post_id>/<str:reaction_type>/", views.group_add_or_remove_reaction, name="group_add_or_remove_reaction"),
    path("general_library", views.general_library, name="general_library"),
    path("my_library", views.my_library, name="my_library"),
    path("view_video/<int:video_id>/", views.view_video, name="view_video"),
    path("view_document/<int:document_id>/", views.view_document, name="view_document"),
    path("upload_document/", views.upload_document, name="upload_document"),
    path("upload_video/", views.upload_video, name="upload_video"),
    path('category/<str:category_name>/', views.category_detail, name='category_detail'),
    path('add_to_favorites/<int:item_id>/<str:item_type>/', views.add_to_favorites, name='add_to_favorites'),
    path('forum/', views.forum, name='forum'),
    path('forum/create_topic/', views.create_topic, name='create_topic'),
    path('forum/topic/<int:topic_id>/', views.view_topic, name='view_topic'),
    path('forum/topic/<int:topic_id>/add_post/', views.add_forum_post, name='add_forum_post'),
    path('new_announcement', views.new_announcement, name="new_announcement"),
    path("announcements", views.announcements, name="announcements"),
    path('all_groups/', views.all_groups, name='all_groups'),
    path("login", views.login_view, name="network_login"),
    path("logout", views.logout_view, name="network_logout"),
    path("register", views.register, name="network_register"),
    path('password_reset/',auth_views.PasswordResetView.as_view(),name='password_reset'),
    path('password_reset/done/',auth_views.PasswordResetDoneView.as_view(),name='password_reset_done'),
    path('reset/<uidb64>/<token>/',auth_views.PasswordResetConfirmView.as_view(),name='password_reset_confirm'),
    path('reset/done/',auth_views.PasswordResetCompleteView.as_view(),name='password_reset_complete'),
    # Include the URLs from auctions_urls.py, market and mobile app
    path("auctions/", include("network.urls_auctions")),
    path("market/", include("network.urls_market")),
    
    path('api/', include('network.api.urls')),
    
    # Web App URLs (replicates mobile app)
    path('web/', web_views.web_home, name='web_home'),
    path('web/marketplace/', web_views.web_marketplace, name='web_marketplace'),
    path('web/product/<int:product_id>/', web_views.web_product_detail, name='web_product_detail'),
    path('web/profile/<int:user_id>/', web_views.web_profile, name='web_profile'),
    path('web/profile/', web_views.web_profile, name='web_profile_current'),
    path('web/messages/', web_views.web_messages, name='web_messages'),
    path('web/search/', web_views.web_search, name='web_search'),
    path('web/notifications/', web_views.web_notifications, name='web_notifications'),
    path('web/cart/', web_views.web_cart, name='web_cart'),
    path('web/my-suq/', web_views.web_my_suq, name='web_my_suq'),
    path('web/settings/', web_views.web_settings, name='web_settings'),
    path('web/add-product/', web_views.web_add_product, name='web_add_product'),
    path('web/edit-profile/', web_views.web_edit_profile, name='web_edit_profile'),
    path('web/active-listings/', web_views.web_active_listings, name='web_active_listings'),
    path('web/my-sales/', web_views.web_my_sales, name='web_my_sales'),
    path('web/my-orders/', web_views.web_my_orders, name='web_my_orders'),



]




