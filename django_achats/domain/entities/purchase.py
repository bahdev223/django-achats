from dataclasses import dataclass, field
from decimal import Decimal
from datetime import datetime
from typing import Optional


@dataclass
class PurchaseItemEntity:
    product_id: int
    product_name: str
    quantity: int
    unit_price: Decimal
    tax_rate: Decimal = Decimal("0")
    discount_pct: Decimal = Decimal("0")
    subtotal: Decimal = Decimal("0")
    tax_amount: Decimal = Decimal("0")
    discount_amount: Decimal = Decimal("0")
    total: Decimal = Decimal("0")


@dataclass
class PurchaseEntity:
    id: Optional[int] = None
    number: Optional[str] = None
    supplier_id: Optional[int] = None
    supplier_name: str = ""
    status: str = "draft"
    items: list[PurchaseItemEntity] = None
    subtotal: Decimal = Decimal("0")
    tax_total: Decimal = Decimal("0")
    discount_total: Decimal = Decimal("0")
    grand_total: Decimal = Decimal("0")
    currency: str = "XOF"
    notes: str = ""
    version: int = 1
    created_by_id: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    confirmed_at: Optional[datetime] = None
    received_at: Optional[datetime] = None
    cancelled_at: Optional[datetime] = None

    def __post_init__(self):
        if self.items is None:
            self.items = []
