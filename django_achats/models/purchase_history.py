from django.db import models
from django.utils.translation import gettext_lazy as _


class PurchaseHistory(models.Model):
    purchase = models.ForeignKey(
        "django_achats.Purchase", on_delete=models.CASCADE, related_name="history",
    )
    action = models.CharField(max_length=50)
    old_value = models.JSONField(null=True, blank=True)
    new_value = models.JSONField(null=True, blank=True)
    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
    )
    performed_at = models.DateTimeField(auto_now_add=True)
    reason = models.TextField(blank=True)

    class Meta:
        verbose_name = "Historique d'achat"
        verbose_name_plural = "Historiques d'achat"
        ordering = ["-performed_at"]

    def __str__(self):
        return f"{self.purchase.number} - {self.action}"
