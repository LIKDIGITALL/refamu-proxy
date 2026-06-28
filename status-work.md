# Status work - SIAMU medical ref / RefAMU

Date: 2026-06-14  
Contexte: verification du module `siamu_medical_ref`, upgrade des modules, puis tests de modification/publication vers RefAMU.

Derniere mise a jour: 2026-06-14.

## 1. Upgrade des modules

L'upgrade Odoo a ete execute sur la base `db-ref-prod` dans le conteneur `siamu_medical_ref-web-1`.

Modules upgrades:

- `siamu_auth_client`
- `siamu_disease`
- `siamu_medical_acts`
- `siamu_medical_product`
- `siamu_medical_ref_edit`
- `siamu_mq_publish`
- `siamu_prescribers`
- `siamu_providers`
- `siamu_refamu`

Backup avant upgrade:

- `backups/siamu_medical_ref_before_module_upgrade_20260602_005853.dump`

Point technique important:

- L'upgrade a d'abord bloque car la dependance Python `pika` manquait dans l'image Odoo.
- `pika` a ete installe dans le conteneur courant pour permettre les tests.
- Cette dependance n'est pas encore bakee dans l'image `liksoft/likos:v16-0-4`; si le conteneur est recree, il faudra l'ajouter dans l'image ou la reinstaller.

Etat apres upgrade:

- Health Odoo OK: `/web/health` retourne `{"status": "pass"}`.
- RabbitMQ OK apres redemarrage du service `rabbitmq-management`.
- Services RefAMU Rabbit/consumer/publisher redevenus operationnels.

## 2. Configuration utilisee pour les tests

Configuration RefAMU active cote Odoo:

- `api_url = http://host.docker.internal:5001`
- `main_source = external`
- `allow_local_fallback = false`

Consequence importante:

- En mode `external`, `action_approve()` envoie la demande au proxy RefAMU.
- Le record local de base n'est pas modifie directement par l'approbation.
- Le chemin attendu est: demande Odoo -> proxy RefAMU -> notification publisher -> RabbitMQ.

Chemin technique trace:

```text
Odoo edit request
  -> action_approve()
  -> refamu-proxy API
  -> refamu-rmq-publisher /publish/notify
  -> RabbitMQ exchange siamu.prestataire.prod.1
```

## 3. Tests acte, produit, sejour

Marker de test:

- `codex_trace_20260602_011121`

### Acte

- Modele base: `siamu.medical.act`
- Record id: `6876`
- Code: `L234`
- Request: `siamu.medical.act.edit`
- Request id: `520`
- Statut: `approved`
- Statut externe: `sent`
- External request id: `siamu_medical_ref:siamu.medical.act.edit:520:update`
- Publication: `siamu.medical.act.update`
- RabbitMQ: publie sur `siamu.prestataire.prod.1`, `sent=1`, `errors=0`
- Persistance proxy: non implementee pour cette entite (`stored=false`, `reason=not_implemented_for_entity`)

### Produit

- Modele base: `siamu.medical.product`
- Record id: `13085`
- Code: `0000921`
- Request: `siamu.medical.product.edit`
- Request id: `5`
- Statut: `approved`
- Statut externe: `sent`
- External request id: `siamu_medical_ref:siamu.medical.product.edit:5:update`
- Publication: `siamu.medical.product.update`
- RabbitMQ: publie sur `siamu.prestataire.prod.1`, `sent=1`, `errors=0`
- Persistance proxy: OK
  - Regime: `CNSS`
  - Target id: `1548`
  - Code: `0000921`

### Sejour / admission

- Modele base: `siamu.medical.admission.act`
- Record id: `1`
- Code: `P160`
- Price id: `121`
- Request: `siamu.medical.admission.price.request`
- Request id: `19`
- Statut: `approved`
- Statut externe: `sent`
- External request id: `siamu_medical_ref:siamu.medical.admission.price.request:19:create`
- Publication: `siamu.medical.admission.act.create`
- RabbitMQ: publie sur `siamu.prestataire.prod.1`, `sent=1`, `errors=0`
- Persistance proxy: non implementee pour cette entite (`stored=false`, `reason=not_implemented_for_entity`)

## 4. Tests prestataire, prescripteur, maladie, ALD

Marker de test:

- `codex_trace2_20260602_011609`

### Prestataire

- Modele base: `siamu.medical.provider`
- Record id: `762`
- Code: `020134`
- Request: `siamu.medical.provider.edit`
- Request id: `68`
- Statut: `approved`
- Statut externe: `sent`
- External request id: `siamu_medical_ref:siamu.medical.provider.edit:68:update`
- Publication: `siamu.medical.provider.update`
- RabbitMQ: publie sur `siamu.prestataire.prod.1`, `sent=1`, `errors=0`
- Persistance proxy: non implementee pour cette entite
- Log proxy: `No bridge_entity configured for siamu.medical.provider`

### Prescripteur

- Modele base: `siamu.medical.prescriber`
- Record id: `10343`
- Code: `0101464`
- Request: `siamu.medical.prescriber.edit`
- Request id: `14`
- Statut: `approved`
- Statut externe: `sent`
- External request id: `siamu_medical_ref:siamu.medical.prescriber.edit:14:update`
- Publication: `siamu.medical.prescriber.update`
- RabbitMQ: publie sur `siamu.prestataire.prod.1`, `sent=1`, `errors=0`
- Persistance proxy: non implementee pour cette entite
- Log proxy: `No bridge_entity configured for siamu.medical.prescriber`

### Maladie

- Modele base: `siamu.disease.base`
- Record id: `1`
- Code: `A00`
- Request: `siamu.disease.edit`
- Request id: `1`
- Statut: `approved`
- Statut externe: `sent`
- External request id: `siamu_medical_ref:siamu.disease.edit:1:create`
- Publication: `siamu.disease.base.create`
- RabbitMQ: publie sur `siamu.prestataire.prod.1`, `sent=1`, `errors=0`
- Persistance proxy: non implementee pour cette entite
- Log proxy: `No bridge_entity configured for siamu.disease.base`

Anomalie identifiee:

- Une modification d'une maladie existante sort en operation `create` au lieu de `update`.
- Le payload externe semble mal prepare.
- Cause probable: le modele `siamu.disease.edit` ne surcharge pas correctement les methodes attendues par le workflow externe, notamment `_prepare_vals()` et le champ d'identification du record cible.

### ALD

- Modele base: `siamu.ald.ref`
- Record teste: id `1`, code `ALD001`
- Pas de modele de demande externe trouve du type `siamu.ald.ref.edit`.
- ALD ne passe donc pas par le meme workflow "demande de modification -> approbation -> envoi externe".
- Test effectue via publication MQ directe:
  - `siamu.ald.ref.action_publish_to_mq`
  - `siamu.mq.publish.config.publish_message`
  - RabbitMQ
- Message recu avec:
  - `model = siamu.ald.ref`
  - `record_id = 1`
  - `method = manual_publish`
  - `code = ALD001`
  - `name = INSUFFISANCE CARDIAQUE`

Point a noter:

- Le champ `disease_id` etait vide sur `ALD001` dans le message exporte.

## 5. Synthese fonctionnelle

Ce qui fonctionne:

- L'upgrade des modules est passe.
- L'authentification RefAMU fonctionne.
- Les demandes de modification sont creees et approuvees cote Odoo.
- Le statut externe passe bien a `sent`.
- Les notifications partent vers le proxy.
- Le publisher publie bien vers RabbitMQ sur `siamu.prestataire.prod.1`.
- Les entites suivantes ont ete tracees jusqu'a RabbitMQ:
  - acte
  - produit
  - sejour/admission
  - prestataire
  - prescripteur
  - maladie
  - ALD via publication directe

Ce qui ne fonctionne pas encore ou reste incomplet:

- La persistance proxy etait initialement implementee uniquement pour les produits.
- Actes, prestataires, prescripteurs et maladies etaient notifies/publies, mais non stockes cote proxy.
- Maladie avait une anomalie de workflow externe: modification envoyee comme `create`.
- Sejours/admissions etaient non persistables proprement cote proxy faute de lignes tarifaires dans le payload externe.
- ALD n'a pas de workflow externe de modification comparable aux autres entites.
- La dependance `pika` doit etre ajoutee durablement dans l'image Odoo.

## 6. Corrections appliquees

### Proxy RefAMU

Fichier modifie:

- `admin_api.py`

Corrections:

- Ajout de builders de payload consumer pour:
  - `acts`
  - `providers`
  - `prescribers`
  - `diseases`
- Ajout d'une persistance generique via `MODEL_REGISTRY` pour:
  - actes -> `actes_medicaux`
  - prestataires -> `prestataires`
  - prescripteurs -> `prescripteurs`
  - maladies -> `diseases`
- Ajout d'une persistance dediee pour les sejours/admissions:
  - chaque ligne prix admission Odoo devient une ligne `sejours_hospitaliers`
  - cle composite: `type_prestataire`, `salle_hospitalisation`, `libelle_duree_sejour`
  - `create` et `update` font un upsert
  - `delete` supprime la ligne locale correspondante si elle existe
- Conservation du comportement produit existant.

Tests proxy:

- `python3 -m py_compile admin_api.py`: OK.
- Build Docker `refamu-proxy`: OK.
- Test fonctionnel dans l'image Docker:
  - acte test -> `stored=true`
  - prestataire test -> `stored=true`
  - prescripteur test -> `stored=true`
  - maladie test -> `stored=true`
- Test workflow admission Odoo -> proxy:
  - request `siamu.medical.admission.price.request` id `20`
  - external id `siamu_medical_ref:siamu.medical.admission.price.request:20:create`
  - reponse proxy: `stored=true`
  - target creee: `sejours_hospitaliers` id `79`
  - cle: `CHU`, `Réanimation - Polyvalente`, `codex_sejour_persist_20260602_0136`
  - valeurs: `jour_debut=99`, `jour_fin=100`, `base_remboursement=12345`, `taux_prise_en_charge=80`
  - la ligne temporaire id `79` a ete supprimee apres verification
  - audit RefAMU conserve: audit id `13`, action `create`, entity `sejours`
- Les donnees temporaires `TST-*-CODEX` ont ete nettoyees apres test.
- Service `refamu-proxy` redemarre sur la nouvelle image.
- Health proxy OK: `/api/v1/health`.

### Odoo / siamu_medical_ref

Fichiers modifies par l'agent dans `/Users/siliconminds/dev/siamu_medical_ref`:

- `addons/siamu_medical_ref_edit/models/disease/siamu_disease_abstract.py`
- `addons/siamu_medical_ref_edit/models/disease/siamu_disease_edit.py`
- `addons/siamu_medical_ref_edit/models/admission/admission_price_request.py`
- `addons/siamu_refamu/__manifest__.py`

Corrections:

- `siamu.disease.edit` prepare maintenant un payload externe complet.
- Une modification d'une maladie existante sort maintenant en:
  - `operation = update`
  - `base_model = siamu.disease.base`
  - `target_record_id` renseigne
  - `target_record_code` renseigne
  - `values` complet
- Ajout d'un `create()` sur `siamu.disease.edit` pour precharger les champs depuis `disease_id`, meme hors onchange UI.
- Ajout de la dependance Python `pika` dans le manifest `siamu_refamu` via `external_dependencies`.
- `siamu.medical.admission.price.request` exporte maintenant:
  - `code`
  - `name`
  - `description`
  - `admission_id`
  - `prices`
- Chaque ligne `prices` contient:
  - `level_id`
  - `room_type_id`
  - `ref_type_id`
  - `base_price`
  - `rate`
  - `price`
  - `duration_min`
  - `duration_max`
  - `duration_name`
  - `action`
  - `is_modified`

Deploiement runtime:

- Modules Odoo mis a jour:
  - `siamu_refamu`
  - `siamu_medical_ref_edit`
- Serveur Odoo redemarre.
- Health Odoo OK: `/web/health`.

Test bout en bout maladie apres correction:

- Marker: `codex_fix_trace_20260602_0131`
- Request: `siamu.disease.edit`
- Request id: `4`
- Maladie cible: `A00`
- Payload avant envoi:
  - `operation = update`
  - `base_model = siamu.disease.base`
  - `target_record_id = 1`
  - `target_record_code = A00`
- Apres approbation:
  - `state = approved`
  - `external_status = sent`
  - `external_request_id = siamu_medical_ref:siamu.disease.edit:4:update`
  - reponse proxy: `stored=true`
  - target proxy: `diseases`, id `2`, code `A00`, action `update`
- Audit RefAMU:
  - audit id `12`
  - entity `diseases`
  - action `update`
  - marker retrouve dans `changes`

## 7. Schema precis de gestion des donnees

### Principe general

La source de decision est Odoo `siamu_medical_ref`.

En configuration actuelle:

- `main_source = external`
- `api_url = http://host.docker.internal:5001`
- `allow_local_fallback = false`

Donc une approbation Odoo ne modifie pas directement le referentiel local Odoo. Elle produit une demande externe vers RefAMU Proxy.

Flux standard:

```text
Utilisateur / validateur Odoo
  -> demande de modification Odoo
  -> action_submit()
  -> action_approve()
  -> _prepare_external_payload()
  -> POST RefAMU Proxy /api/v2/admin/refdata/<entity>/requests
  -> persistance locale RefAMU si supportee
  -> audit_logs
  -> notification subscribers
  -> refamu-rmq-publisher
  -> RabbitMQ exchange siamu.prestataire.prod.1
```

### Statuts Odoo

Chaque demande Odoo suit les statuts metier:

```text
draft -> submitted -> approved
                  -> rejected
```

Pour l'envoi externe, les champs de suivi sont:

- `external_status`
  - `none`
  - `sent`
  - `error`
  - `synced`
- `external_request_id`
- `external_response`
- `external_error`

Un envoi correct donne:

```text
state = approved
external_status = sent
external_request_id = siamu_medical_ref:<request_model>:<request_id>:<operation>
```

### Payload externe Odoo

Tous les objets envoyes au proxy suivent ce format:

```json
{
  "source_system": "siamu_medical_ref",
  "request_model": "...",
  "request_id": 0,
  "entity": "...",
  "operation": "create|update|delete",
  "base_model": "...",
  "target_record_id": 0,
  "target_record_code": "...",
  "requested_by": "...",
  "approved_by": "...",
  "values": {}
}
```

### Mapping des entites

| Objet | Request Odoo | Entity API | Model publie | Table RefAMU | Cle de persistance |
| --- | --- | --- | --- | --- | --- |
| Acte | `siamu.medical.act.edit` | `acts` | `siamu.medical.act` | `actes_medicaux` | `code` |
| Produit | `siamu.medical.product.edit` | `products` | `siamu.medical.product` | `produits_pharmaceutiques` / `tns_produits_sante` | `code` / `code_produit` |
| Sejour | `siamu.medical.admission.price.request` | `admissions` | `siamu.medical.admission.act` | `sejours_hospitaliers` | `type_prestataire + salle_hospitalisation + libelle_duree_sejour` |
| Prestataire | `siamu.medical.provider.edit` | `providers` | `siamu.medical.provider` | `prestataires` | `code` |
| Prescripteur | `siamu.medical.prescriber.edit` | `prescribers` | `siamu.medical.prescriber` | `prescripteurs` | `code` |
| Maladie | `siamu.disease.edit` | `diseases` | `siamu.disease.base` | `diseases` | `code` |
| ALD | pas de request edit externe | publication MQ directe | `siamu.ald.ref` | `ald_refs` seulement via flux existants | `code` |

### Regles de persistance proxy

Le proxy recoit la demande sur:

```text
POST /api/v2/admin/refdata/<entity>/requests
```

Puis:

1. Il transforme le payload Odoo via un builder:
   - `_build_act_consumer_data`
   - `_build_product_consumer_data`
   - `_build_admission_consumer_data`
   - `_build_provider_consumer_data`
   - `_build_prescriber_consumer_data`
   - `_build_disease_consumer_data`
2. Il persiste:
   - produits: logique specifique produit CNSS/TNS
   - sejours: logique dediee par lignes de prix
   - autres referentiels: persistance generique via `MODEL_REGISTRY`
3. Il ecrit un audit dans `audit_logs`.
4. Il publie un evenement aux subscribers.

### Produits

Le produit est le cas le plus riche.

Persistance possible dans deux cibles:

- CNSS: `produits_pharmaceutiques`
- TNS: `tns_produits_sante`

La selection CNSS/TNS depend:

- des lignes prix
- des regimes detectes
- du champ `tns_supported`

Les tarifs CNSS sont historises dans `tarifs`.
Les prix TNS sont historises dans `tns_historique_prix_produit`.

### Sejours hospitaliers

Odoo envoie une demande globale `siamu.medical.admission.price.request` avec une liste `prices`.

Chaque ligne `prices` contient notamment:

- `level_id`
- `room_type_id`
- `base_price`
- `rate`
- `price`
- `duration_min`
- `duration_max`
- `duration_name`
- `action`
- `is_modified`

Le proxy transforme chaque ligne en entree `sejours_hospitaliers`:

```text
level_id.display_name      -> type_prestataire
room_type_id.display_name  -> salle_hospitalisation
duration_name              -> libelle_duree_sejour
duration_min               -> jour_debut
duration_max               -> jour_fin
base_price                 -> base_remboursement
rate                       -> taux_prise_en_charge
```

La cle fonctionnelle est:

```text
(type_prestataire, salle_hospitalisation, libelle_duree_sejour)
```

Comportement:

- `create`: cree si absent, met a jour si deja present
- `update`: met a jour si present, cree si absent
- `delete`: supprime si present
- `is_modified = false`: ignore la ligne

### Publication RabbitMQ

Apres persistance, le proxy publie toujours une notification:

```text
refamu-proxy
  -> refamu-rmq-publisher /publish/notify
  -> exchange siamu.prestataire.prod.1
  -> event_type = data_change
```

Exemples de routing fonctionnel:

- `siamu.medical.act.update`
- `siamu.medical.product.update`
- `siamu.medical.admission.act.create`
- `siamu.medical.provider.update`
- `siamu.medical.prescriber.update`
- `siamu.disease.base.update`

### Audit

Chaque persistance proxy cree une ligne dans:

```text
audit_logs
```

Champs principaux:

- `action`
- `entity_type`
- `entity_id`
- `changes`
- `created_at`

Exemples verifies:

- maladie: audit id `12`, `entity_type=diseases`, `action=update`
- sejour: audit id `13`, `entity_type=sejours`, `action=create`

### Etat actuel par entite

| Objet | Payload Odoo | Persistance proxy | Audit | RabbitMQ | Etat |
| --- | --- | --- | --- | --- | --- |
| Acte | OK | OK | OK | OK | operationnel |
| Produit | OK | OK | OK | OK | operationnel |
| Sejour | OK | OK | OK | OK | operationnel |
| Prestataire | OK | OK | OK | OK | operationnel |
| Prescripteur | OK | OK | OK | OK | operationnel |
| Maladie | OK, corrige en `update` | OK | OK | OK | operationnel |
| ALD | publication MQ directe uniquement | pas de workflow edit externe | partiel | OK via MQ direct | a cadrer |

### Points de vigilance

- `pika` est declare dans le manifest Odoo, mais doit etre installe durablement dans l'image.
- ALD n'a toujours pas de workflow de demande externe comparable aux autres referentiels.
- Les tests ont ete faits sur des demandes reelles, avec nettoyage des donnees temporaires RefAMU quand necessaire.
- Les premiers chapitres de ce document gardent l'historique avant correction; l'etat de reference actuel est cette section et la section corrections.

## 8. Actions recommandees

1. Ajouter `pika` dans l'image Odoo ou dans le processus de build/deploiement.
   - Le manifest declare maintenant la dependance, mais l'image doit encore l'installer durablement au build.
2. Decider si ALD doit rester uniquement en publication MQ directe ou recevoir un workflow de demande externe comme les autres referentiels.
3. Ajouter une configuration `bridge_entity` si les notifications doivent aussi alimenter un bridge specifique en plus de RabbitMQ.
4. Nettoyer les warnings Odoo non bloquants:
   - `siamu_glossary` non installable
   - labels dupliques
   - parametre `ondelete` inconnu sur certains champs produit

## 9. Deploiement test images - 2026-06-14

Objectif: disposer d'images pretes pour tester la persistance et la publication RefAMU.

Images construites:

| Image | Usage | Statut |
| --- | --- | --- |
| `liksoft/refamu-api:latest` | API proxy RefAMU | build OK, conteneur healthy |
| `liksoft/refamu-publisher:latest` | publication RabbitMQ | build OK, conteneur healthy |
| `liksoft/refamu-consumer:latest` | consommation RabbitMQ referentiels | build OK, conteneur healthy |
| `liksoft/refamu-patient-consumer:latest` | ingestion patient | build OK, conteneur healthy |
| `liksoft/likos:v16-0-4-refamu-test` | Odoo test avec `pika` integre | build OK, Odoo healthy |
| `liksoft/siamu-publisher-service:v1.0.0-refamu-test` | publisher initial sync corrige | build OK, discovery OK |

Image Odoo test:

- Fichier de build: `Dockerfile.odoo-refamu-test`
- Base: `liksoft/likos:v16-0-4`
- Ajout: `pika>=1.3.0`
- Verification dans le conteneur: `pika 1.4.1`

Services redeployes:

```text
refamu-proxy
refamu-rmq-publisher
refamu-rmq-consumer
refamu-patient-consumer
siamu_medical_ref-web-1
siamu_medical_ref-nginx-1
```

L'instance Odoo de test utilise actuellement:

```text
siamu_medical_ref-web-1 -> liksoft/likos:v16-0-4-refamu-test
```

Checks de sante verifies:

| Service | Endpoint / check | Resultat |
| --- | --- | --- |
| RefAMU proxy | `http://localhost:5001/api/v1/health` | healthy |
| RefAMU publisher | `http://localhost:8080/health` | healthy, RabbitMQ connecte |
| RefAMU consumer | `http://localhost:8081/health` | healthy, RabbitMQ connecte |
| RefAMU patient consumer | `http://localhost:8085/health` | healthy, RabbitMQ connecte |
| Odoo direct | `http://127.0.0.1:8069/web/health` dans le conteneur | `{"status": "pass"}` |
| Odoo via nginx | `https://localhost:10810/web/health` | `{"status": "pass"}` |
| Odoo web | `https://localhost:10810/web` | `303` vers `/web/login` |

Point d'attention deploiement:

- `siamu_medical_ref-nginx-1` a ete redemarre apres recreation du conteneur Odoo pour reprendre la nouvelle IP upstream.
- `siamu_medical_ref-siamu-publisher-1` redemarre en boucle car l'image `liksoft/siamu-publisher-service:v1.0.0` embarque une auto-discovery bugguee:
  - elle passe les options XML-RPC `attributes` et `limit` comme arguments positionnels au lieu de kwargs;
  - les erreurs sont silencieusement ignorees pendant la detection;
  - resultat: `Discovered 0 models with export_json`, alors que les modeles existent bien dans Odoo.
- Verification directe Odoo: les modules `siamu_refamu`, `siamu_medical_acts`, `siamu_medical_product`, `siamu_providers`, `siamu_prescribers`, `siamu_disease` sont installes.
- Verification XML-RPC directe: `export_json` repond sur les modeles suivants:
  - `siamu.ald.ref`
  - `siamu.disease.base`
  - `siamu.medical.act`
  - `siamu.medical.admission.act`
  - `siamu.medical.prescriber`
  - `siamu.medical.product`
  - `siamu.medical.provider`
- Le code local de `siamu_publisher_service/src/publisher.py` contient deja la correction de discovery; un test avec ce code monte dans le conteneur trouve bien les 7 modeles.
- Une image test corrigee a ete construite: `liksoft/siamu-publisher-service:v1.0.0-refamu-test`.
- Verification avec cette image, sans publication des donnees: `python src/cli.py discover` detecte les 7 modeles exportables.
- Ce service est separe du workflow de demandes externes teste via RefAMU proxy; il n'est pas bloquant pour tester actes, produits, sejours, prestataires, prescripteurs et maladies via le proxy.

Etat de readiness test:

- Backend RefAMU: pret.
- Odoo `siamu_medical_ref`: pret avec image test contenant `pika`.
- Workflow persistance/publication RefAMU: pret pour relancer les tests fonctionnels.
- ALD: persistance proxy et notification RabbitMQ operationnelles; l'ecran Odoo de demande ALD dedie reste hors perimetre du test courant.

## 10. Correction publisher initial sync - 2026-06-15

Probleme corrige:

- Le conteneur `siamu_medical_ref-siamu-publisher-1` utilisait `liksoft/siamu-publisher-service:v1.0.0`.
- Cette image contient une auto-discovery XML-RPC incorrecte: `limit` et `attributes` sont passes comme arguments positionnels au lieu de kwargs.
- Effet observe: le service detectait `0` modele `export_json` et redemarrait en boucle.

Correction appliquee pour les tests:

- Image corrigee construite: `liksoft/siamu-publisher-service:v1.0.0-refamu-test`.
- Override compose ajoute: `docker-compose.siamu-publisher-test.yml`.
- L'override force:
  - `image: liksoft/siamu-publisher-service:v1.0.0-refamu-test`
  - `restart: "no"`
  - `RUN_MODE: once`
  - `MODELS_TO_PUBLISH: siamu.medical.admission.act`

Validation:

```text
siamu.medical.admission.act: total=2, published=2, skipped=0, errors=0
TOTAL: 2 records published, 0 errors
```

Etat Docker apres correction:

```text
siamu_medical_ref-siamu-publisher-1 -> liksoft/siamu-publisher-service:v1.0.0-refamu-test -> Exited (0)
```

Trace Redis confirmee:

```text
siamu_publisher:siamu.medical.admission.act:1
siamu_publisher:siamu.medical.admission.act:3
```

Interpretation:

- `siamu_medical_ref` possede bien des modeles exportables.
- Le publisher corrige fonctionne.
- Le redemarrage en boucle est corrige en mode test par `restart: "no"`.
- La publication complete de tous les referentiels reste volontairement non lancee pour eviter d'envoyer environ 35k enregistrements sans validation explicite.

## 11. Correction ALD workflow proxy - 2026-06-15

Probleme:

- ALD etait present dans le bulk/export proxy (`ald_refs`) mais pas dans le routeur des demandes externes `refdata/<entity>/requests`.
- Un payload `entity=ald` n'etait donc pas persistable via le meme chemin que maladie, prestataire, prescripteur, acte, produit et sejour.

Correction:

- Ajout du builder `_build_ald_consumer_data`.
- Mapping ajoute:
  - `ald` / `alds` -> modele consumer `siamu.ald.ref`
  - `ald` / `alds` -> registre proxy `ald`
- Rebuild et redeploiement de `liksoft/refamu-api:latest` sur `refamu-proxy`.

Validation:

Payload test:

```text
entity=ald
code=ALD-CODEX-20260615
operation=create
```

Resultat proxy:

```text
stored=true
target.entity=ald
target.id=73879
published=true
```

Verification base:

```text
ald_refs.code=ALD-CODEX-20260615
publish_status=published
audit_logs.id=14
audit_logs.entity_type=ald
audit_logs.action=create
```

Verification RabbitMQ:

```text
Received notify request: siamu.ald.ref.create
Published to exchange='siamu.prestataire.prod.1'
event_type=data_change
sent=1
errors=0
```

Nettoyage:

- La ligne temporaire `ALD-CODEX-20260615` a ete supprimee de `ald_refs`.
- L'audit de test est conserve comme trace.

## 12. Test Odoo -> RefAMU Proxy creation/modification - 2026-06-15

Objectif:

- Tester une creation depuis Odoo via le workflow externe.
- Tester une modification depuis Odoo via le workflow externe.
- Verifier ou la donnee se positionne dans RefAMU Proxy.

Configuration Odoo utilisee:

```text
refamu.config.id=1
api_url=http://host.docker.internal:5001
api_username=admin
main_source=external
allow_local_fallback=false
```

Authentification Odoo -> RefAMU Proxy:

```text
refamu.config.action_authenticate -> succes
```

### Creation depuis Odoo

Demande Odoo:

```text
model=siamu.disease.new
request_id=2
code=CODOO0615
operation=create
```

Etat Odoo apres approbation:

```text
state=approved
external_status=sent
external_request_id=siamu_medical_ref:siamu.disease.new:2:create
```

Positionnement RefAMU Proxy:

```text
table=diseases
id=73677
code=CODOO0615
name=Maladie test creation Odoo 20260615
publish_status=published
```

Audit RefAMU Proxy:

```text
audit_logs.id=15
action=create
entity_type=diseases
entity_id=73677
```

### Modification depuis Odoo

Support local Odoo cree pour disposer d'un enregistrement source modifiable:

```text
model=siamu.disease.base
id=16204
code=CODOO0615
```

Demande Odoo:

```text
model=siamu.disease.edit
request_id=6
code=CODOO0615
operation=update
```

Etat Odoo apres approbation:

```text
state=approved
external_status=sent
external_request_id=siamu_medical_ref:siamu.disease.edit:6:update
```

Positionnement RefAMU Proxy apres modification:

```text
table=diseases
id=73677
code=CODOO0615
name=Maladie test MODIFIEE BIS depuis Odoo 20260615
description=Deuxieme modification depuis Odoo vers RefAMU proxy
symptoms=symptome modifie bis
is_longterm=false
publish_status=published
```

Trace technique stockee dans RefAMU Proxy:

```json
{
  "source_system": "siamu_medical_ref",
  "request_model": "siamu.disease.edit",
  "request_id": 6,
  "operation": "update",
  "target_record_id": 16204,
  "target_record_code": "CODOO0615"
}
```

Audit RefAMU Proxy:

```text
audit_logs.id=17
action=update
entity_type=diseases
entity_id=73677
```

Notification RabbitMQ:

```text
Received notify request: siamu.disease.base.update
id=siamu_medical_ref:siamu.disease.edit:6:update
Published to exchange='siamu.prestataire.prod.1'
event_type=data_change
model=siamu.disease.base
sent=1
errors=0
```

Chemin confirme:

```text
Odoo siamu.disease.new/edit
  -> action_submit
  -> action_approve
  -> refamu.config.send_reference_request
  -> POST /api/v2/admin/refdata/diseases/requests
  -> RefAMU Proxy table diseases
  -> audit_logs
  -> refamu-rmq-publisher /publish/notify
  -> RabbitMQ exchange siamu.prestataire.prod.1
```

Points observes:

- Le code RefAMU Proxy `diseases.code` est limite a 20 caracteres. Un premier test avec `CODEX-ODOO-CREATE-20260615` a echoue en base car le code etait trop long.
- En XML-RPC, `action_submit` retourne `None`, ce qui provoque un warning/exception de serialisation cote RPC. L'etat passe quand meme a `submitted`. L'UI Odoo peut ne pas etre affectee, mais pour les tests automatises il faudrait retourner `True`.
- La creation du support local Odoo a declenche le publisher direct Odoo `siamu_mq_publish`, qui tente RabbitMQ `172.30.0.102:5672` et timeoute. Ce flux est distinct du workflow RefAMU Proxy, qui a bien publie via `refamu-rmq-publisher`.

## 2026-06-15 - Retour RefAMU Proxy vers siamu_medical_ref: acte L232

### Constat utilisateur

Dans RefAMU Proxy, l'acte `L232` etait bien modifie:

```text
code=L232
label=(TEST EDIT) REEDUCATION D'UN PIED ...
chapter=PIED
refund_status=ENTENTE PREALABLE
```

Dans Odoo `siamu_medical_ref`, l'acte `L232` affichait encore l'ancien libelle.

### Diagnostic

Le flux Odoo -> RefAMU Proxy fonctionnait:

```text
Odoo demande de modification
  -> RefAMU Proxy /api/v2/admin/refdata/acts/requests
  -> table actes_medicaux
  -> refamu-rmq-publisher /publish/notify
  -> exchange RabbitMQ siamu.prestataire.prod.1
```

La publication RabbitMQ etait confirmee:

```text
Received notify request: siamu.medical.act.update
id=siamu_medical_ref:siamu.medical.act.edit:523:update
Published to exchange='siamu.prestataire.prod.1'
sent=1
errors=0
```

Le blocage etait cote consommation:

- aucune queue durable n'etait liee a `siamu.prestataire.prod.1` au moment de la publication;
- le message fanout initial a donc ete perdu;
- l'ancien consumer `siamu-external-siamu-ref-consumer-1` etait arrete et configurait l'ancien exchange `siamu_export_json`, pas `siamu.prestataire.prod.1`;
- l'image consumer generique `liksoft/siamu-consumer-service:v1.1.0` n'etait pas adaptee au schema local `siamu_medical_ref` pour `siamu.medical.act`:
  - elle cherchait/ecrivait `external_id`, champ absent dans cette base;
  - elle ecrivait `category` et `group`, alors que la table locale expose `category_id`, `group_id` et `chapter`.

### Corrections appliquees

Fichiers ajoutes/modifies:

```text
admin_api.py
docker-compose.siamu-consumer-test.yml
/Users/siliconminds/dev/siamu_medical_ref/siamu_consumer_service/src/handlers/medical_act_handler.py
```

Corrections:

- `admin_api.py`: le payload consumer pour les actes contient maintenant `name`, `code`, `refund_status`, `status`, `chapter/category`, `active`.
- `siamu_medical_ref/siamu_consumer_service/src/handlers/medical_act_handler.py`: handler adapte directement dans le module source au schema local Odoo:
  - identification par `name` uniquement;
  - override de `_find_existing_record()` pour ignorer `external_id` meme si le payload le contient;
  - ecriture limitee aux champs existants: `name`, `label`, `refund_status`, `description`, `active`, `chapter`;
  - pas de champ `external_id`, `category` ou `group`.
- L'image `liksoft/siamu-consumer-service:v1.1.1-refamu-test` se build maintenant directement depuis `/Users/siliconminds/dev/siamu_medical_ref/siamu_consumer_service`.
- `docker-compose.siamu-consumer-test.yml`: service durable de test:

```text
container=siamu_medical_ref-refamu-consumer
image=liksoft/siamu-consumer-service:v1.1.1-refamu-test
exchange=siamu.prestataire.prod.1
queue=siamu_medical_ref_refamu_queue
odoo_url=http://web:8069
odoo_database=db-ref-prod
odoo_user=APP_USER_SIAMU
```

L'utilisateur technique `APP_USER_SIAMU` a ete configure pour XML-RPC avec le mot de passe de test `RefamuTest2026!`.

### Verification L232

Republication de `L232` apres demarrage du consumer. Le test final a volontairement inclus `external_id=L232` pour verifier le comportement du prochain flux reel Odoo -> RefAMU Proxy.

```text
refamu-rmq-publisher /publish/notify
  -> RabbitMQ exchange siamu.prestataire.prod.1
  -> queue siamu_medical_ref_refamu_queue
  -> siamu_medical_ref-refamu-consumer
  -> XML-RPC Odoo siamu.medical.act.write()
```

Logs consumer:

```text
Processing: siamu.medical.act (id=manual:L232:update4, method=write)
Updated siamu.medical.act id=6874
Successfully processed: siamu.medical.act (id=manual:L232:update4)
```

Etat Odoo final:

```text
id=6874
name=L232
label=(TEST EDIT) REEDUCATION D'UN PIED (A L'EXCLUSION DE L'ARTICULATION TIBIOTARSIENNE) EN RELATION AVEC UNE INTERVENTION CHIRURGICALE SUR L'AVANT-PIED PAR SEANCE D'UNE DUREE DE 30 MINUTES
refund_status=ENTENTE PREALABLE
chapter=PIED
write_date=2026-06-15 03:40:44.931138
```

Etat RabbitMQ final:

```text
siamu_medical_ref_refamu_queue      messages=0 unacked=0 consumers=1
siamu_medical_ref_refamu_queue_dlq  messages=0 unacked=0 consumers=0
```

### Commandes utiles

Demarrer le consumer de test:

```bash
docker compose -f docker-compose.siamu-consumer-test.yml up -d
```

Verifier les logs:

```bash
docker logs --tail 120 siamu_medical_ref-refamu-consumer
```

Verifier la queue:

```bash
docker exec rabbitmq-management rabbitmqctl list_queues -p refamu name messages messages_unacknowledged consumers | rg 'siamu_medical_ref_refamu_queue|name'
```

Verifier L232 dans Odoo:

```bash
docker exec siamu_medical_ref-db-1 psql -U liksoft -d db-ref-prod -c "select id, name, label, refund_status, chapter, write_date from siamu_medical_act where name='L232';"
```

## 2026-06-15 - Build images deploiement test et guide HTML

Images `siamu_medical_ref` buildées localement:

```text
liksoft/likos:v16-0-4-refamu-test
liksoft/siamu-publisher-service:v1.0.0-refamu-test
liksoft/siamu-consumer-service:v1.1.1-refamu-test
```

Images RefAMU Proxy rebuildées localement:

```text
liksoft/refamu-api:latest
liksoft/refamu-web:latest
liksoft/refamu-publisher:latest
liksoft/refamu-consumer:latest
liksoft/refamu-patient-consumer:latest
```

Guide HTML cree:

```text
deployment-guide-siamu-refamu.html
```

Le guide couvre:

- images et tags a deployer;
- commandes de build;
- demarrage RefAMU Proxy;
- demarrage Odoo `siamu_medical_ref`;
- consumer retour RefAMU vers Odoo;
- configuration RabbitMQ;
- test fonctionnel `L232`;
- commandes de diagnostic.

## 2026-06-15 - Correction RabbitMQ local Odoo

Le publisher Odoo `siamu_mq_publish` pointait vers l'ancienne adresse `172.30.0.102:5672`.
En local, la configuration active est maintenant:

```text
mq_host=host.docker.internal
mq_port=5672
mq_virtual_host=medref
mq_username=supermeister
exchange_name=siamu_export_json
exchange_type=fanout
```

RabbitMQ local a ete prepare avec:

```text
vhost=medref
exchange=siamu_export_json
type=fanout
durable=true
permissions supermeister=.* .* .*
```

Verification:

```text
AMQP depuis le conteneur Odoo: OK
write XML-RPC sur siamu.medical.act L232: 0.027s
log Odoo: Published write event for siamu.medical.act (id=6874) to MQ
```

Le timeout d'environ 30 secondes observe avant la correction n'est plus present.

## 2026-06-16 - Clarification type prestataire / niveau / regime

Correction appliquee dans le module Odoo `siamu_refamu` pour eviter la confusion
entre trois notions distinctes:

```text
type prestataire = USP, CHU, CHR, PHARMACIE, etc.
niveau de soins  = niveau 0, 1, 2, 3, 4
regime AMU       = AMU CNSS / AMU TNS
```

Changements:

- `refamu.type.mapping` est presente comme mapping type prestataire + niveau,
  et non plus comme simple mapping type -> niveau.
- Les creations futures de niveaux passent par `reference` (`Niveau 0`,
  `Niveau 1`, etc.) au lieu de creer un niveau portant le libelle du type
  prestataire.
- Les vues de mapping affichent d'abord le type prestataire, puis le niveau de
  soins.
- Les boutons manuels `Synchroniser via RefAMU` et `Envoyer vers RefAMU` sont
  reserves au groupe technique `base.group_system`.
- Upgrade Odoo `siamu_refamu` effectue avec succes.

Points de vigilance:

- Les anciens doublons historiques dans `siamu.provider.type` et
  `siamu.medical.level` n'ont pas ete migres automatiquement.
- `siamu_provider_level` reste vide; l'historique d'evolution du niveau des
  prestataires n'est pas encore alimente.

## 2026-06-16 - Versioning images test linux/amd64

Tag de release retenu:

```text
refamu-test-20260616.1
```

Fichier cree:

```text
release.env
```

Contenu fonctionnel:

```text
REFAMU_VERSION=refamu-test-20260616.1
SIAMU_ODOO_VERSION=v16-0-4-refamu-test-20260616.1
SIAMU_PUBLISHER_VERSION=v1.0.0-refamu-test-20260616.1
SIAMU_CONSUMER_VERSION=v1.1.1-refamu-test-20260616.1
TARGET_PLATFORM=linux/amd64
```

Images construites et chargees localement en `linux/amd64`:

```text
liksoft/refamu-api:refamu-test-20260616.1
liksoft/refamu-web:refamu-test-20260616.1
liksoft/refamu-publisher:refamu-test-20260616.1
liksoft/refamu-consumer:refamu-test-20260616.1
liksoft/refamu-patient-consumer:refamu-test-20260616.1
liksoft/likos:v16-0-4-refamu-test-20260616.1
liksoft/siamu-publisher-service:v1.0.0-refamu-test-20260616.1
liksoft/siamu-consumer-service:v1.1.1-refamu-test-20260616.1
```

Verification effectuee:

```text
docker image inspect -> linux/amd64 pour les 8 images
docker compose --env-file release.env config --images -> tags RefAMU OK
docker compose --env-file release.env -f docker-compose.deploy.yml config --images -> tags RefAMU OK
docker compose --env-file release.env -f docker-compose.siamu-consumer-test.yml config --images -> tag consumer SIAMU OK
docker compose --env-file release.env -f docker-compose.siamu-publisher-test.yml config --images -> tag publisher SIAMU OK
docker compose --env-file ../proxy-prestaplus/release.env config --images dans siamu_medical_ref -> tags Odoo/SIAMU OK
```

Precision locale:

```text
local.env   -> execution locale Mac/Docker Desktop en linux/arm64
release.env -> images deploiement serveur en linux/amd64
```

Le runtime local a ete remis sur les tags arm64:

```text
liksoft/refamu-api:latest
liksoft/refamu-web:latest
liksoft/refamu-publisher:latest
liksoft/refamu-consumer:latest
liksoft/refamu-patient-consumer:latest
liksoft/likos:v16-0-4-refamu-test
liksoft/siamu-consumer-service:v1.1.1-refamu-test
```
