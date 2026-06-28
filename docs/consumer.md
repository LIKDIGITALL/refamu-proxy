# Consumer Service

## Overview

Le **Consumer** est un service qui tourne en arrière-plan et synchronise les référentiels depuis PrestaPlus (CARDAMU) vers REFAMU Server.

## Fonctionnement

```python
def run_consumer():
    while True:  # Boucle infinie
        # 1. Sync référentiels depuis PrestaPlus
        for module in ["actes", "medicaments", "pathologies"]:
            process_batch(module)

        # 2. Sync prestataires
        process_prestataires()

        # 3. Sync prescripteurs
        process_prescripteurs()

        # 4. Sync patients (RabbitMQ)
        process_patients()

        # 5. Sync ICD (1x/jour)
        process_icd()

        # 6. Sync ALD (1x/jour)
        process_ald()

        # 7. Sync patients via DB directe (1x/jour)
        process_patient_cardamu_sync()

        time.sleep(interval)
```

## Configuration

| Variable | Description | Défaut |
|----------|-------------|---------|
| `CONSUMER_INTERVAL_SECONDS` | Interval entre les cycles | 300 (5 min) |
| `CONSUMER_BATCH_SIZE` | Taille des lots | 500 |
| `ICD_SYNC_INTERVAL_HOURS` | Interval sync ICD/ALD | 24 (1 jour) |

## Modules Synchronisés

### Actes Médicaux (`actes`)

- Source: PrestaPlus API `/api/prestaplus/actes`
- Destination: Table `acte_medicals`
- Publication: RabbitMQ `refamu.bulk.acte.export`

### Produits Pharmaceutiques (`medicaments`)

- Source: PrestaPlus API `/api/prestaplus/produits`
- Destination: Table `produit_pharmaceutiques`
- Publication: RabbitMQ `refamu.bulk.produit.export`

### Prestataires

- Source: PrestaPlus API
- Destination: Table `prestataires`
- Publication: RabbitMQ `refamu.bulk.prestataire.export`

### Prescripteurs

- Source: PrestaPlus API
- Destination: Table `prescripteurs`
- Publication: RabbitMQ `refamu.bulk.prescripteur.export`

### Patients

- Source: RabbitMQ (patient_ingest)
- Destination: Table `patients`
- Publication: RabbitMQ `refamu.bulk.patient.export`

### Diseases (ICD-10/ICD-11)

- Source: Import externe (ICD-10 JSON, WHO ICD-11 API)
- Destination: Table `diseases`
- Publication: RabbitMQ `refamu.bulk.disease.export`
- Fréquence: 1x/jour

### ALD

- Source: Liste locale (44 pathologies chroniques)
- Destination: Table `ald_refs`
- Publication: RabbitMQ `refamu.bulk.ald.export`
- Fréquence: 1x/jour

## Commandes

```bash
# Lancer le consumer
docker-compose up -d consumer

# Voir les logs
docker-compose logs -f consumer

# Lancer manuellement
python consumer.py
```
