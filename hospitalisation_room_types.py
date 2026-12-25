"""Canonical room classification helpers for hospitalisation prices."""

import re
import unicodedata


ROOM_COMMODITY_OPTIONS = [
    {"value": "ac", "label": "Climatisee"},
    {"value": "fan", "label": "Ventilee"},
    {"value": "common", "label": "Commune"},
    {"value": "observation", "label": "Observation"},
    {"value": "reanimation", "label": "Reanimation"},
    {"value": "rea", "label": "Reanimation polyvalente"},
]

CLIENT_ROOM_TYPE_BY_COMMODITY = {
    "ac": "ac",
    "fan": "fan",
    "common": "common",
    "observation": "daily",
    "reanimation": "intensive",
    "rea": "rea",
}

COMMODITY_BY_CLIENT_ROOM_TYPE = {
    "ac": "ac",
    "fan": "fan",
    "common": "common",
    "daily": "observation",
    "intensive": "reanimation",
    "rea": "rea",
}

_ALIASES = {
    "ac": "ac",
    "clim": "ac",
    "climatise": "ac",
    "climatisee": "ac",
    "climatis": "ac",
    "fan": "fan",
    "ventil": "fan",
    "ventile": "fan",
    "ventilee": "fan",
    "ventille": "fan",
    "ventillee": "fan",
    "common": "common",
    "commune": "common",
    "salle commune": "common",
    "observation": "observation",
    "daily": "observation",
    "reanimation polyvalente": "rea",
    "rea polyvalente": "rea",
    "polyvalente": "rea",
    "rea": "rea",
    "reanimation": "reanimation",
    "intensive": "reanimation",
    "soins intensifs": "reanimation",
}


def _norm(value):
    text = str(value or "").strip().lower()
    if not text:
        return ""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return " ".join(text.replace("'", " ").replace("-", " ").split())


def normalize_type_commodite(value=None, room_name=None):
    """Return medical_ref commodity code: ac/fan/common/observation/reanimation/rea."""
    for candidate in (room_name, value):
        normalized = _norm(candidate)
        if normalized and "polyvalente" in normalized:
            return "rea"
    for candidate in (value, room_name):
        normalized = _norm(candidate)
        if not normalized:
            continue
        if normalized in COMMODITY_BY_CLIENT_ROOM_TYPE:
            return COMMODITY_BY_CLIENT_ROOM_TYPE[normalized]
        if normalized in _ALIASES:
            return _ALIASES[normalized]
        for token, code in sorted(_ALIASES.items(), key=lambda item: len(item[0]), reverse=True):
            if token in normalized:
                return code
    return ""


def client_room_type(type_commodite=None, room_name=None):
    """Return client admission room_type code."""
    commodity = normalize_type_commodite(type_commodite, room_name)
    return CLIENT_ROOM_TYPE_BY_COMMODITY.get(commodity, "")


def parse_room_capacity(room_name=None):
    """Return (room_min, room_max) from a hospitalisation room label.

    Exact room labels such as "Cabine climatisee avec 2 lits" map to (2, 2).
    Range labels such as "Salle commune 3 a 6 lits" map to (3, 6).
    Labels without bed information map to (0, 0).
    """
    normalized = _norm(room_name)
    if not normalized:
        return 0, 0

    range_match = re.search(r"\b(\d+)\s*(?:a|to|-)\s*(\d+)\s*lits?\b", normalized)
    if range_match:
        return int(range_match.group(1)), int(range_match.group(2))

    exact_match = re.search(r"\bavec\s+(\d+)\s*lits?\b", normalized)
    if exact_match:
        beds = int(exact_match.group(1))
        return beds, beds

    fallback_match = re.search(r"\b(\d+)\s*lits?\b", normalized)
    if fallback_match:
        beds = int(fallback_match.group(1))
        return beds, beds

    return 0, 0
