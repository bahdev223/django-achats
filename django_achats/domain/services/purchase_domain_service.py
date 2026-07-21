from decimal import Decimal
from datetime import datetime
from django_achats.domain.entities.purchase import PurchaseEntity, PurchaseItemEntity
from django_achats.domain.value_objects.purchase_status import PurchaseStatus
from django_achats.domain.validators.purchase_validator import (
    validate_quantity, validate_unit_price,
    validate_purchase_can_modify, validate_purchase_can_confirm,
)
from django_achats.domain.services.pricing_service import PricingService


class PurchaseDomainService:
    def __init__(self, pricing: PricingService | None = None):
        self.pricing = pricing or PricingService()

    def create_purchase(self, supplier_id: int | None = None, supplier_name: str = "") -> PurchaseEntity:
        return PurchaseEntity(
            supplier_id=supplier_id,
            supplier_name=supplier_name,
            status=PurchaseStatus.DRAFT,
        )

    def add_item(self, purchase: PurchaseEntity, product_id: int, product_name: str,
                 quantity: int, unit_price: Decimal, tax_rate: Decimal = Decimal("0"),
                 discount_pct: Decimal = Decimal("0")) -> PurchaseItemEntity:
        validate_purchase_can_modify(purchase.status, purchase.id or 0)
        validate_quantity(quantity)
        validate_unit_price(unit_price)

        subtotal = self.pricing.calculate_subtotal(quantity, unit_price)
        tax_amount = self.pricing.calculate_tax(subtotal, tax_rate)
        discount_amount = self.pricing.calculate_discount(subtotal, discount_pct)
        total = self.pricing.calculate_total(subtotal, tax_amount, discount_amount)

        item = PurchaseItemEntity(
            product_id=product_id, product_name=product_name,
            quantity=quantity, unit_price=unit_price,
            tax_rate=tax_rate, discount_pct=discount_pct,
            subtotal=subtotal, tax_amount=tax_amount,
            discount_amount=discount_amount, total=total,
        )
        purchase.items.append(item)
        self._recalculate(purchase)
        return item

    def remove_item(self, purchase: PurchaseEntity, item_index: int) -> None:
        validate_purchase_can_modify(purchase.status, purchase.id or 0)
        if 0 <= item_index < len(purchase.items):
            purchase.items.pop(item_index)
            self._recalculate(purchase)

    def confirm(self, purchase: PurchaseEntity) -> None:
        validate_purchase_can_confirm(purchase.status, purchase.id or 0)
        purchase.status = PurchaseStatus.CONFIRMED
        purchase.confirmed_at = datetime.now()

    def mark_received(self, purchase: PurchaseEntity) -> None:
        if purchase.status not in ("confirmed",):
            raise PurchaseCannotModifyError(purchase.id or 0, purchase.status)
        purchase.status = PurchaseStatus.RECEIVED
        purchase.received_at = datetime.now()

    def cancel(self, purchase: PurchaseEntity, reason: str = "") -> None:
        if purchase.status not in PurchaseStatus.can_cancel():
            raise PurchaseCannotModifyError(purchase.id or 0, purchase.status)
        purchase.status = PurchaseStatus.CANCELLED
        purchase.cancelled_at = datetime.now()

    def _recalculate(self, purchase: PurchaseEntity) -> None:
        purchase.subtotal = sum(item.subtotal for item in purchase.items)
        purchase.tax_total = sum(item.tax_amount for item in purchase.items)
        purchase.discount_total = sum(item.discount_amount for item in purchase.items)
        purchase.grand_total = self.pricing.calculate_total(
            purchase.subtotal, purchase.tax_total, purchase.discount_total
        )
