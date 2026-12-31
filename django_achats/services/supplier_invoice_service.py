from decimal import Decimal
from django.db import transaction
from django.core.exceptions import ValidationError

from django_achats.models import SupplierInvoice, SupplierInvoiceDueDate
from django_achats.domain.events.supplier_invoice_events import (
    SupplierInvoiceEvent, SupplierInvoiceEvents,
)


class SupplierInvoiceService:
    """
    Enregistre une facture fournisseur réelle et son échéancier contractuel.
    Les paiements effectifs restent gérés par django-comptes.
    """

    @transaction.atomic
    def register(
        self, *, entreprise_id: str, invoice_number: str, supplier_name: str,
        issued_at, received_at, total_amount: Decimal,
        due_dates: list[dict], supplier_id: int | None = None,
        purchase_id: int | None = None, subtotal: Decimal = Decimal("0"),
        tax_total: Decimal = Decimal("0"), discount_total: Decimal = Decimal("0"),
        currency: str = "XOF", notes: str = "", source_reference: str = "",
        performed_by_id: int | None = None,
    ) -> SupplierInvoice:
        total_amount = Decimal(total_amount)
        if total_amount <= 0:
            raise ValidationError("Le montant total de la facture doit être positif.")
        if not due_dates:
            raise ValidationError("Une facture fournisseur doit comporter au moins une échéance.")

        normalized = []
        for index, item in enumerate(due_dates, start=1):
            amount = Decimal(item["amount"])
            if amount <= 0:
                raise ValidationError("Chaque échéance doit avoir un montant positif.")
            normalized.append({
                "sequence": item.get("sequence", index),
                "due_date": item["due_date"],
                "amount": amount,
                "label": item.get("label", ""),
            })
        if sum((item["amount"] for item in normalized), Decimal("0")) != total_amount:
            raise ValidationError("La somme des échéances doit être égale au total TTC de la facture.")

        invoice = SupplierInvoice.objects.create(
            entreprise_id=str(entreprise_id),
            invoice_number=invoice_number,
            supplier_id=supplier_id,
            supplier_name=supplier_name,
            purchase_id=purchase_id,
            issued_at=issued_at,
            received_at=received_at,
            subtotal=subtotal,
            tax_total=tax_total,
            discount_total=discount_total,
            total_amount=total_amount,
            currency=currency,
            notes=notes,
            source_reference=source_reference,
        )
        SupplierInvoiceDueDate.objects.bulk_create([
            SupplierInvoiceDueDate(invoice=invoice, **item) for item in normalized
        ])

        payload = {
                "entreprise_id": invoice.entreprise_id,
                "invoice_id": invoice.pk,
                "invoice_number": invoice.invoice_number,
                "supplier_id": invoice.supplier_id,
                "supplier_name": invoice.supplier_name,
                "purchase_id": invoice.purchase_id,
                "issued_at": invoice.issued_at.isoformat(),
                "received_at": invoice.received_at.isoformat(),
                "subtotal": str(invoice.subtotal),
                "tax_total": str(invoice.tax_total),
                "discount_total": str(invoice.discount_total),
                "total_amount": str(invoice.total_amount),
                "currency": invoice.currency,
                "due_dates": [
                    {
                        "sequence": due.sequence,
                        "due_date": due.due_date.isoformat(),
                        "amount": str(due.amount),
                        "label": due.label,
                    }
                    for due in invoice.due_dates.all()
                ],
            }
            envelope = {
                "event_id": str(invoice.pk),
                "event_type": SupplierInvoiceEvents.RECEIVED,
                "entreprise_id": invoice.entreprise_id,
                "data": payload,
            }
            from django_achats.models import IntegrationOutbox
            IntegrationOutbox.objects.create(
                event_type=SupplierInvoiceEvents.RECEIVED,
                payload=envelope,
            )
            from django_achats.signals.supplier_invoice_signals import supplier_invoice_event
            transaction.on_commit(lambda: supplier_invoice_event.send(
                sender=self.__class__,
                event=SupplierInvoiceEvent(
                    name=SupplierInvoiceEvents.RECEIVED,
                    invoice_id=invoice.pk,
                    data=payload,
                    performed_by_id=performed_by_id,
                ),
            ))

        publish()
        return invoice
