def cleanup_expired_draft_purchases(days: int = 30):
    from datetime import timedelta
    from django.utils import timezone
    from django_achats.models import Purchase
    cutoff = timezone.now() - timedelta(days=days)
    deleted, _ = Purchase.objects.filter(status="draft", created_at__lt=cutoff).delete()
    return deleted
