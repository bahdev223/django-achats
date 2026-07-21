from django.db import models
from django.utils.translation import gettext_lazy as _


class Purchase(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", _("Brouillon")
        CONFIRMED = "confirmed", _("Confirmé")
        RECEIVED = "received", _("Reçu")
        COMPLETED = "completed", _("Terminé")
        CANCELLED = "cancelled", _("Annulé")

    number = models.CharField(max_length=50, unique=True, verbose_name="Numéro")
    supplier_id = models.IntegerField(null=True, blank=True, verbose_name="Fournisseur ID")
    supplier_name = models.CharField(max_length=255, blank=True, verbose_name="Nom fournisseur")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT, verbose_name="Statut")
    subtotal = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    tax_total = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    discount_total = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    grand_total = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    currency = models.CharField(max_length=5, default="XOF")
    notes = models.TextField(blank=True)
    version = models.PositiveIntegerField(default=1)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)
    received_at = models.DateTimeField(null=True, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Achat"
        verbose_name_plural = "Achats"
        ordering = ["-created_at"]
        permissions = [
            ("create_purchase", "Can create purchases"),
            ("edit_purchase", "Can edit purchases"),
            ("delete_purchase", "Can delete purchases"),
            ("confirm_purchase", "Can confirm purchases"),
            ("cancel_purchase", "Can cancel purchases"),
            ("receive_purchase", "Can receive purchases"),
        ]

    def __str__(self):
        return f"{self.number} ({self.get_status_display()})"
