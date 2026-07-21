from django.contrib import admin
from django_achats.models import Purchase, PurchaseItem, PurchaseHistory, PurchaseAuditLog, PurchaseVersion


class PurchaseItemInline(admin.TabularInline):
    model = PurchaseItem
    extra = 0
    readonly_fields = ["subtotal", "tax_amount", "discount_amount", "total"]


class PurchaseHistoryInline(admin.TabularInline):
    model = PurchaseHistory
    extra = 0
    readonly_fields = ["action", "old_value", "new_value", "performed_by", "performed_at", "reason"]
    can_delete = False


@admin.register(Purchase)
class PurchaseAdmin(admin.ModelAdmin):
    list_display = ["number", "supplier_name", "status", "grand_total", "currency", "version", "created_at"]
    list_filter = ["status", "created_at"]
    search_fields = ["number", "supplier_name"]
    readonly_fields = ["number", "subtotal", "tax_total", "discount_total", "grand_total", "version"]
    inlines = [PurchaseItemInline, PurchaseHistoryInline]
    actions = ["confirm_purchases", "receive_purchases", "cancel_purchases"]

    def confirm_purchases(self, request, queryset):
        svc = PurchaseService()
        for p in queryset.filter(status="draft"):
            svc.confirm(p.id, performed_by_id=request.user.id)
        self.message_user(request, f"{queryset.count()} achat(s) confirmé(s).")
    confirm_purchases.short_description = "Confirmer les achats sélectionnés"

    def receive_purchases(self, request, queryset):
        svc = PurchaseService()
        for p in queryset.filter(status="confirmed"):
            svc.mark_received(p.id, performed_by_id=request.user.id)
        self.message_user(request, f"{queryset.count()} achat(s) reçu(s).")
    receive_purchases.short_description = "Marquer reçus"

    def cancel_purchases(self, request, queryset):
        svc = PurchaseService()
        for p in queryset.filter(status__in=["draft", "confirmed"]):
            svc.cancel(p.id, performed_by_id=request.user.id)
        self.message_user(request, f"{queryset.count()} achat(s) annulé(s).")
    cancel_purchases.short_description = "Annuler les achats sélectionnés"


@admin.register(PurchaseItem)
class PurchaseItemAdmin(admin.ModelAdmin):
    list_display = ["purchase", "product_name", "quantity", "unit_price", "total"]


@admin.register(PurchaseHistory)
class PurchaseHistoryAdmin(admin.ModelAdmin):
    list_display = ["purchase", "action", "performed_by", "performed_at"]
    readonly_fields = ["purchase", "action", "old_value", "new_value", "performed_by", "performed_at", "reason"]


@admin.register(PurchaseAuditLog)
class PurchaseAuditLogAdmin(admin.ModelAdmin):
    list_display = ["purchase", "action", "performed_by", "performed_at"]
    readonly_fields = ["purchase", "action", "details", "performed_by", "performed_at"]


@admin.register(PurchaseVersion)
class PurchaseVersionAdmin(admin.ModelAdmin):
    list_display = ["purchase", "version_number", "created_by", "created_at"]
    readonly_fields = ["purchase", "version_number", "snapshot", "created_by", "created_at"]
