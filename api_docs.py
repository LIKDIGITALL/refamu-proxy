"""
API Documentation — Swagger UI + OpenAPI 3.0 spec
===================================================
Serves interactive API docs for external consumers (prestataires).
Only documents public read endpoints; does NOT expose admin/import routes.
"""

from flask import Blueprint, jsonify, render_template_string

docs_bp = Blueprint("api_docs", __name__)

# ---------------------------------------------------------------------------
# Swagger UI (CDN-based)
# ---------------------------------------------------------------------------

SWAGGER_HTML = """<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="UTF-8">
  <title>API ReferAMU — Documentation</title>
  <link rel="stylesheet" href="https://unpkg.com/swagger-ui-dist@5.11.0/swagger-ui.css">
  <style>
    body { margin: 0; background: #fafafa; }
    .topbar { display: none; }
  </style>
</head>
<body>
  <div id="swagger-ui"></div>
  <script src="https://unpkg.com/swagger-ui-dist@5.11.0/swagger-ui-bundle.js"></script>
  <script>
    SwaggerUIBundle({
      url: '/api/docs/openapi.json',
      dom_id: '#swagger-ui',
      deepLinking: true,
      presets: [SwaggerUIBundle.presets.apis, SwaggerUIBundle.SwaggerUIStandalonePreset],
      layout: 'BaseLayout',
    });
  </script>
</body>
</html>"""


@docs_bp.route("/api/docs")
def swagger_ui():
    return render_template_string(SWAGGER_HTML)


# ---------------------------------------------------------------------------
# OpenAPI 3.0 spec
# ---------------------------------------------------------------------------

@docs_bp.route("/api/docs/openapi.json")
def openapi_spec():
    spec = {
        "openapi": "3.0.3",
        "info": {
            "title": "API ReferAMU",
            "version": "2.0.0",
            "description": (
                "API de consultation des référentiels de l'Assurance Maladie Universelle (AMU) au Togo.\n\n"
                "Deux référentiels sont disponibles :\n"
                "- **CNSS** — Nomenclature CNSS (actes médicaux, produits pharmaceutiques, tarifs, séjours, prestataires, prescripteurs)\n"
                "- **TNS** — Nomenclature TNS (actes médicaux, produits de santé, tarifs hospitalisation, groupes)\n\n"
                "## Authentification\n\n"
                "Toutes les requêtes doivent inclure un en-tête `X-API-Key` :\n"
                "```\n"
                "X-API-Key: sk_live_votre_cle_ici\n"
                "```\n"
                "Les clés API sont fournies par l'administrateur INAM. "
                "Elles permettent uniquement la **lecture** des données (méthodes GET).\n\n"
                "## Format de réponse\n\n"
                "Toutes les réponses suivent le même format :\n"
                "```json\n"
                '{\n'
                '  "success": true,\n'
                '  "message": "OK",\n'
                '  "code": 200,\n'
                '  "timestamp": "2025-01-01T00:00:00Z",\n'
                '  "data": { ... }\n'
                '}\n'
                "```\n"
            ),
            "contact": {"name": "INAM — Support technique"},
        },
        "servers": [{"url": "/", "description": "Serveur courant"}],
        "security": [{"ApiKeyAuth": []}],
        "components": {
            "securitySchemes": {
                "ApiKeyAuth": {
                    "type": "apiKey",
                    "in": "header",
                    "name": "X-API-Key",
                    "description": "Clé API fournie par l'administrateur (format : sk_live_xxx)",
                },
            },
            "schemas": {
                "ApiResponse": {
                    "type": "object",
                    "properties": {
                        "success": {"type": "boolean"},
                        "message": {"type": "string"},
                        "code": {"type": "integer"},
                        "timestamp": {"type": "string", "format": "date-time"},
                        "data": {},
                    },
                },
                "PaginatedList": {
                    "type": "object",
                    "properties": {
                        "items": {"type": "array", "items": {}},
                        "total": {"type": "integer"},
                        "page": {"type": "integer"},
                        "page_size": {"type": "integer"},
                        "total_pages": {"type": "integer"},
                    },
                },
            },
            "parameters": {
                "page": {
                    "name": "page",
                    "in": "query",
                    "schema": {"type": "integer", "default": 1},
                    "description": "Numéro de page",
                },
                "page_size": {
                    "name": "page_size",
                    "in": "query",
                    "schema": {"type": "integer", "default": 20, "maximum": 100},
                    "description": "Nombre d'éléments par page (max 100)",
                },
                "search": {
                    "name": "search",
                    "in": "query",
                    "schema": {"type": "string"},
                    "description": "Terme de recherche (recherche dans le code et le libellé)",
                },
            },
        },
        "tags": [
            {"name": "CNSS — Actes médicaux", "description": "Nomenclature des actes médicaux CNSS"},
            {"name": "CNSS — Produits pharmaceutiques", "description": "Nomenclature des produits pharmaceutiques CNSS"},
            {"name": "CNSS — Séjours hospitaliers", "description": "Tarifs des séjours hospitaliers CNSS"},
            {"name": "CNSS — Prestataires", "description": "Prestataires conventionnés"},
            {"name": "CNSS — Prescripteurs", "description": "Prescripteurs conventionnés"},
            {"name": "CNSS — Recherche", "description": "Recherche globale CNSS"},
            {"name": "CNSS — Statistiques", "description": "Statistiques globales CNSS"},
            {"name": "TNS — Actes médicaux", "description": "Nomenclature des actes médicaux TNS"},
            {"name": "TNS — Produits de santé", "description": "Produits de santé TNS"},
            {"name": "TNS — Catégories", "description": "Catégories d'actes TNS"},
            {"name": "TNS — Groupes", "description": "Groupes et hiérarchies TNS"},
            {"name": "TNS — Hospitalisation", "description": "Tarifs et simulation hospitalisation TNS"},
            {"name": "TNS — Recherche", "description": "Recherche globale TNS"},
            {"name": "TNS — Statistiques", "description": "Statistiques globales TNS"},
            {"name": "Authentification", "description": "Vérification de l'authentification"},
        ],
        "paths": _build_paths(),
    }
    return jsonify(spec)


def _build_paths():
    """Build all path definitions for the OpenAPI spec."""
    paths = {}

    # -----------------------------------------------------------------------
    # Auth
    # -----------------------------------------------------------------------
    paths["/api/v1/auth/me"] = {
        "get": {
            "tags": ["Authentification"],
            "summary": "Vérifier l'authentification",
            "description": "Retourne les informations de l'utilisateur authentifié. Utile pour vérifier que la clé API est valide.",
            "responses": _ok_response("Informations utilisateur"),
        }
    }

    # -----------------------------------------------------------------------
    # CNSS — Actes médicaux
    # -----------------------------------------------------------------------
    paths["/api/v2/db/actes"] = {
        "get": {
            "tags": ["CNSS — Actes médicaux"],
            "summary": "Liste des actes médicaux",
            "description": "Retourne la liste paginée des actes médicaux CNSS avec filtres optionnels.",
            "parameters": [
                _ref_param("page"), _ref_param("page_size"), _ref_param("search"),
                _query_param("code", "string", "Filtrer par code"),
                _query_param("chapitre", "string", "Filtrer par chapitre"),
                _query_param("statut", "string", "Filtrer par statut (P, D, …)"),
                _query_param("titre", "string", "Filtrer par titre"),
            ],
            "responses": _ok_response("Liste paginée des actes médicaux"),
        }
    }
    paths["/api/v2/db/actes/{code}"] = {
        "get": {
            "tags": ["CNSS — Actes médicaux"],
            "summary": "Détail d'un acte médical",
            "description": "Retourne les détails complets d'un acte médical par son code, incluant les tarifs actifs.",
            "parameters": [_path_param("code", "Code de l'acte médical")],
            "responses": _ok_response("Détail de l'acte médical"),
        }
    }
    paths["/api/v2/db/actes/chapitres"] = {
        "get": {
            "tags": ["CNSS — Actes médicaux"],
            "summary": "Liste des chapitres",
            "description": "Retourne la liste des chapitres distincts pour le filtrage.",
            "responses": _ok_response("Liste des chapitres"),
        }
    }
    paths["/api/v2/db/actes/statuts"] = {
        "get": {
            "tags": ["CNSS — Actes médicaux"],
            "summary": "Liste des statuts",
            "description": "Retourne la liste des statuts distincts des actes.",
            "responses": _ok_response("Liste des statuts"),
        }
    }

    # -----------------------------------------------------------------------
    # CNSS — Produits pharmaceutiques
    # -----------------------------------------------------------------------
    paths["/api/v2/db/produits"] = {
        "get": {
            "tags": ["CNSS — Produits pharmaceutiques"],
            "summary": "Liste des produits pharmaceutiques",
            "description": "Retourne la liste paginée des produits pharmaceutiques CNSS avec filtres optionnels.",
            "parameters": [
                _ref_param("page"), _ref_param("page_size"), _ref_param("search"),
                _query_param("code", "string", "Filtrer par code"),
                _query_param("forme", "string", "Filtrer par forme pharmaceutique"),
                _query_param("type", "string", "Filtrer par type de médicament"),
            ],
            "responses": _ok_response("Liste paginée des produits"),
        }
    }
    paths["/api/v2/db/produits/{code}"] = {
        "get": {
            "tags": ["CNSS — Produits pharmaceutiques"],
            "summary": "Détail d'un produit pharmaceutique",
            "parameters": [_path_param("code", "Code du produit")],
            "responses": _ok_response("Détail du produit"),
        }
    }

    # -----------------------------------------------------------------------
    # CNSS — Séjours hospitaliers
    # -----------------------------------------------------------------------
    paths["/api/v2/db/sejours"] = {
        "get": {
            "tags": ["CNSS — Séjours hospitaliers"],
            "summary": "Liste des tarifs de séjours hospitaliers",
            "description": "Retourne les tarifs des séjours hospitaliers CNSS par type de prestataire et catégorie de chambre.",
            "parameters": [
                _ref_param("page"), _ref_param("page_size"),
                _query_param("type_prestataire", "string", "Filtrer par type de prestataire"),
                _query_param("salle", "string", "Filtrer par salle d'hospitalisation"),
            ],
            "responses": _ok_response("Liste paginée des séjours"),
        }
    }
    paths["/api/v2/db/sejours/types"] = {
        "get": {
            "tags": ["CNSS — Séjours hospitaliers"],
            "summary": "Types de prestataires pour séjours",
            "responses": _ok_response("Liste des types de prestataires"),
        }
    }
    paths["/api/v2/db/sejours/salles"] = {
        "get": {
            "tags": ["CNSS — Séjours hospitaliers"],
            "summary": "Salles d'hospitalisation",
            "responses": _ok_response("Liste des salles"),
        }
    }
    paths["/api/v2/db/sejours/simuler"] = {
        "get": {
            "tags": ["CNSS — Séjours hospitaliers"],
            "summary": "Simuler un séjour hospitalier",
            "description": "Calcule la prise en charge pour un séjour hospitalier donné.",
            "parameters": [
                _query_param("type_prestataire", "string", "Type de prestataire", required=True),
                _query_param("salle", "string", "Salle d'hospitalisation", required=True),
                _query_param("duree", "integer", "Durée du séjour en jours", required=True),
            ],
            "responses": _ok_response("Résultat de la simulation"),
        }
    }

    # -----------------------------------------------------------------------
    # CNSS — Prestataires
    # -----------------------------------------------------------------------
    paths["/api/v2/db/prestataires"] = {
        "get": {
            "tags": ["CNSS — Prestataires"],
            "summary": "Liste des prestataires conventionnés",
            "parameters": [
                _ref_param("page"), _ref_param("page_size"), _ref_param("search"),
                _query_param("type", "string", "Filtrer par type de prestataire"),
                _query_param("region", "string", "Filtrer par région"),
            ],
            "responses": _ok_response("Liste paginée des prestataires"),
        }
    }
    paths["/api/v2/db/prestataires/{code}"] = {
        "get": {
            "tags": ["CNSS — Prestataires"],
            "summary": "Détail d'un prestataire",
            "parameters": [_path_param("code", "Code du prestataire")],
            "responses": _ok_response("Détail du prestataire"),
        }
    }
    paths["/api/v2/db/prestataires/types"] = {
        "get": {
            "tags": ["CNSS — Prestataires"],
            "summary": "Types de prestataires",
            "responses": _ok_response("Liste des types"),
        }
    }
    paths["/api/v2/db/prestataires/regions"] = {
        "get": {
            "tags": ["CNSS — Prestataires"],
            "summary": "Régions des prestataires",
            "responses": _ok_response("Liste des régions"),
        }
    }

    # -----------------------------------------------------------------------
    # CNSS — Prescripteurs
    # -----------------------------------------------------------------------
    paths["/api/v2/db/prescripteurs"] = {
        "get": {
            "tags": ["CNSS — Prescripteurs"],
            "summary": "Liste des prescripteurs",
            "parameters": [
                _ref_param("page"), _ref_param("page_size"), _ref_param("search"),
                _query_param("specialite", "string", "Filtrer par spécialité"),
                _query_param("corps", "string", "Filtrer par corps"),
            ],
            "responses": _ok_response("Liste paginée des prescripteurs"),
        }
    }
    paths["/api/v2/db/prescripteurs/{code}"] = {
        "get": {
            "tags": ["CNSS — Prescripteurs"],
            "summary": "Détail d'un prescripteur",
            "parameters": [_path_param("code", "Code du prescripteur")],
            "responses": _ok_response("Détail du prescripteur"),
        }
    }
    paths["/api/v2/db/prescripteurs/specialites"] = {
        "get": {
            "tags": ["CNSS — Prescripteurs"],
            "summary": "Spécialités des prescripteurs",
            "responses": _ok_response("Liste des spécialités"),
        }
    }
    paths["/api/v2/db/prescripteurs/corps"] = {
        "get": {
            "tags": ["CNSS — Prescripteurs"],
            "summary": "Corps des prescripteurs",
            "responses": _ok_response("Liste des corps"),
        }
    }

    # -----------------------------------------------------------------------
    # CNSS — Recherche & Statistiques
    # -----------------------------------------------------------------------
    paths["/api/v2/db/search"] = {
        "get": {
            "tags": ["CNSS — Recherche"],
            "summary": "Recherche globale",
            "description": "Recherche simultanée dans les actes médicaux et produits pharmaceutiques CNSS.",
            "parameters": [
                _query_param("q", "string", "Terme de recherche", required=True),
                _ref_param("page"), _ref_param("page_size"),
            ],
            "responses": _ok_response("Résultats de recherche (actes + produits)"),
        }
    }
    paths["/api/v2/db/stats"] = {
        "get": {
            "tags": ["CNSS — Statistiques"],
            "summary": "Statistiques globales CNSS",
            "description": "Retourne les compteurs globaux : nombre d'actes, produits, prestataires, prescripteurs, etc.",
            "responses": _ok_response("Statistiques"),
        }
    }

    # -----------------------------------------------------------------------
    # TNS — Catégories
    # -----------------------------------------------------------------------
    paths["/api/v2/tns/categories"] = {
        "get": {
            "tags": ["TNS — Catégories"],
            "summary": "Liste des catégories d'actes",
            "parameters": [
                _query_param("type", "string", "Filtrer par type (LABO, IMAGERIE, HOSPITALISATION, …)"),
                _query_param("parent_id", "integer", "Filtrer par catégorie parente"),
            ],
            "responses": _ok_response("Liste des catégories"),
        }
    }
    paths["/api/v2/tns/categories/tree"] = {
        "get": {
            "tags": ["TNS — Catégories"],
            "summary": "Arborescence des catégories",
            "description": "Retourne les catégories sous forme d'arbre hiérarchique avec le nombre d'actes par catégorie.",
            "parameters": [
                _query_param("type", "string", "Filtrer par type de catégorie"),
            ],
            "responses": _ok_response("Arborescence des catégories"),
        }
    }

    # -----------------------------------------------------------------------
    # TNS — Groupes
    # -----------------------------------------------------------------------
    paths["/api/v2/tns/groupes/source-types"] = {
        "get": {
            "tags": ["TNS — Groupes"],
            "summary": "Types de sources des groupes",
            "responses": _ok_response("Liste des types de sources"),
        }
    }
    paths["/api/v2/tns/groupes/tree"] = {
        "get": {
            "tags": ["TNS — Groupes"],
            "summary": "Arborescence des groupes",
            "parameters": [
                _query_param("source_type", "string", "Filtrer par type de source"),
                _query_param("include_hidden", "boolean", "Inclure les groupes masqués (défaut: false)"),
            ],
            "responses": _ok_response("Arborescence des groupes"),
        }
    }
    paths["/api/v2/tns/groupes/{id}"] = {
        "get": {
            "tags": ["TNS — Groupes"],
            "summary": "Détail d'un groupe",
            "description": "Retourne les détails d'un groupe avec ses sous-groupes et le fil d'Ariane.",
            "parameters": [_path_param("id", "ID du groupe")],
            "responses": _ok_response("Détail du groupe"),
        }
    }
    paths["/api/v2/tns/groupes/{id}/actes"] = {
        "get": {
            "tags": ["TNS — Groupes"],
            "summary": "Actes d'un groupe",
            "description": "Retourne les actes médicaux appartenant à un groupe (et ses sous-groupes).",
            "parameters": [
                _path_param("id", "ID du groupe"),
                _ref_param("page"), _ref_param("page_size"),
                _query_param("include_children", "boolean", "Inclure les sous-groupes (défaut: true)"),
            ],
            "responses": _ok_response("Liste paginée des actes du groupe"),
        }
    }

    # -----------------------------------------------------------------------
    # TNS — Actes médicaux
    # -----------------------------------------------------------------------
    paths["/api/v2/tns/actes"] = {
        "get": {
            "tags": ["TNS — Actes médicaux"],
            "summary": "Liste des actes médicaux TNS",
            "description": "Retourne la liste paginée des actes médicaux TNS avec filtres optionnels.",
            "parameters": [
                _ref_param("page"), _ref_param("page_size"), _ref_param("search"),
                _query_param("category_id", "integer", "Filtrer par catégorie"),
                _query_param("type_prestataire", "string", "Filtrer par type de prestataire"),
                _query_param("code", "string", "Filtrer par code"),
                _query_param("groupe_id", "integer", "Filtrer par groupe"),
                _query_param("exclude_hospitalisation", "boolean", "Exclure les actes d'hospitalisation"),
                _query_param("view_mode", "string", "Mode d'affichage : code (défaut) ou sections"),
                _query_param("actif", "string", "Filtrer par statut actif (true/false, défaut: true)"),
            ],
            "responses": _ok_response("Liste paginée des actes TNS"),
        }
    }
    paths["/api/v2/tns/actes/types-prestataires"] = {
        "get": {
            "tags": ["TNS — Actes médicaux"],
            "summary": "Types de prestataires (TNS)",
            "responses": _ok_response("Liste des types de prestataires"),
        }
    }
    paths["/api/v2/tns/actes/{id}"] = {
        "get": {
            "tags": ["TNS — Actes médicaux"],
            "summary": "Détail d'un acte TNS",
            "description": "Retourne les détails complets d'un acte TNS, incluant tarifs, groupes et détails hospitalisation.",
            "parameters": [_path_param("id", "ID de l'acte")],
            "responses": _ok_response("Détail de l'acte TNS"),
        }
    }
    paths["/api/v2/tns/actes/{id}/prix"] = {
        "get": {
            "tags": ["TNS — Actes médicaux"],
            "summary": "Prix actuel d'un acte",
            "description": "Retourne le prix en vigueur à une date donnée.",
            "parameters": [
                _path_param("id", "ID de l'acte"),
                _query_param("type_prestataire", "string", "Type de prestataire"),
                _query_param("date", "string", "Date au format YYYY-MM-DD (défaut: aujourd'hui)"),
            ],
            "responses": _ok_response("Prix de l'acte"),
        }
    }
    paths["/api/v2/tns/actes/{id}/historique-prix"] = {
        "get": {
            "tags": ["TNS — Actes médicaux"],
            "summary": "Historique des prix d'un acte",
            "parameters": [
                _path_param("id", "ID de l'acte"),
                _query_param("type_prestataire", "string", "Filtrer par type de prestataire"),
            ],
            "responses": _ok_response("Historique des prix"),
        }
    }
    paths["/api/v2/tns/actes/{id}/evolution-prix"] = {
        "get": {
            "tags": ["TNS — Actes médicaux"],
            "summary": "Évolution des prix d'un acte",
            "description": "Retourne l'évolution chronologique des prix pour graphique.",
            "parameters": [
                _path_param("id", "ID de l'acte"),
                _query_param("type_prestataire", "string", "Filtrer par type de prestataire"),
            ],
            "responses": _ok_response("Évolution des prix"),
        }
    }

    # -----------------------------------------------------------------------
    # TNS — Produits de santé
    # -----------------------------------------------------------------------
    paths["/api/v2/tns/produits"] = {
        "get": {
            "tags": ["TNS — Produits de santé"],
            "summary": "Liste des produits de santé TNS",
            "parameters": [
                _ref_param("page"), _ref_param("page_size"), _ref_param("search"),
                _query_param("code", "string", "Filtrer par code produit"),
                _query_param("classe", "string", "Filtrer par classe pharmacothérapeutique"),
                _query_param("forme", "string", "Filtrer par forme"),
                _query_param("type_produit", "string", "Filtrer par type de produit"),
                _query_param("actif", "string", "Filtrer par statut actif (true/false, défaut: true)"),
            ],
            "responses": _ok_response("Liste paginée des produits TNS"),
        }
    }
    paths["/api/v2/tns/produits/classes"] = {
        "get": {
            "tags": ["TNS — Produits de santé"],
            "summary": "Classes pharmacothérapeutiques",
            "responses": _ok_response("Liste des classes"),
        }
    }
    paths["/api/v2/tns/produits/formes"] = {
        "get": {
            "tags": ["TNS — Produits de santé"],
            "summary": "Formes pharmaceutiques",
            "responses": _ok_response("Liste des formes"),
        }
    }
    paths["/api/v2/tns/produits/{id}"] = {
        "get": {
            "tags": ["TNS — Produits de santé"],
            "summary": "Détail d'un produit de santé",
            "parameters": [_path_param("id", "ID du produit")],
            "responses": _ok_response("Détail du produit"),
        }
    }
    paths["/api/v2/tns/produits/{id}/prix"] = {
        "get": {
            "tags": ["TNS — Produits de santé"],
            "summary": "Prix actuel d'un produit",
            "parameters": [
                _path_param("id", "ID du produit"),
                _query_param("date", "string", "Date au format YYYY-MM-DD"),
            ],
            "responses": _ok_response("Prix du produit"),
        }
    }
    paths["/api/v2/tns/produits/{id}/historique-prix"] = {
        "get": {
            "tags": ["TNS — Produits de santé"],
            "summary": "Historique des prix d'un produit",
            "parameters": [_path_param("id", "ID du produit")],
            "responses": _ok_response("Historique des prix"),
        }
    }
    paths["/api/v2/tns/produits/{id}/evolution-prix"] = {
        "get": {
            "tags": ["TNS — Produits de santé"],
            "summary": "Évolution des prix d'un produit",
            "parameters": [_path_param("id", "ID du produit")],
            "responses": _ok_response("Évolution des prix"),
        }
    }

    # -----------------------------------------------------------------------
    # TNS — Hospitalisation
    # -----------------------------------------------------------------------
    paths["/api/v2/tns/hospitalisation/options"] = {
        "get": {
            "tags": ["TNS — Hospitalisation"],
            "summary": "Options disponibles pour l'hospitalisation",
            "description": "Retourne les types de prestataires, types de commodités et plages de lits disponibles.",
            "responses": _ok_response("Options d'hospitalisation"),
        }
    }
    paths["/api/v2/tns/hospitalisation/tarifs"] = {
        "get": {
            "tags": ["TNS — Hospitalisation"],
            "summary": "Simuler un tarif d'hospitalisation",
            "parameters": [
                _query_param("type_prestataire", "string", "Type de prestataire", required=True),
                _query_param("type_commodite", "string", "Type de commodité", required=True),
                _query_param("nombre_lits", "integer", "Nombre de lits (défaut: 1)"),
                _query_param("duree_sejour", "integer", "Durée du séjour en jours (défaut: 1)"),
                _query_param("prix_journalier_prestataire", "number", "Prix journalier du prestataire"),
                _query_param("date", "string", "Date au format YYYY-MM-DD"),
            ],
            "responses": _ok_response("Résultat de la simulation"),
        }
    }
    paths["/api/v2/tns/hospitalisation/liste"] = {
        "get": {
            "tags": ["TNS — Hospitalisation"],
            "summary": "Liste des tarifs d'hospitalisation",
            "parameters": [
                _query_param("type_prestataire", "string", "Filtrer par type de prestataire"),
                _query_param("type_commodite", "string", "Filtrer par type de commodité"),
                _ref_param("page"), _ref_param("page_size"),
            ],
            "responses": _ok_response("Liste des tarifs"),
        }
    }
    paths["/api/v2/tns/hospitalisation/actes/options"] = {
        "get": {
            "tags": ["TNS — Hospitalisation"],
            "summary": "Options pour simulation d'actes hospitaliers",
            "responses": _ok_response("Options des actes hospitaliers"),
        }
    }
    paths["/api/v2/tns/hospitalisation/actes/simuler"] = {
        "get": {
            "tags": ["TNS — Hospitalisation"],
            "summary": "Simuler un acte hospitalier",
            "parameters": [
                _query_param("acte_id", "integer", "ID de l'acte", required=True),
                _query_param("type_prestataire", "string", "Type de prestataire"),
                _query_param("prix_prestataire", "number", "Prix du prestataire"),
                _query_param("quantite", "integer", "Quantité (défaut: 1)"),
                _query_param("date", "string", "Date au format YYYY-MM-DD"),
            ],
            "responses": _ok_response("Résultat de la simulation"),
        }
    }

    # -----------------------------------------------------------------------
    # TNS — Recherche & Statistiques
    # -----------------------------------------------------------------------
    paths["/api/v2/tns/search"] = {
        "get": {
            "tags": ["TNS — Recherche"],
            "summary": "Recherche globale TNS",
            "description": "Recherche simultanée dans les actes médicaux et produits de santé TNS.",
            "parameters": [
                _query_param("q", "string", "Terme de recherche", required=True),
                _ref_param("page"), _ref_param("page_size"),
                _query_param("type", "string", "Type de résultat : all (défaut), actes, produits"),
            ],
            "responses": _ok_response("Résultats de recherche"),
        }
    }
    paths["/api/v2/tns/search/suggestions"] = {
        "get": {
            "tags": ["TNS — Recherche"],
            "summary": "Suggestions de recherche",
            "description": "Retourne des suggestions d'auto-complétion basées sur les codes et libellés.",
            "parameters": [
                _query_param("q", "string", "Début du terme de recherche", required=True),
                _query_param("limit", "integer", "Nombre maximum de suggestions (défaut: 10, max: 20)"),
            ],
            "responses": _ok_response("Liste de suggestions"),
        }
    }
    paths["/api/v2/tns/stats"] = {
        "get": {
            "tags": ["TNS — Statistiques"],
            "summary": "Statistiques globales TNS",
            "description": "Retourne les compteurs globaux du référentiel TNS.",
            "responses": _ok_response("Statistiques TNS"),
        }
    }

    return paths


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _ok_response(description):
    return {
        "200": {
            "description": description,
            "content": {
                "application/json": {
                    "schema": {"$ref": "#/components/schemas/ApiResponse"}
                }
            },
        },
        "401": {"description": "Non authentifié — clé API manquante ou invalide"},
        "403": {"description": "Accès refusé"},
    }


def _query_param(name, schema_type, description, required=False):
    return {
        "name": name,
        "in": "query",
        "required": required,
        "schema": {"type": schema_type},
        "description": description,
    }


def _path_param(name, description):
    return {
        "name": name,
        "in": "path",
        "required": True,
        "schema": {"type": "string"},
        "description": description,
    }


def _ref_param(name):
    return {"$ref": f"#/components/parameters/{name}"}
