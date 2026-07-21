from django_achats.models import PurchaseAuditLog


def log_audit(purchase, action, performed_by=None, details=None, request=None):
    PurchaseAuditLog.objects.create(
        purchase=purchase, action=action, details=details or {},
        performed_by=performed_by,
        ip_address=request.META.get("REMOTE_ADDR") if request else None,
        user_agent=request.META.get("HTTP_USER_AGENT", "") if request else "",
    )
