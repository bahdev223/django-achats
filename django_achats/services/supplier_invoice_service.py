from decimal import Decimal, InvalidOperation
from django.db import transaction
from django.core.exceptions import ValidationError
from django.utils import timezone

from django_achats.models import (
    IntegrationOutbox, SupplierInvoice, SupplierInvoiceLine, SupplierInvoiceDueDate,
)
from django_achats.domain.events.supplier_invoice_events import (
    SupplierInvoiceEvent, SupplierInvoiceEvents,
)


class SupplierInvoiceService:
    """Enregistre une facture fournisseur et publie son événement via outbox."""

    @transaction.atomic
    def register(
        self, *, entreprise_id: str, invoice_number: str, supplier_name: str,
        issued_at, received_at, total_amount: Decimal,
        due_dates: list[dict], lines: list[dict],
        supplier_id: int | None = None, purchase_id: int | None = None,
        subtotal: Decimal = Decimal("0"), tax_total: Decimal = Decimal("0"),
        discount_total: Decimal = Decimal("0"), currency: str = "XOF",
        notes: str = "", source_reference: str = "",
        performed_by_id: int | None = None,
    ) -> SupplierInvoice:
        if not str(entreprise_id or "").strip():
            raise ValidationError("L'entreprise propriétaire est obligatoire.")
        try:
            total_amount = Decimal(str(total_amount))
            subtotal = Decimal(str(subtotal))
            tax_total = Decimal(str(tax_total))
            discount_total = Decimal(str(discount_total))
        except (InvalidOperation, TypeError, ValueError) as exc:
            raise ValidationError("Les totaux de la facture doivent être des montants décimaux valides.") from exc
        if total_amount <= 0:
            raise ValidationError("Le montant total de la facture doit être positif.")
        if not due_dates:
            raise ValidationError("Une facture fournisseur doit comporter au moins une échéance.")
        if not lines:
            raise ValidationError("La facture fournisseur doit comporter au moins une ligne détaillée.")

        normalized_due_dates = []
        for index, item in enumerate(due_dates, start=1):
            try:
                amount = Decimal(str(item["amount"]))
            except (InvalidOperation, TypeError, ValueError, KeyError) as exc:
                raise ValidationError(f"Échéance {index} : montant invalide.") from exc
            if amount <= 0:
                raise ValidationError("Chaque échéance doit avoir un montant positif.")
            normalized_due_dates.append({
                "sequence": item.get("sequence", index),
                "due_date": item["due_date"],
                "amount": amount,
                "label": item.get("label", ""),
            })
        if sum((item["amount"] for item in normalized_due_dates), Decimal("0")) != total_amount:
            raise ValidationError("La somme des échéances doit être égale au total TTC de la facture.")

        normalized_lines = []
        for index, item in enumerate(lines, start=1):
            try:
                nature = SupplierInvoiceLine.AccountingNature(item["accounting_nature"])
                quantity = Decimal(str(item.get("quantity", "1")))
                unit_price = Decimal(str(item["unit_price"]))
                discount = Decimal(str(item.get("discount_amount", "0")))
                net = Decimal(str(item["net_amount"]))
                tax_rate = Decimal(str(item.get("tax_rate", "0")))
                tax = Decimal(str(item.get("tax_amount", "0")))
                tax_deductible = bool(item.get("tax_deductible", True))
            except (KeyError, ValueError, TypeError, InvalidOperation) as exc:
                raise ValidationError(f"Ligne fournisseur {index} : données ou nature comptable invalides.") from exc
            if not isinstance(item.get("tax_deductible", True), bool):
                raise ValidationError(f"Ligne fournisseur {index} : tax_deductible doit être un booléen.")
            if quantity <= 0 or min(unit_price, discount, net, tax_rate, tax) < 0:
                raise ValidationError(f"Ligne fournisseur {index} : quantité ou montant invalide.")
            if not str(item.get("designation", "")).strip():
                raise ValidationError(f"Ligne fournisseur {index} : la désignation est obligatoire.")
            normalized_lines.append({
                "sequence": item.get("sequence", index),
                "designation": str(item["designation"]).strip(),
                "product_id": item.get("product_id"),
                "product_reference": item.get("product_reference", ""),
                "accounting_nature": nature,
                "accounting_key": item.get("accounting_key", ""),
                "quantity": quantity,
                "unit": item.get("unit", ""),
                "unit_price": unit_price,
                "discount_amount": discount,
                "net_amount": net,
                "tax_rate": tax_rate,
                "tax_code": item.get("tax_code", ""),
                "tax_amount": tax,
                "tax_deductible": tax_deductible,
            })

        lines_net = sum((item["net_amount"] for item in normalized_lines), Decimal("0"))
        lines_tax = sum((item["tax_amount"] for item in normalized_lines), Decimal("0"))
        if lines_net != subtotal or lines_tax != tax_total:
            raise ValidationError(
                "Les totaux HT/TVA de l'en-tête doivent correspondre à la somme des lignes."
            )
        if subtotal + tax_total != total_amount:
            raise ValidationError("Le total TTC doit être égal au total HT augmenté de la TVA.")
        if discount_total < 0:
            raise ValidationError("La remise globale ne peut pas être négative.")
        line_discounts = sum((item["discount_amount"] for item in normalized_lines), Decimal("0"))
        if line_discounts != discount_total:
            raise ValidationError("La remise totale de l’en-tête doit correspondre à la somme des remises des lignes.")
        for index, item in enumerate(normalized_lines, start=1):
            expected_net = (item["quantity"] * item["unit_price"] - item["discount_amount"]).quantize(Decimal("0.01"), rounding="ROUND_HALF_UP")
            if expected_net != item["net_amount"]:
                raise ValidationError(f"Ligne fournisseur {index} : le montant HT net ne correspond pas à quantité × prix − remise.")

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
        SupplierInvoiceLine.objects.bulk_create([
            SupplierInvoiceLine(invoice=invoice, **item) for item in normalized_lines
        ])
        SupplierInvoiceDueDate.objects.bulk_create([
            SupplierInvoiceDueDate(invoice=invoice, **item) for item in normalized_due_dates
        ])

        payload = {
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
            "lines": [
                {
                    "sequence": line["sequence"],
                    "designation": line["designation"],
                    "product_id": line["product_id"],
                    "product_reference": line["product_reference"],
                    "accounting_nature": line["accounting_nature"].value,
                    "accounting_key": line["accounting_key"],
                    "quantity": str(line["quantity"]),
                    "unit": line["unit"],
                    "unit_price": str(line["unit_price"]),
                    "discount_amount": str(line["discount_amount"]),
                    "net_amount": str(line["net_amount"]),
                    "tax_rate": str(line["tax_rate"]),
                    "tax_code": line["tax_code"],
                    "tax_amount": str(line["tax_amount"]),
                    "tax_deductible": line["tax_deductible"],
                }
                for line in normalized_lines
            ],
            "due_dates": [
                {
                    "sequence": due["sequence"],
                    "due_date": due["due_date"].isoformat() if hasattr(due["due_date"], "isoformat") else str(due["due_date"]),
                    "amount": str(due["amount"]),
                    "label": due["label"],
                }
                for due in normalized_due_dates
            ],
        }
        envelope = {
            "event_id": str(invoice.pk),
            "event_type": SupplierInvoiceEvents.RECEIVED,
            "entreprise_id": invoice.entreprise_id,
            "data": payload,
        }
        IntegrationOutbox.objects.create(
            event_type=SupplierInvoiceEvents.RECEIVED,
            payload=envelope,
        )

        def publish_local_signal():
            from django_achats.signals.supplier_invoice_signals import supplier_invoice_event
            supplier_invoice_event.send(
                sender=self.__class__,
                event=SupplierInvoiceEvent(
                    name=SupplierInvoiceEvents.RECEIVED,
                    invoice_id=invoice.pk,
                    data=payload,
                    performed_by_id=performed_by_id,
                ),
            )

        transaction.on_commit(publish_local_signal)
        return invoice

    @transaction.atomic
    def cancel(self, *, invoice_id: int, reason: str, cancelled_at=None, performed_by_id=None) -> SupplierInvoice:
        """Annule une facture et publie l'événement de compensation inter-applications."""
        if not str(reason or "").strip():
            raise ValidationError("Le motif d'annulation est obligatoire.")
        invoice = SupplierInvoice.objects.select_for_update().get(pk=invoice_id)
        if invoice.status in (
            SupplierInvoice.Status.CANCELLED,
            SupplierInvoice.Status.CANCELLATION_PENDING,
        ):
            return invoice

        if invoice.credit_notes.exists():
            raise ValidationError(
                "Cette facture comporte déjà un ou plusieurs avoirs. "
                "Utilisez une régularisation complémentaire au lieu d'une annulation totale."
            )
        operation_date = cancelled_at or timezone.localdate()
        invoice.status = SupplierInvoice.Status.CANCELLATION_PENDING
        invoice.save(update_fields=["status", "updated_at"])
        payload = {
            "invoice_id": invoice.pk,
            "invoice_number": invoice.invoice_number,
            "supplier_id": invoice.supplier_id,
            "supplier_name": invoice.supplier_name,
            "issued_at": invoice.issued_at.isoformat(),
            "cancelled_at": operation_date.isoformat(),
            "reason": str(reason).strip(),
            "currency": invoice.currency,
            "total_amount": str(invoice.total_amount),
        }
        envelope = {
            "event_id": "cancel-{}".format(invoice.pk),
            "event_type": SupplierInvoiceEvents.CANCELLED,
            "entreprise_id": invoice.entreprise_id,
            "data": payload,
        }
        event, created = IntegrationOutbox.objects.get_or_create(
            event_type=SupplierInvoiceEvents.CANCELLED,
            payload__event_id=envelope["event_id"],
            defaults={"payload": envelope},
        )
        if not created and event.failed_at is not None:
            # A user may retry after correcting the blocking business condition
            # (for example, after the supplier payment has been reversed).
            event.payload = envelope
            event.attempts = 0
            event.available_at = timezone.now()
            event.failed_at = None
            event.delivered_at = None
            event.last_error = ""
            event.save(update_fields=[
                "payload", "attempts", "available_at", "failed_at",
                "delivered_at", "last_error",
            ])

        def publish_local_signal():
            from django_achats.signals.supplier_invoice_signals import supplier_invoice_event
            supplier_invoice_event.send(
                sender=self.__class__,
                event=SupplierInvoiceEvent(
                    name=SupplierInvoiceEvents.CANCELLED,
                    invoice_id=invoice.pk,
                    data=payload,
                    performed_by_id=performed_by_id,
                ),
            )
        transaction.on_commit(publish_local_signal)
        return invoice
