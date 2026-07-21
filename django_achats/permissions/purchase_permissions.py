from rest_framework.permissions import BasePermission


class CanCreatePurchase(BasePermission):
    def has_permission(self, request, view):
        return request.user.has_perm("django_achats.create_purchase")


class CanEditPurchase(BasePermission):
    def has_permission(self, request, view):
        return request.user.has_perm("django_achats.edit_purchase")


class CanDeletePurchase(BasePermission):
    def has_permission(self, request, view):
        return request.user.has_perm("django_achats.delete_purchase")


class CanConfirmPurchase(BasePermission):
    def has_permission(self, request, view):
        return request.user.has_perm("django_achats.confirm_purchase")


class CanCancelPurchase(BasePermission):
    def has_permission(self, request, view):
        return request.user.has_perm("django_achats.cancel_purchase")


class CanReceivePurchase(BasePermission):
    def has_permission(self, request, view):
        return request.user.has_perm("django_achats.receive_purchase")
