# market/views.py
from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.db.models import Q
from django.shortcuts import render, get_object_or_404, redirect
from decimal import Decimal
from network.models import *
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
from django.conf import settings
import datetime
from django.utils import timezone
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
    Ordering: Featured products first, then normal products, then poor products last.
    """
    # NOTE: Keep the base queryset clean for safety and performance
    queryset = Product.objects.filter(is_active=True, is_sold_out=False).order_by('-is_featured', 'poor', '-created_at')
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
                
        # IMPORTANT: You must return the filtered queryset with proper ordering
        return queryset.order_by('-is_featured', 'poor', '-created_at')
    
class ProductDetailView(generics.RetrieveAPIView):
    """
    API view for a single product.
    """
    queryset = Product.objects.all()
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
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, *args, **kwargs):
        # Check if user is in Nigeria
        user_country = getattr(request.user, 'country', 'Nigeria') or 'Nigeria'
        if user_country.lower() != 'nigeria':
            return Response(
                {'error': 'Marketplace features are currently only available to users in Nigeria. We are working on expanding to other countries soon.'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Debug: Log request data
        print("\n=== ADD PRODUCT REQUEST ===")
        print(f"Request data keys: {request.data.keys()}")
        print(f"Country: {request.data.get('country')}")
        print(f"City: {request.data.get('city')}")
        print(f"Address Line1: {request.data.get('address_line1')}")
        print(f"Address Line2: {request.data.get('address_line2')}")
        print(f"Postal Code: {request.data.get('postal_code')}")
        print("===========================\n")
        
        # The serializer needs the request context to access uploaded files
        serializer = ProductSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            product = serializer.save()  # The custom create method will be called here
            print(f"\n=== PRODUCT CREATED ===")
            print(f"Product ID: {product.id}")
            print(f"Country: {product.country}")
            print(f"City: {product.city}")
            print(f"Address Line1: {product.address_line1}")
            print("========================\n")
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        print(f"\n=== SERIALIZER ERRORS ===")
        print(serializer.errors)
        print("==========================\n")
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
        serializer = CartSerializer(cart)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request):
        # Check if user is in Nigeria
        user_country = getattr(request.user, 'country', 'Nigeria') or 'Nigeria'
        if user_country.lower() != 'nigeria':
            return Response(
                {'error': 'Adding items to cart is currently only available to users in Nigeria. We are working on expanding to other countries soon.'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        product_id = request.data.get('product_id')
        quantity = request.data.get('quantity', 1)

        try:
            product = Product.objects.get(id=product_id, is_active=True, is_sold_out=False)
        except Product.DoesNotExist:
            return Response({'error': 'Product not found or unavailable'}, status=status.HTTP_404_NOT_FOUND)

        cart, created = Cart.objects.get_or_create(user=request.user)
        cart_item, item_created = CartItem.objects.get_or_create(cart=cart, product=product, defaults={'quantity': quantity})
        
        if not item_created:
            cart_item.quantity += quantity
            cart_item.save()

        return Response(CartSerializer(cart).data, status=status.HTTP_200_OK)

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
        if not cart.items.exists():
            return Response({'error': 'Cart is empty'}, status=status.HTTP_400_BAD_REQUEST)

        # Calculate total amount and currency (simplified for now)
        total_amount = sum(item.product.price * item.quantity for item in cart.items.all())
        order_currency = cart.items.first().product.currency

        # Create the order
        order = Order.objects.create(
            buyer=request.user,
            total_amount=total_amount,
            order_currency=order_currency,
            status='Pending'
        )
        
        # Create order items and clear cart
        for item in cart.items.all():
            OrderItem.objects.create(
                order=order,
                product=item.product,
                quantity=item.quantity,
                price_at_purchase=item.product.price
            )

            seller = item.product.seller
            if seller != request.user:
                NotificationService.create(
                    recipient=seller,
                    sender=request.user,
                    notification_type='purchase',
                    message=f"Your product '{item.product.title}' has been purchased.",
                    metadata={'product_id': item.product.id, 'order_id': order.id}
                )

            item.delete()

        serializer = OrderSerializer(order)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    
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
        product_id = self.request.query_params.get('product_id')
        if product_id:
            return self.queryset.filter(product__id=product_id)
        return self.queryset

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
        cart_items = CartItem.objects.filter(cart__user=user)
        if not cart_items.exists():
            return Response({"error": "Your cart is empty."}, status=400)

        total_items = sum(item.quantity for item in cart_items)
        total_amount = sum(Decimal(item.product.price) * item.quantity for item in cart_items)

        reference = f"MD-{user.id}-{timezone.now().strftime('%Y%m%d%H%M%S')}"
        print(f"🧾 ManualDelivery Reference: {reference}")

        manual_delivery = ManualDelivery.objects.create(
            user=user,
            full_name=user.get_full_name() or user.username,
            email=user.email,
            phone_number=user.phone_number,
            total_items=total_items,
            total_amount=total_amount,
            reference=reference,
        )

        # Create order records
        order = Order.objects.create(
            buyer=user,
            total_amount=total_amount,
            flutterwave_tx_ref=reference,  # no payment ref
            delivery_type="manual",
        )
        for item in cart_items:
            OrderItem.objects.create(
                order=order,
                product=item.product,
                seller=item.product.seller,
                quantity=item.quantity,
                price_at_purchase=item.product.price,
            )

        # Clear cart
        deleted_count, _ = CartItem.objects.filter(cart__user=user).delete()
        print(f"🧹 Cleared {deleted_count} cart items for user {user.username}")

        # --- Send email to superusers using HTML template (non-blocking) ---
        # Wrap email sending in try-except so it doesn't fail the checkout if email fails
        try:
            message = "A new manual delivery request has been made. Please process this order accordingly."
            additional_details = {
                'Reference': reference,
                'Buyer': user.get_full_name() or user.username,
                'Email': user.email,
                'Phone': user.phone_number or 'Not provided',
                'Total Items': str(total_items),
                'Total Amount': f"₦{total_amount:,.2f}",
            }
            EmailService.send_admin_notification(
                subject=f"New Manual Checkout: {reference}",
                message=message,
                additional_details=additional_details,
            )
            print(f"📧 HTML email notification sent to superusers")
        except Exception as email_error:
            # Log email error but don't fail the checkout
            print(f"⚠️ Failed to send email notification (non-critical): {email_error}")
            print(traceback.format_exc())

        return Response({
            "message": "Order placed successfully. We will contact you shortly.",
            "reference": manual_delivery.reference,
            "total_items": total_items,
            "total_amount": str(total_amount),
        }, status=201)

    except Exception as e:
        print("🔥 Exception during manual checkout:")
        print(traceback.format_exc())
        return Response({"error": str(e)}, status=500)

    finally:
        print("=== MANUAL CHECKOUT ENDED ===\n")

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def initialize_payment(request):
    from decimal import Decimal
    import traceback
    import json

    print("\n=== INITIALIZE PAYMENT STARTED ===")

    try:
        print("✅ AUTHENTICATED USER:", request.user)
        print("📩 RAW REQUEST DATA:", request.data)

        user = request.user
        data = request.data
        total = Decimal(data.get('total', '0'))

        if total <= 0:
            print("❌ Invalid total amount:", total)
            return Response({"error": "Invalid total amount"}, status=400)

        tx_ref = f"TX-{user.id}-{timezone.now().strftime('%Y%m%d%H%M%S')}"
        print("🧾 Transaction Reference:", tx_ref)

        payload = {
            "tx_ref": tx_ref,
            "amount": str(total),
            "currency": "NGN",
            "redirect_url": "suqsphere://payment-success",
            "customer": {
                "email": user.email,
                "name": user.get_full_name() or user.username,
                 "phone_number": user.phone_number,
            },
            "customizations": {
                "title": "Suqsphere Purchase",
                "description": "Payment for items",
            },
        }

        print("📦 Payload Sent to Flutterwave:", payload)

        headers = {
            "Authorization": f"Bearer {settings.FLW_SECRET_KEY}",
            "Content-Type": "application/json",
        }

        print("🔐 Headers:", headers)

        response = requests.post("https://api.flutterwave.com/v3/payments", json=payload, headers=headers)
        print("🌍 Flutterwave Response Code:", response.status_code)
        print("📨 Flutterwave Response Body:", response.text)

        res_data = response.json()

        if res_data.get("status") == "success":
            print("✅ Payment initialized successfully!")

            order = Order.objects.create(
                buyer=user,
                total_amount=total,
                flutterwave_tx_ref=tx_ref,
                delivery_type="automated",
            )

            # Add order items
            cart_items = CartItem.objects.filter(cart__user=user)
            order_items_list = []
            for item in cart_items:
                order_item = OrderItem.objects.create(
                    order=order,
                    product=item.product,
                    seller=item.product.seller,
                    quantity=item.quantity,
                    price_at_purchase=item.product.price,
                )
                order_items_list.append({
                    'product': item.product,
                    'quantity': item.quantity,
                    'price': item.product.price,
                    'order_item': order_item
                })
            print(f"🛒 Order #{order.id} created with {cart_items.count()} items")

            # ⚠️ Email will be sent by mark_order_paid endpoint AFTER payment is confirmed
            print(f"📧 Email will be sent after payment confirmation via /api/mark-order-paid/")

            return Response({"payment_link": res_data["data"]["link"], "tx_ref": tx_ref})

        else:
            print("❌ Flutterwave responded with error:", res_data)
            return Response({"error": res_data}, status=400)

    except Exception as e:
        print("🔥 Exception occurred during payment initialization:")
        print(traceback.format_exc())
        return Response({"error": str(e)}, status=500)

    finally:
        print("=== INITIALIZE PAYMENT ENDED ===\n")


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def terminal_africa_shipping_quote(request):
    """
    Calculate shipping cost using Terminal Africa TShip API
    According to docs: https://docs.terminal.africa/tship
    Flow: Create Shipment -> Get Rates from Shipment
    """
    from decimal import Decimal
    import traceback

    print("\n=== TERMINAL AFRICA SHIPPING QUOTE STARTED ===")

    try:
        user = request.user
        data = request.data

        destination_state = data.get('destination_state')
        destination_city = data.get('destination_city')
        destination_address = data.get('destination_address')
        destination_country = data.get('destination_country', 'Nigeria')
        weight = float(data.get('weight', 1))  # Default to 1kg if not provided

        if not destination_state or not destination_city:
            return Response(
                {"error": "Destination state and city are required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        print(f"📍 Destination: {destination_address}, {destination_city}, {destination_state}, {destination_country}")
        print(f"📦 Weight: {weight}kg")

        # Terminal Africa TShip API requires:
        # 1. Create Addresses (origin and destination)
        # 2. Create Parcel (with weight/dimensions)
        # 3. Create Shipment (with addresses and parcel)
        # 4. Get Rates from Shipment
        
        # Get origin address from cart items (pickup info is stored on the Product).
        # NOTE: Terminal Africa shipments have a single pickup address. If cart contains
        # multiple pickup locations, we fail fast for now (user should checkout separately).
        from network.models import CartItem
        cart_items = CartItem.objects.filter(cart__user=user).select_related('product', 'product__seller')
        if not cart_items.exists():
            return Response({"error": "Your cart is empty."}, status=status.HTTP_400_BAD_REQUEST)

        first_product = cart_items.first().product
        origin_country = getattr(first_product, 'country', 'Nigeria') or 'Nigeria'
        origin_state = getattr(first_product, 'state', 'LAGOS') or 'LAGOS'
        origin_city = getattr(first_product, 'city', 'Ikeja') or 'Ikeja'
        origin_address = getattr(first_product, 'address_line1', '') or ''
        origin_address2 = getattr(first_product, 'address_line2', '') or ''
        origin_postal = getattr(first_product, 'postal_code', '') or ''

        # Validate all items share the same pickup address
        pickup_signature = (origin_country, origin_state, origin_city, origin_address, origin_address2, origin_postal)
        for ci in cart_items:
            p = ci.product
            sig = (
                getattr(p, 'country', 'Nigeria') or 'Nigeria',
                getattr(p, 'state', 'LAGOS') or 'LAGOS',
                getattr(p, 'city', 'Ikeja') or 'Ikeja',
                getattr(p, 'address_line1', '') or '',
                getattr(p, 'address_line2', '') or '',
                getattr(p, 'postal_code', '') or '',
            )
            if sig != pickup_signature:
                return Response(
                    {
                        "error": "Your cart contains items with different pickup locations. Please checkout items from one pickup location at a time."
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

        # Pickup contact details: use seller info from the first product
        seller = getattr(first_product, 'seller', None)
        pickup_contact_name = (seller.get_full_name() if seller else '') or 'SuqSphere Seller'
        pickup_contact_phone = (getattr(seller, 'phone_number', None) if seller else None) or "+2340000000000"
        pickup_contact_email = (getattr(seller, 'email', None) if seller else None) or "support@suqsphere.com"

        # Terminal Africa TShip API uses Bearer token authentication
        # Format: Authorization: Bearer SECRET_KEY
        headers = {
            "Authorization": f"Bearer {settings.TERMINAL_AFRICA_SECRET_KEY}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        
        print(f"🔐 Using Terminal Africa Base URL: {settings.TERMINAL_AFRICA_BASE_URL}")
        print(f"🔑 Using Secret Key: {settings.TERMINAL_AFRICA_SECRET_KEY[:20]}...")

        # Step 1: Create Origin Address
        # Map country name to country code
        country_code_map = {
            'Nigeria': 'NG',
            'Ghana': 'GH',
            'Kenya': 'KE',
            'South Africa': 'ZA',
        }
        origin_country_code = country_code_map.get(origin_country, 'NG')
        
        origin_address_payload = {
            "name": pickup_contact_name,
            "address_line1": origin_address or origin_city,
            "city": origin_city,
            "state": origin_state,
            "country": origin_country_code,
            "contact_name": pickup_contact_name,
            "contact_phone": pickup_contact_phone,
            "contact_email": pickup_contact_email,
        }

        print(f"🌍 Step 1: Creating origin address...")
        origin_response = requests.post(
            f"{settings.TERMINAL_AFRICA_BASE_URL}/addresses",
            json=origin_address_payload,
            headers=headers
        )
        print(f"Origin Address Response: {origin_response.status_code} - {origin_response.text}")

        if origin_response.status_code not in [200, 201]:
            raise Exception(f"Failed to create origin address: {origin_response.text}")

        origin_data = origin_response.json()
        
        # Extract origin address ID - handle different response formats
        origin_address_id = None
        if origin_data.get('data'):
            if isinstance(origin_data['data'], dict):
                origin_address_id = origin_data['data'].get('id') or origin_data['data'].get('_id') or origin_data['data'].get('address_id')
            elif isinstance(origin_data['data'], list) and len(origin_data['data']) > 0:
                origin_address_id = origin_data['data'][0].get('id') or origin_data['data'][0].get('_id') or origin_data['data'][0].get('address_id')
        else:
            origin_address_id = origin_data.get('id') or origin_data.get('_id') or origin_data.get('address_id')
        
        if not origin_address_id:
            raise Exception(f"Failed to extract origin address ID from response: {origin_response.text}")
        
        print(f"📍 Origin Address ID: {origin_address_id}")

        # Step 2: Create Destination Address
        # Get country code from destination_country if provided
        destination_country_code = country_code_map.get(destination_country, 'NG')
        
        destination_address_payload = {
            "name": user.get_full_name() or user.username,
            "address_line1": destination_address or f"{destination_city}, {destination_state}",
            "city": destination_city,
            "state": destination_state,
            "country": destination_country_code,
            "contact_name": user.get_full_name() or user.username,
            "contact_phone": user.phone_number or "+2340000000000",
            "contact_email": user.email,
        }

        print(f"🌍 Step 2: Creating destination address...")
        dest_response = requests.post(
            f"{settings.TERMINAL_AFRICA_BASE_URL}/addresses",
            json=destination_address_payload,
            headers=headers
        )
        print(f"Destination Address Response: {dest_response.status_code} - {dest_response.text}")

        if dest_response.status_code not in [200, 201]:
            raise Exception(f"Failed to create destination address: {dest_response.text}")

        dest_data = dest_response.json()
        
        # Extract destination address ID - handle different response formats
        dest_address_id = None
        if dest_data.get('data'):
            if isinstance(dest_data['data'], dict):
                dest_address_id = dest_data['data'].get('id') or dest_data['data'].get('_id') or dest_data['data'].get('address_id')
            elif isinstance(dest_data['data'], list) and len(dest_data['data']) > 0:
                dest_address_id = dest_data['data'][0].get('id') or dest_data['data'][0].get('_id') or dest_data['data'][0].get('address_id')
        else:
            dest_address_id = dest_data.get('id') or dest_data.get('_id') or dest_data.get('address_id')
        
        if not dest_address_id:
            raise Exception(f"Failed to extract destination address ID from response: {dest_response.text}")
        
        print(f"📍 Destination Address ID: {dest_address_id}")

        # Step 3: Create Parcel
        # Get product info from cart for description and items
        product_titles = []
        parcel_items = []
        total_items = 0
        
        if cart_items.exists():
            cart_items_list = list(cart_items.select_related('product'))
            # First pass: calculate total items
            for cart_item in cart_items_list:
                total_items += cart_item.quantity
            
            # Second pass: create items with proportional weight
            for cart_item in cart_items_list:
                product = cart_item.product
                item_desc = f"{cart_item.quantity}x {product.title}"
                product_titles.append(item_desc)
                
                # Calculate item weight (distribute total weight proportionally)
                item_weight = (weight / total_items) * cart_item.quantity if total_items > 0 else weight / len(cart_items_list)
                
                # Get currency code from product currency
                # Currency model has currencyName field (e.g., "NGN", "USD")
                currency_code = "NGN"  # Default to NGN
                if product.currency:
                    currency_name = product.currency.currencyName or ''
                    # Extract currency code (should be uppercase like "NGN", "USD")
                    if currency_name:
                        currency_code = currency_name.upper().strip()
                    # Ensure it's a valid 3-letter code, default to NGN if not
                    if len(currency_code) != 3:
                        currency_code = "NGN"
                
                parcel_items.append({
                    "name": product.title,  # Required: name field
                    "description": product.title,  # Optional: description field
                    "quantity": cart_item.quantity,
                    "value": float(product.price * cart_item.quantity),
                    "weight": round(item_weight, 2),
                    "currency": currency_code,  # Required: currency field
                })
        
        # If no cart items, create a default item
        if not parcel_items:
            parcel_items = [{
                "name": "Product shipment",  # Required: name field
                "description": "Product shipment",  # Optional: description field
                "quantity": 1,
                "value": 0.0,
                "weight": weight,
                "currency": "NGN",  # Required: currency field
            }]
        
        parcel_description = f"Package containing: {', '.join(product_titles[:3])}" if product_titles else "Product shipment"
        if len(product_titles) > 3:
            parcel_description += f" and {len(product_titles) - 3} more item(s)"
        
        parcel_payload = {
            "description": parcel_description[:500],  # Limit description length
            "weight": weight,
            "weight_unit": "kg",
            # Default dimensions if not provided
            "length": 10,
            "width": 10,
            "height": 10,
            "dimension_unit": "cm",
            "items": parcel_items[:10],  # Limit to 10 items max
        }
        
        print(f"📦 Parcel payload: description='{parcel_description[:100]}...', items_count={len(parcel_items)}")

        print(f"🌍 Step 3: Creating parcel...")
        parcel_response = requests.post(
            f"{settings.TERMINAL_AFRICA_BASE_URL}/parcels",
            json=parcel_payload,
            headers=headers
        )
        print(f"Parcel Response: {parcel_response.status_code} - {parcel_response.text}")

        if parcel_response.status_code not in [200, 201]:
            raise Exception(f"Failed to create parcel: {parcel_response.text}")

        parcel_data = parcel_response.json()
        
        # Extract parcel ID - Terminal Africa returns it in different formats
        parcel_id = None
        if parcel_data.get('data'):
            # Check if data is a dict with id field
            if isinstance(parcel_data['data'], dict):
                parcel_id = parcel_data['data'].get('id') or parcel_data['data'].get('_id') or parcel_data['data'].get('parcel_id')
            # Check if data is a list
            elif isinstance(parcel_data['data'], list) and len(parcel_data['data']) > 0:
                parcel_id = parcel_data['data'][0].get('id') or parcel_data['data'][0].get('_id') or parcel_data['data'][0].get('parcel_id')
        else:
            # Try direct fields
            parcel_id = parcel_data.get('id') or parcel_data.get('_id') or parcel_data.get('parcel_id')
        
        if not parcel_id:
            raise Exception(f"Failed to extract parcel ID from response: {parcel_response.text}")
        
        print(f"📦 Extracted Parcel ID: {parcel_id}")

        # Step 4: Create Shipment
        # Terminal Africa API requires "parcels" array (not parcel_id)
        shipment_payload = {
            "pickup_address_id": origin_address_id,
            "delivery_address_id": dest_address_id,
            "parcels": [parcel_id],  # Use parcels array as required by API
        }
        
        print(f"🚢 Shipment payload:")
        print(f"   pickup_address_id: {origin_address_id}")
        print(f"   delivery_address_id: {dest_address_id}")
        print(f"   parcels: [{parcel_id}]")

        print(f"🌍 Step 4: Creating shipment...")
        shipment_response = requests.post(
            f"{settings.TERMINAL_AFRICA_BASE_URL}/shipments",
            json=shipment_payload,
            headers=headers
        )
        print(f"Shipment Response: {shipment_response.status_code} - {shipment_response.text}")

        if shipment_response.status_code not in [200, 201]:
            raise Exception(f"Failed to create shipment: {shipment_response.text}")

        shipment_data = shipment_response.json()
        shipment_id = shipment_data.get('data', {}).get('id') if shipment_data.get('data') else shipment_data.get('id')

        # Step 5: Get Rates from Shipment
        print(f"🌍 Step 5: Getting rates for shipment {shipment_id}...")
        rates_response = requests.get(
            f"{settings.TERMINAL_AFRICA_BASE_URL}/rates?shipment_id={shipment_id}",
            headers=headers
        )
        print(f"Rates Response: {rates_response.status_code} - {rates_response.text}")

        if rates_response.status_code == 200:
            rates_data = rates_response.json()
            
            # Extract rates from response
            rates = rates_data.get('data', {}).get('rates', []) if rates_data.get('data') else rates_data.get('rates', [])
            
            if rates and len(rates) > 0:
                # Get the first (cheapest) rate
                first_rate = rates[0]
                shipping_cost = float(first_rate.get('total_amount', 0) or first_rate.get('amount', 0))
                
                print(f"✅ Shipping cost calculated: ₦{shipping_cost}")
                
                return Response({
                    "status": "success",
                    "shipping_cost": shipping_cost,
                    "currency": "NGN",
                    "rates": rates,  # Return all rates for frontend selection
                    "shipment_id": shipment_id,
                    "pickup_address_id": origin_address_id,
                    "delivery_address_id": dest_address_id,
                    "parcel_id": parcel_id,
                })
            else:
                # If no rates, use default calculation
                default_cost = weight * 500  # ₦500 per kg
                print(f"⚠️ No rates available, using default: ₦{default_cost}")
                
                return Response({
                    "status": "success",
                    "shipping_cost": default_cost,
                    "currency": "NGN",
                    "rates": [],
                    "note": "Using default shipping rate",
                })
        else:
            # API call failed, use default calculation
            default_cost = weight * 500
            print(f"❌ Terminal Africa API call failed, using default: ₦{default_cost}")
            print(f"Error: {rates_response.text}")
            
            return Response({
                "status": "success",
                "shipping_cost": default_cost,
                "currency": "NGN",
                "rates": [],
                "note": "Using default shipping rate due to API error",
            })

    except Exception as e:
        print("🔥 Exception occurred during shipping quote calculation:")
        print(traceback.format_exc())
        
        # Return default shipping cost on error
        weight = float(request.data.get('weight', 1))
        default_cost = weight * 500
        
        return Response({
            "status": "success",
            "shipping_cost": default_cost,
            "currency": "NGN",
            "rates": [],
            "note": "Using default shipping rate due to error",
            "error": str(e),
        }, status=status.HTTP_200_OK)  # Return 200 even on error so checkout can proceed

    finally:
        print("=== TERMINAL AFRICA SHIPPING QUOTE ENDED ===\n")



def create_kwik_delivery(order):
    url = "https://api.kwik.delivery/api/v1/deliveries"
    headers = {
        "Authorization": f"Bearer {settings.KWIK_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "pickup": {
            "address": "Warehouse address",
            "contact_name": "Suqsphere Dispatch",
            "contact_phone": "+2348000000000"
        },
        "dropoff": {
            "address": "Customer Address",
            "contact_name": order.buyer.get_full_name(),
            "contact_phone": order.buyer.profile.phone_number,
        },
        "package": {
            "weight": "2kg",
            "description": f"Order #{order.id} items"
        },
    }

    response = requests.post(url, json=payload, headers=headers)
    if response.status_code == 201:
        data = response.json()
        order.kwik_delivery_id = data["id"]
        order.delivery_status = "picked_up"
        order.save()
        return data
    else:
        return None

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def complete_checkout(request):
    import json
    print('\n========== CHECKOUT COMPLETE ENDPOINT ==========')
    print(f'⏱️  Timestamp: {datetime.datetime.now().isoformat()}')
    print(f'👤 User: {request.user}')
    print(f'📦 Request data: {request.data}')
    
    tx_ref = request.data.get('tx_ref')  # Flutterwave tx_ref generated in initialize_payment (Order.flutterwave_tx_ref)
    transaction_id = request.data.get('transaction_id')  # Flutterwave transaction id for verification

    print(f'🔍 Extracted tx_ref: {tx_ref}')
    print(f'🔍 Extracted transaction_id: {transaction_id}')

    # ✅ Verify payment with Flutterwave
    headers = {'Authorization': f'Bearer {settings.FLW_SECRET_KEY}'}
    if not tx_ref:
        print('❌ CRITICAL: tx_ref is empty/None!')
        return Response({'detail': 'tx_ref is required.'}, status=400)

    print(f'✅ tx_ref validated: {tx_ref}')

    # If transaction_id missing, try to look it up by tx_ref
    if not transaction_id:
        print('🔄 transaction_id missing, looking up by tx_ref...')
        try:
            lookup_url = f"https://api.flutterwave.com/v3/transactions?tx_ref={tx_ref}"
            print(f'🌐 Flutterwave lookup URL: {lookup_url}')
            lookup_resp = requests.get(lookup_url, headers=headers, timeout=10)
            lookup_data = lookup_resp.json()
            print(f'📨 Flutterwave lookup response: {lookup_data}')
            # Handle both list and single formats
            if lookup_data.get('status') == 'success' and lookup_data.get('data'):
                # data may be a list or dict
                found = lookup_data['data']
                if isinstance(found, list) and len(found) > 0:
                    transaction_id = found[0].get('id') or found[0].get('transaction_id')
                elif isinstance(found, dict):
                    transaction_id = found.get('id') or found.get('transaction_id')
                print(f'✅ Found transaction_id: {transaction_id}')
        except Exception as e:
            print(f'⚠️ Lookup failed: {e}')
            transaction_id = transaction_id

    if not transaction_id:
        print('❌ transaction_id still empty after lookup')
        return Response({'detail': 'transaction_id not found. Please provide transaction_id or try again.'}, status=400)

    print(f'✅ transaction_id ready: {transaction_id}')
    verify_url = f"https://api.flutterwave.com/v3/transactions/{transaction_id}/verify"
    print(f'🌐 Verifying with URL: {verify_url}')
    response = requests.get(verify_url, headers=headers, timeout=10)
    data = response.json()
    print(f'📨 Verification response: {data}')

    if data.get('status') == 'success' and data.get('data', {}).get('status') == 'successful':
        print('✅ Payment verified as successful')
        # Ensure tx_ref matches
        if data.get('data', {}).get('tx_ref') != tx_ref:
            print(f'❌ tx_ref mismatch: {data.get("data", {}).get("tx_ref")} != {tx_ref}')
            return Response({'detail': 'Payment verification tx_ref mismatch.'}, status=400)

        # Find the pre-created order (created in initialize_payment)
        order = Order.objects.filter(buyer=request.user, flutterwave_tx_ref=tx_ref).order_by('-id').first()
        if not order:
            print(f'❌ Order not found for tx_ref: {tx_ref}')
            return Response({'detail': 'Order not found for this tx_ref.'}, status=404)

        print(f'✅ Found order: {order.id}')

        # Mark paid
        order.transaction_id = str(transaction_id)
        order.payment_status = 'Successful'
        order.status = 'Paid'
        order.save(update_fields=['transaction_id', 'payment_status', 'status'])
        print(f'✅ Order marked as paid')

        # 🧹 Clear the cart only after successful payment verification
        deleted_count, _ = CartItem.objects.filter(cart__user=request.user).delete()
        print(f"🧹 Cleared {deleted_count} items from user's cart after successful payment")

        # 📧 Email will be sent by webhook, not here
        print(f'📧 Email will be triggered by Flutterwave webhook')

        return Response({'detail': 'Payment verified. Order marked paid.', 'order_id': order.id})
    else:
        print(f'❌ Payment verification failed')
        return Response({'detail': 'Payment verification failed.'}, status=400)




@api_view(['POST'])
@permission_classes([IsAuthenticated])
def mark_order_paid(request):
    """
    Called by mobile app when PaymentSuccessScreen loads (which means payment succeeded).
    Marks the order as paid, clears cart, and sends confirmation email immediately.
    """
    print('\n========== MARK ORDER PAID ENDPOINT ==========')
    print(f'⏱️  Timestamp: {datetime.datetime.now().isoformat()}')
    print(f'👤 User: {request.user}')
    print(f'📦 Request data: {request.data}')
    
    tx_ref = request.data.get('tx_ref')
    print(f'🔍 tx_ref: {tx_ref}')
    
    if not tx_ref:
        print('❌ tx_ref is required')
        return Response({'detail': 'tx_ref is required.'}, status=400)
    
    try:
        # Find the order created by initialize_payment
        order = Order.objects.filter(buyer=request.user, flutterwave_tx_ref=tx_ref).order_by('-id').first()
        if not order:
            print(f'❌ Order not found for tx_ref: {tx_ref}')
            return Response({'detail': 'Order not found for this tx_ref.'}, status=404)
        
        print(f'✅ Found order: {order.id}')
        
        # Mark order as paid
        order.payment_status = 'Successful'
        order.status = 'Paid'
        order.save(update_fields=['payment_status', 'status'])
        print(f'✅ Order marked as paid')
        
        # Clear cart
        deleted_count, _ = CartItem.objects.filter(cart__user=request.user).delete()
        print(f'🧹 Cleared {deleted_count} items from cart')
        
        # Send confirmation email with product URLs and seller info
        try:
            print('📧 Sending confirmation email...')
            
            order_items = OrderItem.objects.filter(order=order).select_related('product', 'seller')
            total_items = sum(item.quantity for item in order_items)
            
            # Build order items summary for email with product URLs and seller info
            items_summary = []
            for item in order_items:
                product_url = f"https://suqsphere.com/product/{item.product.id}"
                seller_email = item.seller.email if item.seller else 'N/A'
                seller_phone = item.seller.phone_number if item.seller else 'N/A'
                items_summary.append(
                    f"• {item.quantity}x {item.product.title} (₦{item.price_at_purchase})\n"
                    f"  Product: {product_url}\n"
                    f"  Seller: {item.seller.get_full_name() or item.seller.username if item.seller else 'N/A'} | "
                    f"Email: {seller_email} | Phone: {seller_phone}"
                )
            
            additional_details = {
                'Order ID': str(order.id),
                'Transaction ID': order.flutterwave_tx_ref,
                'Buyer': request.user.get_full_name() or request.user.username,
                'Email': request.user.email,
                'Phone': request.user.phone_number or 'N/A',
                'Total Items': str(total_items),
                'Total Amount': f"₦{order.total_amount:,.2f}",
                'Items': '\n'.join(items_summary) if items_summary else 'N/A',
                'Order Date': order.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            }
            
            EmailService.send_admin_notification(
                subject=f"New Order #{order.id} - Payment Successful",
                message=f"Customer {request.user.get_full_name() or request.user.username} has completed payment.",
                additional_details=additional_details,
            )
            print(f'✅ Confirmation email sent for Order #{order.id}')
        except Exception as e:
            print(f'⚠️ Error sending email (non-critical): {str(e)}')
            print(traceback.format_exc())
        
        return Response({
            'detail': 'Payment confirmed. Order marked paid and confirmation email sent.',
            'order_id': order.id
        }, status=200)
    
    except Exception as e:
        print(f'❌ Error: {str(e)}')
        print(traceback.format_exc())
        return Response({'detail': str(e)}, status=500)


def _process_order_after_payment(order, request_data=None):
    """Handle admin notification emails and shipping creation for a paid order."""
    import json

    # --- Send email to superusers using EmailService (same approach as manual_checkout) ---
    try:
        order_items = OrderItem.objects.filter(order=order).select_related('product', 'seller')
        total_items = sum(item.quantity for item in order_items)
        
        message = "A new Flutterwave payment has been received and processed. Order is ready for fulfillment."
        
        # Build order items summary for email with product URLs and seller info
        items_summary = []
        for item in order_items:
            product_url = f"https://suqsphere.com/product/{item.product.id}"
            seller_email = item.seller.email if item.seller else 'N/A'
            seller_phone = item.seller.phone_number if item.seller else 'N/A'
            items_summary.append(
                f"• {item.quantity}x {item.product.title} (₦{item.price_at_purchase})\n"
                f"  Product: {product_url}\n"
                f"  Seller: {item.seller.get_full_name() or item.seller.username if item.seller else 'N/A'} | "
                f"Email: {seller_email} | Phone: {seller_phone}"
            )
        
        additional_details = {
            'Order ID': str(order.id),
            'Transaction ID': order.transaction_id or 'N/A',
            'Buyer': order.buyer.get_full_name() or order.buyer.username if order.buyer else 'Unknown',
            'Email': order.buyer.email if order.buyer else 'N/A',
            'Phone': order.buyer.phone_number if order.buyer else 'N/A',
            'Total Items': str(total_items),
            'Total Amount': f"₦{order.total_amount:,.2f}",
            'Items': '\n'.join(items_summary) if items_summary else 'N/A',
            'Order Date': order.created_at.strftime('%Y-%m-%d %H:%M:%S'),
        }
        
        EmailService.send_admin_notification(
            subject=f"New Order #{order.id} - Payment Successful",
            message=message,
            additional_details=additional_details,
        )
        print(f"✅ Order notification email sent to admins for Order #{order.id}")
    except Exception as email_error:
        # Log email error but don't fail the process
        print(f"⚠️ Failed to send order notification email (non-critical): {email_error}")
        print(traceback.format_exc())

    # Create Terminal Africa shipment if we have all required metadata
    try:
        rate_id = order.terminal_africa_rate_id
        pickup_address_id = order.terminal_africa_pickup_address_id
        delivery_address_id = order.terminal_africa_delivery_address_id
        parcel_id = order.terminal_africa_parcel_id

        if rate_id and pickup_address_id and delivery_address_id and parcel_id:
            headers_ta = {
                "Authorization": f"Bearer {settings.TERMINAL_AFRICA_SECRET_KEY}",
                "Content-Type": "application/json",
                "Accept": "application/json",
            }

            shipment_payload = {
                "pickup_address_id": pickup_address_id,
                "delivery_address_id": delivery_address_id,
                "parcels": [parcel_id],
                "rate_id": rate_id,
            }

            ta_resp = requests.post(
                f"{settings.TERMINAL_AFRICA_BASE_URL}/shipments",
                json=shipment_payload,
                headers=headers_ta,
            )

            if ta_resp.status_code in [200, 201]:
                ta_data = ta_resp.json()
                shipment_id = None
                if ta_data.get('data') and isinstance(ta_data['data'], dict):
                    shipment_id = ta_data['data'].get('id') or ta_data['data'].get('_id')
                shipment_id = shipment_id or ta_data.get('id') or ta_data.get('_id')

                order.terminal_africa_shipment_id = shipment_id
                order.kwik_delivery_id = shipment_id or order.kwik_delivery_id
                order.delivery_status = 'PickedUp'
                order.status = 'Shipped'
                order.save(update_fields=['terminal_africa_shipment_id', 'kwik_delivery_id', 'delivery_status', 'status'])
            else:
                print("❌ Terminal Africa shipment creation failed:", ta_resp.status_code, ta_resp.text)
    except Exception as e:
        print("🔥 Terminal Africa shipping error:", str(e))
        rate_id = order.terminal_africa_rate_id
        pickup_address_id = order.terminal_africa_pickup_address_id
        delivery_address_id = order.terminal_africa_delivery_address_id
        parcel_id = order.terminal_africa_parcel_id

        if rate_id and pickup_address_id and delivery_address_id and parcel_id:
            headers_ta = {
                "Authorization": f"Bearer {settings.TERMINAL_AFRICA_SECRET_KEY}",
                "Content-Type": "application/json",
                "Accept": "application/json",
            }

            shipment_payload = {
                "pickup_address_id": pickup_address_id,
                "delivery_address_id": delivery_address_id,
                "parcels": [parcel_id],
                "rate_id": rate_id,
            }

            ta_resp = requests.post(
                f"{settings.TERMINAL_AFRICA_BASE_URL}/shipments",
                json=shipment_payload,
                headers=headers_ta,
            )

            if ta_resp.status_code in [200, 201]:
                ta_data = ta_resp.json()
                shipment_id = None
                if ta_data.get('data') and isinstance(ta_data['data'], dict):
                    shipment_id = ta_data['data'].get('id') or ta_data['data'].get('_id')
                shipment_id = shipment_id or ta_data.get('id') or ta_data.get('_id')

                order.terminal_africa_shipment_id = shipment_id
                order.kwik_delivery_id = shipment_id or order.kwik_delivery_id
                order.delivery_status = 'PickedUp'
                order.status = 'Shipped'
                order.save(update_fields=['terminal_africa_shipment_id', 'kwik_delivery_id', 'delivery_status', 'status'])
            else:
                print("❌ Terminal Africa shipment creation failed:", ta_resp.status_code, ta_resp.text)
    except Exception as e:
        print("🔥 Terminal Africa shipping error:", str(e))


@api_view(['POST'])
@permission_classes([AllowAny])
def flutterwave_webhook(request):
    """Endpoint for Flutterwave to POST transaction events. This allows server-side processing
    when Flutterwave notifies us directly (no auth token)."""
    print('\n========== FLUTTERWAVE WEBHOOK RECEIVED ==========')
    print(f'⏱️  Timestamp: {datetime.datetime.now().isoformat()}')
    
    import hashlib
    import hmac
    import json
    
    # 🔐 Verify webhook signature for security
    secret_hash = "Boolean@int95Boolean@int95Boolean@int95Boolean@int95Boolean@int95"
    
    try:
        # Get the signature from request header
        signature = request.headers.get('verificationHash') or request.headers.get('X-Flutterwave-Signature') or ''
        print(f'🔐 Signature from header: {signature[:50]}...' if signature else '🔐 Signature from header: MISSING')
        
        # Get raw body
        if hasattr(request, 'body'):
            body = request.body
            if isinstance(body, bytes):
                body = body.decode('utf-8')
        else:
            body = json.dumps(request.data)
        
        print(f'📦 Raw body length: {len(body)} bytes')
        
        # Compute HMAC-SHA256 signature
        if signature:
            computed_hash = hmac.new(
                secret_hash.encode('utf-8'),
                body.encode('utf-8'),
                hashlib.sha256
            ).hexdigest()
            
            print(f'✅ Computed hash: {computed_hash[:50]}...')
            
            if signature.lower() != computed_hash.lower():
                print(f'❌ SIGNATURE MISMATCH! Request may be fraudulent.')
                return Response({'detail': 'Invalid webhook signature.'}, status=401)
            else:
                print(f'✅ Signature verified successfully!')
        else:
            print(f'⚠️  No signature provided, proceeding (webhook may be from Flutterwave test)')
        
        # Proceed with webhook processing
        payload = request.data or {}
        print(f'📦 Webhook payload: {payload}')
        
        tx_ref = payload.get('data', {}).get('tx_ref') or payload.get('tx_ref') or payload.get('data', {}).get('meta', {}).get('tx_ref')
        transaction_id = payload.get('data', {}).get('id') or payload.get('id') or payload.get('data', {}).get('transaction_id')

        print(f'🔍 Extracted tx_ref: {tx_ref}')
        print(f'🔍 Extracted transaction_id: {transaction_id}')

        if not tx_ref:
            print('❌ tx_ref missing in webhook payload')
            return Response({'detail': 'tx_ref missing in webhook payload.'}, status=400)

        # Try to verify transaction with Flutterwave using transaction_id if available
        headers = {'Authorization': f'Bearer {settings.FLW_SECRET_KEY}'}
        found_success = False
        if transaction_id:
            print(f'🔄 Verifying with transaction_id: {transaction_id}')
            verify_url = f"https://api.flutterwave.com/v3/transactions/{transaction_id}/verify"
            resp = requests.get(verify_url, headers=headers, timeout=10)
            data = resp.json()
            print(f'📨 Flutterwave response: {data}')
            if data.get('status') == 'success' and data.get('data', {}).get('status') == 'successful' and data.get('data', {}).get('tx_ref') == tx_ref:
                found_success = True
                print('✅ Verified via transaction_id')

        if not found_success:
            print('🔄 Trying lookup by tx_ref...')
            # Try lookup by tx_ref
            try:
                lookup_url = f"https://api.flutterwave.com/v3/transactions?tx_ref={tx_ref}"
                lookup_resp = requests.get(lookup_url, headers=headers, timeout=10)
                lookup_data = lookup_resp.json()
                print(f'📨 Lookup response: {lookup_data}')
                if lookup_data.get('status') == 'success' and lookup_data.get('data'):
                    found = lookup_data['data']
                    if isinstance(found, list) and len(found) > 0:
                        item = found[0]
                        if item.get('status') == 'successful' and item.get('tx_ref') == tx_ref:
                            transaction_id = item.get('id') or item.get('transaction_id')
                            found_success = True
                            print(f'✅ Verified via lookup, transaction_id: {transaction_id}')
                    elif isinstance(found, dict) and found.get('status') == 'successful' and found.get('tx_ref') == tx_ref:
                        transaction_id = found.get('id') or found.get('transaction_id')
                        found_success = True
                        print(f'✅ Verified via lookup (dict), transaction_id: {transaction_id}')
            except Exception as e:
                print(f'⚠️ Lookup failed: {e}')
                pass

        if not found_success:
            print('❌ Transaction not verified or not successful')
            return Response({'detail': 'Transaction not verified or not successful.'}, status=400)

        print(f'\n✅ Payment verified! Now sending confirmation email...')
        
        # 📧 FIND THE ORDER AND SEND EMAIL
        # The order was already created by initialize_payment or checkout/complete
        order = Order.objects.filter(flutterwave_tx_ref=tx_ref).order_by('-id').first()
        if not order:
            print(f'⚠️ Order not found for tx_ref: {tx_ref}. May have already been processed.')
            return Response({'detail': 'Order not found for this tx_ref.'}, status=404)

        print(f'✅ Found order: {order.id}')
        
        # 📧 SEND ADMIN CONFIRMATION EMAIL (webhook confirms payment with Flutterwave)
        try:
            print('📧 Sending payment confirmation email from webhook...')
            _process_order_after_payment(order, request.data)
            print('✅ Confirmation email sent from webhook')
        except Exception as e:
            print(f"⚠️ Failed to send confirmation email: {e}")
            import traceback
            print(traceback.format_exc())

        return Response({'detail': 'Webhook processed, order confirmed and email sent.'})
    
    except Exception as e:
        print(f'❌ Webhook processing error: {str(e)}')
        import traceback
        print(traceback.format_exc())
        return Response({'detail': f'Webhook error: {str(e)}'}, status=500)
    except Exception as e:
        print('🔥 Webhook processing error:', str(e))
        return Response({'detail': str(e)}, status=500)


    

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


class SalesHistoryView(generics.ListAPIView):
    """Fetch all completed sales by the logged-in user (seller)."""
    serializer_class = CompletedPurchaseSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return CompletedPurchase.objects.filter(seller=self.request.user).order_by('-id')