from django.urls import path

from apps.cart.views import CartItemAddView, CartItemDetailView, CartMergeView, CartView

app_name = "cart"

urlpatterns = [
    path("", CartView.as_view(), name="cart-detail-clear"),
    path("items/", CartItemAddView.as_view(), name="cart-item-add"),
    path("items/<uuid:pk>/", CartItemDetailView.as_view(), name="cart-item-detail"),
    path("merge/", CartMergeView.as_view(), name="cart-merge"),
]
