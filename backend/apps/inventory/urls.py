from django.urls import path

from apps.inventory.views import (
    BusinessStockAdjustView,
    BusinessStockBalanceListView,
    BusinessStockMovementListView,
)

urlpatterns = [
    path("balances/", BusinessStockBalanceListView.as_view(), name="inventory-balances"),
    path("adjust/", BusinessStockAdjustView.as_view(), name="inventory-adjust"),
    path("movements/", BusinessStockMovementListView.as_view(), name="inventory-movements"),
]
