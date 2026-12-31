# django-achats

Moteur d'achats professionnel pour Django.

## Quick start — commandes d'achat

```python
from django_achats.services import PurchaseService

svc = PurchaseService()
purchase = svc.create(supplier_name="Fournisseur A")
svc.add_item(purchase.id, product_id=1, product_name="Produit X", quantity=10, unit_price=50)
svc.confirm(purchase.id)
svc.mark_received(purchase.id)
```

## Factures fournisseurs et échéancier

Une commande d'achat (`Purchase`) n'est pas une facture fournisseur. La facture reçue est enregistrée séparément, éventuellement rattachée à une commande, avec son numéro externe, ses dates, ses montants et un échéancier contractuel.

```python
from datetime import date
from decimal import Decimal
from django_achats.services import SupplierInvoiceService

invoice = SupplierInvoiceService().register(
    invoice_number="FF-2026-001",
    supplier_id=12,
    supplier_name="Fournisseur A",
    issued_at=date(2026, 12, 20),
    received_at=date(2026, 12, 22),
    subtotal=Decimal("100000"),
    tax_total=Decimal("18000"),
    total_amount=Decimal("118000"),
    due_dates=[
        {"due_date": date(2027, 1, 20), "amount": Decimal("59000")},
        {"due_date": date(2027, 2, 20), "amount": Decimal("59000")},
    ],
)
```

L'événement `supplier_invoice.received` est publié après validation de la transaction DB. Son payload contient les identifiants de la facture, le fournisseur, les montants et toutes les échéances. Les modules de trésorerie et de comptabilité consomment cet événement selon leurs propres règles. Les règlements effectifs ne sont pas stockés ici : ils restent la responsabilité de `django-comptes`.

La somme des échéances doit être égale au montant TTC de la facture. Les paiements partiels sont enregistrés dans le module de trésorerie et ne modifient pas l'échéancier contractuel d'origine.

## Licence MIT
