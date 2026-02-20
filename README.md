# PrestaPlus INAM API Proxy v2

Middleware qui récupère les données de **prestaplus.inam.tg** (RAMO INAM) et les expose en **JSON structuré** pour intégration SIAMU (CNSS Togo).

```
SIAMU / Odoo  ──►  PrestaPlus Proxy  ──►  prestaplus.inam.tg
   (JSON)            (Flask API)             (HTML POST → parse)
```

## Démarrage

```bash
# Docker
docker-compose up -d

# ou Python direct
pip install -r requirements.txt
python app.py
# → http://localhost:5000
```

---

## API Médicaments

Confirmé par capture réseau : le formulaire envoie `typeMedicament`, `code`, `groupeTherapeutique`, `dci`, `nomCommercial` en POST.

### Recherche multi-champs
```bash
# Par code
GET /api/v1/medicaments?code=0000008

# Par DCI
GET /api/v1/medicaments?dci=ARTEMETHER

# Par type + nom commercial
GET /api/v1/medicaments?type_medicament=GENERIQUE&nom_commercial=LUMITER

# Combinaison libre
GET /api/v1/medicaments?type_medicament=CAMEG&dci=paracetamol&groupe_therapeutique=antalgique
```

### Réponse type
```json
{
  "success": true,
  "message": "1 résultat(s)",
  "data": [
    {
      "code": "0000008",
      "nom_commercial": "LUMITER 20/120",
      "dci": "ARTEMETHER+LUMEFANTRINE",
      "forme": "Comprimé sec",
      "type": "GENERIQUE",
      "dosage": "20MG/120MG",
      "detail_id": "0000008",
      "has_substitutions": true,
      "substitution_id": "0000008"
    }
  ],
  "meta": { "total": 1, "page": 1, "module": "medicaments" }
}
```

### Détails d'un médicament
```bash
GET /api/v1/medicaments/0000008/details
```

### Substitutions d'un médicament
```bash
GET /api/v1/medicaments/0000008/substitutions
```

### Types de médicaments disponibles
```bash
GET /api/v1/medicaments/types
# → ["CAMEG", "DISPOSITIFS MEDICAUX", "GENERIQUE", "PRODUITS SANGUINS ET DERIVES", "SPECIALITE"]
```

### Tous les médicaments
```bash
# Tous
GET /api/v1/medicaments/all

# Filtré par type
GET /api/v1/medicaments/all?type_medicament=GENERIQUE

# Certains préfixes
GET /api/v1/medicaments/all?prefixes=A,B,L&type_medicament=CAMEG
```

---

## API Actes de Santé

```bash
GET /api/v1/actes?code=A101
GET /api/v1/actes/A101/details
GET /api/v1/actes/all
```

Colonnes : `code`, `libelle`, `statut`, `article`, `chapitre`, `titre`

---

## API Pathologies

```bash
GET /api/v1/pathologies?code=J00
GET /api/v1/pathologies/J00/details
GET /api/v1/pathologies/all
```

---

## API Bénéficiaires

```bash
GET /api/v1/beneficiaires?code=12345
GET /api/v1/beneficiaires/12345/details
# Pas de /all (confidentialité)
```

---

## Endpoints utilitaires

| Méthode | Endpoint | Description |
|---------|----------|-------------|
| GET | `/api/v1/search?q=<query>` | Recherche cross-module |
| GET | `/api/v1/modules` | Liste modules + params acceptés |
| GET | `/api/v1/health` | État du service |
| POST | `/api/v1/cache/clear` | Vider le cache |

---

## Intégration SIAMU / Odoo

```python
import requests

PROXY = "http://prestaplus-proxy:5000/api/v1"

# Rechercher un médicament par DCI
r = requests.get(f"{PROXY}/medicaments", params={"dci": "paracetamol"})
meds = r.json()["data"]

# Détails
r = requests.get(f"{PROXY}/medicaments/0000008/details")
detail = r.json()["data"]

# Substitutions
r = requests.get(f"{PROXY}/medicaments/0000008/substitutions")
subs = r.json()["data"]["substitutions"]

# Recherche cross-module
r = requests.get(f"{PROXY}/search", params={"q": "paludisme", "modules": "medicaments,pathologies"})
```

### JavaScript (recherche temps réel)
```javascript
const PROXY = 'http://localhost:5000/api/v1';

let timer;
document.getElementById('search').addEventListener('input', (e) => {
    clearTimeout(timer);
    timer = setTimeout(async () => {
        const r = await fetch(`${PROXY}/medicaments?dci=${encodeURIComponent(e.target.value)}`);
        const { data } = await r.json();
        renderResults(data);
    }, 300);
});
```

---

## Configuration

```env
PRESTAPLUS_BASE_URL=https://prestaplus.inam.tg
CACHE_TTL_SECONDS=300
API_KEY=your-secret-key          # production
CORS_ORIGINS=https://siamu.cnss.tg
```