# CARDAMU Sync

## Overview

Le **CARDAMU Sync** permet de synchroniser les patients directement depuis les bases de données PostgreSQL de CARDAMU. Cette méthode est plus rapide que RabbitMQ pour les gros volumes.

## Cas d'Usage

1. **Sync initiale** - Importer tous les patients lors de la mise en place
2. **Sync delta** - Synchroniser les patients modifiés sur une période (ex: 7 derniers jours)
3. **Sync par régime** - Synchroniser un régime spécifique (TNS, CNSS, INAM)

## Configuration

### 1. Ajouter une connexion CARDAMU

```bash
curl -X POST http://localhost:5000/api/v2/admin/cardamu-db-configs \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "regime": "tns",
    "regime_name": "TNS",
    "db_host": "tns-db.internal",
    "db_port": 5432,
    "db_name": "cardamu_tns",
    "db_user": "odoo",
    "db_password": "xxx",
    "is_active": true
  }'
```

### 2. Tester la connexion

```bash
curl -X POST http://localhost:5000/api/v2/admin/cardamu-db-configs/1/test \
  -H "Authorization: Bearer <token>"
```

## Sync

### Sync Initiale

Synchronise tous les patients de toutes les bases CARDAMU configurées.

```bash
curl -X POST http://localhost:5000/api/v2/admin/patients/sync/cardamu/initial \
  -H "Authorization: Bearer <token>"
```

### Sync Delta

Synchronise les patients créés/modifiés dans les N derniers jours.

```bash
curl -X POST http://localhost:5000/api/v2/admin/patients/sync/cardamu/delta \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"days": 7}'
```

### Sync par Régime

Synchronise les patients d'un régime spécifique.

```bash
curl -X POST http://localhost:5000/api/v2/admin/patients/sync/cardamu/tns \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "date_from": "2026-01-01",
    "date_to": "2026-03-15"
  }'
```

## Source de Données

La sync interroge la table `siamu_card_data` de CARDAMU:

```sql
SELECT
    card_number, first_name, last_name, sex,
    birth_date, birth_place, phone, email, address,
    nationality, insurance_number, employer_number,
    employer_name, main_insured_name, main_insured_card_number,
    card_type, profile, profile_code, insured_state,
    insured_state_code, is_compliant, active, request_date
FROM siamu_card_data
WHERE card_number IS NOT NULL
  AND request_date >= '2026-01-01'
ORDER BY request_date DESC
LIMIT 5000
```

## Intégration Consumer

Le consumer intègre automatiquement la sync CARDAMU:

```python
# sync patient CARDAMU 1x/jour
if should_sync_patients:
    result = sync_by_date_range(days=7)
```

Configuration:
- Interval: 24 heures (comme ICD/ALD)
- Jours de rétroaction: 7 jours
