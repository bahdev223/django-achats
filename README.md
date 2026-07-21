# django-achats

Moteur d'achats professionnel pour Django.

## Quick start

```python
from django_achats.services import PurchaseService

svc = PurchaseService()
purchase = svc.create(supplier_name="Fournisseur A")
svc.add_item(purchase.id, product_id=1, product_name="Produit X", quantity=10, unit_price=50)
svc.confirm(purchase.id)
svc.mark_received(purchase.id)
```

## Licence MIT
