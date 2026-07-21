from dataclasses import dataclass
from decimal import Decimal
from typing import Optional


@dataclass
class PurchaseItemEntity:
    id: Optional[int] = None
    purchase_id: Optional[int] = None
    product_id: int = 0
    product_name: str = ""
    quantity: int = 1
    unit_price: Decimal = Decimal("0")
    tax_rate: Decimal = Decimal("0")
    discount_pct: Decimal = Decimal("0")
    subtotal: Decimal = Decimal("0")
    tax_amount: Decimal = Decimal("0")
    discount_amount: Decimal = Decimal("0")
    total: Decimal = Decimal("0")
