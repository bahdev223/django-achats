from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from django_achats.domain.events.supplier_invoice_events import (
    SupplierCreditNoteEvent, SupplierInvoiceEvents,
)
from django_achats.models import (
    IntegrationOutbox, SupplierCreditNote, SupplierCreditNoteLine, SupplierInvoice, SupplierInvoiceLine,
)
from django_achats.signals.supplier_invoice_signals import supplier_invoice_event


class SupplierCreditNoteService:
    """Enregistre un avoir fournisseur et publie son événement de compensation."""

    @staticmethod
    @transaction.atomic
    def register(
        *, invoice_id: int, credit_note_number: str, issued_at, reason: str,
        lines: list[dict], performed_by_id: int | None = None,
    ) -> SupplierCreditNote:
        if not str(credit_note_number or "").strip():
            raise ValidationError("Le numéro de l'avoir fournisseur est obligatoire.")
        if not str(reason or "").strip():
            raise ValidationError("Le motif de l'avoir fournisseur est obligatoire.")
        if not lines:
            raise ValidationError("Un avoir fournisseur doit comporter au moins une ligne.")

        invoice = SupplierInvoice.objects.select_for_update().get(pk=invoice_id)
        if invoice.status != SupplierInvoice.Status.RECEIVED:
            raise ValidationError("Un avoir ne peut être rattaché qu'à une facture fournisseur reçue.")
        if issued_at < invoice.issued_at:
            raise ValidationError("La date de l'avoir ne peut pas précéder la date de la facture d'origine.")

        normalized = []
        total_net = Decimal("0.00")
        total_tax = Decimal("0.00")
        for index, item in enumerate(lines, start=1):
            try:
                quantity = Decimal(str(item.get("quantity", "1")))
                net = Decimal(str(item["net_amount"])).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                tax_rate = Decimal(str(item.get("tax_rate", "0")))
                tax = Decimal(str(item.get("tax_amount", "0"))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            except (KeyError, TypeError, ValueError, InvalidOperation) as exc:
                raise ValidationError(f"Ligne d'avoir {index} : montant ou quantité invalide.") from exc
            nature = str(item.get("accounting_nature") or "").strip().lower()
            if nature not in {choice for choice, _ in SupplierInvoiceLine.AccountingNature.choices}:
                raise ValidationError(f"Ligne d'avoir {index} : nature comptable invalide.")
            if quantity <= 0 or min(net, tax, tax_rate) < 0:
                raise ValidationError(f"Ligne d'avoir {index} : quantité ou montant invalide.")
            designation = str(item.get("designation") or "").strip()
            if not designation:
                raise ValidationError(f"Ligne d'avoir {index} : désignation obligatoire.")
            deductible = item.get("tax_deductible", True)
            if not isinstance(deductible, bool):
                raise ValidationError(f"Ligne d'avoir {index} : tax_deductible doit être un booléen.")
            invoice_line_id = item.get("invoice_line_id")
            if not invoice_line_id:
                raise ValidationError(f"Ligne d'avoir {index} : la ligne de facture d'origine est obligatoire.")
            invoice_line = invoice.lines.filter(pk=invoice_line_id).first()
            if invoice_line is None:
                raise ValidationError(f"Ligne d'avoir {index} : la ligne source n'appartient pas à la facture.")
            if (
                nature != invoice_line.accounting_nature
                or str(item.get("accounting_key", "")) != invoice_line.accounting_key
                or str(item.get("tax_code") or "") != invoice_line.tax_code
                or tax_rate != invoice_line.tax_rate
                or deductible != invoice_line.tax_deductible
            ):
                raise ValidationError(f"Ligne d'avoir {index} : l'imputation et le traitement TVA doivent reprendre ceux de la ligne source.")
            invoice_line_id = invoice_line.pk
            previous = invoice_line.credit_note_lines.aggregate(
                quantity=Sum("quantity"), net=Sum("net_amount"), tax=Sum("tax_amount")
            )
            previous_quantity = previous["quantity"] or Decimal("0")
            previous_net = previous["net"] or Decimal("0")
            previous_tax = previous["tax"] or Decimal("0")
            current_rows = [row for row in normalized if row["invoice_line_id"] == invoice_line_id]
            current_quantity = sum((row["quantity"] for row in current_rows), Decimal("0"))
            current_net = sum((row["net_amount"] for row in current_rows), Decimal("0"))
            current_tax = sum((row["tax_amount"] for row in current_rows), Decimal("0"))
            if (
                previous_quantity + current_quantity + quantity > invoice_line.quantity
                or previous_net + current_net + net > invoice_line.net_amount
                or previous_tax + current_tax + tax > invoice_line.tax_amount
            ):
                raise ValidationError(f"Ligne d'avoir {index} : le cumul des avoirs dépasse la ligne de facture d'origine.")
            normalized.append({
                "invoice_line_id": invoice_line_id,
                "sequence": item.get("sequence", index),
                "designation": designation,
                "accounting_nature": nature,
                "accounting_key": str(item.get("accounting_key") or ""),
                "quantity": quantity,
                "unit": str(item.get("unit") or ""),
                "net_amount": net,
                "tax_rate": tax_rate,
                "tax_code": str(item.get("tax_code") or ""),
                "tax_amount": tax,
                "tax_deductible": deductible,
            })
            total_net += net
            total_tax += tax

        total_net = total_net.quantize(Decimal("0.01"))
        total_tax = total_tax.quantize(Decimal("0.01"))
        total = total_net + total_tax
        if total <= 0:
            raise ValidationError("Le montant TTC de l'avoir doit être positif.")

        already_credited = invoice.credit_notes.aggregate(total=Sum("total_amount"))["total"] or Decimal("0.00")
        if already_credited + total > invoice.total_amount:
            raise ValidationError("Le cumul des avoirs dépasserait le montant TTC de la facture d'origine.")

        credit_note = SupplierCreditNote.objects.create(
            entreprise_id=invoice.entreprise_id,
            invoice=invoice,
            credit_note_number=str(credit_note_number).strip(),
            issued_at=issued_at,
            reason=str(reason).strip(),
            subtotal=total_net,
            tax_total=total_tax,
            total_amount=total,
            currency=invoice.currency,
        )
        SupplierCreditNoteLine.objects.bulk_create([
            SupplierCreditNoteLine(credit_note=credit_note, **item) for item in normalized
        ])
        payload = {
            "credit_note_id": credit_note.pk,
            "credit_note_number": credit_note.credit_note_number,
            "invoice_id": invoice.pk,
            "invoice_number": invoice.invoice_number,
            "supplier_id": invoice.supplier_id,
            "supplier_name": invoice.supplier_name,
            "issued_at": credit_note.issued_at.isoformat(),
            "reason": credit_note.reason,
            "currency": credit_note.currency,
            "subtotal": str(total_net),
            "tax_total": str(total_tax),
            "total_amount": str(total),
            "lines": [
                {
                    "sequence": row["sequence"],
                    "invoice_line_id": row["invoice_line_id"],
                    "designation": row["designation"],
                    "accounting_nature": row["accounting_nature"],
                    "accounting_key": row["accounting_key"],
                    "quantity": str(row["quantity"]),
                    "unit": row["unit"],
                    "net_amount": str(row["net_amount"]),
                    "tax_rate": str(row["tax_rate"]),
                    "tax_code": row["tax_code"],
                    "tax_amount": str(row["tax_amount"]),
                    "tax_deductible": row["tax_deductible"],
                }
                for row in normalized
            ],
        }
        envelope = {
            "event_id": str(credit_note.pk),
            "event_type": SupplierInvoiceEvents.CREDIT_NOTE_RECEIVED,
            "entreprise_id": invoice.entreprise_id,
            "data": payload,
        }
        IntegrationOutbox.objects.create(
            event_type=SupplierInvoiceEvents.CREDIT_NOTE_RECEIVED,
            payload=envelope,
        )
        supplier_invoice_event.send(
            sender=SupplierCreditNoteService,
            event=SupplierCreditNoteEvent(
                name=SupplierInvoiceEvents.CREDIT_NOTE_RECEIVED,
                credit_note_id=credit_note.pk,
                invoice_id=invoice.pk,
                data=payload,
                performed_by_id=performed_by_id,
            ),
        )
        return credit_note

    @staticmethod
    @transaction.atomic
    def retry_delivery(*, credit_note_id: int) -> SupplierCreditNote:
        """Remet en file un avoir dont la livraison a été rejetée définitivement."""
        credit_note = SupplierCreditNote.objects.select_for_update().get(pk=credit_note_id)
        event = IntegrationOutbox.objects.select_for_update().filter(
            event_type=SupplierInvoiceEvents.CREDIT_NOTE_RECEIVED,
            payload__event_id=str(credit_note.pk),
        ).first()
        if event is None:
            raise ValidationError("Événement d'intégration de l'avoir introuvable.")
        if event.delivered_at is not None:
            return credit_note
        event.attempts = 0
        event.available_at = timezone.now()
        event.failed_at = None
        event.last_error = ""
        event.save(update_fields=["attempts", "available_at", "failed_at", "last_error"])
        return credit_note
