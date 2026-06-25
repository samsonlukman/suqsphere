# market/views.py
from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Case, IntegerField, Q, Value, When
from django.shortcuts import render, get_object_or_404, redirect
from decimal import ROUND_HALF_UP, Decimal
from network.models import *
from network.moderation_utils import filter_product_reviews_for_viewer, filter_products_for_viewer
from django.core.mail import send_mail
from network.email_service import EmailService
import traceback
from .serializers import *
from rest_framework import viewsets, permissions
from rest_framework.generics import ListAPIView
from rest_framework.parsers import MultiPartParser, FormParser
from django.db.models import Q
from rest_framework import generics
from network.notifications.service import NotificationService
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.throttling import ScopedRateThrottle
from django.conf import settings
from django.http import HttpResponse
from django.utils import timezone
from rest_framework.authentication import SessionAuthentication
from .authentication import LenientTokenAuthentication
from network.cart_utils import (
    cart_has_other_states_than,
    compute_cart_pricing,
    group_cart_items_by_state,
)
from network.suqsphere_shirt import (
    ALLOWED_SHIRT_COLORS,
    ALLOWED_SHIRT_SIZES,
    is_suqsphere_shirt_product,
    normalize_shirt_color,
    normalize_shirt_size,
    suqsphere_shirt_cart_validation_error,
)
from network.embedly_client import EmbedlyAPIError, EmbedlyClient
from network.embedly_service import _org_hub_account_digits, wallet_status_for_user
import uuid
# Ensure Product, ProductSerializer are imported from their respective locations
from django.db.models import Q
from rest_framework import generics
# Ensure Product, ProductSerializer are imported from their respective locations


def _friendly_market_wallet_checkout_error(raw: str) -> str | None:
    """
    Embedly/partner APIs sometimes return a generic “payment method no longer available” style
    message when the app or channel is outdated. Replace with copy that tells users to update.
    """
    if not raw or not isinstance(raw, str):
        return None
    low = raw.strip().lower()
    if "no longer available" not in low:
        return None
    if (
        "payment method" in low
        or "suqsphere wallet" in low
        or ("pay" in low and "wallet" in low)
        or ("checkout" in low and "wallet" in low)
    ):
        return (
            "Your SuqSphere app version does not support this checkout. "
            "Update SuqSphere from the Play Store or App Store, then pay with your SuqSphere wallet at checkout."
        )
    return None


# --- Legacy marketplace routes (still wired on some servers’ urls.py) -----------------
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def complete_checkout(request):
    """Legacy card/Flutterwave completion path; market checkout is wallet-based now."""
    return HttpResponse(status=status.HTTP_410_GONE)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def initialize_payment(request):
    """Legacy card payment init; removed in favour of wallet checkout."""
    return HttpResponse(status=status.HTTP_410_GONE)


@api_view(["POST"])
@permission_classes([AllowAny])
def flutterwave_webhook(request):
    """Legacy Flutterwave webhook — does not modify orders; requires valid verif-hash."""
    secret = (getattr(settings, "FLW_SECRET_KEY", None) or "").strip()
    verif = (request.headers.get("verif-hash") or request.META.get("HTTP_VERIF_HASH") or "").strip()
    if not secret or "PLACEHOLDER" in secret.upper() or verif != secret:
        return Response({"status": "unauthorized"}, status=status.HTTP_401_UNAUTHORIZED)
    return Response({"status": "ignored"}, status=status.HTTP_200_OK)


class CategoryListView(ListAPIView):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer


class ProductListView(generics.ListAPIView):
    """
    API view for listing all products. Supports comprehensive search and filtering.
    """
    # NOTE: Keep the base queryset clean for safety and performance
    queryset = Product.objects.filter(is_active=True, is_sold_out=False).order_by('-created_at')
    serializer_class = ProductSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        queryset = super().get_queryset()
        query_params = self.request.query_params

        # --- 1. Text Search (Includes Title, Description, Category, Seller, State) ---
        search_query = query_params.get('search', None)
        if search_query:
            # Apply search across multiple fields (case-insensitive containment)
            queryset = queryset.filter(
                Q(title__icontains=search_query) | 
                Q(description__icontains=search_query) |
                # The field name for searching by category is the relationship field: 'category__categoryName'
                Q(category__categoryName__icontains=search_query) |  
                Q(seller__username__icontains=search_query) |        
                Q(state__icontains=search_query)                    
            ).distinct() # Use .distinct() to prevent duplicate results from Q lookups

        # --- 2. Simple Filters (Exact/Specific Match) ---
        
        # Category Filter (This one works)
        category_id = query_params.get('category_id', None)
        if category_id:
            # We convert the value to an integer for a strict ID comparison, though Django handles string-to-int conversion usually.
            queryset = queryset.filter(category__id=category_id) 
        
        # Seller Filter
        seller_id = query_params.get('seller_id', None)
        if seller_id:
            try:
                queryset = queryset.filter(seller__id=int(seller_id))
            except ValueError:
                print(f"DEBUG: Invalid seller_id filter value received: seller_id={seller_id}")
                pass
            
        # State Filter (Must match the state short code, e.g., 'LAGOS')
        state = query_params.get('state', None)
        if state:
            # Use __iexact for case-insensitive exact match
            queryset = queryset.filter(state__iexact=state) 
            
        is_featured = query_params.get('is_featured', None)
        if is_featured in ['true', 'True', '1']:
            queryset = queryset.filter(is_featured=True)

        # --- 3. Range Filters (Price & Stock) ---
        
        # Price Range
        min_price = query_params.get('min_price', None)
        max_price = query_params.get('max_price', None)

        try:
            if min_price:
                # Convert to float and filter: price greater than or equal to (gte)
                queryset = queryset.filter(price__gte=float(min_price))
            if max_price:
                # Convert to float and filter: price less than or equal to (lte)
                queryset = queryset.filter(price__lte=float(max_price))
        except ValueError:
             # Log the error but continue without the price filter
             print(f"DEBUG: Invalid price filter value received: min={min_price}, max={max_price}")
             pass

        # Stock Quantity
        min_stock = query_params.get('min_stock', None)
        if min_stock:
            try:
                # Convert to integer and filter: stock greater than or equal to (gte)
                queryset = queryset.filter(stock_quantity__gte=int(min_stock))
            except ValueError:
                print(f"DEBUG: Invalid stock filter value received: min_stock={min_stock}")
                pass 
                
        # IMPORTANT: You must return the filtered queryset
        queryset = filter_products_for_viewer(queryset, self.request.user if self.request.user.is_authenticated else None)
        user = self.request.user
        if user.is_authenticated and getattr(user, 'state', None):
            st = user.state
            queryset = queryset.annotate(
                _same_state=Case(
                    When(state=st, then=Value(0)),
                    default=Value(1),
                    output_field=IntegerField(),
                )
            ).order_by('_same_state', '-created_at')
        return queryset
    

class ProductDetailView(generics.RetrieveAPIView):
    """
    API view for a single product.
    """
    queryset = Product.objects.filter(moderation_removed=False)
    serializer_class = ProductSerializer

    def retrieve(self, request, *args, **kwargs):
        # If someone opens the API URL in a browser, send them to the canonical deep link.
        accept = (request.META.get("HTTP_ACCEPT") or "").lower()
        if "text/html" in accept:
            product_id = kwargs.get("pk")
            return redirect(f"/product/{product_id}")
        return super().retrieve(request, *args, **kwargs)

class AddProductView(APIView):
    """
    API view for adding a new product with multiple image uploads and address fields.
    Only users in Nigeria can add products.
    """
    permission_classes = [IsAuthenticated]
    authentication_classes = [LenientTokenAuthentication, SessionAuthentication]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, *args, **kwargs):
        # Check if user is in Nigeria
        user_country = getattr(request.user, 'country', 'Nigeria') or 'Nigeria'
        if user_country.lower() != 'nigeria':
            return Response(
                {'error': 'Marketplace features are currently only available to users in Nigeria. We are working on expanding to other countries soon.'},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = ProductSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            product = serializer.save()

            # Notify ALL users (except seller): "New product posted" with product name and image
            base_url = getattr(settings, 'FRONTEND_URL', None) or 'https://suqsphere.com'
            first_img = product.images.first()
            product_image_url = None
            if first_img and first_img.image:
                u = first_img.image.url
                product_image_url = u if u.startswith('http') else (base_url.rstrip('/') + (u if u.startswith('/') else '/' + u))
            all_recipients = User.objects.exclude(id=request.user.id)
            for recipient in all_recipients:
                NotificationService.create(
                    recipient=recipient,
                    sender=request.user,
                    notification_type='new_product',
                    message=f"{request.user.username} posted a new product: {product.title}",
                    metadata={'product_id': product.id},
                    push_extra={
                        'product_name': product.title,
                        'product_image_url': product_image_url,
                    }
                )

            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
class ProductDeleteView(generics.DestroyAPIView):
    """
    API view to delete a product.
    Only the owner of the product can delete it.
    """
    queryset = Product.objects.all()
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        # Ensure only the owner can see and delete their own products
        return self.queryset.filter(seller=self.request.user)
    
class ProductStatusUpdateView(generics.UpdateAPIView):
    """
    API view to toggle the active status of a product.
    """
    queryset = Product.objects.all()
    permission_classes = [IsAuthenticated]
    serializer_class = ProductSerializer

    def get_queryset(self):
        # Ensure only the owner can update their own products
        return self.queryset.filter(seller=self.request.user)

class MyProductsListView(generics.ListAPIView):
    """
    API view to list all products owned by the authenticated user.
    """
    permission_classes = [IsAuthenticated]
    serializer_class = ProductSerializer

    def get_queryset(self):
        return Product.objects.filter(seller=self.request.user).order_by('-created_at')


class FriendsProductListView(APIView):
    """
    API view to get products from a user's friends.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user

        # Get users followed by the current user
        following_ids = Follow.objects.filter(follower=user).values_list('following_id', flat=True)

        # Get users who follow the current user
        followers_ids = Follow.objects.filter(following=user).values_list('follower_id', flat=True)

        # Find the intersection to get friends (mutually followed users)
        friends_ids = set(following_ids).intersection(followers_ids)

        # Get products from sellers who are friends of the current user
        products = Product.objects.filter(seller__id__in=friends_ids, is_active=True).order_by('-created_at')

        serializer = ProductSerializer(products, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

class CartView(APIView):
    """
    API view for the user's shopping cart.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        cart, created = Cart.objects.get_or_create(user=request.user)
        serializer = CartSerializer(cart, context={'request': request})
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request):
        # Check if user is in Nigeria
        user_country = getattr(request.user, 'country', 'Nigeria') or 'Nigeria'
        if user_country.lower() != 'nigeria':
            return Response(
                {'error': 'Adding items to cart is currently only available to users in Nigeria. We are working on expanding to other countries soon.'},
                status=status.HTTP_403_FORBIDDEN
            )
        if user_country.lower() == 'nigeria' and not getattr(request.user, 'state', None):
            return Response(
                {
                    'error': 'Please set your state in your profile before adding items to the cart.',
                    'code': 'profile_state_required',
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        product_id = request.data.get('product_id')
        quantity = request.data.get('quantity', 1)
        try:
            quantity = int(quantity)
        except (TypeError, ValueError):
            quantity = 1
        if quantity < 1:
            return Response({'error': 'quantity must be at least 1'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            product = Product.objects.get(id=product_id, is_active=True, is_sold_out=False)
        except Product.DoesNotExist:
            return Response({'error': 'Product not found or unavailable'}, status=status.HTTP_404_NOT_FOUND)

        size_norm = ""
        color_norm = ""
        if is_suqsphere_shirt_product(product):
            size_norm = normalize_shirt_size(request.data.get("shirt_size"))
            color_norm = normalize_shirt_color(request.data.get("shirt_color"))
            if size_norm not in ALLOWED_SHIRT_SIZES:
                return Response(
                    {"error": "Choose a shirt size: L or XL."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if color_norm not in ALLOWED_SHIRT_COLORS:
                return Response(
                    {"error": "Choose a shirt color: Green, Yellow, or Brown."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        cart, created = Cart.objects.get_or_create(user=request.user)
        different_state_notice = None
        if cart.items.exists() and cart_has_other_states_than(cart, product):
            different_state_notice = (
                'This item is from a different location. It will be processed as a separate order.'
            )

        cart_item, item_created = CartItem.objects.get_or_create(
            cart=cart,
            product=product,
            shirt_size=size_norm,
            shirt_color=color_norm,
            defaults={"quantity": quantity},
        )

        if not item_created:
            cart_item.quantity += quantity
            cart_item.save()

        payload = CartSerializer(cart, context={'request': request}).data
        if different_state_notice:
            payload['different_state_notice'] = different_state_notice
        return Response(payload, status=status.HTTP_200_OK)

    def delete(self, request):
        cart_item_id = request.data.get("cart_item_id")
        product_id = request.data.get("product_id")
        if cart_item_id is not None:
            qs = CartItem.objects.filter(cart__user=request.user, pk=cart_item_id)
            if not qs.exists():
                return Response({'error': 'Item not found in cart'}, status=status.HTTP_404_NOT_FOUND)
            qs.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)
        if product_id is not None:
            qs = CartItem.objects.filter(cart__user=request.user, product_id=product_id)
            n = qs.count()
            if n == 0:
                return Response({'error': 'Item not found in cart'}, status=status.HTTP_404_NOT_FOUND)
            if n > 1:
                return Response(
                    {
                        'error': 'Multiple variants of this product are in your cart. '
                        'Open the cart and remove the line using the remove button for that variant.'
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )
            qs.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)
        return Response({'error': 'cart_item_id or product_id is required'}, status=status.HTTP_400_BAD_REQUEST)
        

class CartItemUpdateView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, *args, **kwargs):
        cart_item_id = request.data.get("cart_item_id")
        product_id = request.data.get("product_id")
        try:
            if cart_item_id is not None:
                cart_item = CartItem.objects.get(cart__user=request.user, pk=cart_item_id)
            elif product_id is not None:
                qs = CartItem.objects.filter(cart__user=request.user, product_id=product_id)
                if qs.count() > 1:
                    return Response(
                        {
                            'error': 'Multiple cart lines for this product. Open the cart and use quantity controls there, '
                            'or pass cart_item_id from each line.'
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )
                cart_item = qs.get()
            else:
                return Response(
                    {'error': 'cart_item_id or product_id is required'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        except CartItem.DoesNotExist:
            return Response({'error': 'Cart item not found'}, status=status.HTTP_404_NOT_FOUND)

        new_quantity = request.data.get('quantity')
        try:
            new_quantity = int(new_quantity)
        except (TypeError, ValueError):
            return Response({'error': 'Quantity must be a number'}, status=status.HTTP_400_BAD_REQUEST)
        if new_quantity < 1:
            return Response({'error': 'Quantity must be at least 1'}, status=status.HTTP_400_BAD_REQUEST)

        if new_quantity > cart_item.product.stock_quantity:
            return Response({'error': 'Cannot add more than available stock'}, status=status.HTTP_400_BAD_REQUEST)

        cart_item.quantity = new_quantity
        cart_item.save()
        return Response(CartItemSerializer(cart_item).data, status=status.HTTP_200_OK)

class CheckoutView(APIView):
    """
    Handles the checkout process.
    """
    permission_classes = [IsAuthenticated]
    throttle_scope = "checkout"

    @transaction.atomic
    def post(self, request):
        if not request.data:
            return Response({"error": "Invalid request."}, status=status.HTTP_400_BAD_REQUEST)

        from network.models import Cart

        try:
            cart = Cart.objects.select_for_update().get(user=request.user)
        except Cart.DoesNotExist:
            return Response({"error": "Cart is empty"}, status=status.HTTP_400_BAD_REQUEST)
        cart_items = list(
            cart.items.select_related("product", "product__seller", "product__currency").all()
        )
        if not cart_items:
            return Response({"error": "Cart is empty"}, status=status.HTTP_400_BAD_REQUEST)

        shirt_err = suqsphere_shirt_cart_validation_error(cart_items)
        if shirt_err:
            return Response({'error': shirt_err}, status=status.HTTP_400_BAD_REQUEST)

        pricing = compute_cart_pricing(request.user, cart_items)
        orders_created = []
        for g in pricing['groups']:
            order_currency = g['items'][0].product.currency
            order = Order.objects.create(
                buyer=request.user,
                total_amount=g['order_total'],
                shipping_cost=g['delivery_fee'],
                order_currency=order_currency,
                status='Pending',
                state=g['state_code'],
            )
            for item in g['items']:
                OrderItem.objects.create(
                    order=order,
                    product=item.product,
                    seller=item.product.seller,
                    quantity=item.quantity,
                    price_at_purchase=item.product.price,
                    shirt_size=item.shirt_size or "",
                    shirt_color=item.shirt_color or "",
                )

                seller = item.product.seller
                if seller != request.user:
                    NotificationService.create(
                        recipient=seller,
                        sender=request.user,
                        notification_type='purchase',
                        message=f"Your product '{item.product.title}' has been purchased.",
                        metadata={'product_id': item.product.id, 'order_id': order.id},
                    )

                item.delete()
            orders_created.append(order)

        return Response(
            {
                'orders': OrderSerializer(orders_created, many=True).data,
                'order': OrderSerializer(orders_created[0]).data if orders_created else None,
            },
            status=status.HTTP_201_CREATED,
        )
    
class UserOrdersView(generics.ListAPIView):
    """Fetch all orders made by the logged-in user."""
    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Order.objects.filter(buyer=self.request.user).order_by('-id')


class PurchaseHistoryView(generics.ListAPIView):
    """Fetch all completed purchases by the logged-in user (buyer)."""
    serializer_class = CompletedPurchaseSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return CompletedPurchase.objects.filter(buyer=self.request.user).order_by('-id')


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def my_sales(request):
    user = request.user
    
    # Get orders where any OrderItem has this user as seller
    orders = Order.objects.filter(
        items__seller=user, 
        status='Delivered'  # Only delivered orders
    ).distinct().order_by('-created_at')

    for i in orders:
        print(i)
    
    serializer = OrderSerializer(orders, many=True)
    return Response(serializer.data)
    


class CreateCompletedPurchaseView(generics.CreateAPIView):
    """
    Record a successful purchase after payment.
    Expected POST data:
    {
      "product_id": 5,
      "quantity": 2,
      "total_price": 4000.00,
      "payment_method": "card"
    }
    """
    serializer_class = CompletedPurchaseSerializer
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, *args, **kwargs):
        buyer = request.user
        product_id = request.data.get('product_id')
        quantity = request.data.get('quantity', 1)
        total_price = request.data.get('total_price')
        payment_method = request.data.get('payment_method', 'wallet')

        if not product_id or not total_price:
            return Response({'error': 'Product ID and total price are required.'}, status=status.HTTP_400_BAD_REQUEST)

        product = get_object_or_404(Product, id=product_id)
        seller = product.user  # assuming Product has a `user` field as the seller

        completed = CompletedPurchase.objects.create(
            buyer=buyer,
            seller=seller,
            product=product,
            quantity=quantity,
            total_price=total_price,
            payment_method=payment_method,
            status='Completed'
        )

        serializer = CompletedPurchaseSerializer(completed)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

class ReviewViewSet(viewsets.ModelViewSet):
    queryset = Review.objects.all()
    serializer_class = ReviewSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = self.queryset.filter(moderation_removed=False)
        product_id = self.request.query_params.get("product_id")
        if product_id:
            qs = qs.filter(product__id=product_id)
        return filter_product_reviews_for_viewer(qs, self.request.user)

    def perform_create(self, serializer):
        from django.db import IntegrityError
        from network.utils.purchase_verification import user_may_review_product

        product_id = self.request.data.get("product")
        product = Product.objects.get(id=product_id)
        if not user_may_review_product(self.request.user, product):
            raise PermissionDenied(
                "You can only review products you have purchased and received."
            )
        try:
            serializer.save(author=self.request.user, product=product)
        except IntegrityError:
            from rest_framework.exceptions import APIException

            conflict = APIException(detail="You have already reviewed this product.")
            conflict.status_code = status.HTTP_409_CONFLICT
            raise conflict

    def perform_update(self, serializer):
        if serializer.instance.author_id != self.request.user.id:
            raise PermissionDenied("You can only edit your own reviews.")
        serializer.save()

    def perform_destroy(self, instance):
        if instance.author_id != self.request.user.id:
            raise PermissionDenied("You can only delete your own reviews.")
        instance.delete()

    def update(self, request, *args, **kwargs):
        if self.get_object().author_id != request.user.id:
            raise PermissionDenied("You can only edit your own reviews.")
        return super().update(request, *args, **kwargs)

    def partial_update(self, request, *args, **kwargs):
        if self.get_object().author_id != request.user.id:
            raise PermissionDenied("You can only edit your own reviews.")
        return super().partial_update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        if self.get_object().author_id != request.user.id:
            raise PermissionDenied("You can only delete your own reviews.")
        return super().destroy(request, *args, **kwargs)


class CurrencyListView(ListAPIView):
    queryset = Currency.objects.all()
    serializer_class = CurrencySerializer


@api_view(['POST'])
@permission_classes([IsAuthenticated])
@transaction.atomic
def manual_checkout(request):
    print("\n=== MANUAL CHECKOUT STARTED ===")
    try:
        user = request.user
        cart = Cart.objects.select_for_update().get(user=user)
        cart_items_qs = CartItem.objects.filter(cart=cart).select_related(
            'product', 'product__seller', 'product__currency'
        )
        if not cart_items_qs.exists():
            return Response({"error": "Your cart is empty."}, status=400)

        cart_items = list(cart_items_qs)
        shirt_err = suqsphere_shirt_cart_validation_error(cart_items)
        if shirt_err:
            return Response({"error": shirt_err}, status=400)

        pricing = compute_cart_pricing(user, cart_items)
        batch_ts = timezone.now().strftime('%Y%m%d%H%M%S')
        batch_ref = f"MD-{user.id}-{batch_ts}"

        total_items = sum(item.quantity for item in cart_items)
        total_amount = pricing['grand_total']

        orders_payload = []
        for g in pricing['groups']:
            group_items = g['items']
            group_total = g['order_total']
            group_qty = sum(i.quantity for i in group_items)
            state_code = g['state_code']
            ref = f"{batch_ref}-{state_code}"[:100]

            order = Order.objects.create(
                buyer=user,
                total_amount=group_total,
                shipping_cost=g['delivery_fee'],
                flutterwave_tx_ref=ref,
                delivery_type="manual",
                order_currency=group_items[0].product.currency,
                state=state_code,
            )
            for item in group_items:
                OrderItem.objects.create(
                    order=order,
                    product=item.product,
                    seller=item.product.seller,
                    quantity=item.quantity,
                    price_at_purchase=item.product.price,
                    shirt_size=item.shirt_size or "",
                    shirt_color=item.shirt_color or "",
                )

            ManualDelivery.objects.create(
                user=user,
                order=order,
                full_name=user.get_full_name() or user.username,
                email=user.email,
                phone_number=user.phone_number,
                total_items=group_qty,
                total_amount=group_total,
                reference=ref,
            )
            orders_payload.append({
                'order_id': order.id,
                'reference': ref,
                'state': state_code,
                'state_label': g['state_label'],
                'total_amount': str(group_total),
                'total_items': group_qty,
            })

        deleted_count, _ = CartItem.objects.filter(cart=cart).delete()
        print(f"🧹 Cleared {deleted_count} cart items for user {user.username}")

        try:
            message = "A new manual delivery request has been made. Please process this order accordingly."
            additional_details = {
                'Batch reference': batch_ref,
                'Order IDs': ', '.join(str(o['order_id']) for o in orders_payload),
                'Buyer': user.get_full_name() or user.username,
                'Email': user.email,
                'Phone': user.phone_number or 'Not provided',
                'Total Items': str(total_items),
                'Total Amount': f"₦{total_amount:,.2f}",
            }
            EmailService.send_admin_notification(
                subject=f"New Manual Checkout: {batch_ref}",
                message=message,
                additional_details=additional_details,
            )
            print(f"📧 HTML email notification sent to superusers")
        except Exception as email_error:
            print(f"⚠️ Failed to send email notification (non-critical): {email_error}")
            print(traceback.format_exc())

        return Response({
            "message": "Order placed successfully. We will contact you shortly.",
            "reference": batch_ref,
            "orders": orders_payload,
            "total_items": total_items,
            "total_amount": str(total_amount),
        }, status=201)

    except Exception as e:
        print("🔥 Exception during manual checkout:")
        print(traceback.format_exc())
        return Response({"error": str(e)}, status=500)

    finally:
        print("=== MANUAL CHECKOUT ENDED ===\n")


def _wallet_available_decimal(wallet_status):
    balances = wallet_status.get("balances") if isinstance(wallet_status, dict) else None
    if not isinstance(balances, dict):
        return None
    av = balances.get("available")
    if av is None:
        return None
    try:
        return Decimal(str(av))
    except Exception:
        return None


@api_view(["POST"])
@permission_classes([IsAuthenticated])
@throttle_classes([ScopedRateThrottle])
@transaction.atomic
def market_wallet_checkout(request):
    """
    Pay for the current cart by moving funds from the buyer's Embedly wallet VA to the
    organization hub VA (EMBEDLY_ORGAN_HUB_ACCOUNT_NUMBER — never hardcoded).
    """
    print("\n=== MARKET WALLET CHECKOUT STARTED ===")
    try:
        user = request.user
        data = request.data or {}
        client_total = data.get("total")

        buyer_email = (data.get("buyer_email") or data.get("email") or getattr(user, "email", "") or "").strip()
        buyer_phone = (data.get("buyer_phone") or data.get("phone") or getattr(user, "phone_number", "") or "").strip()
        if buyer_email and (not getattr(user, "email", None) or not user.email):
            user.email = buyer_email[:254]
            user.save(update_fields=["email"])
        if buyer_phone and (not getattr(user, "phone_number", None) or not user.phone_number):
            user.phone_number = buyer_phone[:32]
            user.save(update_fields=["phone_number"])

        from network.models import Cart

        cart = Cart.objects.select_for_update().get(user=user)
        cart_items_qs = CartItem.objects.filter(cart=cart).select_related(
            "product", "product__seller", "product__currency"
        )
        if not cart_items_qs.exists():
            return Response({"error": "Your cart is empty."}, status=400)

        cart_items = list(cart_items_qs)
        shirt_err = suqsphere_shirt_cart_validation_error(cart_items)
        if shirt_err:
            return Response({"error": shirt_err}, status=400)

        pricing = compute_cart_pricing(user, cart_items)
        grand_total = pricing["grand_total"]
        if not isinstance(grand_total, Decimal):
            grand_total = Decimal(str(grand_total))
        grand_total = grand_total.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        if client_total is not None and client_total != "":
            try:
                ct = Decimal(str(client_total)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            except Exception:
                return Response({"error": "Invalid total."}, status=400)
            if ct != grand_total:
                return Response(
                    {"error": "Cart total does not match. Please refresh your cart."},
                    status=400,
                )

        from_acct = "".join(c for c in str(getattr(user, "embedly_virtual_account_number", "") or "") if c.isdigit())[
            :10
        ]
        if len(from_acct) != 10:
            return Response(
                {"error": "Your SuqSphere wallet virtual account is not set up. Open Wallet and complete provisioning first."},
                status=400,
            )

        to_acct = _org_hub_account_digits()
        if len(to_acct) != 10:
            return Response(
                {"detail": "Market wallet payments are not configured (organization receive account)."},
                status=503,
            )
        if from_acct == to_acct:
            return Response({"error": "Invalid wallet configuration."}, status=400)

        ws = wallet_status_for_user(user)
        available = _wallet_available_decimal(ws)
        if available is None:
            return Response(
                {"error": "Could not read your wallet balance. Try again shortly or open Wallet to refresh."},
                status=503,
            )
        available = available.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        if available < grand_total:
            return Response(
                {
                    "error": "Insufficient wallet balance for this cart total.",
                    "code": "insufficient_balance",
                    "available_balance": str(available),
                    "required_total": str(grand_total),
                },
                status=400,
            )

        amount_naira = int(grand_total.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        if amount_naira < 1:
            return Response({"error": "Invalid payment amount."}, status=400)

        batch_ts = timezone.now().strftime("%Y%m%d%H%M%S")
        batch_ref = f"MKTW-{user.id}-{batch_ts}"
        tx_ref = f"{batch_ref}-{uuid.uuid4().hex[:10]}"[:120]

        body = {
            "fromAccount": from_acct,
            "toAccount": to_acct,
            "amount": amount_naira,
            "transactionReference": tx_ref,
            "remarks": (data.get("remarks") or "Market checkout").strip()[:240],
        }

        try:
            raw = EmbedlyClient().wallet_to_wallet_transfer_v2(body)
        except EmbedlyAPIError as e:
            code = e.status_code or 502
            if code < 400:
                code = 502
            raw_msg = str(e)
            friendly = _friendly_market_wallet_checkout_error(raw_msg)
            err_payload = {"error": friendly or raw_msg}
            if friendly:
                err_payload["code"] = "app_update_required_for_checkout"
            elif isinstance(e.payload, dict):
                err_payload["payload"] = e.payload
            return Response(err_payload, status=code)

        total_items = sum(item.quantity for item in cart_items)
        orders_payload = []
        line_items = []

        for g in pricing["groups"]:
            group_items = g["items"]
            group_total = Decimal(str(g["order_total"])).quantize(Decimal("0.01"))
            group_qty = sum(i.quantity for i in group_items)
            state_code = g["state_code"]
            ref = f"{batch_ref}-{state_code}"[:100]

            order = Order.objects.create(
                buyer=user,
                total_amount=group_total,
                shipping_cost=g["delivery_fee"],
                flutterwave_tx_ref=tx_ref,
                transaction_id=str(tx_ref)[:200],
                delivery_type="manual",
                order_currency=group_items[0].product.currency,
                state=state_code,
                payment_status="Successful",
                status="Paid",
            )
            for item in group_items:
                OrderItem.objects.create(
                    order=order,
                    product=item.product,
                    seller=item.product.seller,
                    quantity=item.quantity,
                    price_at_purchase=item.product.price,
                    shirt_size=item.shirt_size or "",
                    shirt_color=item.shirt_color or "",
                )
                line_total = (item.product.price or Decimal("0")) * Decimal(item.quantity)
                ptitle = item.product.title if item.product else "—"
                if is_suqsphere_shirt_product(item.product) and (
                    (item.shirt_size or "").strip() or (item.shirt_color or "").strip()
                ):
                    ptitle = f"{ptitle} (Size {item.shirt_size or '—'}, Color {item.shirt_color or '—'})"
                line_items.append(
                    {
                        "product_title": ptitle,
                        "quantity": item.quantity,
                        "unit_price": str(item.product.price),
                        "line_total": str(line_total.quantize(Decimal("0.01"))),
                        "state_label": g.get("state_label") or state_code,
                    }
                )

            ManualDelivery.objects.create(
                user=user,
                order=order,
                full_name=user.get_full_name() or user.username,
                email=user.email,
                phone_number=user.phone_number,
                total_items=group_qty,
                total_amount=group_total,
                reference=ref,
            )
            orders_payload.append(
                {
                    "order_id": order.id,
                    "reference": ref,
                    "state": state_code,
                    "state_label": g.get("state_label") or "",
                    "total_amount": str(group_total),
                    "total_items": group_qty,
                }
            )

        CartItem.objects.filter(cart=cart).delete()
        WalletHistoryEvent.objects.create(
            user=user,
            direction=WalletHistoryEvent.Direction.DEBIT,
            amount=grand_total,
            currency="NGN",
            source="market_wallet_checkout",
            reference=tx_ref,
            note=f"Marketplace checkout ({batch_ref})",
            metadata={"batch_ref": batch_ref, "orders_count": len(orders_payload)},
        )

        buyer_name = user.get_full_name() or user.username
        buyer_email = (user.email or "").strip() or ((data.get("buyer_email") or data.get("email") or "")[:254])
        buyer_phone = (user.phone_number or "").strip() or ((data.get("buyer_phone") or data.get("phone") or "")[:32])
        support_to = getattr(settings, "SUPPORT_EMAIL", None) or "support@suqsphere.com"

        order_lines_txt = []
        for li in line_items:
            order_lines_txt.append(
                f"- {li['product_title']} x{li['quantity']} @ ₦{li['unit_price']} = ₦{li['line_total']} ({li['state_label']})"
            )
        additional_details = {
            "Batch reference": batch_ref,
            "Wallet transaction ref": tx_ref,
            "Buyer name": buyer_name,
            "Username": user.username,
            "Email": buyer_email or "—",
            "Phone": buyer_phone or "—",
            "Total paid (wallet)": f"₦{grand_total:,.2f}",
            "Order IDs": ", ".join(str(o["order_id"]) for o in orders_payload),
            "Items": "\n".join(order_lines_txt) if order_lines_txt else "—",
        }
        try:
            EmailService.send_html_email(
                subject=f"Market wallet order: {batch_ref}",
                template_name="emails/admin_notification.html",
                context={
                    "message": "A customer paid for marketplace items using their SuqSphere wallet.",
                    "additional_details": additional_details,
                    "site_name": "Suqsphere",
                },
                recipient_list=[support_to],
            )
        except Exception as email_error:
            print(f"Market wallet checkout email error: {email_error}")
            print(traceback.format_exc())

        return Response(
            {
                "ok": True,
                "payment_method": "wallet",
                "reference": batch_ref,
                "transaction_reference": tx_ref,
                "total_amount": str(grand_total),
                "total_items": total_items,
                "orders": orders_payload,
                "line_items": line_items,
                "embedly": raw if isinstance(raw, dict) else {"data": raw},
                "available_balance_after_note": "Balance on device may refresh after a short delay.",
            },
            status=201,
        )
    except Exception as e:
        print("Exception in market_wallet_checkout:", traceback.format_exc())
        return Response({"error": str(e)}, status=500)
    finally:
        print("=== MARKET WALLET CHECKOUT ENDED ===\n")


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def mark_order_paid(request):
    """
    Manually mark an order as paid (e.g. after bank transfer or external payment).
    Body: { "order_id": <int>, optional "transaction_id": "<string>" }
    Caller must be the order buyer or staff.
    """
    order_id = request.data.get('order_id')
    if order_id is None:
        return Response({'detail': 'order_id is required.'}, status=status.HTTP_400_BAD_REQUEST)
    try:
        order = Order.objects.get(id=order_id)
    except Order.DoesNotExist:
        return Response({'detail': 'Order not found.'}, status=status.HTTP_404_NOT_FOUND)
    if order.buyer_id != request.user.id and not request.user.is_staff:
        return Response({'detail': 'You may only mark your own orders as paid.'}, status=status.HTTP_403_FORBIDDEN)
    if order.payment_status == 'Successful':
        return Response({'detail': 'Order is already marked paid.', 'order_id': order.id}, status=status.HTTP_200_OK)
    order.payment_status = 'Successful'
    order.status = 'Paid'
    if request.data.get('transaction_id'):
        order.transaction_id = str(request.data.get('transaction_id'))
    order.save(update_fields=['payment_status', 'status', 'transaction_id'])
    return Response({'detail': 'Order marked as paid.', 'order_id': order.id}, status=status.HTTP_200_OK)


class SalesHistoryView(generics.ListAPIView):
    """Fetch all completed sales by the logged-in user (seller)."""
    serializer_class = CompletedPurchaseSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return CompletedPurchase.objects.filter(seller=self.request.user).order_by('-id')


market_wallet_checkout.throttle_scope = "checkout"