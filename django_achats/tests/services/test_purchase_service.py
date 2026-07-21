import pytest
from decimal import Decimal
from django_achats.services import PurchaseService
from django_achats.models import Purchase


class TestPurchaseService:
    def test_create_purchase(self, db):
        svc = PurchaseService()
        purchase = svc.create(supplier_name="Fournisseur Test")
        assert purchase.id is not None
        assert purchase.status == "draft"
        assert purchase.number.startswith("ACH-")

    def test_add_item(self, db):
        svc = PurchaseService()
        purchase = svc.create(supplier_name="Test")
        item = svc.add_item(purchase.id, product_id=1, product_name="Produit A", quantity=5, unit_price=Decimal("50"))
        assert item.id is not None
        assert item.total == Decimal("250.00")

    def test_confirm_purchase(self, db):
        svc = PurchaseService()
        purchase = svc.create(supplier_name="Test")
        svc.add_item(purchase.id, product_id=1, product_name="P", quantity=1, unit_price=Decimal("100"))
        purchase = svc.confirm(purchase.id)
        assert purchase.status == "confirmed"

    def test_cancel_purchase(self, db):
        svc = PurchaseService()
        purchase = svc.create(supplier_name="Test")
        purchase = svc.cancel(purchase.id, reason="Erreur")
        assert purchase.status == "cancelled"

    def test_mark_received(self, db):
        svc = PurchaseService()
        purchase = svc.create(supplier_name="Test")
        svc.add_item(purchase.id, product_id=1, product_name="P", quantity=1, unit_price=Decimal("100"))
        svc.confirm(purchase.id)
        purchase = svc.mark_received(purchase.id)
        assert purchase.status == "received"
