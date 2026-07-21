from django.db import models
from django.utils.translation import gettext_lazy as _


class PurchaseAuditLog(models.Model):
    class Action(models.TextChoices):
        CREATE = "create_purchase", "Création achat"
        ADD_ITEM = "add_item", "Ajout article"
        REMOVE_ITEM = "remove_item", "Suppression article"
        CONFIRM = "confirm", "Confirmation"
        RECEIVE = "receive", "Réception"
        CANCEL = "cancel", "Annulation"
        COMPLETE = "complete", "Terminaison"

    purchase = models.ForeignKey(
        "django_achats.Purchase", on_delete=models.CASCADE, related_name="audit_logs",
    )
    action = models.CharField(max_length=50, choices=Action.choices)
    details = models.JSONField(null=True, blank=True)
    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
    )
    performed_at = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)

    class Meta:
        verbose_name = "Audit d'achat"
        verbose_name_plural = "Audits d'achat"
        ordering = ["-performed_at"]
