from django.apps import AppConfig


class AchatsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "django_achats"
    label = "achats"
    verbose_name = "Achats"

    def ready(self):
        import django_achats.signals
