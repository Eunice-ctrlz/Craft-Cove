from products.models import Product, WishlistItem

SESSION_WISHLIST_KEY = "wishlist"


def get_session_wishlist_ids(request):
    return set(request.session.get(SESSION_WISHLIST_KEY, []))


def save_session_wishlist_ids(request, wishlist_ids):
    request.session[SESSION_WISHLIST_KEY] = list(wishlist_ids)
    request.session.modified = True


def merge_session_wishlist_into_user(request, user):
    session_ids = get_session_wishlist_ids(request)
    if not session_ids:
        return

    for product_id_str in session_ids:
        try:
            product_id = int(product_id_str)
        except (TypeError, ValueError):
            continue

        product = Product.objects.filter(id=product_id, is_active=True).first()
        if not product:
            continue

        WishlistItem.objects.get_or_create(user=user, product=product)


def sync_user_wishlist_to_session(request, user):
    db_ids = set(
        WishlistItem.objects.filter(user=user, product__is_active=True)
        .values_list("product_id", flat=True)
    )
    save_session_wishlist_ids(request, {str(product_id) for product_id in db_ids})
