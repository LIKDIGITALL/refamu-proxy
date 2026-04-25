"""
PrestaPlus INAM API Proxy v3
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
import unicodedata
import logging
import hashlib
from datetime import datetime, timedelta
from functools import wraps

from flask import Flask, jsonify, request, render_template_string
from flask_cors import CORS
from flask_jwt_extended import jwt_required, get_jwt_identity
from werkzeug.security import generate_password_hash
import requests as http_requests
from bs4 import BeautifulSoup
import click

from config import Config
from extensions import db, migrate, jwt
from models import User, SearchLog

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

logging.basicConfig(
    level=getattr(logging, Config.LOG_LEVEL),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("prestaplus-proxy")

# Silence urllib3 InsecureRequestWarning when PRESTAPLUS_VERIFY_SSL=false
if not Config.PRESTAPLUS_VERIFY_SSL:
    import urllib3
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    logger.warning("PRESTAPLUS_VERIFY_SSL=false — SSL verification disabled for upstream PrestaPlus")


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


cache = SimpleCache(Config.CACHE_TTL_SECONDS)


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


rl = RateLimiter(Config.RATE_LIMIT_MAX_REQUESTS, Config.RATE_LIMIT_WINDOW_SECONDS)


# ---------------------------------------------------------------------------
# Decorators
# ---------------------------------------------------------------------------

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
        predefined = Config.COLUMN_MAPS.get(module, [])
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
        # Strip accents: é→e, è→e, ç→c, etc.
        key = unicodedata.normalize("NFD", key)
        key = "".join(c for c in key if unicodedata.category(c) != "Mn")
        key = re.sub(r"[^a-z0-9_]+", "_", key)
        return key.strip("_")


# ---------------------------------------------------------------------------
# Fetcher
# ---------------------------------------------------------------------------

class PrestaPlusFetcher:
    def __init__(self, cfg):
        self.cfg = cfg
        self.session = http_requests.Session()
        self.session.headers.update({
            "User-Agent": "SIAMU-Proxy/3.0 (CNSS Togo)",
            "Accept": "text/html,application/xhtml+xml",
            "Accept-Language": "fr-FR,fr;q=0.9",
        })

    def _post(self, url, data):
        try:
            r = self.session.post(url, data=data, timeout=self.cfg.REQUEST_TIMEOUT, verify=self.cfg.PRESTAPLUS_VERIFY_SSL)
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


fetcher = PrestaPlusFetcher(Config)


# ---------------------------------------------------------------------------
# INAM Prestataires Fetcher (www.inam.tg)
# ---------------------------------------------------------------------------

class INAMPrestataireFetcher:
    """Fetch and parse the prestataires conventionnés list from www.inam.tg."""

    def __init__(self, cfg):
        self.cfg = cfg
        self.session = http_requests.Session()
        self.session.headers.update({
            "User-Agent": "SIAMU-Proxy/3.0 (CNSS Togo)",
            "Accept": "text/html,application/xhtml+xml",
            "Accept-Language": "fr-FR,fr;q=0.9",
        })

    def fetch_prestataires(self) -> list[dict]:
        """Fetch and parse all prestataires from the INAM page."""
        url = self.cfg.INAM_PRESTATAIRES_URL
        try:
            timeout = getattr(self.cfg, 'INAM_PRESTATAIRES_TIMEOUT', 60)
            r = self.session.get(url, timeout=timeout, verify=self.cfg.PRESTAPLUS_VERIFY_SSL)
            r.raise_for_status()
        except http_requests.Timeout:
            raise ExternalServiceError("INAM prestataires page timeout")
        except http_requests.RequestException as e:
            raise ExternalServiceError(f"INAM prestataires error: {e}")

        return self._parse(r.text)

    @staticmethod
    def _parse(html: str) -> list[dict]:
        """
        Parse the prestataires page HTML.

        The page renders each provider in a Bootstrap modal (div.modal.fade).
        Structure per modal:
          - Header: <b>Region: {region}</b>
          - Body <p> tags:
            - Type Prestataire: {type}
            - Code Prestataire: <span class="badge">{code}</span>
            - Nom Prestataire: {nom}
            - Statut Prestataire: {statut}
            - Téléphone: {tel}
        """
        soup = BeautifulSoup(html, "html.parser")
        results = []

        for modal in soup.find_all("div", class_="modal"):
            record = {}

            # Region from modal-header <b>
            header_b = modal.select_one(".modal-header b")
            if header_b:
                text = header_b.get_text(strip=True)
                if text.startswith("Region:"):
                    record["region"] = text[len("Region:"):].strip()

            # Fields from modal-body <p> tags
            body = modal.select_one(".modal-body")
            if not body:
                continue

            for p_tag in body.find_all("p"):
                text = p_tag.get_text(strip=True)

                if text.startswith("Type Prestataire:"):
                    record["type_prestataire"] = text[len("Type Prestataire:"):].strip()
                elif text.startswith("Code Prestataire:"):
                    badge = p_tag.find("span", class_="badge")
                    record["code"] = badge.get_text(strip=True) if badge else text[len("Code Prestataire:"):].strip()
                elif text.startswith("Nom Prestataire:"):
                    record["nom"] = text[len("Nom Prestataire:"):].strip()
                elif text.startswith("Statut Prestataire:"):
                    record["statut"] = text[len("Statut Prestataire:"):].strip()
                elif "léphone" in text:  # Téléphone or Telephone
                    tel_val = text.split(":", 1)[-1].strip()
                    record["telephone"] = tel_val if "pas de" not in tel_val.lower() else None

            if record.get("code") and record.get("nom"):
                results.append(record)

        return results


prestataire_fetcher = INAMPrestataireFetcher(Config)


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
# Search logging helper
# ---------------------------------------------------------------------------

def _log_search(module, search_params, result_count, cached, user_id=None):
    """Insert a SearchLog record (best-effort, never blocks response)."""
    try:
        log = SearchLog(
            user_id=user_id,
            module=module,
            search_params=search_params,
            result_count=result_count,
            cached=cached,
            ip_address=request.remote_addr,
        )
        db.session.add(log)
        db.session.commit()
    except Exception:
        db.session.rollback()
        logger.warning("Failed to log search", exc_info=True)


def _current_user_id():
    """Get current JWT user id, or None if no auth context."""
    try:
        return get_jwt_identity()
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Page HTML de statut (root /)
# ---------------------------------------------------------------------------

STATUS_PAGE_HTML = r"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<title>RefAMU — Hub des données de référence de l'AMU</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
  :root {
    --bg:#0b1220; --card:#121a2b; --border:#1f2a44; --text:#e6edf7; --muted:#8aa0c2;
    --up:#22c55e; --down:#ef4444; --degraded:#f59e0b; --disabled:#6b7280; --accent:#3b82f6;
  }
  *{box-sizing:border-box}
  body{margin:0;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;background:var(--bg);color:var(--text);line-height:1.5}
  header{padding:24px 32px;border-bottom:1px solid var(--border);display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px}
  header h1{margin:0;font-size:20px;font-weight:600}
  header .meta{color:var(--muted);font-size:13px}
  main{padding:24px 32px;max-width:1200px;margin:0 auto}
  .overall{display:inline-flex;align-items:center;gap:8px;padding:6px 14px;border-radius:999px;font-weight:600;font-size:14px}
  .overall.healthy{background:rgba(34,197,94,.15);color:var(--up);border:1px solid rgba(34,197,94,.3)}
  .overall.degraded{background:rgba(245,158,11,.15);color:var(--degraded);border:1px solid rgba(245,158,11,.3)}
  .overall.unhealthy{background:rgba(239,68,68,.15);color:var(--down);border:1px solid rgba(239,68,68,.3)}
  .grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:16px;margin-top:24px}
  .card{background:var(--card);border:1px solid var(--border);border-radius:12px;padding:18px}
  .card h3{margin:0 0 12px;font-size:15px;display:flex;align-items:center;justify-content:space-between;gap:8px}
  .badge{font-size:11px;padding:3px 10px;border-radius:999px;font-weight:600;text-transform:uppercase;letter-spacing:.5px}
  .badge.up,.badge.active,.badge.enabled{background:rgba(34,197,94,.18);color:var(--up)}
  .badge.idle,.badge.not_initialized,.badge.disabled{background:rgba(107,114,128,.2);color:var(--disabled)}
  .badge.degraded{background:rgba(245,158,11,.18);color:var(--degraded)}
  .badge.down,.badge.unknown{background:rgba(239,68,68,.18);color:var(--down)}
  .row{display:flex;justify-content:space-between;padding:6px 0;border-bottom:1px solid rgba(255,255,255,.04);font-size:13px}
  .row:last-child{border-bottom:none}
  .row .k{color:var(--muted)}
  .row .v{color:var(--text);font-family:"SF Mono",Menlo,monospace;font-size:12px;text-align:right;max-width:60%;overflow-wrap:anywhere}
  .links{display:flex;gap:8px;flex-wrap:wrap;margin-top:8px}
  .links a{color:var(--accent);text-decoration:none;font-size:13px;padding:4px 10px;border:1px solid var(--border);border-radius:6px}
  .links a:hover{background:var(--border)}
  .err{color:var(--down);font-size:12px;font-family:monospace;background:rgba(239,68,68,.08);padding:8px;border-radius:6px;margin-top:8px;word-break:break-all}
  .loading{text-align:center;color:var(--muted);padding:60px}
  .records{display:grid;grid-template-columns:repeat(2,1fr);gap:6px;margin-top:8px}
  .records .pill{background:rgba(59,130,246,.1);border:1px solid rgba(59,130,246,.2);border-radius:6px;padding:6px 10px;font-size:12px;display:flex;justify-content:space-between}
  .records .pill .n{color:var(--accent);font-weight:600}
  footer{display:flex;justify-content:center;align-items:center;gap:12px;flex-wrap:wrap;padding:20px 24px;color:var(--muted);font-size:12px;border-top:1px solid var(--border);margin-top:24px}
  footer .sep{opacity:.4}
</style>
</head>
<body>
<header>
  <div>
    <h1>RefAMU API <span style="color:var(--muted);font-weight:400">— Hub des données de référence de l'AMU</span></h1>
    <div class="meta" id="meta">Chargement…</div>
  </div>
  <div id="overall-wrap"></div>
</header>
<main>
  <div class="links">
    <a href="/api/v1/health">/api/v1/health</a>
    <a href="/api/v1/status">/api/v1/status</a>
    <a href="/api/v1/modules">/api/v1/modules</a>
    <a href="/api/docs">/api/docs</a>
  </div>
  <div id="content" class="loading">Chargement du statut…</div>
</main>
<footer>
  <span>Auto-rafraîchissement 15s · <span id="last-fetch">—</span></span>
  <span class="sep">·</span>
  <span style="text-transform:uppercase;letter-spacing:.5px;font-size:11px">Propulsé par <strong style="color:var(--accent)">LIKSOFT</strong></span>
  <span class="sep">·</span>
  <span>Écrire au dev : <a href="mailto:siamu@liksoft.tg" style="color:var(--accent);text-decoration:none">siamu@liksoft.tg</a></span>
</footer>
<script>
const SERVICE_LABELS = {
  database:"Base de données",
  prestaplus_upstream:"PrestaPlus (upstream)",
  rabbitmq_publisher:"RabbitMQ Publisher",
  consumer:"Consumer (crawler)",
  cache:"Cache"
};
function row(k,v){return `<div class="row"><span class="k">${k}</span><span class="v">${v}</span></div>`;}
function renderService(name,svc){
  const label=SERVICE_LABELS[name]||name;
  const status=svc.status||"unknown";
  let body="";
  if(svc.records){
    body+='<div class="records">';
    for(const [k,v] of Object.entries(svc.records)){
      body+=`<div class="pill"><span>${k}</span><span class="n">${v.toLocaleString()}</span></div>`;
    }
    body+="</div>";
  }
  for(const [k,v] of Object.entries(svc)){
    if(["status","records","error"].includes(k))continue;
    body+=row(k,typeof v==="object"?JSON.stringify(v):v);
  }
  if(svc.error)body+=`<div class="err">${svc.error}</div>`;
  return `<div class="card"><h3>${label}<span class="badge ${status}">${status}</span></h3>${body}</div>`;
}
async function refresh(){
  try{
    const r=await fetch("/api/v1/status",{cache:"no-store"});
    const j=await r.json();
    const d=j.data||{};
    const overall=d.overall||"unknown";
    document.getElementById("overall-wrap").innerHTML=`<span class="overall ${overall}">● ${overall.toUpperCase()}</span>`;
    document.getElementById("meta").textContent=`Version ${d.version||"?"} · ${d.timestamp||""}`;
    const services=d.services||{};
    document.getElementById("content").className="grid";
    document.getElementById("content").innerHTML=Object.entries(services).map(([n,s])=>renderService(n,s)).join("");
    document.getElementById("last-fetch").textContent=new Date().toLocaleTimeString();
  }catch(e){
    document.getElementById("content").innerHTML=`<div class="err">Erreur de chargement: ${e.message}</div>`;
  }
}
refresh();
setInterval(refresh,15000);
</script>
</body>
</html>"""


# ---------------------------------------------------------------------------
# App factory
# ---------------------------------------------------------------------------

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # Convert int token expiry to timedelta for flask-jwt-extended
    app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(
        seconds=Config.JWT_ACCESS_TOKEN_EXPIRES
    )
    app.config["JWT_REFRESH_TOKEN_EXPIRES"] = timedelta(
        seconds=Config.JWT_REFRESH_TOKEN_EXPIRES
    )

    CORS(app, origins=Config.CORS_ORIGINS)

    # Init extensions
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)

    # Register blueprints
    from auth import auth_bp
    from db_api import db_bp
    from admin_api import admin_bp
    from api_docs import docs_bp  # Swagger UI
    from docs_api import docs_bp as markdown_docs_bp  # Markdown docs
    app.register_blueprint(auth_bp)
    app.register_blueprint(db_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(docs_bp)
    app.register_blueprint(markdown_docs_bp)

    # TNS Référentiel
    import tns.models  # noqa: F401 — let Alembic detect TNS tables
    from tns.api import tns_bp
    app.register_blueprint(tns_bp)
    from tns.import_tns import register_cli as tns_register_cli
    tns_register_cli(app)

    # Seed du découpage administratif togolais
    from seed_togo_admin import seed_togo_admin
    app.cli.add_command(seed_togo_admin)

    # Backup & Restore
    from backup_restore import backup_bp, register_backup_cli, start_backup_scheduler
    app.register_blueprint(backup_bp)
    register_backup_cli(app)
    # Start auto-backup scheduler (only in non-CLI context)
    if os.getenv("FLASK_RUN_FROM_CLI") != "true":
        start_backup_scheduler(app)

    # ------------------------------------------------------------------
    # Startup security warnings for dangerous config defaults
    # ------------------------------------------------------------------
    if app.config.get("JWT_SECRET_KEY") == "change-me-in-production":
        logger.warning("SECURITY: JWT_SECRET_KEY is using the default value. Set JWT_SECRET_KEY in your .env")
    if "prestaplus:prestaplus" in app.config.get("SQLALCHEMY_DATABASE_URI", ""):
        logger.warning("SECURITY: DATABASE_URL is using default credentials. Set DATABASE_URL in your .env")
    if app.config.get("CORS_ORIGINS") == ["*"] or "*" in (app.config.get("CORS_ORIGINS") or []):
        logger.warning("SECURITY: CORS_ORIGINS is set to '*'. Restrict origins in production via .env")

    # ------------------------------------------------------------------
    # Route factory
    # ------------------------------------------------------------------

    def register_module(mod_name):
        """Register search, details, and bulk routes for a module."""
        mcfg = Config.MODULES[mod_name]
        param_map = mcfg.get("form_params", {"code": "code"})

        # ---- SEARCH ----
        def mk_search(mod, pmap):
            @rate_limit
            @jwt_required()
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
                if Config.CACHE_ENABLED:
                    c = cache.get(f"{mod}_list", ck)
                    if c is not None:
                        t = len(c)
                        s, e = (page - 1) * limit, page * limit
                        _log_search(mod, form, t, True, _current_user_id())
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

                if Config.CACHE_ENABLED:
                    cache.set(f"{mod}_list", ck, results)

                t = len(results)
                s, e = (page - 1) * limit, page * limit
                _log_search(mod, form, t, False, _current_user_id())
                return _resp(data=results[s:e], message=f"{t} résultat(s)", meta=_page_meta(t, page, limit, False, mod))

            fn.__name__ = f"{mod}_search"
            return fn

        app.add_url_rule(f"/api/v1/{mod_name}", endpoint=f"{mod_name}_search",
                         view_func=mk_search(mod_name, param_map), methods=["GET"])

        # ---- DETAILS ----
        def mk_details(mod):
            @rate_limit
            @jwt_required()
            def fn(item_id):
                item_id = item_id.strip()
                if Config.CACHE_ENABLED:
                    c = cache.get(f"{mod}_det", item_id)
                    if c:
                        return _resp(data=c, message="Détails (cache)", meta={"cached": True, "module": mod})
                try:
                    r = fetcher.fetch_details(mod, item_id)
                except ExternalServiceError as ex:
                    return _resp(error=str(ex), code=502)
                if Config.CACHE_ENABLED:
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
                @jwt_required()
                def fn():
                    default_pfx = ",".join(chr(i) for i in range(65, 91))
                    pfx = [p.strip().upper() for p in request.args.get("prefixes", default_pfx).split(",") if p.strip()]

                    # For medicaments, accept type_medicament filter on bulk
                    type_med = request.args.get("type_medicament", "").strip() if mod == "medicaments" else ""
                    ck = f"{mod}_all|{'|'.join(sorted(pfx))}|t={type_med}"

                    if Config.CACHE_ENABLED:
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

                    if Config.CACHE_ENABLED and all_r:
                        cache.set("bulk", ck, all_r)

                    return _resp(data=all_r, message=f"{len(all_r)} résultat(s)",
                                 meta={"total": len(all_r), "prefixes": pfx, "errors": errs or None, "cached": False, "module": mod})

                fn.__name__ = f"{mod}_all"
                return fn

            app.add_url_rule(f"/api/v1/{mod_name}/all", endpoint=f"{mod_name}_all",
                             view_func=mk_all(mod_name, param_map), methods=["GET"])

    # Register all modules
    for _m in Config.MODULES:
        register_module(_m)

    # ------------------------------------------------------------------
    # Medicaments-specific: substitutions endpoint
    # ------------------------------------------------------------------

    @app.route("/api/v1/medicaments/<string:med_id>/substitutions", methods=["GET"])
    @rate_limit
    @jwt_required()
    def medicament_substitutions(med_id):
        med_id = med_id.strip()
        if Config.CACHE_ENABLED:
            c = cache.get("med_sub", med_id)
            if c:
                return _resp(data=c, message="Substitutions (cache)", meta={"cached": True})

        try:
            r = fetcher.fetch_substitutions(med_id)
        except ExternalServiceError as ex:
            return _resp(error=str(ex), code=502)

        if Config.CACHE_ENABLED:
            cache.set("med_sub", med_id, r)

        return _resp(data=r, message=f"{r['count']} substitution(s)", meta={"cached": False})

    # ------------------------------------------------------------------
    # Medicaments-specific: type values endpoint (public)
    # ------------------------------------------------------------------

    @app.route("/api/v1/medicaments/types", methods=["GET"])
    def medicament_types():
        types = Config.MODULES["medicaments"].get("type_values", [])
        return _resp(data=types, message=f"{len(types)} types disponibles")

    # ------------------------------------------------------------------
    # Cross-module search
    # ------------------------------------------------------------------

    @app.route("/api/v1/search", methods=["GET"])
    @rate_limit
    @jwt_required()
    def cross_search():
        query = request.args.get("q", "").strip()
        if not query:
            return _resp(error="Parameter 'q' is required", code=400)

        valid = set(Config.MODULES.keys())
        mods_str = request.args.get("modules", ",".join(valid))
        mods = [m.strip() for m in mods_str.split(",") if m.strip() in valid]
        if not mods:
            return _resp(error="No valid modules specified", code=400)

        results, errors = {}, {}
        for mod in mods:
            pmap = Config.MODULES[mod].get("form_params", {"code": "code"})
            form = {k: "" for k in pmap}
            form[list(pmap.keys())[0]] = query
            ck = "|".join(f"{k}={v}" for k, v in sorted(form.items()))

            if Config.CACHE_ENABLED:
                c = cache.get(f"{mod}_list", ck)
                if c is not None:
                    results[mod] = {"data": c, "count": len(c), "cached": True}
                    continue
            try:
                data = fetcher.fetch_list(mod, form)
                results[mod] = {"data": data, "count": len(data), "cached": False}
                if Config.CACHE_ENABLED:
                    cache.set(f"{mod}_list", ck, data)
            except ExternalServiceError as e:
                errors[mod] = str(e)
                results[mod] = {"data": [], "count": 0, "error": str(e)}

        total = sum(r["count"] for r in results.values())
        _log_search("cross", {"q": query, "modules": mods}, total, False, _current_user_id())
        return _resp(data=results, message=f"{total} résultat(s) dans {len(mods)} module(s)",
                     meta={"total": total, "modules_searched": mods, "errors": errors or None})

    # ------------------------------------------------------------------
    # Prestataires conventionnés (from www.inam.tg)
    # ------------------------------------------------------------------

    @app.route("/api/v1/prestataires", methods=["GET"])
    @rate_limit
    @jwt_required()
    def prestataires_list():
        """Fetch prestataires conventionnés from www.inam.tg."""
        region = request.args.get("region", "").strip()
        type_prest = request.args.get("type_prestataire", "").strip()
        search = request.args.get("q", "").strip()
        page = max(1, int(request.args.get("page", 1)))
        limit = min(200, max(1, int(request.args.get("limit", 50))))

        ck = f"region={region}|type={type_prest}|q={search}"
        if Config.CACHE_ENABLED:
            c = cache.get("prestataires", ck)
            if c is not None:
                filtered = c
                t = len(filtered)
                s, e = (page - 1) * limit, page * limit
                _log_search("prestataires", {"region": region, "type_prestataire": type_prest, "q": search}, t, True, _current_user_id())
                return _resp(data=filtered[s:e], message=f"{t} prestataire(s)",
                             meta=_page_meta(t, page, limit, True, "prestataires"))

        try:
            all_data = prestataire_fetcher.fetch_prestataires()
        except ExternalServiceError as ex:
            return _resp(error=str(ex), code=502)

        # Filter
        filtered = all_data
        if region:
            filtered = [p for p in filtered if region.lower() in (p.get("region", "") or "").lower()]
        if type_prest:
            filtered = [p for p in filtered if type_prest.lower() in (p.get("type_prestataire", "") or "").lower()]
        if search:
            q_lower = search.lower()
            filtered = [p for p in filtered if (
                q_lower in (p.get("nom", "") or "").lower()
                or q_lower in (p.get("code", "") or "").lower()
                or q_lower in (p.get("region", "") or "").lower()
                or q_lower in (p.get("type_prestataire", "") or "").lower()
            )]

        if Config.CACHE_ENABLED:
            cache.set("prestataires", ck, filtered)

        t = len(filtered)
        s, e = (page - 1) * limit, page * limit
        _log_search("prestataires", {"region": region, "type_prestataire": type_prest, "q": search}, t, False, _current_user_id())
        return _resp(data=filtered[s:e], message=f"{t} prestataire(s)",
                     meta=_page_meta(t, page, limit, False, "prestataires"))

    # ------------------------------------------------------------------
    # Utility routes (public)
    # ------------------------------------------------------------------

    @app.route("/", methods=["GET"])
    def index():
        """Page HTML de statut — consomme /api/v1/status et s'auto-rafraîchit."""
        return render_template_string(STATUS_PAGE_HTML)

    @app.route("/api/v1/health", methods=["GET"])
    def health():
        return _resp(data={
            "status": "healthy",
            "version": "3.0",
            "cache_size": cache.size,
            "target": Config.PRESTAPLUS_BASE_URL,
            "modules": {k: v["label"] for k, v in Config.MODULES.items()},
        }, message="PrestaPlus INAM Proxy v3 running")

    @app.route("/api/v1/status", methods=["GET"])
    def status_page():
        """Status page — checks all services and returns their state."""
        from models import (ActeMedical, ProduitPharmaceutique, SejourHospitalier,
                            Prestataire, Prescripteur, Patient, Disease, AldRef,
                            ConsumerState)
        from bridge_publisher import PUBLISHER_URL, BRIDGE_ENABLED, BRIDGE_EXCHANGE

        services = {}

        # 1. Database (PostgreSQL)
        try:
            count = db.session.execute(db.text("SELECT 1")).scalar()
            actes = db.session.query(ActeMedical).count()
            produits = db.session.query(ProduitPharmaceutique).count()
            sejours = db.session.query(SejourHospitalier).count()
            prestataires = db.session.query(Prestataire).count()
            prescripteurs = db.session.query(Prescripteur).count()
            patients = db.session.query(Patient).count()
            diseases = db.session.query(Disease).count()
            alds = db.session.query(AldRef).count()
            from urllib.parse import urlparse
            _u = urlparse(Config.SQLALCHEMY_DATABASE_URI)
            services["database"] = {
                "status": "up",
                "type": "PostgreSQL",
                "host": _u.hostname or "local",
                "port": _u.port or 5432,
                "database": (_u.path or "/").lstrip("/") or "—",
                "records": {
                    "actes": actes,
                    "produits": produits,
                    "sejours": sejours,
                    "prestataires": prestataires,
                    "prescripteurs": prescripteurs,
                    "patients": patients,
                    "diseases": diseases,
                    "alds": alds,
                },
            }
        except Exception as e:
            services["database"] = {"status": "down", "error": str(e)}

        # 2. PrestaPlus upstream
        try:
            r = http_requests.get(Config.PRESTAPLUS_BASE_URL, timeout=5, verify=Config.PRESTAPLUS_VERIFY_SSL)
            services["prestaplus_upstream"] = {
                "status": "up" if r.status_code < 500 else "degraded",
                "url": Config.PRESTAPLUS_BASE_URL,
                "http_code": r.status_code,
                "response_time_ms": int(r.elapsed.total_seconds() * 1000),
            }
        except Exception as e:
            services["prestaplus_upstream"] = {
                "status": "down",
                "url": Config.PRESTAPLUS_BASE_URL,
                "error": str(e),
            }

        # 3. RabbitMQ Bridge Publisher
        if BRIDGE_ENABLED:
            try:
                r = http_requests.get(f"{PUBLISHER_URL}/health", timeout=3)
                services["rabbitmq_publisher"] = {
                    "status": "up" if r.status_code == 200 else "degraded",
                    "url": PUBLISHER_URL,
                    "exchange": BRIDGE_EXCHANGE,
                    "http_code": r.status_code,
                }
            except Exception as e:
                services["rabbitmq_publisher"] = {
                    "status": "down",
                    "url": PUBLISHER_URL,
                    "exchange": BRIDGE_EXCHANGE,
                    "error": str(e),
                }
        else:
            services["rabbitmq_publisher"] = {"status": "disabled"}

        # 4. Consumer (crawler) state — un état par module
        try:
            states = db.session.query(ConsumerState).all()
            if states:
                # Considéré "actif" si au moins un module a tourné dans les 2× l'intervalle
                threshold = timedelta(seconds=Config.CONSUMER_INTERVAL_SECONDS * 2)
                now = datetime.utcnow()
                last_run = max((s.last_run_at for s in states if s.last_run_at), default=None)
                is_active = last_run is not None and (now - last_run) < threshold
                services["consumer"] = {
                    "status": "active" if is_active else "idle",
                    "modules_tracked": len(states),
                    "last_run_at": last_run.isoformat() if last_run else None,
                    "total_processed": sum(s.total_processed or 0 for s in states),
                    "interval_seconds": Config.CONSUMER_INTERVAL_SECONDS,
                    "modules": {
                        s.module: {
                            "prefix": s.current_prefix,
                            "offset": s.current_offset,
                            "cycles": s.cycle_count,
                            "processed": s.total_processed,
                            "last_run_at": s.last_run_at.isoformat() if s.last_run_at else None,
                        } for s in states
                    },
                }
            else:
                services["consumer"] = {"status": "not_initialized"}
        except Exception as e:
            services["consumer"] = {"status": "unknown", "error": str(e)}

        # 5. Cache
        services["cache"] = {
            "status": "enabled" if Config.CACHE_ENABLED else "disabled",
            "size": cache.size,
            "ttl_seconds": Config.CACHE_TTL_SECONDS,
        }

        # Overall status
        statuses = [s.get("status") for s in services.values()]
        if all(s in ("up", "active", "idle", "enabled", "disabled", "not_initialized") for s in statuses):
            overall = "healthy"
        elif any(s == "down" for s in statuses):
            overall = "unhealthy"
        else:
            overall = "degraded"

        return _resp(data={
            "overall": overall,
            "version": "3.0",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "services": services,
        }, message=f"System status: {overall}")

    @app.route("/api/v1/modules", methods=["GET"])
    def list_modules():
        info = {}
        for name, cfg in Config.MODULES.items():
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
        info["medicaments"]["endpoints"]["substitutions"] = "/api/v1/medicaments/<id>/substitutions"
        info["medicaments"]["endpoints"]["types"] = "/api/v1/medicaments/types"
        return _resp(data=info, message=f"{len(info)} modules disponibles")

    @app.route("/api/v1/cache/clear", methods=["POST"])
    @jwt_required()
    def clear_cache():
        cache.clear()
        return _resp(message="Cache vidé")

    # ------------------------------------------------------------------
    # Error handlers
    # ------------------------------------------------------------------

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

    # ------------------------------------------------------------------
    # CLI commands
    # ------------------------------------------------------------------

    @app.cli.command("create-user")
    @click.argument("username")
    @click.argument("password")
    @click.option("--roles", default="user", help="Comma-separated roles (admin,manager,user,prestataire)")
    def create_user(username, password, roles):
        """Create a new API user.  Usage: flask create-user <username> <password> [--roles admin,manager]"""
        if len(password) < 8:
            click.echo("Error: password must be at least 8 characters.")
            return

        if User.query.filter_by(username=username).first():
            click.echo(f"Error: user '{username}' already exists.")
            return

        user = User(
            username=username,
            password_hash=generate_password_hash(password),
            roles=roles,
        )
        db.session.add(user)
        db.session.commit()
        click.echo(f"User '{username}' created (id={user.id}, roles={roles}).")

    @app.cli.command("ensure-user")
    @click.argument("username")
    @click.argument("password")
    @click.option("--roles", default="user", help="Comma-separated roles (admin,manager,user,prestataire)")
    @click.option("--force", is_flag=True, help="Force update password and roles even if user exists")
    def ensure_user(username, password, roles, force):
        """Create a user if it doesn't exist (idempotent). Usage: flask ensure-user <username> <password> [--roles admin] [--force]"""
        if len(password) < 8:
            click.echo("Error: password must be at least 8 characters.")
            raise SystemExit(1)

        existing = User.query.filter_by(username=username).first()
        if existing:
            if force:
                existing.password_hash = generate_password_hash(password)
                existing.roles = roles
                db.session.commit()
                click.echo(f"User '{username}' updated (id={existing.id}, roles={roles}).")
            else:
                click.echo(f"User '{username}' already exists (id={existing.id}), skipping.")
            return

        user = User(
            username=username,
            password_hash=generate_password_hash(password),
            roles=roles,
        )
        db.session.add(user)
        db.session.commit()
        click.echo(f"User '{username}' created (id={user.id}, roles={roles}).")

    return app


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    app = create_app()
    port = int(os.getenv("PORT", 5001))
    debug = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    logger.info(f"PrestaPlus Proxy v3 starting on port {port}")
    logger.info(f"Target: {Config.PRESTAPLUS_BASE_URL}")
    logger.info(f"Modules: {', '.join(Config.MODULES.keys())}")
    app.run(host="0.0.0.0", port=port, debug=debug)
