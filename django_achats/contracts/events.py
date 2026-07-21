from typing import Protocol
from decimal import Decimal


class PurchaseEventContract(Protocol):
    def on_purchase_created(self, purchase_id: int, data: dict) -> None:
        ...

    def on_purchase_confirmed(self, purchase_id: int, data: dict) -> None:
        ...

    def on_purchase_cancelled(self, purchase_id: int, data: dict) -> None:
        ...

    def on_purchase_received(self, purchase_id: int, data: dict) -> None:
        ...

    def on_purchase_completed(self, purchase_id: int, data: dict) -> None:
        ...
