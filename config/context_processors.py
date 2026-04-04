from orders.models import Cart
from products.models import WishlistItem

def nav_counts(request):
    if request.user.is_authenticated:
        try:
            cart = Cart.objects.get(user=request.user)
            cart_item_count = sum(item.quantity for item in cart.items.all())
        except Cart.DoesNotExist:
            cart_item_count = 0
            
        wishlist_item_count = request.user.wishlist_items.count()
    else:
        cart_item_count = 0
        wishlist_item_count = 0

    return {
        'cart_item_count': cart_item_count,
        'wishlist_item_count': wishlist_item_count,
    }