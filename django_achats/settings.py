from django.conf import settings

DEFAULTS = {
    "AUTO_NUMBERING": True,
    "ENABLE_TAX": True,
    "ENABLE_DISCOUNT": True,
    "ENABLE_HISTORY": True,
    "ENABLE_AUDIT": True,
    "DEFAULT_CURRENCY": "XOF",
    "VERSIONING_ENABLED": True,
}


def get_setting(name):
    val = getattr(settings, "ACHATS", {}).get(name)
    if val is None:
        return DEFAULTS[name]
    return val
