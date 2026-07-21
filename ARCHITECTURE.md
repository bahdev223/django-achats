# Architecture de django-achats

Même structure que django-ventes :

```
django_achats/
├── contracts/        # Interfaces pour autres packages
├── domain/           # Logique métier pure
├── models/           # Modèles Django ORM
├── services/         # Services applicatifs
├── selectors/        # Sélecteurs de données
├── queries/          # Requêtes analytiques
├── api/              # Vues API REST
├── serializers/      # Serializers DRF
├── permissions/      # Permissions
├── admin/            # Django Admin
├── signals/          # Système d'événements
├── tasks/            # Tâches asynchrones
├── audit/            # Journal d'audit
├── tests/            # Tests
└── utils/            # Utilitaires
```
