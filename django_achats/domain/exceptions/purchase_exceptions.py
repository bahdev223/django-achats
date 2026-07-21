from decimal import Decimal


class PurchaseError(Exception):
    pass


class PurchaseNotFoundError(PurchaseError):
    def __init__(self, purchase_id: int):
        self.purchase_id = purchase_id
        super().__init__(f"Purchase #{purchase_id} not found.")


class PurchaseAlreadyConfirmedError(PurchaseError):
    def __init__(self, purchase_id: int):
        self.purchase_id = purchase_id
        super().__init__(f"Purchase #{purchase_id} is already confirmed.")


class PurchaseAlreadyCancelledError(PurchaseError):
    def __init__(self, purchase_id: int):
        self.purchase_id = purchase_id
        super().__init__(f"Purchase #{purchase_id} is already cancelled.")


class PurchaseCannotModifyError(PurchaseError):
    def __init__(self, purchase_id: int, status: str):
        self.purchase_id = purchase_id
        self.status = status
        super().__init__(f"Cannot modify purchase #{purchase_id} in status '{status}'.")


class InvalidQuantityError(PurchaseError):
    def __init__(self, quantity: int):
        self.quantity = quantity
        super().__init__(f"Invalid quantity: {quantity}.")


class InvalidPriceError(PurchaseError):
    def __init__(self, price: Decimal):
        self.price = price
        super().__init__(f"Invalid price: {price}.")
