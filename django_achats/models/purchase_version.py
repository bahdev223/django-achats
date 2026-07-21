from django.db import models
from django.utils.translation import gettext_lazy as _


class PurchaseVersion(models.Model):
    purchase = models.ForeignKey(
        "django_achats.Purchase", on_delete=models.CASCADE, related_name="versions",
    )
    version_number = models.PositiveIntegerField()
    snapshot = models.JSONField()
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Version d'achat"
        verbose_name_plural = "Versions d'achat"
        unique_together = [("purchase", "version_number")]
        ordering = ["-version_number"]
