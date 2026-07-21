from typing import Protocol, Optional
from django_achats.domain.entities.purchase import PurchaseEntity


class PurchaseRepositoryInterface(Protocol):
    def get(self, purchase_id: int) -> Optional[PurchaseEntity]:
        ...

    def save(self, entity: PurchaseEntity) -> PurchaseEntity:
        ...

    def delete(self, purchase_id: int) -> None:
        ...
