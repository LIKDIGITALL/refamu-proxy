"""Canonical 2D price dimension helpers for RefAMU export."""

from sqlalchemy import func

from models import TypePrestataire

CARE_LEVEL_TOKENS = frozenset({'0', '1', '2', '3', '4'})


def is_care_level_reference(value):
    ref = str(value or '').strip()
    if not ref:
        return False
    if ref in CARE_LEVEL_TOKENS:
        return True
    upper = ref.upper()
    return upper.startswith('NIV') or upper.startswith('NIVEAU')


def lookup_type_prestataire(type_name):
    name = str(type_name or '').strip()
    if not name:
        return None
    return TypePrestataire.query.filter(
        func.upper(TypePrestataire.nom) == name.upper()
    ).first()


def resolve_price_dimensions(type_prestataire=None, niveau_soins=None):
    """Map DB storage (type_prestataire) to canonical 2D export fields."""
    provider_type = str(type_prestataire or '').strip()
    care_level = str(niveau_soins or '').strip()
    if not care_level and provider_type:
        tp = lookup_type_prestataire(provider_type)
        if tp and tp.niveau_soins is not None:
            care_level = str(tp.niveau_soins)
    level_code = f'NIV{care_level}' if care_level.isdigit() else ''
    return {
        'level_reference': care_level,
        'provider_type': provider_type,
        'provider_type_code': provider_type,
        'level': provider_type or care_level,
        'level_code': level_code,
        'type_prestataire': provider_type,
    }