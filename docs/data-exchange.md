# RefAMU — Guide d'échange de données

## Vue d'ensemble

RefAMU est le référentiel central de données médicales. Il peut recevoir des données
depuis plusieurs sources et les fusionner sans écraser les champs existants.

```
┌──────────────┐   ┌──────────────┐   ┌──────────────┐
│   CARDAMU    │   │ SIAMU Odoo   │   │  Autre App   │
│  (patients)  │   │(prestataires)│   │  (actes…)    │
└──────┬───────┘   └──────┬───────┘   └──────┬───────┘
       │                  │                  │
       │  RabbitMQ        │  REST API        │  RabbitMQ
       ▼                  ▼                  ▼
┌─────────────────────────────────────────────────────┐
│                    RefAMU Server                    │
│                                                     │
│  ┌───────────┐  ┌───────────┐  ┌──────────────────┐│
│  │  Patient   │  │ Consumer  │  │   REST API       ││
│  │  Ingest    │  │ (request/ │  │  /api/v2/db/*    ││
│  │  Consumer  │  │  reply)   │  │  /api/v2/admin/* ││
│  └───────────┘  └───────────┘  └──────────────────┘│
│                       │                             │
│                       ▼                             │
│              ┌─────────────────┐                    │
│              │   PostgreSQL    │                    │
│              │  (prestaplus)   │                    │
│              └─────────────────┘                    │
└─────────────────────────────────────────────────────┘
```

## Canaux de réception

| Canal | Exchange | Usage |
|-------|----------|-------|
| Patient Ingest | `refamu.patient.ingest` | Réception patients (CARDAMU → RefAMU) |
| Request/Reply  | `refamu.request`        | Lecture seule (get/list/export) |
| REST API       | HTTP `:5001`            | CRUD complet (lecture + écriture) |
| Bridge (sortie)| `siamu.bridge`          | Notifications de changements (RefAMU → Odoo) |

## Connexion RabbitMQ

```
Host:     rabbitmq (ou IP du serveur RabbitMQ)
Port:     5672
VHost:    refamu
```

---

## 1. Patient — `refamu.patient.ingest`

### Exchange & Routing Keys

| Exchange | Type | Routing Key | Action |
|----------|------|-------------|--------|
| `refamu.patient.ingest` | topic | `patient.sync.upsert` | Créer ou mettre à jour un patient |
| `refamu.patient.ingest` | topic | `patient.sync.delete` | Désactiver un patient (soft delete) |
| `refamu.patient.ingest` | topic | `patient.sync.compliance` | Mettre à jour la conformité |
| `refamu.patient.ingest` | topic | `patient.bulk.import` | Import en masse (max 5000) |

### Format du message

```json
{
  "message_id": "550e8400-e29b-41d4-a716-446655440000",
  "source_instance": "cardamu-tns",
  "payload": {
    // ... champs patient (voir ci-dessous)
  }
}
```

### Champs Patient

| Champ | Type | Max | Obligatoire | Description |
|-------|------|-----|:-----------:|-------------|
| **`amu_number`** | string | 20 | **OUI** | Numéro AMU (clé unique) |
| `first_name` | string | 200 | | Prénom |
| `last_name` | string | 200 | | Nom |
| `full_name` | string | 500 | | Nom complet |
| `birth_date` | string | — | | Date de naissance (ISO: `YYYY-MM-DD`) |
| `birth_place` | string | 200 | | Lieu de naissance |
| `sex` | string | 1 | | Sexe (`M` / `F`) |
| `phone` | string | 50 | | Téléphone |
| `email` | string | 200 | | Email |
| `address` | text | — | | Adresse |
| `region` | string | 100 | | Région |
| `prefecture` | string | 100 | | Préfecture |
| `commune` | string | 100 | | Commune |
| `ville` | string | 100 | | Ville |
| `quartier` | string | 150 | | Quartier |
| `citizenship` | string | 100 | | Nationalité (défaut: `TOGO`) |
| **Régime / Classification** |||||
| `regime` | string | 20 | | Code régime (`cnss`, `tns`, etc.) |
| `is_tns` | boolean | — | | Travailleur non salarié |
| `branch` | string | 100 | | Branche |
| `branch_code` | string | 50 | | Code branche |
| `profile` | string | 100 | | Profil |
| `profile_code` | string | 50 | | Code profil |
| `amu_profile` | string | 100 | | Profil AMU |
| `member_type` | string | 50 | | Type de membre |
| **Carte / Assurance** |||||
| `card_number` | string | 50 | | Numéro de carte |
| `card_type` | string | 5 | | Type de carte |
| `insurance_number` | string | 50 | | Numéro d'assurance |
| `employer_number` | string | 50 | | Numéro employeur |
| `employer_name` | string | 300 | | Nom employeur |
| **Assuré principal** |||||
| `main_insured_name` | string | 300 | | Nom de l'assuré principal |
| `main_insured_card_number` | string | 50 | | N° carte assuré principal |
| **Famille** |||||
| `family_id` | integer | — | | ID famille |
| `relation` | string | 50 | | Relation (conjoint, enfant…) |
| `relation_code` | string | 20 | | Code relation |
| **Statut** |||||
| `active` | boolean | — | | Actif (défaut: `true`) |
| `is_deceased` | boolean | — | | Décédé |
| `is_compliant` | boolean | — | | Conforme |
| `state` | string | 50 | | État |
| `state_code` | string | 20 | | Code état |
| `eligibility_state` | string | 50 | | État d'éligibilité TNS |
| `eligibility_block_reason` | text | — | | Motif de blocage d'éligibilité |
| `eligibility_reason` | text | — | | Détail d'éligibilité |
| `eligibility_checked_at` | datetime | — | | Date du dernier contrôle d'éligibilité |
| `deactivation_reason` | text | — | | Motif de désactivation |
| `subscription_status` | string | 50 | | Statut de cotisation TNS |
| `subscription_end_date` | date | — | | Date de fin de droits TNS |
| `supplementary_status` | string | 50 | | Statut complémentaire TNS |
| `main_insured_subscription_status` | string | 50 | | Statut cotisation assuré principal |
| `main_insured_subscription_end_date` | date | — | | Fin de droits assuré principal |
| `main_insured_supplementary_status` | string | 50 | | Statut complémentaire assuré principal |
| **Médical** |||||
| `blood_type` | string | 5 | | Groupe sanguin |
| `medical_history` | text | — | | Antécédents médicaux |
| `extra_info` | object | — | | Données additionnelles (JSON libre) |

### Exemple — Upsert patient

```json
{
  "message_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "source_instance": "cardamu-cnss",
  "payload": {
    "amu_number": "AMU-2026-001234",
    "first_name": "Kodjo",
    "last_name": "AGBEKO",
    "full_name": "AGBEKO Kodjo",
    "birth_date": "1985-03-15",
    "sex": "M",
    "phone": "+228 90 12 34 56",
    "email": "kodjo.agbeko@email.tg",
    "regime": "cnss",
    "card_number": "CNSS-98765",
    "card_type": "AMU",
    "insurance_number": "INS-2026-5678",
    "employer_number": "EMP-001",
    "employer_name": "Société Exemple SARL",
    "active": true,
    "is_compliant": true
  }
}
```

### Exemple — Mise à jour conformité uniquement

```json
{
  "message_id": "f1e2d3c4-b5a6-7890-abcd-ef9876543210",
  "source_instance": "cardamu-cnss",
  "payload": {
    "amu_number": "AMU-2026-001234",
    "is_compliant": false,
    "state": "suspended",
    "state_code": "SUSP",
    "active": false
  }
}
```
Routing key: `patient.sync.compliance`

### Exemple — Import en masse

```json
{
  "message_id": "bulk-import-2026-03-31",
  "source_instance": "cardamu-tns",
  "payload": {
    "patients": [
      { "amu_number": "AMU-001", "first_name": "Ama", "last_name": "KOFFI", "regime": "tns" },
      { "amu_number": "AMU-002", "first_name": "Kofi", "last_name": "MENSAH", "regime": "tns" }
    ]
  }
}
```
Routing key: `patient.bulk.import` — Maximum 5000 patients par message.

---

## 2. Prestataire (Établissements de soins)

### Via REST API — `PATCH /api/v2/db/prestataires/<code>`

### Via Consumer (request/reply) — `refamu.request`

| Routing Key | Action |
|-------------|--------|
| `refamu.fast.prestataire.get` | Obtenir un prestataire par code |
| `refamu.normal.prestataire.list` | Liste paginée |
| `refamu.bulk.prestataire.export` | Export en masse |

### Champs Prestataire

| Champ | Type | Max | Obligatoire | Description |
|-------|------|-----|:-----------:|-------------|
| **`code`** | string | 50 | **OUI** | Code unique du prestataire |
| `reference` | string | 50 | | Référence externe |
| **`nom`** | string | 500 | **OUI** | Nom de l'établissement |
| `type_prestataire` | string | 200 | | Type (Clinique, Hôpital, Pharmacie…) |
| `secteur` | string | 100 | | Secteur (Public, Privé…) |
| `niveau_soins` | string | 200 | | Niveau de soins |
| `region` | string | 200 | | Région |
| `district_sanitaire` | string | 200 | | District sanitaire |
| `statut` | string | 100 | | Statut (Conventionné, Suspendu…) |
| `actif` | boolean | — | | Actif (défaut: `true`) |
| `can_do_polyvalent_rea` | boolean | — | | Peut faire réa polyvalente |
| **Contact** |||||
| `telephone` | string | 100 | | Téléphone |
| `email` | string | 200 | | Email |
| `adresse` | text | — | | Adresse physique |
| **Employeur / Banque** |||||
| `numero_employeur` | string | 100 | | Numéro employeur |
| `banque` | string | 200 | | Nom de la banque |
| `numero_compte` | string | 100 | | Numéro de compte |
| `agence_code` | string | 50 | | Code agence |
| `agence_nom` | string | 200 | | Nom de l'agence |

### Exemple — Mise à jour contacts prestataire

```json
{
  "code": "PREST-LOME-001",
  "telephone": "+228 22 21 34 56",
  "email": "contact@clinique-lome.tg",
  "adresse": "123 Boulevard du 13 Janvier, Lomé",
  "banque": "Ecobank Togo",
  "numero_compte": "TG53 0001 2345 6789"
}
```

> Seuls les champs fournis et **non-vides** sont mis à jour.
> Les champs absents ou `null`/`""` sont ignorés — la donnée existante est préservée.

---

## 3. Acte Médical

### Via Consumer (request/reply) — `refamu.request`

| Routing Key | Action |
|-------------|--------|
| `refamu.fast.acte.get` | Obtenir un acte par code |
| `refamu.fast.acte.chapitres` | Lister les chapitres distincts |
| `refamu.fast.acte.statuts` | Lister les statuts distincts |
| `refamu.normal.acte.list` | Liste paginée |
| `refamu.bulk.acte.export` | Export en masse |

### Champs Acte

| Champ | Type | Max | Obligatoire | Description |
|-------|------|-----|:-----------:|-------------|
| **`code`** | string | 20 | **OUI** | Code unique de l'acte |
| `libelle` | string | 500 | | Libellé de l'acte |
| `statut` | string | 50 | | Statut |
| `article` | string | 100 | | Article de référence |
| `chapitre` | string | 200 | | Chapitre de classification |
| `titre` | string | 500 | | Titre de la section |
| `tarifs` | array | — | | Liste des tarifs (voir format tarif) |

### Exemple

```json
{
  "code": "C001",
  "libelle": "Consultation médicale générale",
  "statut": "Actif",
  "chapitre": "Consultations",
  "tarifs": [
    {
      "type_prestataire": "Clinique",
      "base_remboursement": 3000,
      "taux_remboursement": "80%",
      "part_inam": 2400,
      "part_assure": 600
    },
    {
      "type_prestataire": "Hôpital Public",
      "base_remboursement": 2500,
      "taux_remboursement": "80%",
      "part_inam": 2000,
      "part_assure": 500
    }
  ]
}
```

---

## 4. Produit Pharmaceutique

### Via Consumer (request/reply) — `refamu.request`

| Routing Key | Action |
|-------------|--------|
| `refamu.fast.produit.get` | Obtenir un produit par code |
| `refamu.fast.produit.types` | Lister les types distincts |
| `refamu.fast.produit.formes` | Lister les formes distinctes |
| `refamu.fast.produit.statuts` | Lister les statuts distincts |
| `refamu.fast.produit.groupes` | Lister les groupes thérapeutiques |
| `refamu.normal.produit.list` | Liste paginée |
| `refamu.bulk.produit.export` | Export en masse |

### Champs Produit

| Champ | Type | Max | Obligatoire | Description |
|-------|------|-----|:-----------:|-------------|
| **`code`** | string | 20 | **OUI** | Code unique du produit |
| `nom_commercial` | string | 300 | | Nom commercial |
| `dci` | string | 300 | | Dénomination Commune Internationale |
| `forme` | string | 200 | | Forme galénique (Comprimé, Sirop…) |
| `type_medicament` | string | 100 | | Type (Générique, Spécialité) |
| `dosage` | string | 100 | | Dosage |
| `groupe_therapeutique` | string | 200 | | Groupe thérapeutique |
| `type_emballage` | string | 100 | | Type d'emballage |
| `quantite` | string | 50 | | Quantité par emballage |
| `statut` | string | 50 | | Statut |
| `tarifs` | array | — | | Liste des tarifs |

### Exemple

```json
{
  "code": "MED-PARA-500",
  "nom_commercial": "Paracétamol 500mg",
  "dci": "Paracétamol",
  "forme": "Comprimé",
  "type_medicament": "Générique",
  "dosage": "500mg",
  "groupe_therapeutique": "Antalgiques",
  "quantite": "20",
  "tarifs": [
    {
      "base_remboursement": 750,
      "taux_remboursement": "70%",
      "part_inam": 525,
      "part_assure": 225
    }
  ]
}
```

---

## 5. Prescripteur

### Via Consumer (request/reply) — `refamu.request`

| Routing Key | Action |
|-------------|--------|
| `refamu.fast.prescripteur.get` | Obtenir un prescripteur par code |
| `refamu.fast.prescripteur.specialites` | Lister les spécialités distinctes |
| `refamu.fast.prescripteur.corps` | Lister les corps distincts |
| `refamu.normal.prescripteur.list` | Liste paginée |
| `refamu.bulk.prescripteur.export` | Export en masse |

### Champs Prescripteur

| Champ | Type | Obligatoire | Description |
|-------|------|:-----------:|-------------|
| **`code`** | string | **OUI** | Code unique du prescripteur |
| **`nom`** | string | **OUI** | Nom |
| `prenom` | string | | Prénom |
| `specialite` | string | | Spécialité médicale |
| `corps` | string | | Corps médical |
| `telephone` | string | | Téléphone principal |
| `telephone2` | string | | Téléphone secondaire |
| `email` | string | | Email |
| `adresse` | string | | Adresse |
| `fax` | string | | Fax |
| `num_carte_identite` | string | | Numéro de carte d'identité |
| `statut` | integer | | Statut (0 = inactif) |

### Exemple

```json
{
  "code": "DR-2026-001",
  "nom": "AMEGAH",
  "prenom": "Koffi",
  "specialite": "Médecine Générale",
  "corps": "Médecin",
  "telephone": "+228 90 45 67 89",
  "email": "dr.amegah@hopital.tg"
}
```

---

## 6. Pathologie (Disease / ICD)

### Via Consumer (request/reply) — `refamu.request`

| Routing Key | Action |
|-------------|--------|
| `refamu.fast.disease.get` | Obtenir une pathologie par code |
| `refamu.normal.disease.list` | Liste paginée |
| `refamu.bulk.disease.export` | Export en masse |

### Champs Disease

| Champ | Type | Max | Obligatoire | Description |
|-------|------|-----|:-----------:|-------------|
| **`code`** | string | 20 | **OUI** | Code ICD (ex: `E10`, `I10`) |
| `name` | string | 500 | | Nom de la pathologie |
| `description` | text | — | | Description |
| `icd_version` | string | 10 | | Version ICD (défaut: `icd10`) |
| `icd_year` | integer | — | | Année ICD |
| `symptoms` | text | — | | Symptômes |
| `treatment` | text | — | | Traitement |
| `prevention` | text | — | | Prévention |
| `complications` | text | — | | Complications |
| `active` | boolean | — | | Actif (défaut: `true`) |
| `is_longterm` | boolean | — | | Maladie de longue durée |

---

## 7. ALD (Affections de Longue Durée)

### Via Consumer (request/reply) — `refamu.request`

| Routing Key | Action |
|-------------|--------|
| `refamu.fast.ald.get` | Obtenir une ALD par code |
| `refamu.normal.ald.list` | Liste paginée |
| `refamu.bulk.ald.export` | Export en masse |

### Champs ALD

| Champ | Type | Max | Obligatoire | Description |
|-------|------|-----|:-----------:|-------------|
| **`code`** | string | 20 | **OUI** | Code ALD (ex: `ALD001`) |
| **`name`** | string | 500 | **OUI** | Libellé de l'ALD |
| `active` | boolean | — | | Actif (défaut: `true`) |
| `is_longterm` | boolean | — | | Longue durée (défaut: `true`) |
| `disease_code` | string | 20 | | Code ICD de la pathologie liée |

---

## 8. Tarif (Prix — SCD Type 2)

Les tarifs suivent un historique **SCD Type 2** : quand un prix change, l'ancien
enregistrement est fermé (`date_fin = aujourd'hui`) et un nouveau est créé.

### Champs Tarif

| Champ | Type | Description |
|-------|------|-------------|
| `type_prestataire` | string | Type de prestataire (null pour médicaments) |
| `base_remboursement` | decimal | Montant de base |
| `taux_remboursement` | string | Taux en % (ex: `"80%"`) |
| `part_inam` | decimal | Part prise en charge |
| `part_assure` | decimal | Part restante à l'assuré |

---

## Format des requêtes RabbitMQ (Request/Reply)

### Enveloppe de requête

Pour **lire** des données via `refamu.request` :

```json
{
  "request_id": "uuid-unique",
  "reply_exchange": "votre.exchange.de.reponse",
  "params": {
    "code": "PREST-001"
  }
}
```

| Champ | Obligatoire | Description |
|-------|:-----------:|-------------|
| `request_id` | **OUI** | UUID unique pour tracer la requête |
| `reply_exchange` | **OUI** | Exchange où RefAMU enverra la réponse |
| `params` | **OUI** | Paramètres de la requête |

### Paramètres courants pour `list`

```json
{
  "request_id": "uuid",
  "reply_exchange": "siamu.bridge",
  "params": {
    "page": 1,
    "page_size": 20,
    "search": "texte libre"
  }
}
```

### Paramètres courants pour `get`

```json
{
  "request_id": "uuid",
  "reply_exchange": "siamu.bridge",
  "params": {
    "code": "PREST-001"
  }
}
```

### Paramètres courants pour `export`

```json
{
  "request_id": "uuid",
  "reply_exchange": "siamu.bridge",
  "params": {
    "page": 1,
    "page_size": 1000
  }
}
```
`page_size` max: 5000

### Enveloppe de réponse

```json
{
  "request_id": "uuid-original",
  "status": "success",
  "routing_key": "refamu.fast.prestataire.get",
  "data": { ... },
  "timestamp": "2026-03-31T10:30:00+00:00",
  "source": "refamu"
}
```

En cas d'erreur :

```json
{
  "request_id": "uuid-original",
  "status": "error",
  "routing_key": "refamu.fast.prestataire.get",
  "error": "Not found",
  "error_code": "NOT_FOUND",
  "timestamp": "2026-03-31T10:30:00+00:00",
  "source": "refamu"
}
```

Codes d'erreur : `INVALID_REQUEST`, `UNKNOWN_ROUTE`, `NO_HANDLER`, `NOT_FOUND`, `INTERNAL_ERROR`

---

## Inscription automatique comme subscriber

Lorsqu'un client envoie une requête (get/list/export) via `refamu.request`, il est
**automatiquement enregistré comme subscriber** pour recevoir les notifications de
changements sur toutes les entités.

Les notifications sont envoyées sur le `reply_exchange` du client via l'exchange
`siamu.bridge` avec un routing key `refdata.{entity}.synced`.

---

## Règle de merge (multi-sources)

> **Principe fondamental** : seuls les champs fournis et **non-vides** écrasent
> la valeur existante. Un champ absent, `null` ou `""` est ignoré.

Cela permet d'alimenter RefAMU depuis plusieurs sources :

| Source | Ce qu'elle alimente |
|--------|---------------------|
| PrestaPlus INAM (crawler) | Actes, produits, tarifs, prestataires (base) |
| CARDAMU (patient ingest) | Patients, conformité |
| SIAMU Odoo (bridge) | Contacts prestataires, prescripteurs |
| Admin API | Tout champ, corrections manuelles |

Chaque source ne met à jour que les champs qu'elle fournit.

---

## Récapitulatif des Routing Keys

### Lecture — Exchange `refamu.request`

| Routing Key | Entité | Action |
|-------------|--------|--------|
| `refamu.fast.acte.get` | Acte | Obtenir par code |
| `refamu.fast.acte.chapitres` | Acte | Chapitres distincts |
| `refamu.fast.acte.statuts` | Acte | Statuts distincts |
| `refamu.normal.acte.list` | Acte | Liste paginée |
| `refamu.bulk.acte.export` | Acte | Export masse |
| `refamu.fast.produit.get` | Produit | Obtenir par code |
| `refamu.fast.produit.types` | Produit | Types distincts |
| `refamu.fast.produit.formes` | Produit | Formes distinctes |
| `refamu.fast.produit.statuts` | Produit | Statuts distincts |
| `refamu.fast.produit.groupes` | Produit | Groupes thérapeutiques |
| `refamu.normal.produit.list` | Produit | Liste paginée |
| `refamu.bulk.produit.export` | Produit | Export masse |
| `refamu.fast.prestataire.get` | Prestataire | Obtenir par code |
| `refamu.fast.prestataire.regions` | Prestataire | Régions distinctes |
| `refamu.fast.prestataire.types` | Prestataire | Types distincts |
| `refamu.fast.prestataire.statuts` | Prestataire | Statuts distincts |
| `refamu.normal.prestataire.list` | Prestataire | Liste paginée |
| `refamu.bulk.prestataire.export` | Prestataire | Export masse |
| `refamu.fast.prescripteur.get` | Prescripteur | Obtenir par code |
| `refamu.fast.prescripteur.specialites` | Prescripteur | Spécialités |
| `refamu.fast.prescripteur.corps` | Prescripteur | Corps distincts |
| `refamu.normal.prescripteur.list` | Prescripteur | Liste paginée |
| `refamu.bulk.prescripteur.export` | Prescripteur | Export masse |
| `refamu.fast.patient.get` | Patient | Obtenir par code |
| `refamu.fast.patient.regimes` | Patient | Régimes distincts |
| `refamu.fast.patient.card-types` | Patient | Types de carte |
| `refamu.normal.patient.list` | Patient | Liste paginée |
| `refamu.normal.patient.search` | Patient | Recherche |
| `refamu.bulk.patient.export` | Patient | Export masse |
| `refamu.fast.disease.get` | Pathologie | Obtenir par code |
| `refamu.normal.disease.list` | Pathologie | Liste paginée |
| `refamu.bulk.disease.export` | Pathologie | Export masse |
| `refamu.fast.ald.get` | ALD | Obtenir par code |
| `refamu.normal.ald.list` | ALD | Liste paginée |
| `refamu.bulk.ald.export` | ALD | Export masse |
| `refamu.normal.search` | Global | Recherche cross-entités |
| `refamu.normal.stats` | Stats | Statistiques globales |
| `refamu.normal.tarif.history` | Tarif | Historique prix |
| `refamu.normal.simulation.sejour` | Séjour | Simulation tarif |

### Écriture — Exchange `refamu.patient.ingest`

| Routing Key | Action |
|-------------|--------|
| `patient.sync.upsert` | Créer/mettre à jour un patient |
| `patient.sync.delete` | Désactiver un patient |
| `patient.sync.compliance` | Mettre à jour conformité |
| `patient.bulk.import` | Import en masse |

### Notifications sortantes — Exchange `siamu.bridge`

| Routing Key | Déclencheur |
|-------------|-------------|
| `refdata.disease.synced` | Nouvelles pathologies importées |
| `refdata.ald.synced` | Nouvelles ALD importées |
| `refdata.patient.synced` | Patient créé/modifié |
