from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class PurchaseEvent:
    name: str
    purchase_id: int
    data: dict
    performed_by_id: Optional[int] = None
    performed_at: datetime = field(default_factory=datetime.now)


class PurchaseEvents:
    CREATED = "purchase.created"
    UPDATED = "purchase.updated"
    CONFIRMED = "purchase.confirmed"
    CANCELLED = "purchase.cancelled"
    RECEIVED = "purchase.received"
    COMPLETED = "purchase.completed"
    ITEM_ADDED = "purchase.item_added"
    ITEM_REMOVED = "purchase.item_removed"
    VERSION_CREATED = "purchase.version_created"
