# PrestaPlus INAM Proxy v3 — Documentation Technique

## Table des matières

1. [Vue d'ensemble](#vue-densemble)
2. [Architecture](#architecture)
3. [Installation & Déploiement](#installation--déploiement)
4. [Configuration](#configuration)
5. [Base de données](#base-de-données)
6. [Authentification JWT](#authentification-jwt)
7. [API v1 — Proxy temps réel](#api-v1--proxy-temps-réel)
8. [API v2 — Données en base (DB API)](#api-v2--données-en-base-db-api)
9. [Consumer (Crawler)](#consumer-crawler)
10. [Import des séjours hospitaliers](#import-des-séjours-hospitaliers)
11. [Application Web (Next.js)](#application-web-nextjs)
12. [Étendre le système : Ajouter un nouveau consumer/module](#étendre-le-système--ajouter-un-nouveau-consumermodule)
13. [Intégration avec Odoo (siamu_refamu)](#intégration-avec-odoo-siamu_refamu)

---

## Vue d'ensemble

**proxy-prestaplus** est un middleware qui :

1. **Proxifie** les requêtes vers `prestaplus.inam.tg` (site INAM du Togo) et retourne du JSON structuré au lieu du HTML brut
2. **Crawle** automatiquement les données (actes médicaux, médicaments, prestataires) et les stocke en PostgreSQL avec historique des tarifs (SCD Type 2)
3. **Expose** les données stockées via une API REST v2 rapide et paginée
4. **Importe** les séjours hospitaliers depuis un fichier Excel
5. **Simule** le coût d'un séjour hospitalier avec calcul par tranches jour/jour

### Sources de données

| Source | Type | Données |
|--------|------|---------|
| `prestaplus.inam.tg` | Scraping HTML | Actes médicaux, Médicaments, Pathologies, Bénéficiaires |
| `www.inam.tg` | Scraping HTML | Prestataires conventionnés (modals Bootstrap) |
| Fichier Excel | Import direct | Séjours hospitaliers (tarifs par tranche de jours) |

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    docker-compose.yml                        │
│                                                             │
│  ┌──────────────┐   ┌──────────────────┐   ┌────────────┐  │
│  │  PostgreSQL   │◄──│  prestaplus-proxy │   │ Next.js    │  │
│  │  (port 5432)  │   │  (port 5001)     │──►│ (port 3200)│  │
│  │               │◄──│  Flask + Gunicorn│   │            │  │
│  │  • users      │   │                  │   └────────────┘  │
│  │  • actes      │   │  API v1 (proxy)  │                   │
│  │  • produits   │   │  API v2 (DB)     │                   │
│  │  • tarifs     │   │  Auth JWT        │                   │
│  │  • sejours    │   └──────────────────┘                   │
│  │  • prestat.   │                                          │
│  │               │   ┌──────────────────┐                   │
│  │               │◄──│ prestaplus-      │                   │
│  │               │   │ consumer         │──► prestaplus     │
│  │               │   │ (crawler)        │    .inam.tg       │
│  │               │   │                  │──► www.inam.tg    │
│  └──────────────┘   └──────────────────┘                   │
└─────────────────────────────────────────────────────────────┘
```

### Fichiers du projet

```
proxy-prestaplus/
├── app.py              # Application Flask principale + proxy v1
├── auth.py             # Blueprint authentification JWT
├── config.py           # Configuration centralisée
├── consumer.py         # Crawler background (actes, médicaments, prestataires)
├── db_api.py           # Blueprint API v2 (données en base)
├── extensions.py       # Extensions Flask (SQLAlchemy, Migrate, JWT)
├── models.py           # Modèles SQLAlchemy (8 tables)
├── import_sejours.py   # Script import Excel → séjours hospitaliers
├── entrypoint.sh       # Point d'entrée Docker (migrations + import)
├── Dockerfile          # Image Docker Python 3.12
├── docker-compose.yml  # Stack complète (4 services)
├── requirements.txt    # Dépendances Python
├── .env.example        # Variables d'environnement
├── data/               # Fichiers Excel (séjours hospitaliers)
├── migrations/         # Alembic (Flask-Migrate)
│   └── versions/
│       ├── d8a7bd9753fe_initial_schema.py
│       ├── 65e86634455d_add_sejours.py
│       └── 2891ec71d911_add_prestataires.py
└── web/                # Application Next.js (frontend)
```

---

## Installation & Déploiement

### Avec Docker (recommandé)

```bash
# Cloner le projet
git clone <repo> && cd proxy-prestaplus

# Copier et configurer l'environnement
cp .env.example .env
# Éditer .env : changer JWT_SECRET_KEY, CORS_ORIGINS, etc.

# Lancer la stack
docker-compose up -d

# Créer le premier utilisateur API
docker exec prestaplus-proxy flask create-user admin 'mot-de-passe-securise'
```

Les 4 services démarrent automatiquement :
- **postgres** : Base de données PostgreSQL 16
- **prestaplus-proxy** : API Flask sur le port 5001
- **prestaplus-consumer** : Crawler background
- **prestaplus-web** : Interface Next.js sur le port 3200

### Séquence de démarrage

1. PostgreSQL démarre et attend le healthcheck
2. `entrypoint.sh` s'exécute :
   - `flask db upgrade` — applique les migrations Alembic
   - `python import_sejours.py` — importe les séjours depuis Excel (si le fichier existe)
3. Gunicorn démarre avec 4 workers
4. Le consumer démarre sa boucle de crawl

### Sans Docker (développement)

```bash
# Prérequis : Python 3.12+, PostgreSQL

pip install -r requirements.txt

# Créer la base
createdb prestaplus

# Migrations
export FLASK_APP=app.py
export DATABASE_URL=postgresql://user:pass@localhost:5432/prestaplus
flask db upgrade

# Import séjours
python import_sejours.py

# Créer un utilisateur
flask create-user admin password123

# Lancer l'API
python app.py

# Lancer le consumer (autre terminal)
python consumer.py
```

---

## Configuration

Toutes les variables sont dans `config.py` et configurables par environnement :

| Variable | Défaut | Description |
|----------|--------|-------------|
| `PRESTAPLUS_BASE_URL` | `https://prestaplus.inam.tg` | URL cible du site PrestaPlus |
| `INAM_PRESTATAIRES_URL` | `https://www.inam.tg/liste-prestataires-conventionnes/` | URL page prestataires INAM |
| `INAM_PRESTATAIRES_TIMEOUT` | `60` | Timeout (s) pour scraping prestataires |
| `DATABASE_URL` | `postgresql://prestaplus:prestaplus@localhost:5432/prestaplus` | URI PostgreSQL |
| `JWT_SECRET_KEY` | `change-me-in-production` | Clé secrète JWT |
| `JWT_ACCESS_TOKEN_EXPIRES` | `3600` | Durée access token (secondes) |
| `JWT_REFRESH_TOKEN_EXPIRES` | `2592000` | Durée refresh token (30 jours) |
| `CACHE_ENABLED` | `true` | Activer le cache en mémoire |
| `CACHE_TTL_SECONDS` | `300` | TTL du cache (5 minutes) |
| `RATE_LIMIT_MAX_REQUESTS` | `60` | Requêtes max par IP par fenêtre |
| `RATE_LIMIT_WINDOW_SECONDS` | `60` | Fenêtre du rate limiter (secondes) |
| `REQUEST_TIMEOUT` | `15` | Timeout HTTP vers PrestaPlus (s) |
| `CORS_ORIGINS` | `*` | Origines CORS autorisées |
| `LOG_LEVEL` | `INFO` | Niveau de log (DEBUG, INFO, WARNING, ERROR) |
| `PORT` | `5001` | Port d'écoute Flask |
| `CONSUMER_INTERVAL_SECONDS` | `300` | Intervalle entre les passes du consumer (s) |
| `CONSUMER_BATCH_SIZE` | `10` | Nombre d'items par batch (consumer) |

### Modules PrestaPlus configurés

Chaque module définit ses URLs, paramètres de formulaire et mapping de colonnes :

```python
MODULES = {
    "actes": {
        "liste": ".../acteSanteAction.php?action=liste",
        "details": ".../acteSanteAction.php?action=details",
        "label": "Actes de Santé",
        "form_params": {"code": "code"},
    },
    "medicaments": {
        "liste": ".../medicamentAction.php?action=liste",
        "details": ".../medicamentAction.php?action=details",
        "substitutions": ".../medicamentAction.php?action=listSubstitute",
        "label": "Médicaments",
        "form_params": {
            "type_medicament": "typeMedicament",
            "code": "code",
            "groupe_therapeutique": "groupeTherapeutique",
            "dci": "dci",
            "nom_commercial": "nomCommercial",
        },
        "type_values": ["CAMEG", "DISPOSITIFS MEDICAUX", "GENERIQUE", ...],
    },
    "pathologies": { ... },
    "beneficiaires": { ... },
}
```

---

## Base de données

### Schéma des tables

PostgreSQL 16 avec 8 tables, gérées par Flask-Migrate (Alembic).

#### `users` — Utilisateurs API

| Colonne | Type | Description |
|---------|------|-------------|
| `id` | INTEGER PK | Identifiant |
| `username` | VARCHAR(80) UNIQUE | Nom d'utilisateur |
| `password_hash` | VARCHAR(256) | Hash bcrypt du mot de passe |
| `is_active` | BOOLEAN | Compte actif |
| `created_at` | DATETIME | Date de création |

#### `search_logs` — Journal des recherches

| Colonne | Type | Description |
|---------|------|-------------|
| `id` | INTEGER PK | Identifiant |
| `user_id` | INTEGER FK(users) | Utilisateur (nullable) |
| `module` | VARCHAR(50) | Module recherché |
| `search_params` | JSON | Paramètres de recherche |
| `result_count` | INTEGER | Nombre de résultats |
| `cached` | BOOLEAN | Résultat du cache |
| `ip_address` | VARCHAR(45) | Adresse IP |
| `searched_at` | DATETIME | Date de la recherche |

#### `actes_medicaux` — Actes médicaux

| Colonne | Type | Description |
|---------|------|-------------|
| `id` | INTEGER PK | Identifiant |
| `code` | VARCHAR(20) UNIQUE | Code de l'acte (ex: `A001`) |
| `libelle` | VARCHAR(500) | Libellé de l'acte |
| `statut` | VARCHAR(50) | Statut (Actif, Inactif, etc.) |
| `article` | VARCHAR(100) | Article de référence |
| `chapitre` | VARCHAR(200) | Chapitre (regroupement) |
| `titre` | VARCHAR(500) | Titre du chapitre |
| `extra_info` | JSON | Données supplémentaires brutes |
| `first_seen_at` | DATETIME | Première observation |
| `last_seen_at` | DATETIME | Dernière observation |

#### `produits_pharmaceutiques` — Médicaments

| Colonne | Type | Description |
|---------|------|-------------|
| `id` | INTEGER PK | Identifiant |
| `code` | VARCHAR(20) UNIQUE | Code du produit |
| `nom_commercial` | VARCHAR(300) | Nom commercial |
| `dci` | VARCHAR(300) | Dénomination Commune Internationale |
| `forme` | VARCHAR(200) | Forme pharmaceutique |
| `type_medicament` | VARCHAR(100) | Type (GENERIQUE, SPECIALITE, CAMEG, etc.) |
| `dosage` | VARCHAR(100) | Dosage |
| `groupe_therapeutique` | VARCHAR(200) | Groupe thérapeutique |
| `type_emballage` | VARCHAR(100) | Type d'emballage |
| `quantite` | VARCHAR(50) | Quantité |
| `statut` | VARCHAR(50) | Statut |
| `extra_info` | JSON | Données brutes |
| `first_seen_at` | DATETIME | Première observation |
| `last_seen_at` | DATETIME | Dernière observation |

#### `tarifs` — Tarifs avec historique (SCD Type 2)

| Colonne | Type | Description |
|---------|------|-------------|
| `id` | INTEGER PK | Identifiant |
| `entity_type` | VARCHAR(20) | `"acte"` ou `"medicament"` |
| `entity_code` | VARCHAR(20) INDEX | Code de l'entité |
| `type_prestataire` | VARCHAR(100) | Type de prestataire (NULL pour médicaments) |
| `base_remboursement` | NUMERIC | Base de remboursement |
| `taux_remboursement` | VARCHAR(10) | Taux (ex: `"100%"`) |
| `part_inam` | NUMERIC | Part INAM |
| `part_assure` | NUMERIC | Part assuré |
| `date_debut` | DATE | Date de début de validité |
| `date_fin` | DATE NULL | Date de fin (NULL = actif) |
| `created_at` | DATETIME | Date d'insertion |

**Contraintes** :
- `UNIQUE(entity_type, entity_code, type_prestataire, date_debut)` — pas de doublon par date
- `INDEX(entity_type, entity_code, date_fin)` — recherche rapide des tarifs actifs

**Suivi SCD Type 2** : Quand un tarif change, l'ancien enregistrement est clos (`date_fin = today`) et un nouvel enregistrement est créé (`date_debut = today, date_fin = NULL`). Cela permet de conserver l'historique complet des prix.

#### `sejours_hospitaliers` — Tarifs de séjours par tranche

| Colonne | Type | Description |
|---------|------|-------------|
| `id` | INTEGER PK | Identifiant |
| `type_prestataire` | VARCHAR(100) INDEX | Type (CHU, Clinique, etc.) |
| `salle_hospitalisation` | VARCHAR(200) | Type de salle (1ère catégorie, etc.) |
| `libelle_duree_sejour` | VARCHAR(100) | Libellé tranche (ex: `"1 à 10 jours"`) |
| `jour_debut` | INTEGER | Jour de début de la tranche |
| `jour_fin` | INTEGER NULL | Jour de fin (NULL = illimité) |
| `base_remboursement` | NUMERIC | Tarif journalier |
| `taux_prise_en_charge` | NUMERIC | Taux de prise en charge (%) |
| `created_at` | DATETIME | Date d'import |

**Contrainte** : `UNIQUE(type_prestataire, salle_hospitalisation, libelle_duree_sejour)`

#### `prestataires` — Prestataires conventionnés

| Colonne | Type | Description |
|---------|------|-------------|
| `id` | INTEGER PK | Identifiant |
| `code` | VARCHAR(50) UNIQUE | Code prestataire |
| `nom` | VARCHAR(500) | Nom du prestataire |
| `type_prestataire` | VARCHAR(200) | Type (CLINIQUE, CHU, PHARMACIE, etc.) |
| `region` | VARCHAR(200) | Région (Lomé-Commune, Maritime, etc.) |
| `statut` | VARCHAR(100) | Statut (Conventionné, Suspendu, etc.) |
| `telephone` | VARCHAR(100) | Numéro de téléphone |
| `extra_info` | JSON | Données brutes du scraping |
| `first_seen_at` | DATETIME | Première observation |
| `last_seen_at` | DATETIME | Dernière observation |

#### `consumer_state` — État du crawler

| Colonne | Type | Description |
|---------|------|-------------|
| `id` | INTEGER PK | Identifiant |
| `module` | VARCHAR(50) UNIQUE | Module (`"actes"`, `"medicaments"`) |
| `current_prefix` | VARCHAR(5) | Préfixe en cours (A-Z, 0-9) |
| `current_offset` | INTEGER | Offset dans le préfixe courant |
| `last_run_at` | DATETIME | Dernier run |
| `total_processed` | INTEGER | Total items traités |
| `cycle_count` | INTEGER | Nombre de cycles complets |

---

## Authentification JWT

Tous les endpoints (sauf `health`, `modules` et `medicaments/types`) nécessitent un JWT Bearer token.

### Créer un utilisateur

```bash
# Via CLI Flask
flask create-user admin password123

# Via API (nécessite un token existant)
POST /api/v1/auth/register
```

### Endpoints auth

#### `POST /api/v1/auth/login`

Authentifie et retourne un couple access/refresh token.

**Corps (JSON)** :
```json
{
  "username": "admin",
  "password": "password123"
}
```

**Réponse (200)** :
```json
{
  "success": true,
  "message": "Login successful",
  "data": {
    "access_token": "eyJ0eXAiOiJKV1Q...",
    "refresh_token": "eyJ0eXAiOiJKV1Q...",
    "username": "admin"
  }
}
```

#### `POST /api/v1/auth/refresh`

Renouvelle l'access token avec un refresh token.

**Header** : `Authorization: Bearer <refresh_token>`

**Réponse (200)** :
```json
{
  "success": true,
  "message": "Token refreshed",
  "data": {
    "access_token": "eyJ0eXAiOiJKV1Q..."
  }
}
```

#### `POST /api/v1/auth/register`

Crée un nouveau compte API (nécessite un access token valide).

**Header** : `Authorization: Bearer <access_token>`

**Corps (JSON)** :
```json
{
  "username": "nouveau_user",
  "password": "motdepasse8chars"
}
```

**Réponse (201)** :
```json
{
  "success": true,
  "message": "User created",
  "data": {"username": "nouveau_user", "id": 2}
}
```

### Utilisation du token

Tous les endpoints protégés nécessitent le header :

```
Authorization: Bearer <access_token>
```

---

## API v1 — Proxy temps réel

L'API v1 proxifie les requêtes en temps réel vers `prestaplus.inam.tg`, parse le HTML et retourne du JSON. Les résultats sont enrichis avec les tarifs (détails) et mis en cache.

### Format de réponse standard

```json
{
  "success": true,
  "message": "Description",
  "code": 200,
  "timestamp": "2025-02-20T12:00:00.000Z",
  "data": { ... },
  "meta": {
    "total": 42,
    "page": 1,
    "limit": 50,
    "pages": 1,
    "cached": false,
    "module": "actes",
    "source": "prestaplus.inam.tg"
  }
}
```

### Endpoints par module

Pour chaque module (`actes`, `medicaments`, `pathologies`, `beneficiaires`), 3 endpoints sont automatiquement enregistrés :

#### Recherche : `GET /api/v1/{module}`

Recherche dans le module avec les paramètres spécifiques.

| Module | Paramètres | Exemple |
|--------|-----------|---------|
| `actes` | `code` | `/api/v1/actes?code=A001` |
| `medicaments` | `type_medicament`, `code`, `groupe_therapeutique`, `dci`, `nom_commercial` | `/api/v1/medicaments?dci=paracetamol` |
| `pathologies` | `code` | `/api/v1/pathologies?code=M54` |
| `beneficiaires` | `code` | `/api/v1/beneficiaires?code=123456` |

**Paramètres communs** :
- `q` : Recherche générique (1er paramètre)
- `page` : Page (défaut: 1)
- `limit` : Items par page (défaut: 50, max: 200)

**Réponse** : Liste d'items avec tarifs enrichis (via appel détails automatique).

```json
{
  "data": [
    {
      "code": "A001",
      "libelle": "Consultation générale",
      "statut": "Actif",
      "chapitre": "ACTES DE CONSULTATION",
      "detail_id": "A001",
      "tarifs": [
        {
          "type_prestataire": "CHU",
          "base_remboursement": 3000,
          "taux_remboursement": "80%",
          "part_inam": 2400,
          "part_assure": 600
        }
      ]
    }
  ]
}
```

#### Détails : `GET /api/v1/{module}/{item_id}/details`

Retourne les détails d'un item spécifique.

```
GET /api/v1/actes/A001/details
```

**Réponse** :
```json
{
  "data": {
    "id": "A001",
    "info": {
      "code": "A001",
      "libelle": "Consultation générale",
      "statut": "Actif"
    },
    "tarifs": [
      {
        "type_prestataire": "CHU",
        "base_remboursement": 3000,
        "taux_remboursement": "80%",
        "part_inam": 2400,
        "part_assure": 600
      },
      {
        "type_prestataire": "Clinique",
        "base_remboursement": 2500,
        "taux_remboursement": "80%",
        "part_inam": 2000,
        "part_assure": 500
      }
    ]
  }
}
```

#### Bulk : `GET /api/v1/{module}/all`

Récupère tous les items en itérant les préfixes A-Z. Non disponible pour `beneficiaires`.

**Paramètres** :
- `prefixes` : Préfixes à parcourir (défaut: A-Z). Ex: `prefixes=A,B,C`
- `type_medicament` : Filtre type (médicaments uniquement)

### Endpoints spécifiques médicaments

#### `GET /api/v1/medicaments/{med_id}/substitutions`

Liste les médicaments substituables.

**Réponse** :
```json
{
  "data": {
    "medication_id": "MED001",
    "substitutions": [["CODE1", "Nom1", "DCI1", ...], ...],
    "count": 3
  }
}
```

#### `GET /api/v1/medicaments/types` (public)

Liste les types de médicaments disponibles.

**Réponse** :
```json
{
  "data": ["CAMEG", "DISPOSITIFS MEDICAUX", "GENERIQUE", "PRODUITS SANGUINS ET DERIVES", "SPECIALITE"]
}
```

### Prestataires conventionnés

#### `GET /api/v1/prestataires`

Liste les prestataires conventionnés depuis `www.inam.tg`.

**Paramètres** :
- `region` : Filtre par région (partiel, insensible à la casse)
- `type_prestataire` : Filtre par type (partiel)
- `q` : Recherche globale (nom, code, région, type)
- `page`, `limit` : Pagination

**Réponse** :
```json
{
  "data": [
    {
      "code": "PRE001",
      "nom": "CHU Sylvanus Olympio",
      "type_prestataire": "CHU",
      "region": "Lomé-Commune",
      "statut": "Conventionné",
      "telephone": "+228 22 21 25 01"
    }
  ]
}
```

### Recherche cross-module

#### `GET /api/v1/search`

Recherche simultanée dans plusieurs modules.

**Paramètres** :
- `q` (requis) : Terme de recherche
- `modules` : Modules à chercher (défaut: tous). Ex: `modules=actes,medicaments`

**Réponse** :
```json
{
  "data": {
    "actes": {"data": [...], "count": 5, "cached": false},
    "medicaments": {"data": [...], "count": 12, "cached": true}
  },
  "meta": {"total": 17, "modules_searched": ["actes", "medicaments"]}
}
```

### Utilitaires

#### `GET /api/v1/health` (public)

```json
{
  "data": {
    "status": "healthy",
    "version": "3.0",
    "cache_size": 42,
    "target": "https://prestaplus.inam.tg",
    "modules": {"actes": "Actes de Santé", "medicaments": "Médicaments", ...}
  }
}
```

#### `GET /api/v1/modules` (public)

Liste les modules avec leurs endpoints et paramètres.

#### `POST /api/v1/cache/clear`

Vide le cache en mémoire (nécessite authentification).

---

## API v2 — Données en base (DB API)

L'API v2 (`/api/v2/db/`) sert les données stockées par le consumer dans PostgreSQL. Plus rapide que v1 (pas de scraping temps réel), avec pagination, filtres et historique des tarifs.

**Préfixe** : `/api/v2/db`

### Statistiques

#### `GET /api/v2/db/stats`

**Réponse** :
```json
{
  "data": {
    "actes_count": 1250,
    "produits_count": 3400,
    "sejours_count": 96,
    "prestataires_count": 420,
    "tarifs_active": 5200,
    "tarifs_total": 5800,
    "searches_count": 1500,
    "consumer": {
      "actes": {
        "current_prefix": "M",
        "current_offset": 30,
        "total_processed": 8500,
        "cycle_count": 2,
        "last_run_at": "2025-02-20T10:30:00"
      },
      "medicaments": { ... }
    }
  }
}
```

### Actes médicaux

#### `GET /api/v2/db/actes`

Liste paginée des actes stockés en base.

**Paramètres** :
| Paramètre | Type | Description |
|-----------|------|-------------|
| `page` | int | Page (défaut: 1) |
| `page_size` | int | Items par page (défaut: 20, max: 100) |
| `search` | string | Recherche sur code ou libellé |
| `chapitre` | string | Filtre exact par chapitre |
| `statut` | string | Filtre exact par statut |
| `type_prestataire` | string | Filtre: uniquement les actes ayant un tarif actif pour ce type |

**Réponse** :
```json
{
  "data": {
    "items": [
      {
        "id": 1,
        "code": "A001",
        "libelle": "Consultation générale",
        "statut": "Actif",
        "article": "Art. 15",
        "chapitre": "ACTES DE CONSULTATION",
        "titre": "...",
        "extra_info": { ... },
        "first_seen_at": "2025-02-01T00:00:00",
        "last_seen_at": "2025-02-20T10:30:00",
        "tarifs": [
          {
            "id": 101,
            "entity_type": "acte",
            "entity_code": "A001",
            "type_prestataire": "CHU",
            "base_remboursement": 3000.0,
            "taux_remboursement": "80%",
            "part_inam": 2400.0,
            "part_assure": 600.0,
            "date_debut": "2025-02-01",
            "date_fin": null,
            "active": true
          }
        ]
      }
    ],
    "total": 1250,
    "page": 1,
    "page_size": 20,
    "total_pages": 63
  }
}
```

#### `GET /api/v2/db/actes/{code}`

Détails d'un acte par code, avec **tout l'historique des tarifs** (actifs + historiques).

#### `GET /api/v2/db/actes/chapitres`

Liste des chapitres distincts.

#### `GET /api/v2/db/actes/statuts`

Liste des statuts distincts.

### Produits pharmaceutiques

#### `GET /api/v2/db/produits`

**Paramètres** :
| Paramètre | Type | Description |
|-----------|------|-------------|
| `page`, `page_size` | int | Pagination |
| `search` | string | Recherche sur code, nom commercial ou DCI |
| `type_medicament` | string | Filtre par type |
| `forme` | string | Filtre par forme pharmaceutique |
| `statut` | string | Filtre par statut |
| `groupe_therapeutique` | string | Filtre par groupe thérapeutique |

#### `GET /api/v2/db/produits/{code}`

Détails d'un produit avec historique complet des tarifs.

#### `GET /api/v2/db/produits/types`

Liste des types de médicaments distincts.

#### `GET /api/v2/db/produits/formes`

Liste des formes pharmaceutiques distinctes.

#### `GET /api/v2/db/produits/statuts`

Liste des statuts distincts.

#### `GET /api/v2/db/produits/groupes-therapeutiques`

Liste des groupes thérapeutiques distincts.

### Séjours hospitaliers

#### `GET /api/v2/db/sejours`

**Paramètres** :
| Paramètre | Type | Description |
|-----------|------|-------------|
| `page`, `page_size` | int | Pagination |
| `type_prestataire` | string | Filtre par type de prestataire |
| `salle` | string | Filtre par salle d'hospitalisation |
| `duree` | string | Filtre par libellé de durée de séjour |
| `search` | string | Recherche sur type ou salle |

**Réponse (item)** :
```json
{
  "id": 1,
  "type_prestataire": "CHU",
  "salle_hospitalisation": "1ère catégorie",
  "libelle_duree_sejour": "1 à 10 jours",
  "jour_debut": 1,
  "jour_fin": 10,
  "base_remboursement": 15000.0,
  "taux_prise_en_charge": 80.0
}
```

#### `GET /api/v2/db/sejours/types-prestataire`

Liste des types de prestataire pour les séjours.

#### `GET /api/v2/db/sejours/salles`

Liste des salles d'hospitalisation distinctes.

#### `GET /api/v2/db/sejours/durees`

Liste des libellés de durée de séjour, ordonnés par jour_debut.

### Prestataires conventionnés

#### `GET /api/v2/db/prestataires`

**Paramètres** :
| Paramètre | Type | Description |
|-----------|------|-------------|
| `page`, `page_size` | int | Pagination |
| `search` | string | Recherche sur code ou nom |
| `region` | string | Filtre par région |
| `type_prestataire` | string | Filtre par type |
| `statut` | string | Filtre par statut |

#### `GET /api/v2/db/prestataires/{code}`

Détails d'un prestataire par code.

#### `GET /api/v2/db/prestataires/regions`

Liste des régions distinctes.

#### `GET /api/v2/db/prestataires/types`

Liste des types de prestataire distincts.

#### `GET /api/v2/db/prestataires/statuts`

Liste des statuts distincts.

### Types de prestataire (global)

#### `GET /api/v2/db/types-prestataire`

Union des types de prestataire provenant des tarifs actifs et des séjours hospitaliers.

### Historique des tarifs

#### `GET /api/v2/db/tarifs/history/{entity_type}/{entity_code}`

Historique complet des tarifs pour une entité.

**Paramètres URL** :
- `entity_type` : `"acte"` ou `"medicament"`
- `entity_code` : Code de l'entité

**Réponse** :
```json
{
  "data": {
    "entity_type": "acte",
    "entity_code": "A001",
    "tarifs": [
      {
        "id": 201, "type_prestataire": "CHU",
        "base_remboursement": 3500.0, "taux_remboursement": "80%",
        "date_debut": "2025-02-15", "date_fin": null, "active": true
      },
      {
        "id": 101, "type_prestataire": "CHU",
        "base_remboursement": 3000.0, "taux_remboursement": "80%",
        "date_debut": "2025-01-01", "date_fin": "2025-02-15", "active": false
      }
    ],
    "count": 2
  }
}
```

### Simulation de séjour hospitalier

#### `GET /api/v2/db/simulation/sejour`

Simule le coût d'un séjour hospitalier jour par jour, en appliquant les tranches tarifaires.

**Paramètres** :
| Paramètre | Type | Requis | Description |
|-----------|------|--------|-------------|
| `type_prestataire` | string | Oui | Type de prestataire (ex: `CHU`) |
| `salle` | string | Oui | Salle d'hospitalisation |
| `duree_sejour` | int | Oui | Nombre de jours (1-365) |
| `prix_journalier` | float | Non | Prix réel facturé/jour (si différent du tarif) |

**Exemple** :
```
GET /api/v2/db/simulation/sejour?type_prestataire=CHU&salle=1ère catégorie&duree_sejour=15
```

**Réponse** :
```json
{
  "data": {
    "type_prestataire": "CHU",
    "salle": "1ère catégorie",
    "duree_sejour": 15,
    "tranches": [
      {
        "label": "1 à 10 jours",
        "jour_debut": 1, "jour_fin": 10,
        "tarif_unitaire": 15000.0,
        "taux_prise_en_charge": 80.0,
        "nb_jours_appliques": 10,
        "sous_total": 150000.0
      },
      {
        "label": "11 à 30 jours",
        "jour_debut": 11, "jour_fin": 15,
        "tarif_unitaire": 12000.0,
        "taux_prise_en_charge": 70.0,
        "nb_jours_appliques": 5,
        "sous_total": 60000.0
      }
    ],
    "detail_jours": [
      {"jour": 1, "tranche": "1 à 10 jours", "tarif_unitaire": 15000, ...},
      ...
    ],
    "total_sejour": 210000.0,
    "total_pbr": 210000.0,
    "base_calcul_remboursement": 210000.0,
    "total_remboursable": 162000,
    "part_patient": 48000.0,
    "taux_moyen": 77.14
  }
}
```

### Recherche cross-module (DB)

#### `GET /api/v2/db/search`

**Paramètres** :
- `q` (requis) : Terme de recherche
- `limit` : Max résultats par module (défaut: 10, max: 50)

**Réponse** :
```json
{
  "data": {
    "actes": [{ ... }],
    "produits": [{ ... }],
    "prestataires": [{ ... }],
    "actes_count": 3,
    "produits_count": 7,
    "prestataires_count": 2
  }
}
```

---

## Consumer (Crawler)

### Principe de fonctionnement

Le consumer (`consumer.py`) est un processus background qui tourne en boucle infinie et crawle les données depuis PrestaPlus et INAM :

```
┌─────────────────────────────────────────────┐
│            Boucle Consumer                   │
│                                              │
│  1. Pour chaque module (actes, medicaments): │
│     a. Lire l'état courant (prefix, offset)  │
│     b. Fetch la liste pour le prefix courant │
│     c. Pour chaque item du batch:            │
│        - Fetch les détails (tarifs)          │
│        - Upsert en base (acte/produit)       │
│        - Upsert les tarifs (SCD Type 2)      │
│     d. Avancer le curseur                    │
│                                              │
│  2. Fetch prestataires (www.inam.tg)         │
│     - Scrape la page complète                │
│     - Upsert chaque prestataire              │
│                                              │
│  3. Sleep(CONSUMER_INTERVAL_SECONDS)         │
│                                              │
│  → Retour à 1.                               │
└─────────────────────────────────────────────┘
```

### Cycle par préfixes

Le consumer utilise un système de **curseur par préfixe** pour parcourir systématiquement toutes les données :

1. **Préfixes** : A, B, C, ..., Z, 0, 1, ..., 9 (36 préfixes)
2. **Batch** : À chaque itération, le consumer traite `CONSUMER_BATCH_SIZE` items du préfixe courant
3. **Avancement** : Quand tous les items d'un préfixe sont traités → passe au préfixe suivant
4. **Cycle complet** : Quand le dernier préfixe (9) est terminé → retour à A, incrémente `cycle_count`

L'état de chaque module est persisté dans la table `consumer_state` :

```
module=actes | prefix=M | offset=30 | total=8500 | cycle=2
module=medicaments | prefix=D | offset=0 | total=12300 | cycle=1
```

### Upsert SCD Type 2 (tarifs)

Le suivi des prix utilise le pattern **Slowly Changing Dimension Type 2** :

```
Tarif existant actif:  base=3000, date_debut=2025-01-01, date_fin=NULL
Nouveau scrape:        base=3500

→ Close ancien:  base=3000, date_debut=2025-01-01, date_fin=2025-02-15
→ Insert nouveau: base=3500, date_debut=2025-02-15, date_fin=NULL
```

Si les prix n'ont pas changé → rien n'est fait (idempotent).

### Upsert des entités

- **Actes** : Upsert par `code` unique. Met à jour libellé, statut, chapitre, extra_info, last_seen_at.
- **Médicaments** : Upsert par `code` unique. Met à jour nom_commercial, dci, forme, dosage, etc.
- **Prestataires** : Upsert par `code` unique. Met à jour nom, type, région, statut, téléphone.

### Configuration du consumer

| Variable | Défaut | Description |
|----------|--------|-------------|
| `CONSUMER_INTERVAL_SECONDS` | `300` | Pause entre les cycles (5 min) |
| `CONSUMER_BATCH_SIZE` | `10` | Items traités par batch par module |
| `REQUEST_TIMEOUT` | `15` | Timeout HTTP par requête |

En production Docker, le consumer est configuré avec `interval=30s` et `batch=50` pour un crawl plus agressif.

---

## Import des séjours hospitaliers

Les séjours hospitaliers sont importés depuis un fichier Excel (`data/Séjour_CategorieChambre_AMU.xlsx`).

### Format du fichier Excel

Le fichier doit contenir une feuille `Table1` avec les colonnes :

| Colonne | Description |
|---------|-------------|
| A | Type de prestataire |
| B | Salle d'hospitalisation |
| C | Libellé durée de séjour |
| D | Jour début |
| E | Jour fin (-1 = illimité) |
| F | Base de remboursement |
| G | Taux de prise en charge |

### Exécution

```bash
# Import par défaut
python import_sejours.py

# Import depuis un fichier spécifique
python import_sejours.py /chemin/vers/fichier.xlsx
```

L'import est **idempotent** : il supprime toutes les données existantes puis réimporte.

Il est également exécuté automatiquement par `entrypoint.sh` au démarrage Docker.

---

## Application Web (Next.js)

Une interface web Next.js est incluse dans le répertoire `web/`. Elle communique avec l'API proxy et fournit une interface de consultation des données.

**Port** : 3200 (en Docker)

**Variables d'environnement** :
- `NEXT_PUBLIC_API_URL` : URL de l'API proxy
- `NEXT_PUBLIC_API_USER` : Utilisateur pour l'auto-login
- `NEXT_PUBLIC_API_PASSWORD` : Mot de passe pour l'auto-login

---

## Étendre le système : Ajouter un nouveau consumer/module

### Cas 1 : Ajouter un nouveau module PrestaPlus (scraping)

Si PrestaPlus INAM ajoute un nouveau type de données (ex: `laboratoires`), voici comment l'intégrer :

#### Étape 1 : Déclarer le module dans `config.py`

```python
MODULES = {
    # ... modules existants ...
    "laboratoires": {
        "liste": f"{BASE}/Control/laboratoireAction.php?action=liste",
        "details": f"{BASE}/Control/laboratoireAction.php?action=details",
        "label": "Laboratoires",
        "form_params": {
            "code": "code",
            "nom": "nomLaboratoire",
        },
    },
}
```

Ajouter le mapping des colonnes :

```python
COLUMN_MAPS = {
    # ... existants ...
    "laboratoires": ["code", "nom", "type", "region", "statut"],
}
```

**Résultat immédiat** : Les endpoints v1 sont automatiquement créés :
- `GET /api/v1/laboratoires?code=...`
- `GET /api/v1/laboratoires/{id}/details`
- `GET /api/v1/laboratoires/all`

Le proxy HTML→JSON fonctionne grâce au `HTMLParser` générique.

#### Étape 2 : Créer le modèle SQLAlchemy dans `models.py`

```python
class Laboratoire(db.Model):
    __tablename__ = "laboratoires"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(50), unique=True, nullable=False, index=True)
    nom = db.Column(db.String(500))
    type_laboratoire = db.Column(db.String(200))
    region = db.Column(db.String(200))
    statut = db.Column(db.String(100))
    extra_info = db.Column(db.JSON)
    first_seen_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    last_seen_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
```

#### Étape 3 : Créer la migration

```bash
flask db migrate -m "add laboratoires table"
flask db upgrade
```

#### Étape 4 : Ajouter la logique d'upsert dans `consumer.py`

```python
from models import Laboratoire

def upsert_laboratoire(details: dict):
    code = details.get("id", "").strip()
    if not code:
        return

    info = details.get("info", {})
    lab = Laboratoire.query.filter_by(code=code).first()
    if lab:
        lab.nom = info.get("nom", lab.nom)
        lab.type_laboratoire = info.get("type", lab.type_laboratoire)
        lab.region = info.get("region", lab.region)
        lab.statut = info.get("statut", lab.statut)
        lab.extra_info = info
        lab.last_seen_at = datetime.utcnow()
    else:
        lab = Laboratoire(
            code=code,
            nom=info.get("nom"),
            type_laboratoire=info.get("type"),
            region=info.get("region"),
            statut=info.get("statut"),
            extra_info=info,
        )
        db.session.add(lab)

    # Si les laboratoires ont des tarifs, ajouter :
    # _upsert_tarifs("laboratoire", code, details.get("tarifs", []))
```

#### Étape 5 : Ajouter le module au consumer loop

Dans `consumer.py`, modifier `run_consumer()` :

```python
def run_consumer():
    # ...
    modules = ["actes", "medicaments", "laboratoires"]  # ← Ajouter ici
    # ...
```

Et dans `process_batch()`, ajouter le dispatch :

```python
if module == "actes":
    upsert_acte(details)
elif module == "medicaments":
    upsert_medicament(details)
elif module == "laboratoires":
    upsert_laboratoire(details)
```

#### Étape 6 : Ajouter les endpoints DB API dans `db_api.py`

```python
from models import Laboratoire

def _laboratoire_to_dict(l):
    return {
        "id": l.id,
        "code": l.code,
        "nom": l.nom,
        "type_laboratoire": l.type_laboratoire,
        "region": l.region,
        "statut": l.statut,
        "extra_info": l.extra_info,
        "first_seen_at": l.first_seen_at.isoformat() if l.first_seen_at else None,
        "last_seen_at": l.last_seen_at.isoformat() if l.last_seen_at else None,
    }

@db_bp.route("/laboratoires", methods=["GET"])
@jwt_required()
def list_laboratoires():
    page = max(1, int(request.args.get("page", 1)))
    page_size = min(100, max(1, int(request.args.get("page_size", 20))))
    search = request.args.get("search", "").strip()

    q = Laboratoire.query
    if search:
        q = q.filter(or_(
            Laboratoire.code.ilike(f"%{search}%"),
            Laboratoire.nom.ilike(f"%{search}%"),
        ))

    q = q.order_by(Laboratoire.nom)
    total = q.count()
    items = q.offset((page - 1) * page_size).limit(page_size).all()

    return _resp(data={
        "items": [_laboratoire_to_dict(l) for l in items],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, (total + page_size - 1) // page_size),
    })

@db_bp.route("/laboratoires/<string:code>", methods=["GET"])
@jwt_required()
def get_laboratoire(code):
    lab = Laboratoire.query.filter_by(code=code.strip()).first()
    if not lab:
        return _resp(error="Laboratoire not found", code=404)
    return _resp(data=_laboratoire_to_dict(lab))
```

#### Étape 7 : Mettre à jour les stats et la recherche globale

Dans `db_api.py`, ajouter aux fonctions `stats()` et `db_search()`.

---

### Cas 2 : Ajouter une source de données externe (non-PrestaPlus)

Pour intégrer une source complètement différente (ex: une API REST, un site web différent), créer un **Fetcher dédié** :

#### Étape 1 : Créer le Fetcher dans `app.py`

Le pattern est similaire à `INAMPrestataireFetcher` :

```python
class NouvelleSourceFetcher:
    """Fetch data from nouvelle-source.tg."""

    def __init__(self, cfg):
        self.cfg = cfg
        self.session = http_requests.Session()
        self.session.headers.update({
            "User-Agent": "SIAMU-Proxy/3.0",
        })

    def fetch_items(self) -> list[dict]:
        """Fetch and parse all items from the external source."""
        url = self.cfg.NOUVELLE_SOURCE_URL
        try:
            r = self.session.get(url, timeout=30, verify=True)
            r.raise_for_status()
        except http_requests.RequestException as e:
            raise ExternalServiceError(f"Nouvelle source error: {e}")

        # Si c'est du JSON :
        return r.json()

        # Si c'est du HTML, parser avec BeautifulSoup :
        # return self._parse(r.text)
```

#### Étape 2 : Ajouter la config dans `config.py`

```python
NOUVELLE_SOURCE_URL = os.getenv("NOUVELLE_SOURCE_URL", "https://api.nouvelle-source.tg/data")
```

#### Étape 3 : Ajouter l'upsert et le consumer

Suivre les mêmes étapes que le Cas 1 (modèle, migration, upsert, consumer loop, endpoints DB).

Le consumer peut être intégré à la boucle existante :

```python
def run_consumer():
    # ...
    with app.app_context():
        while True:
            # Modules PrestaPlus (prefix cycling)
            for module in modules:
                process_batch(fetcher_instance, module, batch_size)

            # Prestataires (page unique)
            process_prestataires()

            # Nouvelle source (page unique ou paginée)
            process_nouvelle_source()

            time.sleep(interval)
```

---

### Cas 3 : Ajouter un import depuis fichier (Excel, CSV)

Similaire à `import_sejours.py` :

#### Créer `import_nouvelles_donnees.py`

```python
import sys
import openpyxl  # ou csv
from app import create_app
from extensions import db
from models import NouveauModele

DEFAULT_PATH = "data/nouvelles_donnees.xlsx"

def import_data(path: str):
    app = create_app()
    with app.app_context():
        wb = openpyxl.load_workbook(path)
        ws = wb["Sheet1"]

        rows = list(ws.iter_rows(min_row=2, values_only=True))
        print(f"Found {len(rows)} rows")

        # Idempotent: clear + reimport
        deleted = NouveauModele.query.delete()
        if deleted:
            print(f"Cleared {deleted} existing records")

        count = 0
        for row in rows:
            col1, col2, col3 = row
            if not col1:
                continue

            record = NouveauModele(
                champ1=str(col1).strip(),
                champ2=str(col2).strip(),
                champ3=float(col3) if col3 else 0,
            )
            db.session.add(record)
            count += 1

        db.session.commit()
        print(f"Imported {count} records")

if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_PATH
    import_data(path)
```

#### Ajouter à `entrypoint.sh`

```bash
if [ -f data/nouvelles_donnees.xlsx ]; then
  echo "Importing nouvelles données..."
  python import_nouvelles_donnees.py || echo "Import skipped"
fi
```

#### Ajouter au `Dockerfile`

```dockerfile
COPY --chown=appuser:appuser import_nouvelles_donnees.py ./
```

---

### Résumé des points d'extension

| Composant | Fichier | Action |
|-----------|---------|--------|
| Module scraping | `config.py` | Déclarer URLs + form_params → endpoints v1 auto |
| Fetcher custom | `app.py` | Créer une classe `XxxFetcher` |
| Modèle DB | `models.py` | Ajouter la classe SQLAlchemy |
| Migration | `migrations/` | `flask db migrate && flask db upgrade` |
| Upsert logic | `consumer.py` | Ajouter `upsert_xxx()` + dispatch dans `process_batch()` |
| Consumer loop | `consumer.py` | Ajouter au `run_consumer()` |
| Endpoints DB | `db_api.py` | Ajouter routes Blueprint |
| Import fichier | `import_xxx.py` | Nouveau script + entrypoint.sh |
| Docker | `Dockerfile` | COPY du nouveau fichier |
| Stats | `db_api.py` | Mettre à jour `stats()` et `db_search()` |

---

## Intégration avec Odoo (siamu_refamu)

Le module Odoo `siamu_refamu` consomme l'API v2 de proxy-prestaplus pour synchroniser les données CNSS dans Odoo.

### Flux de synchronisation

```
proxy-prestaplus (API v2)  →  siamu_refamu (Odoo 16)
GET /api/v2/db/actes       →  refamu.acte (regime=cnss)
GET /api/v2/db/produits    →  refamu.produit (regime=cnss)
GET /api/v2/db/sejours     →  refamu.sejour (regime=cnss)
GET /api/v2/db/prestataires→  refamu.prestataire (regime=cnss)
```

### Configuration côté Odoo

1. Créer une configuration `refamu.config` avec `type_amu = cnss`
2. Renseigner l'URL du proxy (ex: `http://prestaplus-proxy:5001`)
3. Renseigner username/password du compte API
4. Cliquer "S'authentifier" → obtient le JWT
5. Lancer les imports (boutons individuels ou import complet)

### Endpoints utilisés par Odoo

| Endpoint | Modèle Odoo | Méthode |
|----------|-------------|---------|
| `POST /api/v1/auth/login` | `refamu.config` | `action_authenticate()` |
| `POST /api/v1/auth/refresh` | `refamu.config` | `_refresh_token_cnss()` |
| `GET /api/v1/health` | `refamu.config` | `action_test_connection()` |
| `GET /api/v2/db/actes` | `refamu.acte` | `sync_from_cnss()` |
| `GET /api/v2/db/produits` | `refamu.produit` | `sync_from_cnss()` |
| `GET /api/v2/db/sejours` | `refamu.sejour` | `sync_from_cnss()` |
| `GET /api/v2/db/prestataires` | `refamu.prestataire` | `sync_from_cnss()` |

Voir la documentation du module `siamu_refamu` (`DOC.md`) pour les détails du mapping des champs.
