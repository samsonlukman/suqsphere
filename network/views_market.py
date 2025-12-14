from django.contrib.auth import authenticate, login, logout
from django.db import IntegrityError
from django.http import HttpResponse, HttpResponseRedirect
from django.shortcuts import render
from django.urls import reverse
from django.contrib.auth.decorators import login_required
from .views import *
from django.contrib import messages
from django.db.models import Sum
from .models import *



# This function handles the rendering of the index page with all active listings and categories
def market(request):
    if not request.user.is_authenticated:
        return HttpResponseRedirect(reverse('network_login'))
    
    user = request.user
    feed_type = request.GET.get('feed', 'all')  # 'all' or 'friends'
    
    # Get all categories
    allCategories = Category.objects.all()
    
    # Get featured products
    featured_products = Product.objects.filter(
        is_active=True, 
        is_sold_out=False, 
        is_featured=True
    ).order_by('-created_at')[:5]
    
    # Get products based on feed type
    if feed_type == 'friends':
        # Get user's friends
        following = Follow.objects.filter(follower=user).values_list('following', flat=True)
        followers = Follow.objects.filter(following=user).values_list('follower', flat=True)
        friends = set(following).intersection(followers)
        
        # Products from friends only (matching mobile app FriendsMarketScreen.js)
        items = Product.objects.filter(
            is_active=True, 
            is_sold_out=False,
            seller__in=friends
        ).order_by('-created_at')
    else:
        # All products (matching mobile app MarketScreen.js)
        items = Product.objects.filter(
            is_active=True, 
            is_sold_out=False
        ).order_by('-created_at')
    
    # Pagination for initial load
    from django.core.paginator import Paginator
    paginator = Paginator(items, 12)
    page_number = request.GET.get('page', 1)
    page_items = paginator.get_page(page_number)
    
    context = {
        "item": page_items, 
        "category": allCategories,
        "featured_products": featured_products,
        "feed_type": feed_type,
        "has_next_page": page_items.has_next(),
        "next_page_url": f"?page={page_items.next_page_number()}" if page_items.has_next() else None,
    }
    return render(request, "market/index.html", context)

def pay(request, tx_ref):
    if not request.user.is_authenticated:
        error_message = "You need to log in to access this page."
        return render(request, "market/error.html", {
            "error": error_message,
        })

    trans_ref = request.GET.get("tx_ref")
    tx_ref = trans_ref


        # Display a success message to the user
    success_message = "Payment made successfully"

    # Redirect the user to the listing page
    return render(request, "market/pay_success.html", {
        "success_message": success_message,

    })



def closedDetails(request, id):
    """
    Handles the rendering of the details page for a specific product.
    Parameters:
        request: HTTP request object
        id: primary key of the product in the database
    Returns:
        An HTTP response with the product details page rendered
    """
    if not request.user.is_authenticated:
        error_message = "You need to log in to access this page."
        return render(request, "market/error.html", {
            "error": error_message,
        })

    try:
        # Get the product data from the database using the provided primary key
        product = Product.objects.get(pk=id, is_active=True)
    except Product.DoesNotExist:
        return render(request, "market/error.html", {
            "error": "Product not found.",
        })

    # Check if the current user has this product in their cart
    cart, created = Cart.objects.get_or_create(user=request.user)
    isCart = CartItem.objects.filter(cart=cart, product=product).exists()
    
    # Get all comments for the current product
    allComments = MarketComment.objects.filter(product=product)

    # Check if the current user is the seller of the product
    isOwner = request.user == product.seller

    currencies = [
        "AED", "ARS", "AUD", "BRL", "CAD", "CHF", "CZK", "ETB", "EUR", "GBP",
        "GHS", "ILS", "INR", "JPY", "KES", "MAD", "MUR", "MYR", "NGN", "NOK",
        "NZD", "PEN", "PLN", "RUB", "RWF", "SAR", "SEK", "SGD", "SLL", "TZS",
        "UGX", "USD", "XAF", "XOF", "ZAR", "ZMK", "ZMW", "MWK"
    ]

    # Render the listing page with the relevant data
    return render(request, "market/itemDetails.html", {
        "listing": product,
        "isListingInWatchList": isCart,
        "isOwner": isOwner,
        "flutterwaveCurrencies": currencies,
        "allComments": allComments,
    })


# This function handles the removal of a product from the current user's cart
def remove_cart(request, id):
    if not request.user.is_authenticated:
        error_message = "You need to log in to access this page."
        return render(request, "market/error.html", {
            "error": error_message,
        })

    try:
        product = Product.objects.get(pk=id, is_active=True)
    except Product.DoesNotExist:
        return render(request, "market/error.html", {
            "error": "Product not found.",
        })
    
    # Get or create cart for the current user
    cart, created = Cart.objects.get_or_create(user=request.user)
    # Remove the product from the cart
    CartItem.objects.filter(cart=cart, product=product).delete()
    # Redirect to the listing page
    return HttpResponseRedirect(reverse("item", args=(id,)))

# This function handles the addition of a product to the current user's cart
def add_cart(request, id):
    if not request.user.is_authenticated:
        error_message = "You need to log in to access this page."
        return render(request, "market/error.html", {
            "error": error_message,
        })

    try:
        product = Product.objects.get(pk=id, is_active=True, is_sold_out=False)
    except Product.DoesNotExist:
        return render(request, "market/error.html", {
            "error": "Product not found or is sold out.",
        })
    
    # Get or create cart for the current user
    cart, created = Cart.objects.get_or_create(user=request.user)
    # Add the product to the cart (or increase quantity if already exists)
    cart_item, item_created = CartItem.objects.get_or_create(
        cart=cart, 
        product=product, 
        defaults={'quantity': 1}
    )
    if not item_created:
        cart_item.quantity += 1
        cart_item.save()

    # Redirect to the listing page
    return HttpResponseRedirect(reverse("item", args=(id,)))

# This function is responsible for displaying the watchlist page for the user


def display_cart(request):
    if not request.user.is_authenticated:
        error_message = "You need to log in to access this page."
        return render(request, "market/error.html", {
            "error": error_message,
        })

    # Get or create cart for the current user
    cart, created = Cart.objects.get_or_create(user=request.user)
    # Get all the cart items
    cart_items = cart.items.all()

    # Calculate the total amount for each currency in the cart
    amount = {}
    for cart_item in cart_items:
        product = cart_item.product
        currency = product.currency
        if currency:
            currency_name = currency.currencyName if hasattr(currency, 'currencyName') else str(currency)
            if currency_name not in amount:
                amount[currency_name] = 0
            amount[currency_name] += float(product.price * cart_item.quantity)

    currencies = [
        "AED", "ARS", "AUD", "BRL", "CAD", "CHF", "CZK", "ETB", "EUR", "GBP",
        "GHS", "ILS", "INR", "JPY", "KES", "MAD", "MUR", "MYR", "NGN", "NOK",
        "NZD", "PEN", "PLN", "RUB", "RWF", "SAR", "SEK", "SGD", "SLL", "TZS",
        "UGX", "USD", "XAF", "XOF", "ZAR", "ZMK", "ZMW", "MWK"
    ]

    context = {
        "cart_items": cart_items,
        "flutterwaveCurrencies": currencies,
        "amount": amount,
    }

    # Render the cart page, passing in the items and amount to display
    return render(request, "market/cart.html", context)


# This function is responsible for adding a new comment to a product
def addComment(request, id):
    if not request.user.is_authenticated:
        error_message = "You need to log in to access this page."
        return render(request, "market/error.html", {
            "error": error_message,
        })

    try:
        product = Product.objects.get(pk=id, is_active=True)
    except Product.DoesNotExist:
        return render(request, "market/error.html", {
            "error": "Product not found.",
        })
    
    # Get the message for the new comment from the request
    message = request.POST.get("newComment", "").strip()
    if not message:
        return HttpResponseRedirect(reverse("item", args=(id,)))

    # Create a new comment object with the author, product, and message
    newComment = MarketComment(
        author=request.user,
        product=product,
        message=message
    )
    # Save the comment to the database
    newComment.save()
    # Redirect the user back to the listing page
    return HttpResponseRedirect(reverse("item", args=(id,)))


def listing(request, id):
    """
    Handles the rendering of the details page for a specific product.
    Parameters:
        request: HTTP request object
        id: primary key of the product in the database
    Returns:
        An HTTP response with the product listing page rendered
    """
    # Get the product data from the database using the provided primary key
    if not request.user.is_authenticated:
        error_message = "You need to log in to access this page."
        return render(request, "market/error.html", {
            "error": error_message,
        })

    try:
        product = Product.objects.get(pk=id, is_active=True)
    except Product.DoesNotExist:
        return render(request, "market/error.html", {
            "error": "Product not found.",
        })

    # Check if the current user has this product in their cart
    cart, created = Cart.objects.get_or_create(user=request.user)
    isInCart = CartItem.objects.filter(cart=cart, product=product).exists()

    # Get all comments for the current product
    allComments = MarketComment.objects.filter(product=product)

    # Check if the current user is the seller of the product
    isOwner = request.user == product.seller

    # Get related products (same category)
    related_products = Product.objects.filter(
        category=product.category, 
        is_active=True, 
        is_sold_out=False
    ).exclude(id=product.id)[:4]

    # Render the listing page with the relevant data
    return render(request, "market/listing.html", {
        "listing": product,
        "isListingInWatchList": isInCart,
        "allComments": allComments,
        "isOwner": isOwner,
        "related_products": related_products,
    })


def create_listing(request):
    if not request.user.is_authenticated:
        error_message = "You need to log in to access this page."
        return render(request, "market/error.html", {
            "error": error_message,
        })

    if request.method == "GET":
        allCategories = Category.objects.all()
        allCurrencies = Currency.objects.all()
        context = {
            "category": allCategories,
            "currency": allCurrencies,
        }
        return render(request, "market/create.html", context)

    elif request.method == "POST":
        title = request.POST.get("title", "").strip()
        description = request.POST.get("description", "").strip()
        images = request.FILES.getlist("images")  # Get the list of uploaded image files
        price = request.POST.get("price", "0")
        category_id = request.POST.get("category")
        currency_id = request.POST.get("currency")
        state = request.POST.get("state", "LAGOS")
        stock_quantity = request.POST.get("stock_quantity", "1")

        if not title or not description or not price:
            return render(request, "market/error.html", {
                "error": "Please fill in all required fields.",
            })

        try:
            categoryData = Category.objects.get(pk=category_id)
            currencyData = Currency.objects.get(pk=currency_id)
            price_decimal = float(price)
            stock_int = int(stock_quantity)
        except (Category.DoesNotExist, Currency.DoesNotExist, ValueError):
            return render(request, "market/error.html", {
                "error": "Invalid category, currency, price, or stock quantity.",
            })

        # Create the product
        newProduct = Product(
            title=title,
            description=description,
            price=price_decimal,
            category=categoryData,
            seller=request.user,
            currency=currencyData,
            state=state,
            stock_quantity=stock_int,
            is_active=True
        )
        newProduct.save()

        # Add images
        for image in images:
            MarketImage.objects.create(product=newProduct, image=image)

        return HttpResponseRedirect(reverse("market"))


def displayCategory(request, category):
    """
    Handles displaying products in a specific category.
    """
    if request.method == "POST":
        # Get the category selected by the user
        formCategory = request.POST.get("category")
        try:
            category_obj = Category.objects.get(categoryName=formCategory)
        except Category.DoesNotExist:
            return render(request, "market/error.html", {
                "error": "Category not found.",
            })

        # Get all active products in the selected category
        activeItems = Product.objects.filter(is_active=True, is_sold_out=False, category=category_obj).order_by('-created_at')

        # Get all categories to display
        allCategories = Category.objects.all()

        return render(request, "market/category.html", {
            "items": activeItems,
            "category": allCategories
        })
    else:
        # Get the selected category from the URL parameter
        try:
            category_obj = Category.objects.get(categoryName=category)
        except Category.DoesNotExist:
            return render(request, "market/error.html", {
                "error": "Category not found.",
            })

        # Get all active products in the selected category
        activeItems = Product.objects.filter(is_active=True, is_sold_out=False, category=category_obj).order_by('-created_at')

        # Get all categories to display
        allCategories = Category.objects.all()

        return render(request, "market/category.html", {
            "items": activeItems,
            "category": allCategories
        })



def selectedCategories(request):
    if request.method == "POST":
        # Get the category selected by the user
        formCategory = request.POST.get("category")
        try:
            category_obj = Category.objects.get(categoryName=formCategory)
        except Category.DoesNotExist:
            return render(request, "market/error.html", {
                "error": "Category not found.",
            })

        # Get all active products in the selected category
        activeItems = Product.objects.filter(is_active=True, is_sold_out=False, category=category_obj).order_by('-created_at')

        # Get all categories to display
        allCategories = Category.objects.all()

        return render(request, "market/category.html", {
            "items": activeItems,
            "category": allCategories
        })
def my_items(request):
    if not request.user.is_authenticated:
        error_message = "You need to log in to access this page."
        return render(request, "market/error.html", {
            "error": error_message,
        })

    own_items = Product.objects.filter(seller=request.user).order_by('-created_at')
    return render(request, "market/my_items.html", {
        "items": own_items,
    })

def login_view(request):
    if request.method == "POST":

        # Attempt to sign user in
        username = request.POST["username"]
        password = request.POST["password"]
        user = authenticate(request, username=username, password=password)

        # Check if authentication successful
        if user is not None:
            login(request, user)
            return HttpResponseRedirect(reverse("market"))
        else:
            return render(request, "market/login.html", {
                "message": "Invalid username and/or password."
            })
    else:
        return render(request, "market/login.html")


def logout_view(request):
    """
    Handles user logout.
    """
    logout(request)
    return HttpResponseRedirect(reverse("market"))


def register(request):
    if request.method == "POST":
        first_name = request.POST["first_name"]
        last_name = request.POST["last_name"]
        username = request.POST["username"]
        email = request.POST["email"]
        password = request.POST["password"]
        confirmation = request.POST["confirmation"]
        profile_pics = request.FILES.get("profile_pic")

        if password != confirmation:
            return render(request, "network/register.html", {
                "message": "Passwords must match."
            })

        try:
            user = User.objects.create_user(username=username, email=email, password=password)
            user.first_name = first_name
            user.last_name = last_name
            user.save()

            if profile_pics:
                user.profile_pics.save(profile_pics.name, profile_pics, save=True)
        except IntegrityError:
            return render(request, "network/register.html", {
                "message": "Username already taken."
            })
        except ValidationError as e:
            return render(request, "network/register.html", {
                "message": e.message
            })

        login(request, user)
        return HttpResponseRedirect(reverse("market"))
    else:
        return render(request, "network/register.html")

