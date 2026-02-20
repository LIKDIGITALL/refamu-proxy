"""
PrestaPlus INAM API Proxy v2
=============================
Middleware that fetches data from prestaplus.inam.tg and returns clean JSON.
Designed for integration with the SIAMU platform (CNSS Togo).

Confirmed endpoints (from network capture + HTML source):

    Médicaments:
        POST medicamentAction.php?action=liste
             form: typeMedicament, code, groupeTherapeutique, dci, nomCommercial
             table: Code | Nom Commercial | Dci | Forme | Type | Dosage | [details] [substitutions]

        POST medicamentAction.php?action=details       → detail modal
        POST medicamentAction.php?action=listSubstitute → substitutions list

    Actes de Santé:
        POST acteSanteAction.php?action=liste
             form: code
             table: Code | Libellé | Statut | Article | Chapitre | Titre | [details]

        POST acteSanteAction.php?action=details

    Pathologies:
        POST pathologieAction.php?action=liste
        POST pathologieAction.php?action=details

    Bénéficiaires:
        POST beneficiaireAction.php?action=liste
        POST beneficiaireAction.php?action=details

Author: CNSS/SIAMU Technical Team
"""

import os
import re
import time
import logging
import hashlib
from datetime import datetime
from functools import wraps

from flask import Flask, jsonify, request
from flask_cors import CORS
import requests as http_requests
from bs4 import BeautifulSoup

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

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

    # Confirmed column mappings (from actual HTML responses)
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
    API_KEY = os.getenv("API_KEY", None)
    REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", 15))
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    CORS_ORIGINS = os.getenv("CORS_ORIGINS", "*").split(",")


# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------

app = Flask(__name__)
config = Config()
CORS(app, origins=config.CORS_ORIGINS)

logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("prestaplus-proxy")


# ---------------------------------------------------------------------------
# Cache
# ---------------------------------------------------------------------------

class SimpleCache:
    def __init__(self, ttl=300):
        self._store, self._ttl = {}, ttl

    def _key(self, prefix, params):
        return hashlib.md5(f"{prefix}:{params}".encode()).hexdigest()

    def get(self, prefix, params):
        k = self._key(prefix, params)
        e = self._store.get(k)
        if e and time.time() - e["ts"] <= self._ttl:
            return e["data"]
        if e:
            del self._store[k]
        return None

    def set(self, prefix, params, data):
        self._store[self._key(prefix, params)] = {"data": data, "ts": time.time()}

    def clear(self):
        self._store.clear()

    @property
    def size(self):
        return len(self._store)


cache = SimpleCache(config.CACHE_TTL_SECONDS)


# ---------------------------------------------------------------------------
# Rate limiter
# ---------------------------------------------------------------------------

class RateLimiter:
    def __init__(self, mx, window):
        self._reqs, self._mx, self._win = {}, mx, window

    def is_allowed(self, ip):
        now = time.time()
        r = self._reqs.setdefault(ip, [])
        self._reqs[ip] = [t for t in r if now - t < self._win]
        if len(self._reqs[ip]) >= self._mx:
            return False
        self._reqs[ip].append(now)
        return True


rl = RateLimiter(config.RATE_LIMIT_MAX_REQUESTS, config.RATE_LIMIT_WINDOW_SECONDS)


# ---------------------------------------------------------------------------
# Decorators
# ---------------------------------------------------------------------------

def require_api_key(f):
    @wraps(f)
    def dec(*a, **kw):
        if config.API_KEY:
            k = request.headers.get("X-API-Key") or request.args.get("api_key")
            if k != config.API_KEY:
                return _resp(error="Unauthorized", code=401)
        return f(*a, **kw)
    return dec


def rate_limit(f):
    @wraps(f)
    def dec(*a, **kw):
        if not rl.is_allowed(request.remote_addr or "?"):
            return _resp(error="Rate limit exceeded", code=429)
        return f(*a, **kw)
    return dec


# ---------------------------------------------------------------------------
# Exceptions
# ---------------------------------------------------------------------------

class ExternalServiceError(Exception):
    pass


# ---------------------------------------------------------------------------
# HTML Parser
# ---------------------------------------------------------------------------

class HTMLParser:
    """Parse PrestaPlus HTML tables into structured JSON."""

    @classmethod
    def parse_list(cls, html: str, module: str) -> list[dict]:
        soup = BeautifulSoup(html, "html.parser")
        results = []

        # Use confirmed column mapping, fallback to auto-detect
        predefined = config.COLUMN_MAPS.get(module, [])
        auto = cls._detect_columns(soup)

        for row in soup.select("table tr"):
            tds = row.find_all("td")
            if not tds:
                continue

            # Separate data cells from action button cells
            data_tds = []
            for td in tds:
                # A td with ONLY a button is an action column
                btn = td.find("button")
                text = td.get_text(strip=True)
                if btn and (not text or text == btn.get_text(strip=True)):
                    continue  # skip action columns
                data_tds.append(td)

            n = len(data_tds)
            if n < 1:
                continue

            # Pick column names
            if predefined and n <= len(predefined):
                cols = predefined[:n]
            elif auto and n <= len(auto):
                cols = auto[:n]
            else:
                cols = predefined[:n] if predefined else [f"col_{i}" for i in range(n)]

            record = {}
            for i, name in enumerate(cols):
                record[name] = cls._clean(data_tds[i])

            # Extract details button ID
            details_btn = row.select_one("button.details")
            record["detail_id"] = details_btn.get("id", "") if details_btn else record.get("code", "")

            # Extract substitutions button ID (medicaments only)
            sub_btn = row.select_one("button.listsubtitute")
            if sub_btn:
                record["has_substitutions"] = True
                record["substitution_id"] = sub_btn.get("id", "")

            if any(v for k, v in record.items() if k not in ("detail_id", "has_substitutions", "substitution_id")):
                results.append(record)

        return results

    @classmethod
    def parse_details(cls, html: str, item_id: str) -> dict:
        """
        Parse details HTML. Returns structured data:
        - info: product/act metadata from <dl> definition lists
        - tarifs: pricing table rows (actes: 5 cols, medicaments: 4 cols)
        """
        soup = BeautifulSoup(html, "html.parser")
        details = {"id": item_id, "info": {}, "tarifs": []}

        # Extract info from definition lists (dl > dt/dd)
        for dl in soup.find_all("dl"):
            dt = dl.find("dt")
            dd = dl.find("dd")
            if dt and dd:
                k = cls._norm(cls._clean(dt))
                v = cls._clean(dd)
                if k:
                    details["info"][k] = v

        # Extract pricing table
        table = soup.select_one("table.table")
        if table:
            for row in table.select("tbody tr"):
                cells = row.find_all("td")
                if len(cells) >= 5:
                    # Actes: Type Prestataire | Base | Taux | Part INAM | Part assuré
                    details["tarifs"].append({
                        "type_prestataire": cls._clean(cells[0]),
                        "base_remboursement": cls._num(cls._clean(cells[1])),
                        "taux_remboursement": cls._clean(cells[2]),
                        "part_inam": cls._num(cls._clean(cells[3])),
                        "part_assure": cls._num(cls._clean(cells[4])),
                    })
                elif len(cells) >= 4:
                    # Medicaments: Base | Taux | Part INAM | Part bénéficiaire
                    details["tarifs"].append({
                        "base_remboursement": cls._num(cls._clean(cells[0])),
                        "taux_remboursement": cls._clean(cells[1]),
                        "part_inam": cls._num(cls._clean(cells[2])),
                        "part_assure": cls._num(cls._clean(cells[3])),
                    })

        # Remove empty tarifs
        if not details["tarifs"]:
            del details["tarifs"]

        return details

    @staticmethod
    def _num(text: str):
        """Parse numeric string to int or float."""
        text = text.strip().replace(" ", "")
        try:
            return int(text)
        except ValueError:
            try:
                return float(text)
            except ValueError:
                return text

    @classmethod
    def parse_substitutions(cls, html: str, item_id: str) -> dict:
        """Parse substitution list modal HTML."""
        soup = BeautifulSoup(html, "html.parser")
        substitutions = []

        for row in soup.select("table tr"):
            tds = row.find_all("td")
            if not tds:
                continue
            # Extract all non-button cell text
            data = [cls._clean(td) for td in tds if not td.find("button") or td.get_text(strip=True) != td.find("button").get_text(strip=True)]
            if data:
                substitutions.append(data)

        return {
            "medication_id": item_id,
            "substitutions": substitutions,
            "count": len(substitutions),
        }

    @classmethod
    def _detect_columns(cls, soup):
        return [cls._norm(cls._clean(th)) for th in soup.select("table thead th") if cls._clean(th)]

    @staticmethod
    def _clean(el):
        return el.get_text(strip=True) if hasattr(el, "get_text") else str(el).strip()

    @staticmethod
    def _norm(key):
        key = key.lower().strip()
        key = re.sub(r"[^a-z0-9àâäéèêëïîôùûüÿçœæ_]+", "_", key)
        return key.strip("_")


# ---------------------------------------------------------------------------
# Fetcher
# ---------------------------------------------------------------------------

class PrestaPlusFetcher:
    def __init__(self, cfg):
        self.cfg = cfg
        self.session = http_requests.Session()
        self.session.headers.update({
            "User-Agent": "SIAMU-Proxy/2.0 (CNSS Togo)",
            "Accept": "text/html,application/xhtml+xml",
            "Accept-Language": "fr-FR,fr;q=0.9",
        })

    def _post(self, url, data):
        try:
            r = self.session.post(url, data=data, timeout=self.cfg.REQUEST_TIMEOUT, verify=True)
            r.raise_for_status()
            return r.text
        except http_requests.Timeout:
            raise ExternalServiceError("PrestaPlus timeout")
        except http_requests.RequestException as e:
            raise ExternalServiceError(f"PrestaPlus error: {e}")

    def fetch_list(self, module: str, form_data: dict) -> list[dict]:
        """Fetch list for any module using its specific form params."""
        mcfg = self.cfg.MODULES[module]
        param_map = mcfg.get("form_params", {"code": "code"})

        # Map proxy params → PrestaPlus POST field names
        post = {}
        for proxy_key, pp_key in param_map.items():
            post[pp_key] = form_data.get(proxy_key, "")

        html = self._post(mcfg["liste"], post)
        return HTMLParser.parse_list(html, module)

    def fetch_details(self, module: str, item_id: str) -> dict:
        mcfg = self.cfg.MODULES[module]
        html = self._post(mcfg["details"], {"id": item_id})
        return HTMLParser.parse_details(html, item_id)

    def fetch_substitutions(self, item_id: str) -> dict:
        """Fetch medication substitution list."""
        url = self.cfg.MODULES["medicaments"]["substitutions"]
        html = self._post(url, {"id": item_id})
        return HTMLParser.parse_substitutions(html, item_id)


fetcher = PrestaPlusFetcher(config)


# ---------------------------------------------------------------------------
# Response helpers
# ---------------------------------------------------------------------------

def _resp(data=None, message="OK", error=None, code=200, meta=None):
    body = {
        "success": code < 400,
        "message": error or message,
        "code": code,
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "data": data,
    }
    if meta:
        body["meta"] = meta
    return jsonify(body), code


def _page_meta(total, page, limit, cached, module):
    return {
        "total": total,
        "page": page,
        "limit": limit,
        "pages": max(1, (total + limit - 1) // limit),
        "cached": cached,
        "module": module,
        "source": "prestaplus.inam.tg",
    }


# ---------------------------------------------------------------------------
# Route factory
# ---------------------------------------------------------------------------

def register_module(mod_name):
    """Register search, details, and bulk routes for a module."""
    mcfg = config.MODULES[mod_name]
    param_map = mcfg.get("form_params", {"code": "code"})

    # ---- SEARCH ----
    def mk_search(mod, pmap):
        @rate_limit
        @require_api_key
        def fn():
            form = {}
            has_param = False
            for pk in pmap:
                v = request.args.get(pk, "").strip()
                form[pk] = v
                if v:
                    has_param = True

            # Backward compat: accept generic ?q=
            if not has_param:
                q = request.args.get("q", "").strip()
                if q:
                    form[list(pmap.keys())[0]] = q
                    has_param = True

            if not has_param:
                return _resp(
                    error=f"Au moins un paramètre requis: {', '.join(pmap.keys())}",
                    code=400,
                )

            page = max(1, int(request.args.get("page", 1)))
            limit = min(200, max(1, int(request.args.get("limit", 50))))

            ck = "|".join(f"{k}={v}" for k, v in sorted(form.items()))
            if config.CACHE_ENABLED:
                c = cache.get(f"{mod}_list", ck)
                if c is not None:
                    t = len(c)
                    s, e = (page - 1) * limit, page * limit
                    return _resp(data=c[s:e], message=f"{t} résultat(s)", meta=_page_meta(t, page, limit, True, mod))

            try:
                results = fetcher.fetch_list(mod, form)
            except ExternalServiceError as ex:
                return _resp(error=str(ex), code=502)

            # Enrich each result with tarifs from details
            for item in results:
                did = item.get("detail_id") or item.get("code", "")
                if not did:
                    continue
                try:
                    det = fetcher.fetch_details(mod, did)
                    if det.get("tarifs"):
                        item["tarifs"] = det["tarifs"]
                    if det.get("info"):
                        # Merge extra info not already in the list record
                        for k, v in det["info"].items():
                            if k not in item and v:
                                item[k] = v
                except ExternalServiceError:
                    pass  # skip enrichment on error, keep base data

            if config.CACHE_ENABLED:
                cache.set(f"{mod}_list", ck, results)

            t = len(results)
            s, e = (page - 1) * limit, page * limit
            return _resp(data=results[s:e], message=f"{t} résultat(s)", meta=_page_meta(t, page, limit, False, mod))

        fn.__name__ = f"{mod}_search"
        return fn

    app.add_url_rule(f"/api/v1/{mod_name}", endpoint=f"{mod_name}_search",
                     view_func=mk_search(mod_name, param_map), methods=["GET"])

    # ---- DETAILS ----
    def mk_details(mod):
        @rate_limit
        @require_api_key
        def fn(item_id):
            item_id = item_id.strip()
            if config.CACHE_ENABLED:
                c = cache.get(f"{mod}_det", item_id)
                if c:
                    return _resp(data=c, message="Détails (cache)", meta={"cached": True, "module": mod})
            try:
                r = fetcher.fetch_details(mod, item_id)
            except ExternalServiceError as ex:
                return _resp(error=str(ex), code=502)
            if config.CACHE_ENABLED:
                cache.set(f"{mod}_det", item_id, r)
            return _resp(data=r, message="Détails récupérés", meta={"cached": False, "module": mod})

        fn.__name__ = f"{mod}_details"
        return fn

    app.add_url_rule(f"/api/v1/{mod_name}/<string:item_id>/details",
                     endpoint=f"{mod_name}_details",
                     view_func=mk_details(mod_name), methods=["GET"])

    # ---- BULK /all (skip beneficiaires) ----
    if mod_name != "beneficiaires":
        def mk_all(mod, pmap):
            @rate_limit
            @require_api_key
            def fn():
                default_pfx = ",".join(chr(i) for i in range(65, 91))
                pfx = [p.strip().upper() for p in request.args.get("prefixes", default_pfx).split(",") if p.strip()]

                # For medicaments, accept type_medicament filter on bulk
                type_med = request.args.get("type_medicament", "").strip() if mod == "medicaments" else ""
                ck = f"{mod}_all|{'|'.join(sorted(pfx))}|t={type_med}"

                if config.CACHE_ENABLED:
                    c = cache.get("bulk", ck)
                    if c:
                        return _resp(data=c, message=f"{len(c)} résultat(s) (cache)",
                                     meta={"total": len(c), "prefixes": pfx, "cached": True, "module": mod})

                all_r, seen, errs = [], set(), []
                primary = list(pmap.keys())[0]

                for p in pfx:
                    try:
                        form = {k: "" for k in pmap}
                        form[primary] = p
                        if mod == "medicaments" and type_med:
                            form["type_medicament"] = type_med
                        for item in fetcher.fetch_list(mod, form):
                            c = item.get("code", item.get("detail_id", ""))
                            if c not in seen:
                                seen.add(c)
                                all_r.append(item)
                    except ExternalServiceError as ex:
                        errs.append({"prefix": p, "error": str(ex)})

                if config.CACHE_ENABLED and all_r:
                    cache.set("bulk", ck, all_r)

                return _resp(data=all_r, message=f"{len(all_r)} résultat(s)",
                             meta={"total": len(all_r), "prefixes": pfx, "errors": errs or None, "cached": False, "module": mod})

            fn.__name__ = f"{mod}_all"
            return fn

        app.add_url_rule(f"/api/v1/{mod_name}/all", endpoint=f"{mod_name}_all",
                         view_func=mk_all(mod_name, param_map), methods=["GET"])


# Register all modules
for _m in config.MODULES:
    register_module(_m)


# ---------------------------------------------------------------------------
# Medicaments-specific: substitutions endpoint
# ---------------------------------------------------------------------------

@app.route("/api/v1/medicaments/<string:med_id>/substitutions", methods=["GET"])
@rate_limit
@require_api_key
def medicament_substitutions(med_id):
    """
    Get substitution medications for a given medication.

    Path: /api/v1/medicaments/<med_id>/substitutions
    Example: /api/v1/medicaments/0000008/substitutions
    """
    med_id = med_id.strip()
    if config.CACHE_ENABLED:
        c = cache.get("med_sub", med_id)
        if c:
            return _resp(data=c, message="Substitutions (cache)", meta={"cached": True})

    try:
        r = fetcher.fetch_substitutions(med_id)
    except ExternalServiceError as ex:
        return _resp(error=str(ex), code=502)

    if config.CACHE_ENABLED:
        cache.set("med_sub", med_id, r)

    return _resp(data=r, message=f"{r['count']} substitution(s)", meta={"cached": False})


# ---------------------------------------------------------------------------
# Medicaments-specific: type values endpoint
# ---------------------------------------------------------------------------

@app.route("/api/v1/medicaments/types", methods=["GET"])
def medicament_types():
    """Return the list of known medication type values."""
    types = config.MODULES["medicaments"].get("type_values", [])
    return _resp(data=types, message=f"{len(types)} types disponibles")


# ---------------------------------------------------------------------------
# Cross-module search
# ---------------------------------------------------------------------------

@app.route("/api/v1/search", methods=["GET"])
@rate_limit
@require_api_key
def cross_search():
    """
    Search across multiple modules.
    GET /api/v1/search?q=<query>&modules=actes,medicaments,...
    """
    query = request.args.get("q", "").strip()
    if not query:
        return _resp(error="Parameter 'q' is required", code=400)

    valid = set(config.MODULES.keys())
    mods_str = request.args.get("modules", ",".join(valid))
    mods = [m.strip() for m in mods_str.split(",") if m.strip() in valid]
    if not mods:
        return _resp(error="No valid modules specified", code=400)

    results, errors = {}, {}
    for mod in mods:
        pmap = config.MODULES[mod].get("form_params", {"code": "code"})
        form = {k: "" for k in pmap}
        form[list(pmap.keys())[0]] = query
        ck = "|".join(f"{k}={v}" for k, v in sorted(form.items()))

        if config.CACHE_ENABLED:
            c = cache.get(f"{mod}_list", ck)
            if c is not None:
                results[mod] = {"data": c, "count": len(c), "cached": True}
                continue
        try:
            data = fetcher.fetch_list(mod, form)
            results[mod] = {"data": data, "count": len(data), "cached": False}
            if config.CACHE_ENABLED:
                cache.set(f"{mod}_list", ck, data)
        except ExternalServiceError as e:
            errors[mod] = str(e)
            results[mod] = {"data": [], "count": 0, "error": str(e)}

    total = sum(r["count"] for r in results.values())
    return _resp(data=results, message=f"{total} résultat(s) dans {len(mods)} module(s)",
                 meta={"total": total, "modules_searched": mods, "errors": errors or None})


# ---------------------------------------------------------------------------
# Utility routes
# ---------------------------------------------------------------------------

@app.route("/api/v1/health", methods=["GET"])
def health():
    return _resp(data={
        "status": "healthy",
        "version": "2.0",
        "cache_size": cache.size,
        "target": config.PRESTAPLUS_BASE_URL,
        "modules": {k: v["label"] for k, v in config.MODULES.items()},
    }, message="PrestaPlus INAM Proxy v2 running")


@app.route("/api/v1/modules", methods=["GET"])
def list_modules():
    info = {}
    for name, cfg in config.MODULES.items():
        pmap = cfg.get("form_params", {"code": "code"})
        info[name] = {
            "label": cfg["label"],
            "search_params": list(pmap.keys()),
            "endpoints": {
                "search": f"/api/v1/{name}?" + "&".join(f"{k}=<{k}>" for k in pmap),
                "details": f"/api/v1/{name}/<id>/details",
                "all": f"/api/v1/{name}/all" if name != "beneficiaires" else None,
            },
        }
    # Add medicament-specific endpoints
    info["medicaments"]["endpoints"]["substitutions"] = "/api/v1/medicaments/<id>/substitutions"
    info["medicaments"]["endpoints"]["types"] = "/api/v1/medicaments/types"
    return _resp(data=info, message=f"{len(info)} modules disponibles")


@app.route("/api/v1/cache/clear", methods=["POST"])
@require_api_key
def clear_cache():
    cache.clear()
    return _resp(message="Cache vidé")


# Error handlers
@app.errorhandler(404)
def e404(e):
    return _resp(error="Endpoint not found", code=404)

@app.errorhandler(405)
def e405(e):
    return _resp(error="Method not allowed", code=405)

@app.errorhandler(500)
def e500(e):
    logger.exception("Internal error")
    return _resp(error="Internal server error", code=500)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    port = int(os.getenv("PORT", 5001))
    debug = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    logger.info(f"PrestaPlus Proxy v2 starting on port {port}")
    logger.info(f"Target: {config.PRESTAPLUS_BASE_URL}")
    logger.info(f"Modules: {', '.join(config.MODULES.keys())}")
    app.run(host="0.0.0.0", port=port, debug=debug)