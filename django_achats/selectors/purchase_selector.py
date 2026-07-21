from django.db.models import QuerySet, Sum, Count
from django_achats.models import Purchase


class PurchaseSelector:
    def get_by_id(self, purchase_id: int) -> Purchase | None:
        try:
            return Purchase.objects.select_related("created_by").prefetch_related("items").get(id=purchase_id)
        except Purchase.DoesNotExist:
            return None

    def list_purchases(self, status: str | None = None, supplier_id: int | None = None,
                       date_from=None, date_to=None) -> QuerySet[Purchase]:
        qs = Purchase.objects.select_related("created_by").all()
        if status:
            qs = qs.filter(status=status)
        if supplier_id:
            qs = qs.filter(supplier_id=supplier_id)
        if date_from:
            qs = qs.filter(created_at__gte=date_from)
        if date_to:
            qs = qs.filter(created_at__lte=date_to)
        return qs.order_by("-created_at")

    def get_dashboard_stats(self) -> dict:
        from django.db.models import Sum, Count
        return {
            "total_purchases": Purchase.objects.count(),
            "total_cost": Purchase.objects.filter(status__in=["confirmed", "received", "completed"]).aggregate(
                total=Sum("grand_total"))["total"] or 0,
            "draft_count": Purchase.objects.filter(status="draft").count(),
            "confirmed_count": Purchase.objects.filter(status="confirmed").count(),
            "received_count": Purchase.objects.filter(status="received").count(),
            "cancelled_count": Purchase.objects.filter(status="cancelled").count(),
        }
