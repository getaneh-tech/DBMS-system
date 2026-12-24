from django.contrib import admin

from apps.customers.models import CustomerAddress, CustomerProfile


@admin.register(CustomerProfile)
class CustomerProfileAdmin(admin.ModelAdmin):
    list_display = ["user", "default_shipping_city", "preferred_currency", "marketing_opt_in"]


@admin.register(CustomerAddress)
class CustomerAddressAdmin(admin.ModelAdmin):
    list_display = ["user", "label", "recipient_name", "city", "is_default"]
    list_filter = ["city", "is_default"]
