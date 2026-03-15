from django.contrib.auth.models import User
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils.text import slugify

# Create your models here.


class Category(models.Model):
	name = models.CharField(max_length=60, unique=True)
	slug = models.SlugField(max_length=70, unique=True, blank=True)

	class Meta:
		ordering = ("name",)
		verbose_name_plural = "Categories"

	def __str__(self):
		return self.name

	def save(self, *args, **kwargs):
		if not self.slug:
			self.slug = slugify(self.name)
		super().save(*args, **kwargs)


class Product(models.Model):
	artisan = models.ForeignKey(User, on_delete=models.CASCADE, related_name="products")
	category = models.ForeignKey(
		Category,
		on_delete=models.SET_NULL,
		null=True,
		blank=True,
		related_name="products",
	)
	name = models.CharField(max_length=120)
	slug = models.SlugField(max_length=150, unique=True, blank=True)
	description = models.TextField()
	price = models.DecimalField(max_digits=10, decimal_places=2)
	stock_quantity = models.PositiveIntegerField(default=0)
	is_active = models.BooleanField(default=True)
	image = models.ImageField(upload_to="products/", blank=True, null=True)
	created_at = models.DateTimeField(auto_now_add=True)
	updated_at = models.DateTimeField(auto_now=True)

	class Meta:
		ordering = ("-created_at",)

	def __str__(self):
		return self.name

	def save(self, *args, **kwargs):
		if not self.slug:
			self.slug = slugify(f"{self.name}-{self.artisan.username}")
		super().save(*args, **kwargs)


class ProductReview(models.Model):
	product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="reviews")
	user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="product_reviews")
	rating = models.PositiveSmallIntegerField(
		validators=[MinValueValidator(1), MaxValueValidator(5)]
	)
	comment = models.TextField(blank=True)
	is_approved = models.BooleanField(default=True)
	is_flagged_spam = models.BooleanField(default=False)
	created_at = models.DateTimeField(auto_now_add=True)
	updated_at = models.DateTimeField(auto_now=True)

	class Meta:
		ordering = ("-created_at",)
		unique_together = ("product", "user")

	def __str__(self):
		return f"{self.product.name} review by {self.user.username}"


class WishlistItem(models.Model):
	user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="wishlist_items")
	product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="wishlisted_by")
	created_at = models.DateTimeField(auto_now_add=True)

	class Meta:
		unique_together = ("user", "product")
		ordering = ("-created_at",)

	def __str__(self):
		return f"{self.user.username} wishlist -> {self.product.name}"
