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


@dataclass(frozen=True)
class SupplierCreditNoteEvent:
    name: str
    credit_note_id: int
    invoice_id: int
    data: dict
    performed_by_id: Optional[int] = None
    performed_at: datetime = field(default_factory=datetime.now)


class SupplierInvoiceEvents:
    RECEIVED = "supplier_invoice.received"
    CANCELLED = "supplier_invoice.cancelled"
    CREDIT_NOTE_RECEIVED = "supplier_credit_note.received"
