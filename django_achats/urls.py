from django.urls import path
from django_achats.api import (
    create_purchase, list_purchases, get_purchase,
    confirm_purchase, receive_purchase, cancel_purchase, dashboard_stats,
)

app_name = "achats"

urlpatterns = [
    path("api/purchases/", list_purchases, name="purchase-list"),
    path("api/purchases/create/", create_purchase, name="purchase-create"),
    path("api/purchases/<int:purchase_id>/", get_purchase, name="purchase-detail"),
    path("api/purchases/<int:purchase_id>/confirm/", confirm_purchase, name="purchase-confirm"),
    path("api/purchases/<int:purchase_id>/receive/", receive_purchase, name="purchase-receive"),
    path("api/purchases/<int:purchase_id>/cancel/", cancel_purchase, name="purchase-cancel"),
    path("api/dashboard/stats/", dashboard_stats, name="dashboard-stats"),
]
