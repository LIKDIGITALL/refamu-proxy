# Flux patient CARDAMU vers Proxy, Bridge métier et External

Cette note décrit le chemin des données patient depuis les instances CARDAMU jusqu'aux applications métier SIAMU. Le point central est `proxy-prestaplus`, qui reçoit les notifications patient, persiste les données, puis republie les mêmes patients vers le bridge.

## Schéma global

```mermaid
flowchart LR
    subgraph CARDAMU["Sources CARDAMU"]
        TNS["CARDAMU-TNS<br/>/Users/siliconminds/dev/tns-cardamu"]
        CNSS["CARDAMU-CNSS<br/>/Users/siliconminds/dev/cnss-cardamu"]
    end

    subgraph RMQ_IN["RabbitMQ - ingestion patient"]
        EX_IN["Exchange topic<br/>refamu.patient.ingest"]
        Q_SYNC["Queue<br/>refamu.patient.ingest_q<br/>binding patient.sync.#"]
        Q_BULK["Queue<br/>refamu.patient.bulk_ingest_q<br/>binding patient.bulk.#"]
    end

    subgraph PROXY["proxy-prestaplus"]
        INGEST["rabbitmq_service/patient_ingest_service.py"]
        HANDLER["rabbitmq_service/patient_ingest_handler.py"]
        DB[("Table patients")]
        BRIDGE_PAYLOAD["Payload refdata.patient.synced"]
    end

    subgraph RMQ_OUT["RabbitMQ - bridge"]
        EX_BRIDGE["Exchange topic<br/>siamu.bridge"]
    end

    subgraph ODOO["Consommateurs Odoo"]
        METIER["Bridge métier<br/>siamu_sheets_core<br/>siamu_bridge"]
        EXTERNAL["External<br/>siamu-external<br/>siamu_bridge_external"]
        MODEL["siamu.patient.base"]
    end

    TNS -->|patient.sync.upsert<br/>patient.sync.compliance<br/>patient.sync.delete<br/>patient.bulk.import| EX_IN
    CNSS -->|même contrat<br/>regime=cnss<br/>is_tns=false| EX_IN
    EX_IN --> Q_SYNC --> INGEST
    EX_IN --> Q_BULK --> INGEST
    INGEST --> HANDLER --> DB
    HANDLER --> INGEST
    INGEST --> BRIDGE_PAYLOAD -->|routing key refdata.patient.synced| EX_BRIDGE
    EX_BRIDGE --> METIER --> MODEL
    EX_BRIDGE --> EXTERNAL --> MODEL
```

## Principe

CARDAMU ne parle pas directement au Bridge métier ni à External. CARDAMU notifie `proxy-prestaplus` via RabbitMQ sur l'exchange `refamu.patient.ingest`. Le service `patient-ingest` de Proxy traite le message, écrit ou met à jour la table `patients`, puis publie un message de référentiel patient sur l'exchange `siamu.bridge` avec la routing key `refdata.patient.synced`.

Le Bridge métier et External consomment ensuite `refdata.patient.synced` et alimentent `siamu.patient.base`.

## Sources CARDAMU

| Source | Rôle | Contrat attendu |
|--------|------|-----------------|
| `CARDAMU-TNS` | Source TNS | Publie `regime=tns`, `is_tns=true`, les champs patient, géolocalisation et éligibilité TNS |
| `CARDAMU-CNSS` | Source CNSS | Publie le même contrat patient avec `regime=cnss`, `is_tns=false`; les champs TNS peuvent être absents ou vides |

Dans `tns-cardamu`, le flux est porté par `addons/refamu_mq/services/patient_publisher.py`. Les hooks `card_data_hook.py` et `card_trace_hook.py` republient le patient lorsque les champs suivis changent.

Dans `cnss-cardamu`, le repo contient déjà une génération patient (`modules/card_trace_methods.py`) et une publication RabbitMQ générique (`addons/siamu_mq_publish`). Pour être compatible avec Proxy, CNSS doit envoyer le même format d'enveloppe et de payload vers `refamu.patient.ingest`.

## Routing keys d'entrée

| Routing key | Usage | Effet dans Proxy |
|-------------|-------|------------------|
| `patient.sync.upsert` | Création ou mise à jour patient | Upsert dans `patients`, puis publication bridge |
| `patient.sync.compliance` | Mise à jour conformité/éligibilité | Update partiel, puis publication bridge |
| `patient.sync.delete` | Désactivation patient | `active=false`, puis publication bridge avec patient désactivé si les données sont disponibles |
| `patient.bulk.import` | Import en masse | Upsert de chaque patient, puis publication bridge en lot |

## Enveloppe attendue

```json
{
  "message_id": "uuid",
  "source_instance": "cardamu-tns-01",
  "timestamp": "2026-05-20T10:00:00Z",
  "payload": {
    "amu_number": "AMU123456",
    "card_number": "AMU123456",
    "regime": "tns",
    "is_tns": true,
    "first_name": "Afi",
    "last_name": "Kossi",
    "full_name": "Afi Kossi",
    "birth_date": "1985-02-01",
    "birth_place": "Lome",
    "sex": "F",
    "phone": "90000000",
    "email": "afi@example.tg",
    "address": "Rue 1",
    "region": "Maritime",
    "prefecture": "Golfe",
    "commune": "Golfe 3",
    "ville": "Lome",
    "quartier": "Tokoin",
    "citizenship": "TOGOLAISE",
    "insurance_number": "INS123",
    "card_type": "P",
    "member_type": "P",
    "profile": "TNS",
    "profile_code": "TNS",
    "active": true,
    "is_compliant": true,
    "state": "Actif",
    "state_code": "A",
    "eligibility_state": "available",
    "subscription_status": "active",
    "subscription_end_date": "2026-12-31",
    "supplementary_status": "inactive"
  }
}
```

Pour `CARDAMU-CNSS`, le même payload est utilisé avec `regime=cnss` et `is_tns=false`. Les champs d'éligibilité TNS peuvent rester absents, `null` ou vides.

## Champs patient transportés

### Identité et contact

`amu_number`, `first_name`, `last_name`, `full_name`, `birth_date`, `birth_place`, `sex`, `phone`, `email`, `address`, `citizenship`.

### Géolocalisation

`region`, `prefecture`, `commune`, `ville`, `quartier`.

### Régime et carte

`regime`, `is_tns`, `branch`, `branch_code`, `profile`, `profile_code`, `amu_profile`, `member_type`, `card_number`, `card_type`, `insurance_number`, `employer_number`, `employer_name`, `family_id`, `relation`, `relation_code`.

### Statut et éligibilité

`active`, `is_deceased`, `is_compliant`, `state`, `state_code`, `eligibility_state`, `eligibility_block_reason`, `eligibility_reason`, `eligibility_checked_at`, `deactivation_reason`.

### Champs TNS cotisation

`subscription_status`, `subscription_end_date`, `supplementary_status`, `main_insured_subscription_status`, `main_insured_subscription_end_date`, `main_insured_supplementary_status`.

## Traitement dans Proxy

1. `rabbitmq_service/patient_ingest_service.py` écoute `refamu.patient.ingest`.
2. Il extrait `payload`, `source_instance` et la routing key.
3. `rabbitmq_service/patient_ingest_handler.py` valide le patient et applique le filtre d'instance.
4. Les champs sont mappés dans le modèle SQLAlchemy `Patient`.
5. La table `patients` est mise à jour.
6. Le service republie le patient vers `siamu.bridge` avec `refdata.patient.synced`.

Les champs date sont convertis avant stockage:

| Champ | Type attendu |
|-------|--------------|
| `birth_date` | Date ISO `YYYY-MM-DD` |
| `subscription_end_date` | Date ISO `YYYY-MM-DD` |
| `main_insured_subscription_end_date` | Date ISO `YYYY-MM-DD` |
| `eligibility_checked_at` | DateTime ISO |

## Message sortant vers le Bridge

Proxy publie sur:

| Élément | Valeur |
|---------|--------|
| Exchange | `siamu.bridge` |
| Routing key | `refdata.patient.synced` |
| Type | `refdata_sync` |
| Entity | `patient` |

Structure:

```json
{
  "event_type": "refdata_sync",
  "routing_key": "refdata.patient.synced",
  "payload": {
    "entity_type": "patient",
    "records": [
      {
        "external_id": "123",
        "name": "AMU123456",
        "first_name": "Afi",
        "last_name": "Kossi",
        "region": "Maritime",
        "prefecture": "Golfe",
        "commune": "Golfe 3",
        "ville": "Lome",
        "quartier": "Tokoin",
        "regime": "tns",
        "is_tns": true,
        "is_compliant": true,
        "eligibility_state": "available",
        "subscription_status": "active",
        "subscription_end_date": "2026-12-31"
      }
    ]
  }
}
```

## Consommation côté Bridge métier et External

Le Bridge métier (`siamu_sheets_core`) a `PATIENT_SPEC` dans `addons/siamu_bridge/handlers/reference_data_handler.py`. Ce `PATIENT_SPEC` liste les champs acceptés et publiés vers `siamu.patient.base`.

External (`siamu-external`) consomme les messages `refdata.patient.synced` avec `addons/siamu_bridge_external/handlers/refdata_handler.py`. Le handler filtre les valeurs reçues avec les champs existants du modèle `siamu.patient.base`. Les champs ajoutés à `siamu.patient.base` sont donc conservés automatiquement.

## Points de contrôle

| Contrôle | Fichier |
|----------|---------|
| CARDAMU-TNS construit le payload patient | `tns-cardamu/addons/lik_card_management/models/siamu_card_trace.py` |
| CARDAMU-TNS publie vers RabbitMQ | `tns-cardamu/addons/refamu_mq/services/patient_publisher.py` |
| Proxy écoute les routing keys patient | `proxy-prestaplus/rabbitmq_service/patient_ingest_config.py` |
| Proxy persiste les champs | `proxy-prestaplus/rabbitmq_service/patient_ingest_handler.py` et `proxy-prestaplus/models.py` |
| Proxy republie vers le bridge | `proxy-prestaplus/rabbitmq_service/patient_ingest_service.py` |
| Payload bridge manuel/admin | `proxy-prestaplus/bridge_publisher.py` |
| Bridge métier accepte les champs | `siamu_sheets_core/addons/siamu_bridge/handlers/reference_data_handler.py` |
| External écrit dans `siamu.patient.base` | `siamu-external/addons/siamu_bridge_external/handlers/refdata_handler.py` |

## Configuration minimale

Dans Proxy:

```env
PATIENT_INGEST_EXCHANGE=refamu.patient.ingest
PATIENT_INGEST_QUEUE=refamu.patient.ingest_q
PATIENT_BULK_INGEST_QUEUE=refamu.patient.bulk_ingest_q
BRIDGE_EXCHANGE=siamu.bridge
BRIDGE_ENABLED=true
```

Dans CARDAMU-TNS et CARDAMU-CNSS:

```env
RABBITMQ_HOST=...
RABBITMQ_PORT=5672
RABBITMQ_VHOST=refamu
RABBITMQ_USER=...
RABBITMQ_PASSWORD=...
PATIENT_INGEST_EXCHANGE=refamu.patient.ingest
```

La différence principale entre les deux sources est le régime:

| Source | `source_instance` conseillé | `regime` | `is_tns` |
|--------|-----------------------------|----------|----------|
| CARDAMU-TNS | `cardamu-tns-01` | `tns` | `true` |
| CARDAMU-CNSS | `cardamu-cnss-01` | `cnss` | `false` |

## Migration et déploiement

Après les changements de champs côté Proxy, appliquer la migration:

```bash
cd /Users/siliconminds/dev/proxy-prestaplus
flask db upgrade
```

Après les changements côté Odoo CARDAMU-TNS, upgrader les modules concernés pour créer les nouveaux champs dans PostgreSQL Odoo.

## Résumé opérationnel

CARDAMU-TNS et CARDAMU-CNSS doivent tous les deux notifier Proxy, pas directement le Bridge. Proxy devient la source consolidée des patients pour le Bridge métier et External. Cette architecture garantit que les filtres d'instance, les logs, les ACK, la base patient REFAMU et la redistribution bridge passent par un seul point contrôlé.
