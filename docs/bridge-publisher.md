# Bridge Publisher

## Overview

Le **Bridge Publisher** est responsable de la publication des données vers les clients Odoo via RabbitMQ. Il implémente le pattern "Bridge Exchange" pour permettre à plusieurs instances de recevoir les données pertinentes.

## Architecture

```
REFAMU Server
     │
     ├── Actes → publish_to_bridge("actes", records)
     ├── Produits → publish_to_bridge("produits", records)
     ├── Prestataires → publish_to_bridge("prestataires", records)
     ├── Prescripteurs → publish_to_bridge("prescripteurs", records)
     ├── Patients → publish_to_bridge("patients", records)
     ├── Diseases → publish_to_bridge("disease", records)
     └── ALD → publish_to_bridge("ald", records)
           │
           ▼
    RabbitMQ Bridge Exchange
           │
           ▼
    Client Exchanges (par instance)
           │
           ▼
    Odoo Clients (siamu_medical_client)
```

## Exchanges

| Exchange | Type | Description |
|----------|------|-------------|
| `refamu.bridge` | topic | Exchange principal |
| `refamu.bridge.cnss` | topic | Pour instance CNSS |
| `refamu.bridge.tns` | topic | Pour instance TNS |
| `refamu.bridge.inam` | topic | Pour instance INAM |

## Routing Keys

| Entity | Routing Key | Format |
|--------|-------------|--------|
| Actes | `refamu.data.actes` | Bulk export |
| Produits | `refamu.data.produits` | Bulk export |
| Prestataires | `refamu.data.prestataires` | Bulk export |
| Prescripteurs | `refamu.data.prescripteurs` | Bulk export |
| Patients | `refamu.data.patients` | Bulk export |
| Diseases | `refamu.data.diseases` | Bulk export |
| ALD | `refamu.data.alds` | Bulk export |

## Message Format

```json
{
  "entity_type": "actes",
  "action": "publish",
  "timestamp": "2026-03-15T10:30:00Z",
  "count": 100,
  "data": [
    { "code": "A001", "label": "Consultation", ... }
  ]
}
```

## Notification Format

Format pour les notifications de changements:

```json
{
  "entity_type": "actes",
  "action": "create|update|delete|publish",
  "record_id": "A001",
  "data": { ... },
  "timestamp": "2026-03-15T10:30:00Z"
}
```

## Configuration RabbitMQ

```python
# bridge_publisher.py
EXCHANGE_NAME = "refamu.bridge"
EXCHANGE_TYPE = "topic"
```

## Publications par Entité

### Actes

```python
from bridge_publisher import publish_actes_bulk

publish_actes_bulk(actes_list)
```

### Produits

```python
from bridge_publisher import publish_produits_bulk

publish_produits_bulk(produits_list)
```

### Patients

```python
from bridge_publisher import publish_patients_bulk

publish_patients_bulk(patients_list)
```

### Diseases

```python
from bridge_publisher import publish_diseases_bulk

publish_diseases_bulk(diseases_list)
```

### ALD

```python
from bridge_publisher import publish_alds_bulk

publish_alds_bulk(alds_list)
```
