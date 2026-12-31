from decimal import Decimal
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _


class SupplierCreditNote(models.Model):
    """Avoir fournisseur distinct de la facture d'origine."""

    entreprise_id = models.CharField(max_length=64, db_index=True)
    invoice = models.ForeignKey(
        "django_achats.SupplierInvoice",
        on_delete=models.PROTECT,
        related_name="credit_notes",
    )
    credit_note_number = models.CharField(max_length=100)
    issued_at = models.DateField()
    reason = models.TextField()
    subtotal = models.DecimalField(max_digits=18, decimal_places=2)
    tax_total = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0"))
    total_amount = models.DecimalField(max_digits=18, decimal_places=2)
    currency = models.CharField(max_length=5, default="XOF")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-issued_at", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["entreprise_id", "invoice", "credit_note_number"],
                name="achats_unique_supplier_credit_note_number",
            ),
            models.CheckConstraint(
                condition=Q(subtotal__gt=0) & Q(tax_total__gte=0) & Q(total_amount__gt=0),
                name="achats_supplier_credit_note_amounts_positive",
            ),
        ]

    def __str__(self):
        return f"{self.credit_note_number} — {self.invoice.supplier_name}"


class SupplierCreditNoteLine(models.Model):
    credit_note = models.ForeignKey(
        SupplierCreditNote, on_delete=models.CASCADE, related_name="lines"
    )
    invoice_line = models.ForeignKey(
        "django_achats.SupplierInvoiceLine",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="credit_note_lines",
    )
    sequence = models.PositiveSmallIntegerField(default=1)
    designation = models.CharField(max_length=255)
    accounting_nature = models.CharField(max_length=20)
    accounting_key = models.CharField(max_length=100, blank=True)
    quantity = models.DecimalField(max_digits=18, decimal_places=3, default=Decimal("1"))
    unit = models.CharField(max_length=30, blank=True)
    net_amount = models.DecimalField(max_digits=18, decimal_places=2)
    tax_rate = models.DecimalField(max_digits=7, decimal_places=3, default=Decimal("0"))
    tax_code = models.CharField(max_length=40, blank=True)
    tax_amount = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0"))
    tax_deductible = models.BooleanField(default=True)

    class Meta:
        ordering = ["sequence", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["credit_note", "sequence"],
                name="achats_unique_supplier_credit_line_sequence",
            ),
            models.CheckConstraint(
                condition=Q(quantity__gt=0) & Q(net_amount__gte=0)
                & Q(tax_rate__gte=0) & Q(tax_amount__gte=0),
                name="achats_supplier_credit_line_amounts_valid",
            ),
        ]
