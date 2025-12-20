"""
Web App Views - Replicates mobile app functionality using API endpoints
Uses market_views and views from API folder
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.contrib.auth import login, logout
from django.urls import reverse
import requests
from django.conf import settings

# Brand Colors
BRAND_BROWN = '#654321'
BRAND_YELLOW = '#fee367'
BRAND_DARK_GREEN = '#354b32'

@login_required
def web_home(request):
    """Main feed page - replicates mobile app homepage"""
    return render(request, 'web/home.html', {
        'brand_brown': BRAND_BROWN,
        'brand_yellow': BRAND_YELLOW,
        'brand_dark_green': BRAND_DARK_GREEN,
    })

@login_required
def web_marketplace(request):
    """Marketplace page - replicates mobile app marketplace"""
    return render(request, 'web/marketplace.html', {
        'brand_brown': BRAND_BROWN,
        'brand_yellow': BRAND_YELLOW,
        'brand_dark_green': BRAND_DARK_GREEN,
    })

@login_required
def web_product_detail(request, product_id):
    """Product detail page"""
    return render(request, 'web/product_detail.html', {
        'product_id': product_id,
        'brand_brown': BRAND_BROWN,
        'brand_yellow': BRAND_YELLOW,
        'brand_dark_green': BRAND_DARK_GREEN,
    })

@login_required
def web_profile(request, user_id=None):
    """User profile page"""
    if not user_id:
        user_id = request.user.id
    return render(request, 'web/profile.html', {
        'user_id': user_id,
        'brand_brown': BRAND_BROWN,
        'brand_yellow': BRAND_YELLOW,
        'brand_dark_green': BRAND_DARK_GREEN,
    })

@login_required
def web_messages(request):
    """Messages/Chat page"""
    return render(request, 'web/messages.html', {
        'brand_brown': BRAND_BROWN,
        'brand_yellow': BRAND_YELLOW,
        'brand_dark_green': BRAND_DARK_GREEN,
    })

@login_required
def web_search(request):
    """Search page"""
    return render(request, 'web/search.html', {
        'brand_brown': BRAND_BROWN,
        'brand_yellow': BRAND_YELLOW,
        'brand_dark_green': BRAND_DARK_GREEN,
    })

@login_required
def web_notifications(request):
    """Notifications page"""
    return render(request, 'web/notifications.html', {
        'brand_brown': BRAND_BROWN,
        'brand_yellow': BRAND_YELLOW,
        'brand_dark_green': BRAND_DARK_GREEN,
    })

@login_required
def web_cart(request):
    """Shopping cart page"""
    return render(request, 'web/cart.html', {
        'brand_brown': BRAND_BROWN,
        'brand_yellow': BRAND_YELLOW,
        'brand_dark_green': BRAND_DARK_GREEN,
    })

@login_required
def web_my_suq(request):
    """My Suq page - user's marketplace hub"""
    return render(request, 'web/my_suq.html', {
        'brand_brown': BRAND_BROWN,
        'brand_yellow': BRAND_YELLOW,
        'brand_dark_green': BRAND_DARK_GREEN,
    })

@login_required
def web_settings(request):
    """Settings page"""
    return render(request, 'web/settings.html', {
        'brand_brown': BRAND_BROWN,
        'brand_yellow': BRAND_YELLOW,
        'brand_dark_green': BRAND_DARK_GREEN,
    })

@login_required
def web_add_product(request):
    """Add new product page"""
    return render(request, 'web/add_product.html', {
        'brand_brown': BRAND_BROWN,
        'brand_yellow': BRAND_YELLOW,
        'brand_dark_green': BRAND_DARK_GREEN,
    })

@login_required
def web_edit_profile(request):
    """Edit profile page"""
    return render(request, 'web/edit_profile.html', {
        'brand_brown': BRAND_BROWN,
        'brand_yellow': BRAND_YELLOW,
        'brand_dark_green': BRAND_DARK_GREEN,
    })

@login_required
def web_active_listings(request):
    """Active listings page"""
    return render(request, 'web/active_listings.html', {
        'brand_brown': BRAND_BROWN,
        'brand_yellow': BRAND_YELLOW,
        'brand_dark_green': BRAND_DARK_GREEN,
    })

@login_required
def web_my_sales(request):
    """My sales page"""
    return render(request, 'web/my_sales.html', {
        'brand_brown': BRAND_BROWN,
        'brand_yellow': BRAND_YELLOW,
        'brand_dark_green': BRAND_DARK_GREEN,
    })

@login_required
def web_my_orders(request):
    """My orders page"""
    return render(request, 'web/my_orders.html', {
        'brand_brown': BRAND_BROWN,
        'brand_yellow': BRAND_YELLOW,
        'brand_dark_green': BRAND_DARK_GREEN,
    })

