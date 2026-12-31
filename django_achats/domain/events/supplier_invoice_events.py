from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass(frozen=True)
class SupplierInvoiceEvent:
    name: str
    invoice_id: int
    data: dict
    performed_by_id: Optional[int] = None
    performed_at: datetime = field(default_factory=datetime.now)


class SupplierInvoiceEvents:
    RECEIVED = "supplier_invoice.received"
    CANCELLED = "supplier_invoice.cancelled"
