from typing import Protocol, runtime_checkable
from decimal import Decimal


@runtime_checkable
class PurchaseContract(Protocol):
    def get_purchase(self, purchase_id: int) -> dict:
        ...

    def get_purchase_items(self, purchase_id: int) -> list[dict]:
        ...

    def get_purchase_total(self, purchase_id: int) -> Decimal:
        ...

    def is_purchase_confirmed(self, purchase_id: int) -> bool:
        ...

    def is_purchase_cancelled(self, purchase_id: int) -> bool:
        ...
