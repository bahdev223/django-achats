from typing import Optional
from django_achats.models import Purchase
from django_achats.domain.entities.purchase import PurchaseEntity, PurchaseItemEntity


class PurchaseRepository:
    def get(self, purchase_id: int) -> Optional[PurchaseEntity]:
        try:
            purchase = Purchase.objects.prefetch_related("items").get(id=purchase_id)
            return self._to_entity(purchase)
        except Purchase.DoesNotExist:
            return None

    def _to_entity(self, purchase: Purchase) -> PurchaseEntity:
        entity = PurchaseEntity(
            id=purchase.id, number=purchase.number,
            supplier_id=purchase.supplier_id, supplier_name=purchase.supplier_name,
            status=purchase.status, subtotal=purchase.subtotal,
            tax_total=purchase.tax_total, discount_total=purchase.discount_total,
            grand_total=purchase.grand_total, currency=purchase.currency,
            notes=purchase.notes, version=purchase.version,
            created_by_id=purchase.created_by_id,
            created_at=purchase.created_at, updated_at=purchase.updated_at,
            confirmed_at=purchase.confirmed_at, received_at=purchase.received_at,
            cancelled_at=purchase.cancelled_at,
        )
        for item in purchase.items.all():
            entity.items.append(PurchaseItemEntity(
                id=item.id, product_id=item.product_id,
                product_name=item.product_name, quantity=item.quantity,
                unit_price=item.unit_price, tax_rate=item.tax_rate,
                discount_pct=item.discount_pct, subtotal=item.subtotal,
                tax_amount=item.tax_amount, discount_amount=item.discount_amount,
                total=item.total,
            ))
        return entity
