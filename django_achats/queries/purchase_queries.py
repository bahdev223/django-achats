from django.db.models import Sum, Count
from django_achats.models import Purchase, PurchaseItem


class PurchaseQueries:
    def total_spent(self, status: str = "confirmed") -> float:
        return Purchase.objects.filter(status=status).aggregate(total=Sum("grand_total"))["total"] or 0

    def top_products(self, limit: int = 10) -> list[dict]:
        return list(
            PurchaseItem.objects.values("product_id", "product_name")
            .annotate(total_qty=Sum("quantity"), total_cost=Sum("total"))
            .order_by("-total_cost")[:limit]
        )

    def purchases_by_supplier(self, supplier_id: int) -> list[dict]:
        return list(
            Purchase.objects.filter(supplier_id=supplier_id)
            .values("id", "number", "status", "grand_total", "created_at")
            .order_by("-created_at")
        )

    def purchases_by_period(self, start_date, end_date) -> list[dict]:
        return list(
            Purchase.objects.filter(created_at__gte=start_date, created_at__lte=end_date)
            .values("status").annotate(count=Count("id"), total=Sum("grand_total"))
        )
