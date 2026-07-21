from decimal import Decimal
from django.db import transaction
from django_achats.models import Purchase, PurchaseItem, PurchaseHistory, PurchaseAuditLog, PurchaseVersion
from django_achats.domain.entities.purchase import PurchaseEntity, PurchaseItemEntity
from django_achats.domain.services.purchase_domain_service import PurchaseDomainService
from django_achats.domain.events.purchase_events import PurchaseEvent, PurchaseEvents
from django_achats.domain.exceptions.purchase_exceptions import PurchaseNotFoundError
from django_achats.settings import get_setting


class PurchaseService:
    def __init__(self, domain_service: PurchaseDomainService | None = None):
        self.domain = domain_service or PurchaseDomainService()

    def create(self, supplier_id: int | None = None, supplier_name: str = "",
               created_by_id: int | None = None) -> Purchase:
        entity = self.domain.create_purchase(supplier_id, supplier_name)
        purchase = Purchase.objects.create(
            number=self._generate_number(),
            supplier_id=entity.supplier_id,
            supplier_name=entity.supplier_name,
            status=entity.status,
            created_by_id=created_by_id,
        )
        self._record_history(purchase, "created", {}, {"id": purchase.id, "number": purchase.number})
        self._record_audit(purchase, PurchaseAuditLog.Action.CREATE, created_by_id)
        self._publish_event(PurchaseEvents.CREATED, purchase, {})
        return purchase

    def add_item(self, purchase_id: int, product_id: int, product_name: str,
                 quantity: int, unit_price: Decimal, tax_rate: Decimal = Decimal("0"),
                 discount_pct: Decimal = Decimal("0"), performed_by_id: int | None = None) -> PurchaseItem:
        purchase = self._get_or_raise(purchase_id)
        entity = self._to_entity(purchase)
        item_entity = self.domain.add_item(entity, product_id, product_name, quantity, unit_price, tax_rate, discount_pct)
        item = PurchaseItem.objects.create(
            purchase=purchase, product_id=item_entity.product_id,
            product_name=item_entity.product_name, quantity=item_entity.quantity,
            unit_price=item_entity.unit_price, tax_rate=item_entity.tax_rate,
            discount_pct=item_entity.discount_pct, subtotal=item_entity.subtotal,
            tax_amount=item_entity.tax_amount, discount_amount=item_entity.discount_amount,
            total=item_entity.total,
        )
        self._update_totals(purchase, entity)
        self._record_history(purchase, "item_added", {}, {"item_id": item.id})
        self._record_audit(purchase, PurchaseAuditLog.Action.ADD_ITEM, performed_by_id)
        self._publish_event(PurchaseEvents.ITEM_ADDED, purchase, {"item_id": item.id})
        return item

    def confirm(self, purchase_id: int, performed_by_id: int | None = None) -> Purchase:
        purchase = self._get_or_raise(purchase_id)
        entity = self._to_entity(purchase)
        self.domain.confirm(entity)
        purchase.status = entity.status
        purchase.confirmed_at = entity.confirmed_at
        purchase.save(update_fields=["status", "confirmed_at"])
        self._record_history(purchase, "confirmed", {"status": "draft"}, {"status": "confirmed"})
        self._record_audit(purchase, PurchaseAuditLog.Action.CONFIRM, performed_by_id)
        self._publish_event(PurchaseEvents.CONFIRMED, purchase, {})
        return purchase

    def mark_received(self, purchase_id: int, performed_by_id: int | None = None) -> Purchase:
        purchase = self._get_or_raise(purchase_id)
        entity = self._to_entity(purchase)
        self.domain.mark_received(entity)
        purchase.status = entity.status
        purchase.received_at = entity.received_at
        purchase.save(update_fields=["status", "received_at"])
        self._record_history(purchase, "received", {}, {})
        self._record_audit(purchase, PurchaseAuditLog.Action.RECEIVE, performed_by_id)
        self._publish_event(PurchaseEvents.RECEIVED, purchase, {})
        return purchase

    def cancel(self, purchase_id: int, reason: str = "", performed_by_id: int | None = None) -> Purchase:
        purchase = self._get_or_raise(purchase_id)
        entity = self._to_entity(purchase)
        self.domain.cancel(entity, reason)
        purchase.status = entity.status
        purchase.cancelled_at = entity.cancelled_at
        purchase.save(update_fields=["status", "cancelled_at"])
        self._record_history(purchase, "cancelled", {}, {"status": "cancelled"})
        self._record_audit(purchase, PurchaseAuditLog.Action.CANCEL, performed_by_id)
        self._publish_event(PurchaseEvents.CANCELLED, purchase, {"reason": reason})
        return purchase

    def _generate_number(self) -> str:
        if not get_setting("AUTO_NUMBERING"):
            return ""
        prefix = "ACH"
        last = Purchase.objects.filter(number__startswith=prefix).order_by("-id").first()
        num = int(last.number.split("-")[1]) + 1 if last else 1
        return f"{prefix}-{num:06d}"

    def _get_or_raise(self, purchase_id: int) -> Purchase:
        try:
            return Purchase.objects.get(id=purchase_id)
        except Purchase.DoesNotExist:
            raise PurchaseNotFoundError(purchase_id)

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

    def _record_history(self, purchase, action, old_value, new_value, performed_by_id=None, reason=""):
        if not get_setting("ENABLE_HISTORY"):
            return
        PurchaseHistory.objects.create(
            purchase=purchase, action=action, old_value=old_value,
            new_value=new_value, performed_by_id=performed_by_id, reason=reason,
        )

    def _record_audit(self, purchase, action, performed_by_id=None):
        if not get_setting("ENABLE_AUDIT"):
            return
        PurchaseAuditLog.objects.create(purchase=purchase, action=action, performed_by_id=performed_by_id)

    def _publish_event(self, event_name: str, purchase: Purchase, extra: dict | None = None):
        from django_achats.signals.purchase_signals import purchase_event
        data = {
            "purchase_id": purchase.id, "number": purchase.number,
            "status": purchase.status, "grand_total": str(purchase.grand_total),
            "currency": purchase.currency, **(extra or {}),
        }
        purchase_event.send(sender=self.__class__, event=PurchaseEvent(
            name=event_name, purchase_id=purchase.id, data=data,
        ))
