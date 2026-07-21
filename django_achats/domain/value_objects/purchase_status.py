from enum import Enum


class PurchaseStatus(str, Enum):
    DRAFT = "draft"
    CONFIRMED = "confirmed"
    RECEIVED = "received"
    COMPLETED = "completed"
    CANCELLED = "cancelled"

    @classmethod
    def can_modify(cls) -> list[str]:
        return [cls.DRAFT.value]

    @classmethod
    def can_confirm(cls) -> list[str]:
        return [cls.DRAFT.value]

    @classmethod
    def can_cancel(cls) -> list[str]:
        return [cls.DRAFT.value, cls.CONFIRMED.value]
