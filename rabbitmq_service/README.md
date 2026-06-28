# Service RabbitMQ Publisher pour LikOS API

## Vue d'ensemble

Ce projet intègre un service de publication RabbitMQ externe avec LikOS/Odoo pour découpler la publication d'événements de l'application principale.

## Architecture

```
LikOS (Odoo) --> Publisher Service --> RabbitMQ Externe --> Consumers
                      |                       |
                   (HTTP)                 (AMQP Fanout)
                      |                       |
              - likos_api.all                  |
              - likosapi.{model}  -----------+
```

## Fonctionnalités

- ✅ **Publication HTTP** : LikOS communique avec le service via HTTP
- ✅ **RabbitMQ externe** : Connexion à votre infrastructure RabbitMQ existante
- ✅ **Double publication** : 
  - `likos_api.all` : Tous les événements
  - `likosapi.{model}` : Événements spécifiques par modèle
- ✅ **Événements CRUD** : Create, Update, Delete automatiques
- ✅ **Configuration flexible** : Variables d'environnement
- ✅ **Monitoring** : Health checks et logs

## Installation

### 1. Configuration de l'environnement

```bash
# Copier le fichier d'exemple
cp .env.example .env

# Éditer .env avec vos paramètres
vim .env
```

### 2. Configuration requise dans .env

```bash
# URL de votre RabbitMQ externe
RABBITMQ_EXTERNAL_URL=amqp://username:password@rabbitmq.yourserver.com:5672/vhost

# Clé API sécurisée (générer une clé forte)
PUBLISHER_API_KEY=your_very_secure_api_key_here

# Préfixe des exchanges
EXCHANGE_PREFIX=likosapi

# Niveau de log
LOG_LEVEL=INFO
```

### 3. Démarrage des services

```bash
# Construire et démarrer
make up

# Ou directement avec Docker Compose
docker compose up -d --build
```

### 4. Vérification

```bash
# Vérifier le statut
make status

# Tester la publication
make test-publisher

# Voir les logs
make logs
```

## Configuration dans LikOS

Après le démarrage, LikOS se configure automatiquement via les variables d'environnement :

- `RABBITMQ_PUBLISHER_URL=http://publisher-service:8080`
- `RABBITMQ_PUBLISHER_API_KEY=your_api_key`

## Usage

### Publication automatique

Tous les modèles qui héritent de `rabbitmq.publisher.mixin` publieront automatiquement :

```python
class ResPartner(models.Model):
    _name = 'res.partner'
    _inherit = ['res.partner', 'rabbitmq.publisher.mixin']
    
    # Les opérations CREATE, UPDATE, DELETE sont automatiquement publiées
```

### Événements publiés

#### Création d'un enregistrement
```json
{
  "event_type": "create",
  "model": "res.partner",
  "record_id": 42,
  "data": {
    "values": {
      "name": "ACME Corp",
      "email": "contact@acme.com"
    }
  },
  "database": "production_db",
  "user_id": 2,
  "user_login": "admin",
  "timestamp": "2025-09-04T10:30:45.123456"
}
```

#### Modification d'un enregistrement
```json
{
  "event_type": "update",
  "model": "res.partner",
  "record_id": 42,
  "data": {
    "values": {
      "email": "newemail@acme.com"
    },
    "old_values": {
      "email": "contact@acme.com"
    }
  }
}
```

#### Suppression d'un enregistrement
```json
{
  "event_type": "delete",
  "model": "res.partner",
  "record_id": 42,
  "data": {
    "deleted_records": [
      {
        "id": 42,
        "display_name": "ACME Corp"
      }
    ]
  }
}
```

## Exchanges RabbitMQ

### Exchange global : `likos_api.all`
- Reçoit **tous** les événements
- Idéal pour l'audit et la synchronisation globale

### Exchanges par modèle : `likosapi.{model}`
- `likosapi.res_partner` : Événements des partenaires
- `likosapi.product_product` : Événements des produits
- etc.

## Consommation des événements

```python
import asyncio
import aio_pika
import json

async def process_message(message):
    async with message.process():
        data = json.loads(message.body.decode())
        
        event_type = data.get('event_type')
        model = data.get('model')
        record_id = data.get('record_id')
        
        if event_type == 'create':
            print(f"Nouveau {model} créé : ID {record_id}")
        elif event_type == 'update':
            print(f"{model} {record_id} modifié")
        elif event_type == 'delete':
            print(f"{model} {record_id} supprimé")

async def consume_events():
    connection = await aio_pika.connect_robust('amqp://user:pass@rabbitmq:5672/')
    channel = await connection.channel()
    
    # S'abonner à tous les événements
    exchange = await channel.declare_exchange('likos_api.all', aio_pika.ExchangeType.FANOUT)
    queue = await channel.declare_queue('', exclusive=True)
    await queue.bind(exchange)
    await queue.consume(process_message)
    
    await asyncio.Future()  # Run forever

# Démarrer la consommation
asyncio.run(consume_events())
```

## Monitoring

### Health Check
```bash
curl http://localhost:3308/health
```

### Métriques
- Port 3308 : API du service
- Logs : `./logs/publisher/`
- Docker logs : `docker compose logs publisher-service`

## Commandes utiles

```bash
# Gestion des services
make up            # Démarrer
make down          # Arrêter
make restart       # Redémarrer
make status        # Statut

# Monitoring
make logs          # Logs du publisher
make logs-all      # Tous les logs

# Tests
make test-publisher    # Tester la publication
./validate_setup.sh    # Valider l'installation

# Build
make build-publisher   # Reconstruire l'image
```

## Sécurité

- ✅ API Key obligatoire pour toutes les requêtes
- ✅ Utilisateur non-root dans le conteneur
- ✅ Validation des données d'entrée
- ✅ Timeout sur les requêtes HTTP
- ✅ Logs sécurisés (pas de secrets)

## Troubleshooting

### Le service ne démarre pas
```bash
# Vérifier les logs
make logs

# Vérifier la configuration
cat .env

# Tester la connectivité RabbitMQ
docker compose exec publisher-service python -c "import aio_pika; print('OK')"
```

### Problème de publication
```bash
# Tester manuellement
make test-publisher

# Vérifier la configuration LikOS
# Dans LikOS : Configuration > Technique > Paramètres système
# rabbitmq.publisher.url
# rabbitmq.publisher.api_key
```

### RabbitMQ inaccessible
- Vérifier `RABBITMQ_EXTERNAL_URL` dans `.env`
- Tester la connectivité réseau
- Vérifier les credentials RabbitMQ

## Migration depuis l'ancienne version

Si vous utilisez déjà le module `likos_api` avec RabbitMQ intégré :

1. ✅ **Pas de changement de code** : Les modèles continuent de fonctionner
2. ✅ **Même format de messages** : Les consommateurs existants fonctionnent
3. ✅ **Mêmes exchanges** : `likos_api.all` et `likosapi.{model}`
4. ✅ **Configuration automatique** : Variables d'environnement


## Builder 

# Make executable
chmod +x builder.py

# Basic build (dry-run)
python builder.py v1.0.0 --dry-run

# Build and load locally for testing
python builder.py v1.0.0 --load --test

# Build for single platform and load
python builder.py v1.0.0 --platform linux/amd64 --load

# Build and push to registry
export DOCKER_REGISTRY=your-registry.com/your-namespace
python builder.py v1.0.0 --push

# Build without latest tag
python builder.py v1.0.0 --no-latest --push

# Build for specific platforms
python builder.py v1.0.0 --platform linux/amd64 --platform linux/arm64 --push