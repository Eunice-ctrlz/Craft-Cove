from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from User.models import ArtisanProfile, CustomerProfile, UserSettings
from orders.models import Order, OrderItem
from payments.models import PaymentTransaction
from products.models import Category, Product


class Command(BaseCommand):
    help = "Seed marketplace demo data for Craft Cove"

    def handle(self, *args, **options):
        categories = ["Jewelry", "Textiles", "Woodwork", "Pottery"]
        category_objects = {}
        for name in categories:
            category, _ = Category.objects.get_or_create(name=name)
            category_objects[name] = category

        artisan_specs = [
            {
                "username": "artisan_amina",
                "email": "amina@example.com",
                "bio": "Handwoven baskets and textile decor.",
                "location": "Nairobi",
                "lat": -1.286389,
                "lng": 36.817223,
                "capacity": 120,
            },
            {
                "username": "artisan_kimani",
                "email": "kimani@example.com",
                "bio": "Carved wooden decor and utility pieces.",
                "location": "Nakuru",
                "lat": -0.303099,
                "lng": 36.080025,
                "capacity": 90,
            },
        ]

        artisans = []
        for spec in artisan_specs:
            user, created = User.objects.get_or_create(
                username=spec["username"],
                defaults={"email": spec["email"]},
            )
            if created:
                user.set_password("Pass1234!")
                user.save()
            profile, _ = ArtisanProfile.objects.get_or_create(user=user)
            profile.bio = spec["bio"]
            profile.location_name = spec["location"]
            profile.latitude = Decimal(str(spec["lat"]))
            profile.longitude = Decimal(str(spec["lng"]))
            profile.weekly_capacity = spec["capacity"]
            profile.current_week_committed = 0
            profile.save()
            UserSettings.objects.get_or_create(user=user)
            artisans.append(user)

        customer, created = User.objects.get_or_create(
            username="customer_demo",
            defaults={"email": "customer@example.com"},
        )
        if created:
            customer.set_password("Pass1234!")
            customer.save()
        CustomerProfile.objects.get_or_create(
            user=customer,
            defaults={
                "address": "Nairobi",
                "phone_number": "254700000001",
                "email": customer.email,
            },
        )
        UserSettings.objects.get_or_create(user=customer)

        products_data = [
            {
                "artisan": artisans[0],
                "category": category_objects["Textiles"],
                "name": "Kiondo Basket",
                "description": "Handwoven sisal kiondo basket with leather straps.",
                "price": Decimal("2500.00"),
                "stock": 20,
            },
            {
                "artisan": artisans[0],
                "category": category_objects["Jewelry"],
                "name": "Beaded Necklace",
                "description": "Colorful handcrafted beaded necklace.",
                "price": Decimal("1200.00"),
                "stock": 35,
            },
            {
                "artisan": artisans[1],
                "category": category_objects["Woodwork"],
                "name": "Carved Serving Tray",
                "description": "Olive-wood serving tray with etched rim.",
                "price": Decimal("3200.00"),
                "stock": 15,
            },
            {
                "artisan": artisans[1],
                "category": category_objects["Pottery"],
                "name": "Clay Tea Set",
                "description": "Six-piece handmade clay tea set.",
                "price": Decimal("4800.00"),
                "stock": 10,
            },
        ]

        product_objects = []
        for data in products_data:
            product, _ = Product.objects.get_or_create(
                artisan=data["artisan"],
                name=data["name"],
                defaults={
                    "category": data["category"],
                    "description": data["description"],
                    "price": data["price"],
                    "stock_quantity": data["stock"],
                    "is_active": True,
                },
            )
            product.category = data["category"]
            product.description = data["description"]
            product.price = data["price"]
            product.stock_quantity = max(product.stock_quantity, data["stock"])
            product.is_active = True
            product.save()
            product_objects.append(product)

        order, _ = Order.objects.get_or_create(
            customer=customer,
            status=Order.Status.PAID,
            total_amount=Decimal("3700.00"),
        )

        item_a, _ = OrderItem.objects.get_or_create(
            order=order,
            product=product_objects[0],
            artisan=product_objects[0].artisan,
            defaults={"quantity": 1, "price_at_purchase": Decimal("2500.00")},
        )
        item_b, _ = OrderItem.objects.get_or_create(
            order=order,
            product=product_objects[1],
            artisan=product_objects[1].artisan,
            defaults={"quantity": 1, "price_at_purchase": Decimal("1200.00")},
        )

        total = (item_a.price_at_purchase * item_a.quantity) + (item_b.price_at_purchase * item_b.quantity)
        order.total_amount = total
        order.status = Order.Status.PAID
        order.save()

        PaymentTransaction.objects.get_or_create(
            order=order,
            status=PaymentTransaction.Status.SUCCESS,
            amount=total,
            phone_number="254700000001",
            defaults={
                "provider": PaymentTransaction.Provider.DARAJA,
                "response_description": "Seeded successful payment",
                "mpesa_receipt_number": "SEED12345",
                "provider_reference": "SEED12345",
                "callback_processed": True,
            },
        )

        self.stdout.write(self.style.SUCCESS("Marketplace seed data created/updated."))
