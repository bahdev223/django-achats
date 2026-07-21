from decimal import Decimal, ROUND_HALF_UP


class PricingService:
    def calculate_subtotal(self, quantity: int, unit_price: Decimal) -> Decimal:
        return (Decimal(str(quantity)) * unit_price).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def calculate_tax(self, subtotal: Decimal, tax_rate: Decimal) -> Decimal:
        return (subtotal * tax_rate / Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def calculate_discount(self, subtotal: Decimal, discount_pct: Decimal) -> Decimal:
        return (subtotal * discount_pct / Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def calculate_total(self, subtotal: Decimal, tax: Decimal, discount: Decimal) -> Decimal:
        return (subtotal + tax - discount).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
