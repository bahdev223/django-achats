from decimal import Decimal
from django_achats.domain.exceptions.purchase_exceptions import (
    InvalidQuantityError,
    InvalidPriceError,
    PurchaseCannotModifyError,
)


def validate_quantity(quantity: int):
    if quantity <= 0:
        raise InvalidQuantityError(quantity)


def validate_unit_price(price: Decimal):
    if price <= 0:
        raise InvalidPriceError(price)


def validate_purchase_can_modify(status: str, purchase_id: int):
    if status not in ("draft",):
        raise PurchaseCannotModifyError(purchase_id, status)


def validate_purchase_can_confirm(status: str, purchase_id: int):
    from django_achats.domain.exceptions.purchase_exceptions import (
        PurchaseAlreadyConfirmedError,
        PurchaseAlreadyCancelledError,
    )
    if status == "confirmed":
        raise PurchaseAlreadyConfirmedError(purchase_id)
    if status == "cancelled":
        raise PurchaseAlreadyCancelledError(purchase_id)
