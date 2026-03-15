from django.db import transaction
from django.db.models import F
from django.db.models.functions import Greatest

from User.models import ArtisanProfile
from products.models import Product


@transaction.atomic
def release_order_allocations(order) -> None:
    """Return reserved stock/capacity for a cancelled payment order."""
    if order.status != order.Status.CANCELLED:
        return

    for item in order.items.select_related("product", "artisan"):
        Product.objects.filter(pk=item.product_id).update(stock_quantity=F("stock_quantity") + item.quantity)
        ArtisanProfile.objects.filter(user=item.artisan).update(
            current_week_committed=Greatest(F("current_week_committed") - item.quantity, 0)
        )
