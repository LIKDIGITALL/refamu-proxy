# API REFAMU Server

## Overview

REFAMU Server expose plusieurs APIs:

| API | Prefix | Description |
|-----|--------|-------------|
| Public API | `/api/v1` | API publique pour les clients |
| Admin API | `/api/v2/admin` | API d'administration |
| Docs API | `/api/v2/docs` | API pour servir la documentation |

## Authentification

### JWT Token

```bash
# Login pour obtenir un token
curl -X POST http://localhost:5000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "admin@refamu.tg", "password": "xxx"}'

# Response
{
  "access_token": "eyJ...",
  "token_type": "Bearer",
  "expires_in": 86400
}
```

### API Key

```bash
# Utiliser une API key
curl http://localhost:5000/api/v1/actes \
  -H "X-API-Key: your-api-key"
```

## Endpoints Principaux

### Référentiels

| Méthode | Endpoint | Description |
|---------|----------|-------------|
| GET | `/api/v1/actes` | Liste des actes médicaux |
| GET | `/api/v1/actes/<code>` | Détail d'un acte |
| GET | `/api/v1/produits` | Liste des produits |
| GET | `/api/v1/produits/<code>` | Détail d'un produit |
| GET | `/api/v1/prestataires` | Liste des prestataires |
| GET | `/api/v1/prescripteurs` | Liste des prescripteurs |
| GET | `/api/v1/patients` | Liste des patients |
| GET | `/api/v1/diseases` | Liste des maladies (ICD) |
| GET | `/api/v1/ald` | Liste des ALD |

### Admin API

Voir [Admin API](./admin-api.md) pour la liste complète des endpoints d'administration.

## Formats de Réponse

### Succès

```json
{
  "success": true,
  "data": { ... },
  "message": "OK",
  "timestamp": "2026-03-15T10:30:00Z"
}
```

### Erreur

```json
{
  "success": false,
  "error": "Message d'erreur",
  "code": 404,
  "timestamp": "2026-03-15T10:30:00Z"
}
```

## Pagination

Les endpoints list支持分页:

```bash
# Paramètres de pagination
GET /api/v1/actes?page=2&per_page=50
```

Response:

```json
{
  "success": true,
  "data": [...],
  "pagination": {
    "page": 2,
    "per_page": 50,
    "total": 1250,
    "pages": 25
  }
}
```

## Recherche

```bash
# Recherche par code
GET /api/v1/actes/search?code=ABC

# Recherche par libellé
GET /api/v1/actes/search?label=consultation
```

## Filtrage

```bash
# Filtrer par régime
GET /api/v1/actes?regime=cnss

# Filtrer par statut
GET /api/v1/actes?status=active
```
