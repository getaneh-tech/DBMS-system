from django.urls import path

from apps.expenses.views import (
    ExpenseCategoryListCreateView,
    ExpenseDetailView,
    ExpenseListCreateView,
)

urlpatterns = [
    path("", ExpenseListCreateView.as_view(), name="expenses-list-create"),
    path("categories/", ExpenseCategoryListCreateView.as_view(), name="expense-categories"),
    path("<uuid:expense_id>/", ExpenseDetailView.as_view(), name="expenses-detail"),
]
