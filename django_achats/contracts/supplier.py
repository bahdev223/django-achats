from typing import Protocol


class SupplierContract(Protocol):
    def get_supplier(self, supplier_id: int) -> dict:
        ...

    def supplier_exists(self, supplier_id: int) -> bool:
        ...

    def is_supplier_active(self, supplier_id: int) -> bool:
        ...
