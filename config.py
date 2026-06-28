import os

BASE = os.getenv("PRESTAPLUS_BASE_URL", "https://prestaplus.inam.tg")


class Config:
    PRESTAPLUS_BASE_URL = BASE

    MODULES = {
        "actes": {
            "liste": f"{BASE}/Control/acteSanteAction.php?action=liste",
            "details": f"{BASE}/Control/acteSanteAction.php?action=details",
            "label": "Actes de Santé",
            "form_params": {
                "code": "code",
            },
        },
        "medicaments": {
            "liste": f"{BASE}/Control/medicamentAction.php?action=liste",
            "details": f"{BASE}/Control/medicamentAction.php?action=details",
            "substitutions": f"{BASE}/Control/medicamentAction.php?action=listSubstitute",
            "label": "Médicaments",
            "form_params": {
                "type_medicament": "typeMedicament",
                "code": "code",
                "groupe_therapeutique": "groupeTherapeutique",
                "dci": "dci",
                "nom_commercial": "nomCommercial",
            },
            "type_values": [
                "CAMEG",
                "DISPOSITIFS MEDICAUX",
                "GENERIQUE",
                "PRODUITS SANGUINS ET DERIVES",
                "SPECIALITE",
            ],
        },
        "pathologies": {
            "liste": f"{BASE}/Control/pathologieAction.php?action=liste",
            "details": f"{BASE}/Control/pathologieAction.php?action=details",
            "label": "Pathologies",
            "form_params": {
                "code": "code",
            },
        },
        "beneficiaires": {
            "liste": f"{BASE}/Control/beneficiaireAction.php?action=liste",
            "details": f"{BASE}/Control/beneficiaireAction.php?action=details",
            "label": "Bénéficiaires",
            "form_params": {
                "code": "code",
            },
        },
    }

    # INAM website (www.inam.tg) — prestataires conventionnés
    INAM_PRESTATAIRES_URL = os.getenv(
        "INAM_PRESTATAIRES_URL",
        "https://www.inam.tg/liste-prestataires-conventionnes/"
    )
    INAM_PRESTATAIRES_TIMEOUT = int(os.getenv("INAM_PRESTATAIRES_TIMEOUT", 60))

    COLUMN_MAPS = {
        "actes": ["code", "libelle", "statut", "article", "chapitre", "titre"],
        "medicaments": ["code", "nom_commercial", "dci", "forme", "type", "dosage"],
        "pathologies": ["code", "libelle", "chapitre", "categorie"],
        "beneficiaires": ["code", "nom", "prenoms", "date_naissance", "sexe", "statut"],
    }

    CACHE_TTL_SECONDS = int(os.getenv("CACHE_TTL_SECONDS", 300))
    CACHE_ENABLED = os.getenv("CACHE_ENABLED", "true").lower() == "true"
    RATE_LIMIT_MAX_REQUESTS = int(os.getenv("RATE_LIMIT_MAX_REQUESTS", 60))
    RATE_LIMIT_WINDOW_SECONDS = int(os.getenv("RATE_LIMIT_WINDOW_SECONDS", 60))
    REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", 15))
    PRESTAPLUS_VERIFY_SSL = os.getenv("PRESTAPLUS_VERIFY_SSL", "true").lower() == "true"
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    CORS_ORIGINS = os.getenv("CORS_ORIGINS", "*").split(",")

    # Database
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        "postgresql://prestaplus:prestaplus@localhost:5432/prestaplus"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # JWT
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "change-me-in-production")
    JWT_ACCESS_TOKEN_EXPIRES = int(os.getenv("JWT_ACCESS_TOKEN_EXPIRES", 3600))
    JWT_REFRESH_TOKEN_EXPIRES = int(os.getenv("JWT_REFRESH_TOKEN_EXPIRES", 2592000))

    # Consumer
    CONSUMER_INTERVAL_SECONDS = int(os.getenv("CONSUMER_INTERVAL_SECONDS", 300))
    CONSUMER_BATCH_SIZE = int(os.getenv("CONSUMER_BATCH_SIZE", 10))
    ICD_SYNC_INTERVAL_HOURS = int(os.getenv("ICD_SYNC_INTERVAL_HOURS", 24))  # How often to sync ICD data
    PRESTAPLUS_RAMO_SYNC_ENABLED = os.getenv("PRESTAPLUS_RAMO_SYNC_ENABLED", "true").lower() == "true"
    PRESTAPLUS_RAMO_SYNC_INTERVAL_HOURS = int(os.getenv("PRESTAPLUS_RAMO_SYNC_INTERVAL_HOURS", 24))
    PRESTAPLUS_RAMO_SYNC_ON_START = os.getenv("PRESTAPLUS_RAMO_SYNC_ON_START", "true").lower() == "true"
