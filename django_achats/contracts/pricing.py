from typing import Protocol
from decimal import Decimal


class PricingContract(Protocol):
    def calculate_subtotal(self, quantity: int, unit_price: Decimal) -> Decimal:
        ...

    def calculate_tax(self, subtotal: Decimal, tax_rate: Decimal) -> Decimal:
        ...

    def calculate_discount(self, subtotal: Decimal, discount_pct: Decimal) -> Decimal:
        ...

    def calculate_total(self, subtotal: Decimal, tax: Decimal, discount: Decimal) -> Decimal:
        ...
