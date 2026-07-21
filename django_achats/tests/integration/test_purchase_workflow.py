import pytest
from decimal import Decimal
from django_achats.services import PurchaseService
from django_achats.models import Purchase, PurchaseHistory, PurchaseAuditLog


class TestPurchaseWorkflow:
    def test_full_purchase_workflow(self, db):
        svc = PurchaseService()
        purchase = svc.create(supplier_name="Fournisseur A")
        assert purchase.status == "draft"

        svc.add_item(purchase.id, product_id=1, product_name="Produit X", quantity=10, unit_price=Decimal("50"))
        svc.add_item(purchase.id, product_id=2, product_name="Produit Y", quantity=5, unit_price=Decimal("200"))

        purchase = svc.confirm(purchase.id)
        assert purchase.status == "confirmed"

        purchase = svc.mark_received(purchase.id)
        assert purchase.status == "received"

        purchase = svc.cancel(purchase.id, reason="Erreur")
        assert purchase.status == "cancelled"

        assert PurchaseHistory.objects.filter(purchase=purchase).count() >= 3
        assert PurchaseAuditLog.objects.filter(purchase=purchase).count() >= 3
