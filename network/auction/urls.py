from django.urls import path

from network.auction import api_views, views

urlpatterns = [
    path("", views.home, name="auction_home"),
    path("discover/", views.discover, name="auction_discover"),
    path("upcoming/", views.upcoming, name="auction_upcoming"),
    path("live/", views.live_auctions, name="auction_live"),
    path("how-it-works/", views.how_it_works, name="auction_how"),
    path("lot/<int:pk>/", views.lot_detail, name="auction_lot"),
    path("login/", views.auction_login, name="auction_login"),
    path("me/", views.mine, name="auction_mine"),
    path("sell/", views.sell, name="auction_sell"),
    path("sell/<int:pk>/", views.sell_status, name="auction_sell_status"),
    path("staff/", views.staff_home, name="auction_staff"),
    path("staff/<int:pk>/", views.staff_review, name="auction_staff_review"),
]
