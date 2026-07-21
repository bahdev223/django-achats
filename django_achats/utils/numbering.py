from django_achats.models import Purchase


def generate_purchase_number(prefix: str = "ACH") -> str:
    last = Purchase.objects.filter(number__startswith=prefix).order_by("-id").first()
    num = int(last.number.split("-")[1]) + 1 if last else 1
    return f"{prefix}-{num:06d}"
