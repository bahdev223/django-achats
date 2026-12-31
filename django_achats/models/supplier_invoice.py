from decimal import Decimal
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _


class SupplierInvoice(models.Model):
    class Status(models.TextChoices):
        RECEIVED = "received", _("Reçue")
        DISPUTED = "disputed", _("En litige")
        CANCELLED = "cancelled", _("Annulée")

    entreprise_id = models.CharField(max_length=64, db_index=True, verbose_name="Entreprise propriétaire")
    invoice_number = models.CharField(max_length=100, verbose_name="Numéro de facture fournisseur")
    supplier_id = models.IntegerField(null=True, blank=True, db_index=True, verbose_name="Fournisseur ID")
    supplier_name = models.CharField(max_length=255, verbose_name="Fournisseur")
    purchase = models.ForeignKey(
        "django_achats.Purchase", null=True, blank=True,
        on_delete=models.PROTECT, related_name="supplier_invoices",
    )
    issued_at = models.DateField(verbose_name="Date d'émission")
    received_at = models.DateField(verbose_name="Date de réception")
    subtotal = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0"))
    tax_total = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0"))
    discount_total = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0"))
    total_amount = models.DecimalField(max_digits=18, decimal_places=2)
    currency = models.CharField(max_length=5, default="XOF")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.RECEIVED)
    notes = models.TextField(blank=True)
    source_reference = models.CharField(max_length=150, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Facture fournisseur"
        verbose_name_plural = "Factures fournisseurs"
        ordering = ["-issued_at", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["supplier_id", "invoice_number"],
                condition=Q(supplier_id__isnull=False),
                name="achats_unique_supplier_invoice_number",
            ),
        ]

    def __str__(self):
        return f"{self.invoice_number} — {self.supplier_name}"


class SupplierInvoiceDueDate(models.Model):
    invoice = models.ForeignKey(
        SupplierInvoice, on_delete=models.CASCADE, related_name="due_dates",
    )
    sequence = models.PositiveSmallIntegerField(default=1)
    due_date = models.DateField()
    amount = models.DecimalField(max_digits=18, decimal_places=2)
    label = models.CharField(max_length=120, blank=True)

    class Meta:
        verbose_name = "Échéance de facture fournisseur"
        verbose_name_plural = "Échéances de factures fournisseurs"
        ordering = ["due_date", "sequence"]
        constraints = [
            models.UniqueConstraint(
                fields=["invoice", "sequence"],
                name="achats_unique_supplier_invoice_due_sequence",
            ),
            models.CheckConstraint(
                condition=Q(amount__gt=0),
                name="achats_supplier_invoice_due_amount_positive",
            ),
        ]

    def __str__(self):
        return f"{self.invoice.invoice_number} — {self.due_date} — {self.amount}"
