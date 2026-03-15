from django import forms

from .models import Product, ProductReview


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = (
            "name",
            "category",
            "description",
            "price",
            "stock_quantity",
            "is_active",
            "image",
        )


class ProductReviewForm(forms.ModelForm):
    class Meta:
        model = ProductReview
        fields = ("rating", "comment")

    def clean_comment(self):
        comment = (self.cleaned_data.get("comment") or "").strip()
        lower_comment = comment.lower()

        blocked_tokens = ["http://", "https://", "www.", "telegram", "whatsapp"]
        if any(token in lower_comment for token in blocked_tokens):
            raise forms.ValidationError("Links and direct contact spam are not allowed in reviews.")

        if len(comment) > 800:
            raise forms.ValidationError("Review comment is too long.")

        if comment and len(set(comment)) <= 3 and len(comment) >= 12:
            raise forms.ValidationError("Review looks like spam. Please write a clear comment.")

        return comment
