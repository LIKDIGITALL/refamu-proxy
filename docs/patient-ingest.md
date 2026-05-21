# Patient Ingest

## Overview

Le **Patient Ingest** est un service qui réceptionne les patients depuis RabbitMQ. Il permet de recevoir les patients créés/modifiés dans CARDAMU et de les importer dans REFAMU Server.

## Architecture

Voir aussi le schéma complet CARDAMU-TNS/CNSS → Proxy → Bridge métier/External dans [Flux patient CARDAMU](./cardamu-patient-flow.md).

```
RabbitMQ (CARDAMU-TNS / CARDAMU-CNSS)
       │
       ▼ (routing key: patient.sync.*)
Patient Ingest Handler
       │
       ├── Validate payload
       ├── Check instance filter
       ├── Upsert/Delete/Compliance
       │
       ▼
REFAMU Server (patients table)
       │
       ▼ (routing key: refdata.patient.synced)
siamu.bridge → Bridge métier / External
```

## Routing Keys

| Action | Routing Key | Description |
|--------|-------------|-------------|
| Upsert | `patient.sync.upsert` | Créer ou modifier un patient |
| Delete | `patient.sync.delete` | Désactiver un patient |
| Compliance | `patient.sync.compliance` | Mettre à jour le statut de conformité |
| Import | `patient.bulk.import` | Import de masse |

## Instance Filter

Le patient ingest supporte le filtrage par instance. Voir [Instance Filter](./configuration/instance-filter.md).

## Message Format

```json
{
  "message_id": "uuid",
  "source_instance": "cardamu-tns",
  "action": "upsert",
  "payload": {
    "amu_number": "123456",
    "first_name": "John",
    "last_name": "Doe",
    "regime": "cnss",
    "is_compliant": true,
    "active": true
  }
}
```

## Handlers

### Upsert

Crée ou met à jour un patient basé sur `amu_number`.

### Delete

Désactive un patient (soft delete) en mettant `active = false`.

### Compliance

Met à jour uniquement les champs de conformité/éligibilité:
- `is_compliant`
- `state`
- `state_code`
- `active`
- `eligibility_state`
- `eligibility_block_reason`
- `eligibility_reason`
- `eligibility_checked_at`
- `deactivation_reason`
- `subscription_status`
- `subscription_end_date`
- `supplementary_status`
- `main_insured_subscription_status`
- `main_insured_subscription_end_date`
- `main_insured_supplementary_status`

### Import

Import de masse (max 5000 patients par message).

## Configuration

Le service utilise la même configuration de base de données que l'API principale.

```yaml
# docker-compose.yml
services:
  patient-ingest:
    build: .
    command: python rabbitmq_service/patient_ingest_service.py
    environment:
      - DATABASE_URL=postgresql://...
      - RABBITMQ_URL=amqp://...
```
