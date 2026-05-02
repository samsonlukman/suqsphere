# market/views.py
from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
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
import requests
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.utils import timezone
from rest_framework.authentication import SessionAuthentication
from .authentication import LenientTokenAuthentication
from network.cart_utils import (
    cart_has_other_states_than,
    compute_cart_pricing,
    group_cart_items_by_state,
)
from network.embedly_client import EmbedlyAPIError, EmbedlyClient
from network.embedly_service import _org_hub_account_digits, wallet_status_for_user
import uuid
# Ensure Product, ProductSerializer are imported from their respective locations
from django.db.models import Q
from rest_framework import generics
# Ensure Product, ProductSerializer are imported from their respective locations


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
            product = Product.objects.get(id=product_id, is_active=True, is_sold_out=False)
        except Product.DoesNotExist:
            return Response({'error': 'Product not found or unavailable'}, status=status.HTTP_404_NOT_FOUND)

        cart, created = Cart.objects.get_or_create(user=request.user)
        different_state_notice = None
        if cart.items.exists() and cart_has_other_states_than(cart, product):
            different_state_notice = (
                'This item is from a different location. It will be processed as a separate order.'
            )

        cart_item, item_created = CartItem.objects.get_or_create(cart=cart, product=product, defaults={'quantity': quantity})

        if not item_created:
            cart_item.quantity += quantity
            cart_item.save()

        payload = CartSerializer(cart, context={'request': request}).data
        if different_state_notice:
            payload['different_state_notice'] = different_state_notice
        return Response(payload, status=status.HTTP_200_OK)

    def delete(self, request):
        product_id = request.data.get('product_id')
        try:
            cart_item = CartItem.objects.get(cart__user=request.user, product_id=product_id)
            cart_item.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)
        except CartItem.DoesNotExist:
            return Response({'error': 'Item not found in cart'}, status=status.HTTP_404_NOT_FOUND)
        

class CartItemUpdateView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, *args, **kwargs):
        try:
            cart_item = CartItem.objects.get(
                cart__user=request.user,
                product__id=request.data.get('product_id')
            )
        except CartItem.DoesNotExist:
            return Response({'error': 'Cart item not found'}, status=status.HTTP_404_NOT_FOUND)

        new_quantity = request.data.get('quantity')
        if new_quantity is None or new_quantity < 1:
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

    def post(self, request):
        cart = request.user.cart
        cart_items = list(
            cart.items.select_related('product', 'product__seller', 'product__currency').all()
        )
        if not cart_items:
            return Response({'error': 'Cart is empty'}, status=status.HTTP_400_BAD_REQUEST)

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
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        # Filter reviews by product ID
        qs = self.queryset.filter(moderation_removed=False)
        product_id = self.request.query_params.get('product_id')
        if product_id:
            qs = qs.filter(product__id=product_id)
        return filter_product_reviews_for_viewer(qs, self.request.user if self.request.user.is_authenticated else None)

    def perform_create(self, serializer):
        # Set the author and product for the new review
        product_id = self.request.data.get('product')
        product = Product.objects.get(id=product_id)
        serializer.save(author=self.request.user, product=product)


class CurrencyListView(ListAPIView):
    queryset = Currency.objects.all()
    serializer_class = CurrencySerializer


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def manual_checkout(request):
    print("\n=== MANUAL CHECKOUT STARTED ===")
    try:
        user = request.user
        cart_items_qs = CartItem.objects.filter(cart__user=user).select_related(
            'product', 'product__seller', 'product__currency'
        )
        if not cart_items_qs.exists():
            return Response({"error": "Your cart is empty."}, status=400)

        cart_items = list(cart_items_qs)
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

        deleted_count, _ = CartItem.objects.filter(cart__user=user).delete()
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

        cart_items_qs = CartItem.objects.filter(cart__user=user).select_related(
            "product", "product__seller", "product__currency"
        )
        if not cart_items_qs.exists():
            return Response({"error": "Your cart is empty."}, status=400)

        cart_items = list(cart_items_qs)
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
            return Response(
                {"error": str(e), "payload": e.payload if isinstance(e.payload, dict) else None},
                status=code,
            )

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
                )
                line_total = (item.product.price or Decimal("0")) * Decimal(item.quantity)
                line_items.append(
                    {
                        "product_title": item.product.title if item.product else "—",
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

        CartItem.objects.filter(cart__user=user).delete()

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
def initialize_payment(request):
    print("\n=== INITIALIZE PAYMENT (disabled) ===")
    return Response(
        {
            "error": "This payment method is no longer available. Please pay with your SuqSphere wallet from checkout.",
            "code": "flutterwave_disabled",
        },
        status=400,
    )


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


@csrf_exempt
@require_http_methods(["POST"])
@api_view(["POST"])
@permission_classes([AllowAny])
def flutterwave_webhook(request):
    """
    Flutterwave server-to-server webhook (e.g. charge.completed).
    Payload may include: event type, data.tx_ref, data.id, data.status.
    Marks the order paid if status is successful and order exists for tx_ref.
    Always returns 200 so Flutterwave does not retry.
    """
    try:
        payload = request.data if isinstance(request.data, dict) else {}
    except Exception:
        payload = {}
    event_type = payload.get("event") or payload.get("type") or ""
    data = payload.get("data") or {}
    tx_ref = data.get("tx_ref") or payload.get("tx_ref")
    transaction_id = str(data.get("id") or data.get("transaction_id") or "")
    status_val = (data.get("status") or "").lower()

    if not tx_ref:
        return Response({"status": "ignored", "message": "No tx_ref"}, status=status.HTTP_200_OK)

    if event_type not in ("charge.completed", "completed") and status_val not in ("successful", "success"):
        return Response({"status": "ignored", "message": "Not a successful payment event"}, status=status.HTTP_200_OK)

    orders = list(Order.objects.filter(flutterwave_tx_ref=tx_ref).order_by("id"))
    if not orders:
        return Response({"status": "ignored", "message": "Order not found"}, status=status.HTTP_200_OK)

    if all(o.payment_status == "Successful" for o in orders):
        return Response({"status": "ok", "message": "Already paid"}, status=status.HTTP_200_OK)

    if transaction_id:
        verify_url = f"https://api.flutterwave.com/v3/transactions/{transaction_id}/verify"
        headers = {"Authorization": f"Bearer {settings.FLW_SECRET_KEY}"}
        try:
            verify_resp = requests.get(verify_url, headers=headers, timeout=10)
            verify_data = verify_resp.json()
            if verify_data.get("status") != "success" or verify_data.get("data", {}).get("status") != "successful":
                return Response({"status": "ignored", "message": "Verification failed"}, status=status.HTTP_200_OK)
        except Exception:
            return Response({"status": "ignored", "message": "Verification error"}, status=status.HTTP_200_OK)

    for order in orders:
        if order.payment_status == "Successful":
            continue
        order.transaction_id = transaction_id or order.transaction_id
        order.payment_status = "Successful"
        order.status = "Paid"
        order.save(update_fields=["transaction_id", "payment_status", "status"])
        try:
            EmailService.send_payment_success_admin_notification(order)
        except Exception:
            pass
    return Response(
        {
            "status": "ok",
            "order_ids": [o.id for o in orders],
            "order_id": orders[0].id if orders else None,
        },
        status=status.HTTP_200_OK,
    )


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def complete_checkout(request):
    import json
    tx_ref = request.data.get('tx_ref')  # Flutterwave tx_ref generated in initialize_payment (Order.flutterwave_tx_ref)
    transaction_id = request.data.get('transaction_id')  # Flutterwave transaction id for verification

    # ✅ Verify payment with Flutterwave
    headers = {'Authorization': f'Bearer {settings.FLW_SECRET_KEY}'}
    if not transaction_id or not tx_ref:
        return Response({'detail': 'transaction_id and tx_ref are required.'}, status=400)

    verify_url = f"https://api.flutterwave.com/v3/transactions/{transaction_id}/verify"
    response = requests.get(verify_url, headers=headers)
    data = response.json()

    if data['status'] == 'success' and data['data']['status'] == 'successful':
        # Ensure tx_ref matches
        if data.get('data', {}).get('tx_ref') != tx_ref:
            return Response({'detail': 'Payment verification tx_ref mismatch.'}, status=400)

        orders = list(
            Order.objects.filter(buyer=request.user, flutterwave_tx_ref=tx_ref).order_by('id')
        )
        if not orders:
            return Response({'detail': 'Order not found for this tx_ref.'}, status=404)

        for order in orders:
            order.transaction_id = str(transaction_id)
            order.payment_status = 'Successful'
            order.status = 'Paid'
            order.save(update_fields=['transaction_id', 'payment_status', 'status'])

        try:
            for order in orders:
                EmailService.send_payment_success_admin_notification(order)
        except Exception as e:
            print("⚠️ Failed to send admin payment email (non-critical):", e)

        return Response({
            'detail': 'Payment verified. Order(s) marked paid.',
            'order_ids': [o.id for o in orders],
            'order_id': orders[0].id,
        })
    else:
        return Response({'detail': 'Payment verification failed.'}, status=400)


class SalesHistoryView(generics.ListAPIView):
    """Fetch all completed sales by the logged-in user (seller)."""
    serializer_class = CompletedPurchaseSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return CompletedPurchase.objects.filter(seller=self.request.user).order_by('-id')