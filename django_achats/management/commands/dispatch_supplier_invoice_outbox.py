import hashlib
import hmac
import json
import time
from datetime import timedelta
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from django_achats.models import IntegrationOutbox, SupplierInvoice
from django_achats.domain.events.supplier_invoice_events import SupplierInvoiceEvents


class Command(BaseCommand):
    help = "Dispatch les événements de factures fournisseurs vers django-comptes."

    def handle(self, *args, **options):
        url = str(getattr(settings, "TREASURY_WEBHOOK_URL", "") or "").strip()
        secret = str(getattr(settings, "TREASURY_WEBHOOK_SECRET", "") or "")
        if not url or not secret:
            raise CommandError("TREASURY_WEBHOOK_URL et TREASURY_WEBHOOK_SECRET sont obligatoires.")

        sent = 0
        failed = 0
        batch_size = int(getattr(settings, "TREASURY_OUTBOX_BATCH_SIZE", 50))
        for _ in range(batch_size):
            with transaction.atomic():
                event = (
                    IntegrationOutbox.objects.select_for_update(skip_locked=True)
                    .filter(
                        event_type__in=[SupplierInvoiceEvents.RECEIVED, SupplierInvoiceEvents.CANCELLED, SupplierInvoiceEvents.CREDIT_NOTE_RECEIVED],
                        delivered_at__isnull=True,
                        failed_at__isnull=True,
                        available_at__lte=timezone.now(),
                    )
                    .order_by("created_at")
                    .first()
                )
                if event is None:
                    break
                body = json.dumps(
                    event.payload, ensure_ascii=False, separators=(",", ":")
                ).encode("utf-8")
                signature = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
                request = Request(
                    url,
                    data=body,
                    headers={
                        "Content-Type": "application/json",
                        "X-SahelDigital-Signature": "sha256=" + signature,
                    },
                    method="POST",
                )
                try:
                    with urlopen(request, timeout=15) as response:
                        if response.status < 200 or response.status >= 300:
                            raise RuntimeError("HTTP {}".format(response.status))
                    event.delivered_at = timezone.now()
                    event.last_error = ""
                    event.save(update_fields=["delivered_at", "last_error"])
                    if event.event_type == SupplierInvoiceEvents.CANCELLED:
                        invoice_id = (event.payload.get("data") or {}).get("invoice_id")
                        SupplierInvoice.objects.filter(
                            pk=invoice_id,
                            status=SupplierInvoice.Status.CANCELLATION_PENDING,
                        ).update(status=SupplierInvoice.Status.CANCELLED, updated_at=timezone.now())
                    sent += 1
                except HTTPError as exc:
                    event.attempts += 1
                    event.last_error = str(exc)[:4000]
                    if 400 <= exc.code < 500 and exc.code not in (408, 409, 429):
                        # A business rejection is not transient. Keep it visible
                        # for operator correction instead of retrying forever.
                        event.failed_at = timezone.now()
                        fields = ["attempts", "last_error", "failed_at"]
                        if event.event_type == SupplierInvoiceEvents.CANCELLED:
                            invoice_id = (event.payload.get("data") or {}).get("invoice_id")
                            SupplierInvoice.objects.filter(
                                pk=invoice_id,
                                status=SupplierInvoice.Status.CANCELLATION_PENDING,
                            ).update(
                                status=SupplierInvoice.Status.CANCELLATION_BLOCKED,
                                updated_at=timezone.now(),
                            )
                        event.save(update_fields=fields)
                    else:
                        delay = min(3600, 30 * (2 ** min(event.attempts - 1, 7)))
                        event.available_at = timezone.now() + timedelta(seconds=delay)
                        event.save(update_fields=["attempts", "last_error", "available_at"])
                    failed += 1
                except (URLError, TimeoutError, OSError, RuntimeError) as exc:
                    event.attempts += 1
                    event.last_error = str(exc)[:4000]
                    delay = min(3600, 30 * (2 ** min(event.attempts - 1, 7)))
                    event.available_at = timezone.now() + timedelta(seconds=delay)
                    event.save(update_fields=["attempts", "last_error", "available_at"])
                    failed += 1
        self.stdout.write(self.style.SUCCESS(
            "Événements envoyés : {} ; échecs remis en file : {}".format(sent, failed)
        ))
