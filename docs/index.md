# Documentation REFAMU Server

Bienvenue dans la documentation technique du système REFAMU.

## Architecture Générale

```
CARDAMU (Odoo 16)
    │
    ├── PrestaPlus (API) ──────────→ REFAMU Server
    │                                   ├── Actes médicaux
    │                                   ├── Produits pharmaceutiques
    │                                   ├── Prestataires
    │                                   ├── Prescripteurs
    │                                   ├── Patients (RabbitMQ)
    │                                   └── Diseases/ALD
    │
    ├── RabbitMQ ─────────────────→ REFAMU Server
    │                                   └── Patient Ingest
    │
    └── [Optionnel] Direct DB ────→ REFAMU Server
            └── PostgreSQL Sync

REFAMU Server ──────────────────────→ RabbitMQ Bridge
                                           │
                                           └── Odoo Clients (siamu_medical_client)
```

## Composants

| Composant | Description |
|-----------|-------------|
| [API](./api.md) | API REST Flask avec authentification JWT |
| [Consumer](./consumer.md) | Service de synchronisation des référentiels |
| [Patient Ingest](./patient-ingest.md) | Réception des patients via RabbitMQ |
| [Flux patient CARDAMU](./cardamu-patient-flow.md) | Schéma CARDAMU-TNS/CNSS → Proxy → Bridge métier/External |
| [Bridge Publisher](./bridge-publisher.md) | Publication vers les clients Odoo |
| [Models](./models.md) | Modèles de base de données SQLAlchemy |
| [Admin API](./admin-api.md) | API d'administration et de configuration |
| [CARDAMU Sync](./cardamu-sync.md) | Sync directe PostgreSQL depuis CARDAMU |

## Référentiels

- [Actes Médicaux](./referentials/actes.md)
- [Produits Pharmaceutiques](./referentials/produits.md)
- [Prestataires](./referentials/prestataires.md)
- [Prescripteurs](./referentials/prescripteurs.md)
- [Patients](./referentials/patients.md)
- [Diseases (ICD-10/ICD-11)](./referentials/diseases.md)
- [ALD](./referentials/ald.md)

## Configuration

- [Instance Filter](./configuration/instance-filter.md)
- [Regime Config](./configuration/regime-config.md)
- [CARDAMU DB Config](./configuration/cardamu-db-config.md)

## Déploiement

- [Docker Compose](./deployment/docker-compose.md)
- [Environment Variables](./deployment/environment.md)
