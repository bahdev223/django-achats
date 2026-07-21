import pytest
from django.urls import reverse


class TestPurchaseAPI:
    def test_create_purchase(self, client, db):
        response = client.post(reverse("achats:purchase-create"), {"supplier_name": "Test"}, content_type="application/json")
        assert response.status_code == 201
        assert response.data["number"].startswith("ACH-")

    def test_list_purchases(self, client, db):
        response = client.get(reverse("achats:purchase-list"))
        assert response.status_code == 200

    def test_get_purchase_not_found(self, client, db):
        response = client.get(reverse("achats:purchase-detail", args=[999]))
        assert response.status_code == 404
