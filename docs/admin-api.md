# Admin API

## Overview

L'Admin API (`/api/v2/admin`) fournit des endpoints pour l'administration et la configuration de REFAMU Server.

## Authentication

```bash
# JWT Token
curl -X GET http://localhost:5000/api/v2/admin/users \
  -H "Authorization: Bearer <token>"

# API Key
curl -X GET http://localhost:5000/api/v2/admin/users \
  -H "X-API-Key: your-api-key"
```

## Roles

| Role | Permissions |
|------|-------------|
| `admin` | Accès complet |
| `manager` | Gestion des données |
| `user` | Lecture seule |

## Endpoints

### Users

| Méthode | Endpoint | Description |
|---------|----------|-------------|
| GET | `/admin/users` | Liste des utilisateurs |
| POST | `/admin/users` | Créer un utilisateur |
| GET | `/admin/users/<id>` | Détail d'un utilisateur |
| PUT | `/admin/users/<id>` | Modifier un utilisateur |
| DELETE | `/admin/users/<id>` | Supprimer un utilisateur |

### Actes

| Méthode | Endpoint | Description |
|---------|----------|-------------|
| GET | `/admin/actes/chapitres` | Liste des chapitres |
| PUT | `/admin/actes/chapitres` | Mettre à jour les chapitres |
| POST | `/admin/actes/backfill-libelle` | Remplir les libellés manquants |

### Régimes

| Méthode | Endpoint | Description |
|---------|----------|-------------|
| GET | `/admin/regimes` | Liste des régimes |
| POST | `/admin/regimes` | Créer un régime |
| PUT | `/admin/regimes/<code>` | Modifier un régime |
| DELETE | `/admin/regimes/<code>` | Supprimer un régime |

### Instances

| Méthode | Endpoint | Description |
|---------|----------|-------------|
| GET | `/admin/instances` | Liste des instances |
| POST | `/admin/instances` | Créer une instance |
| PUT | `/admin/instances/<code>` | Modifier une instance |
| DELETE | `/admin/instances/<code>` | Supprimer une instance |
| POST | `/admin/instances/<code>/filter-test` | Tester le filtre |

### Patients

| Méthode | Endpoint | Description |
|---------|----------|-------------|
| POST | `/admin/patients/import` | Importer des patients |

### CARDAMU DB Config

| Méthode | Endpoint | Description |
|---------|----------|-------------|
| GET | `/admin/cardamu-db-configs` | Liste des configs |
| POST | `/admin/cardamu-db-configs` | Créer une config |
| PUT | `/admin/cardamu-db-configs/<id>` | Modifier une config |
| DELETE | `/admin/cardamu-db-configs/<id>` | Supprimer une config |
| POST | `/admin/cardamu-db-configs/<id>/test` | Tester la connexion |

### Patient Sync

| Méthode | Endpoint | Description |
|---------|----------|-------------|
| POST | `/admin/patients/sync/cardamu/initial` | Sync initiale |
| POST | `/admin/patients/sync/cardamu/delta` | Sync delta |
| POST | `/admin/patients/sync/cardamu/<regime>` | Sync par régime |

### Import

| Méthode | Endpoint | Description |
|---------|----------|-------------|
| POST | `/admin/import/upload` | Uploader un fichier |
| POST | `/admin/import/<id>/start` | Démarrer un import |
| GET | `/admin/import/<id>/progress` | Progression |
| GET | `/admin/import/<id>/status` | Statut |
| POST | `/admin/import/<id>/cancel` | Annuler |

### Audit & Logs

| Méthode | Endpoint | Description |
|---------|----------|-------------|
| GET | `/admin/audit-log` | Logs d'audit |
| GET | `/admin/message-log` | Logs des messages MQ |
| GET | `/admin/message-log/stats` | Statistiques |

### Subscribers

| Méthode | Endpoint | Description |
|---------|----------|-------------|
| GET | `/admin/subscribers` | Liste des abonnés |
| GET | `/admin/subscribers/summary` | Résumé |
| POST | `/admin/subscribers/<id>/activate` | Activer |
| POST | `/admin/subscribers/<id>/deactivate` | Désactiver |
