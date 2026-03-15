from orders.models import Cart, CartItem
from products.models import Product

SESSION_CART_KEY = "cart"


def get_session_cart(request):
    return request.session.get(SESSION_CART_KEY, {})


def save_session_cart(request, cart_data):
    request.session[SESSION_CART_KEY] = cart_data
    request.session.modified = True


def merge_session_cart_into_user_cart(request, user):
    session_cart = get_session_cart(request)
    if not session_cart:
        return

    cart, _ = Cart.objects.get_or_create(user=user)

    for product_id_str, quantity in session_cart.items():
        try:
            product_id = int(product_id_str)
            clean_quantity = max(int(quantity), 1)
        except (TypeError, ValueError):
            continue

        product = Product.objects.filter(id=product_id, is_active=True).first()
        if not product:
            continue
        if user == product.artisan:
            continue

        clean_quantity = min(clean_quantity, product.stock_quantity)
        if clean_quantity <= 0:
            continue

        cart_item, created = CartItem.objects.get_or_create(
            cart=cart,
            product=product,
            defaults={"quantity": clean_quantity},
        )
        if not created:
            # Use max to avoid duplicating quantities when session was previously synced from DB cart.
            cart_item.quantity = min(max(cart_item.quantity, clean_quantity), product.stock_quantity)
            cart_item.save(update_fields=["quantity"])


def sync_user_cart_to_session(request, user):
    cart = Cart.objects.filter(user=user).first()
    if not cart:
        save_session_cart(request, {})
        return

    cart_data = {}
    items = cart.items.select_related("product").filter(product__is_active=True)
    for item in items:
        quantity = min(max(item.quantity, 1), item.product.stock_quantity)
        if quantity > 0:
            cart_data[str(item.product_id)] = quantity

    save_session_cart(request, cart_data)


def clear_user_cart(user):
    cart = Cart.objects.filter(user=user).first()
    if not cart:
        return
    cart.items.all().delete()
