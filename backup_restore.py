"""
REFERAMU Backup & Restore
==========================
- Flask blueprint with backup download (admin JWT) and restore (master password)
- Auto-backup scheduler with configurable frequency and retention
- CLI commands: flask backup create / flask backup restore
"""

import glob as globmod
import hmac
import io
import json
import logging
import os
import subprocess
import tempfile
import threading
import time
import zipfile
from datetime import datetime, timezone, timedelta
from pathlib import Path
from urllib.parse import urlparse

import click
from flask import Blueprint, Response, jsonify, request, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity

from extensions import db
from decorators import jwt_or_api_key_required, role_required

logger = logging.getLogger(__name__)

backup_bp = Blueprint("backup", __name__, url_prefix="/api/v2/backup")

# ---------------------------------------------------------------------------
# Auto-backup configuration (persisted as JSON file)
# ---------------------------------------------------------------------------
BACKUP_DIR = os.getenv("BACKUP_DIR", "/app/backups")
CONFIG_FILE = os.path.join(BACKUP_DIR, ".backup_config.json")

DEFAULT_CONFIG = {
    "enabled": False,
    "frequency_hours": 24,
    "retention_count": 7,
    "last_backup_at": None,
    "last_backup_file": None,
    "last_backup_size": None,
    "last_backup_records": None,
    "last_error": None,
    "next_backup_at": None,
}

_scheduler_thread = None
_scheduler_stop = threading.Event()
_manual_backup_lock = threading.Lock()


def _ensure_backup_dir():
    Path(BACKUP_DIR).mkdir(parents=True, exist_ok=True)


def _load_config() -> dict:
    _ensure_backup_dir()
    try:
        with open(CONFIG_FILE, "r") as f:
            cfg = json.load(f)
        return {**DEFAULT_CONFIG, **cfg}
    except (FileNotFoundError, json.JSONDecodeError):
        return dict(DEFAULT_CONFIG)


def _save_config(cfg: dict):
    _ensure_backup_dir()
    with open(CONFIG_FILE, "w") as f:
        json.dump(cfg, f, indent=2, default=str)


def _list_backup_files() -> list:
    """List existing backup files sorted newest first."""
    _ensure_backup_dir()
    files = []
    for fp in sorted(
        globmod.glob(os.path.join(BACKUP_DIR, "referamu_backup_*.zip")),
        reverse=True,
    ):
        stat = os.stat(fp)
        files.append({
            "filename": os.path.basename(fp),
            "size_bytes": stat.st_size,
            "size_mb": round(stat.st_size / (1024 * 1024), 1),
            "created_at": datetime.fromtimestamp(
                stat.st_mtime, tz=timezone.utc
            ).isoformat(),
        })
    return files


def _cleanup_old_backups(retention_count: int):
    """Delete oldest backups exceeding retention count."""
    files = sorted(
        globmod.glob(os.path.join(BACKUP_DIR, "referamu_backup_*.zip")),
        reverse=True,
    )
    for old_file in files[retention_count:]:
        try:
            os.remove(old_file)
            logger.info("Deleted old backup: %s", old_file)
        except OSError as e:
            logger.warning("Failed to delete old backup %s: %s", old_file, e)


def _run_auto_backup(app):
    """Execute a single auto-backup cycle."""
    with app.app_context():
        cfg = _load_config()
        try:
            ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
            filename = f"referamu_backup_{ts}.zip"
            filepath = os.path.join(BACKUP_DIR, filename)
            manifest, size_bytes = _create_backup_zip_file(filepath)

            cfg["last_backup_at"] = datetime.now(timezone.utc).isoformat()
            cfg["last_backup_file"] = filename
            cfg["last_backup_size"] = round(size_bytes / (1024 * 1024), 1)
            cfg["last_backup_records"] = manifest.get("total_records", 0)
            cfg["last_error"] = None
            _save_config(cfg)

            _cleanup_old_backups(cfg.get("retention_count", 7))
            logger.info("Auto-backup complete: %s (%.1f MB)", filename, size_bytes / (1024 * 1024))

        except Exception as e:
            cfg["last_error"] = str(e)
            cfg["last_backup_at"] = datetime.now(timezone.utc).isoformat()
            _save_config(cfg)
            logger.error("Auto-backup failed: %s", e)


def _scheduler_loop(app):
    """Background loop that checks if a backup is due."""
    logger.info("Auto-backup scheduler started")
    while not _scheduler_stop.is_set():
        try:
            with app.app_context():
                cfg = _load_config()

            if cfg.get("enabled"):
                freq_hours = cfg.get("frequency_hours", 24)
                last = cfg.get("last_backup_at")

                run_now = False
                if not last:
                    run_now = True
                else:
                    try:
                        last_dt = datetime.fromisoformat(last)
                        if last_dt.tzinfo is None:
                            last_dt = last_dt.replace(tzinfo=timezone.utc)
                        next_dt = last_dt + timedelta(hours=freq_hours)
                        if datetime.now(timezone.utc) >= next_dt:
                            run_now = True
                    except (ValueError, TypeError):
                        run_now = True

                if run_now:
                    _run_auto_backup(app)
                    with app.app_context():
                        cfg = _load_config()
                    cfg["next_backup_at"] = (
                        datetime.now(timezone.utc) + timedelta(hours=freq_hours)
                    ).isoformat()
                    _save_config(cfg)
        except Exception as e:
            logger.error("Scheduler error: %s", e)

        _scheduler_stop.wait(60)

    logger.info("Auto-backup scheduler stopped")


def start_backup_scheduler(app):
    """Start the auto-backup scheduler thread."""
    global _scheduler_thread
    if _scheduler_thread and _scheduler_thread.is_alive():
        return
    _scheduler_stop.clear()
    _scheduler_thread = threading.Thread(
        target=_scheduler_loop, args=(app,), daemon=True, name="auto-backup"
    )
    _scheduler_thread.start()


def _start_manual_backup(app) -> bool:
    """Start a manual backup in the background."""
    if not _manual_backup_lock.acquire(blocking=False):
        return False

    def _worker():
        try:
            _run_auto_backup(app)
        finally:
            _manual_backup_lock.release()

    threading.Thread(
        target=_worker,
        daemon=True,
        name="manual-backup",
    ).start()
    return True


# ---------------------------------------------------------------------------
# Rate-limit store for restore endpoint (in-memory, per-process)
# ---------------------------------------------------------------------------
_restore_attempts: dict = {}  # ip -> [(timestamp, ...)]
RESTORE_MAX_ATTEMPTS = 3
RESTORE_WINDOW_SECONDS = 900  # 15 min


def _rate_limit_check(ip: str) -> bool:
    """Return True if the IP is rate-limited."""
    now = time.time()
    attempts = _restore_attempts.get(ip, [])
    attempts = [t for t in attempts if now - t < RESTORE_WINDOW_SECONDS]
    _restore_attempts[ip] = attempts
    return len(attempts) >= RESTORE_MAX_ATTEMPTS


def _rate_limit_record(ip: str):
    now = time.time()
    _restore_attempts.setdefault(ip, []).append(now)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _check_master_password() -> bool:
    """Validate master password from header or form field."""
    master = os.getenv("MASTER_PASSWORD", "")
    if not master:
        return False
    provided = (
        request.headers.get("X-Master-Password", "")
        or request.form.get("master_password", "")
    )
    return hmac.compare_digest(provided, master)


def _parse_db_url() -> dict:
    """Parse DATABASE_URL into components for pg_dump/psql."""
    url = os.getenv("DATABASE_URL", "")
    parsed = urlparse(url)
    return {
        "host": parsed.hostname or "localhost",
        "port": str(parsed.port or 5432),
        "user": parsed.username or "prestaplus",
        "password": parsed.password or "",
        "dbname": parsed.path.lstrip("/") or "prestaplus",
    }


def _get_table_counts() -> dict:
    """Get row counts for all application tables."""
    # Validate table names against actual DB tables to prevent injection
    try:
        from sqlalchemy import inspect as sa_inspect
        valid_tables = set(sa_inspect(db.engine).get_table_names())
    except Exception:
        valid_tables = None

    tables = [
        "users", "api_keys", "audit_logs", "search_logs",
        "actes_medicaux", "produits_pharmaceutiques", "tarifs",
        "sejours_hospitaliers", "prestataires", "prescripteurs",
        "types_prestataire", "patients", "subscribers", "consumer_state",
        "tns_actes", "tns_produits_sante", "tns_actes_hospitalisation",
        "tns_categories", "tns_groupes", "tns_acte_groupes",
        "tns_acte_tarifs_prestataire",
        "tns_historique_prix_actes", "tns_historique_prix_produits",
        "tns_historique_tarifs_hospitalisation",
    ]
    counts = {}
    for table in tables:
        if valid_tables is not None and table not in valid_tables:
            counts[table] = -1
            continue
        try:
            row = db.session.execute(
                db.text(f"SELECT COUNT(*) FROM {table}")  # noqa: S608
            ).scalar()
            counts[table] = row
        except Exception:
            counts[table] = -1
            db.session.rollback()
    return counts


def _get_db_size() -> str:
    """Get total database size."""
    cfg = _parse_db_url()
    try:
        row = db.session.execute(
            db.text("SELECT pg_size_pretty(pg_database_size(:db))"),
            {"db": cfg["dbname"]},
        ).scalar()
        return row or "unknown"
    except Exception:
        return "unknown"


def _api_response(data=None, message="", code=200, success=True):
    return jsonify({
        "success": success,
        "message": message,
        "code": code,
        "data": data,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }), code


def _create_backup_zip() -> io.BytesIO:
    """Create an in-memory ZIP with dump.sql + manifest.json."""
    _ensure_backup_dir()
    with tempfile.NamedTemporaryFile(suffix=".zip", dir=BACKUP_DIR, delete=False) as tmp:
        tmp_path = tmp.name
    try:
        _create_backup_zip_file(tmp_path)
        with open(tmp_path, "rb") as f:
            data = f.read()
    finally:
        try:
            os.remove(tmp_path)
        except OSError:
            pass

    return io.BytesIO(data)


def _create_backup_zip_file(output_path: str) -> tuple[dict, int]:
    """Create a ZIP backup on disk without holding the dump in memory."""
    cfg = _parse_db_url()
    env = os.environ.copy()
    env["PGPASSWORD"] = cfg["password"]

    _ensure_backup_dir()
    dump_fd, dump_path = tempfile.mkstemp(suffix=".sql", dir=BACKUP_DIR)
    try:
        with os.fdopen(dump_fd, "wb") as dump_file:
            result = subprocess.run(
                [
                    "pg_dump",
                    "-h", cfg["host"],
                    "-p", cfg["port"],
                    "-U", cfg["user"],
                    "-d", cfg["dbname"],
                    "--format=plain",
                    "--clean",
                    "--if-exists",
                    "--no-owner",
                    "--no-privileges",
                ],
                env=env,
                stdout=dump_file,
                stderr=subprocess.PIPE,
                timeout=300,
            )

        if result.returncode != 0:
            raise RuntimeError(f"pg_dump failed: {result.stderr.decode()}")

        dump_size = os.path.getsize(dump_path)

        counts = _get_table_counts()
        manifest = {
            "version": "1.0",
            "application": "referamu",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "database": cfg["dbname"],
            "tables": counts,
            "total_records": sum(v for v in counts.values() if v > 0),
            "dump_size_bytes": dump_size,
        }

        with zipfile.ZipFile(output_path, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.write(dump_path, "dump.sql")
            zf.writestr("manifest.json", json.dumps(manifest, indent=2))

        return manifest, os.path.getsize(output_path)
    finally:
        try:
            os.remove(dump_path)
        except OSError:
            pass


def _filter_dump_sql(dump_sql: bytes) -> bytes:
    """Remove SET statements for params unsupported by the target server."""
    import re
    text = dump_sql.decode("utf-8", errors="replace")
    text = re.sub(
        r"^SET\s+(transaction_timeout|idle_in_transaction_session_timeout)\s*=.*;\s*$",
        "",
        text,
        flags=re.MULTILINE,
    )
    text = re.sub(r"^\\restrict\s+.*$", "", text, flags=re.MULTILINE)
    return text.encode("utf-8")


def _restore_from_zip(zip_bytes: bytes) -> dict:
    """Restore database from a backup ZIP."""
    buf = io.BytesIO(zip_bytes)
    if not zipfile.is_zipfile(buf):
        raise ValueError("Le fichier n'est pas un archive ZIP valide")

    buf.seek(0)
    with zipfile.ZipFile(buf, "r") as zf:
        names = zf.namelist()
        if "dump.sql" not in names:
            raise ValueError("Le backup ne contient pas de fichier dump.sql")

        dump_sql = _filter_dump_sql(zf.read("dump.sql"))

        manifest = None
        if "manifest.json" in names:
            try:
                manifest = json.loads(zf.read("manifest.json"))
            except json.JSONDecodeError:
                pass

    cfg = _parse_db_url()
    env = os.environ.copy()
    env["PGPASSWORD"] = cfg["password"]

    result = subprocess.run(
        [
            "psql",
            "-h", cfg["host"],
            "-p", cfg["port"],
            "-U", cfg["user"],
            "-d", cfg["dbname"],
            "--single-transaction",
        ],
        input=dump_sql,
        env=env,
        capture_output=True,
        timeout=600,
    )

    if result.returncode != 0:
        stderr = result.stderr.decode(errors="replace")
        raise RuntimeError(f"psql restore failed: {stderr[:2000]}")

    post_counts = _get_table_counts()

    return {
        "manifest": manifest,
        "post_restore_counts": post_counts,
        "total_records": sum(v for v in post_counts.values() if v > 0),
    }


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@backup_bp.route("/download", methods=["GET"])
@jwt_or_api_key_required
@role_required("admin")
def download_backup():
    """Download a full database backup as .zip (admin only)."""
    try:
        buf = _create_backup_zip()
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"referamu_backup_{ts}.zip"

        return Response(
            buf.getvalue(),
            mimetype="application/zip",
            headers={"Content-Disposition": f"attachment; filename={filename}"},
        )
    except Exception as e:
        logger.error("Backup failed: %s", e)
        return _api_response(message=f"Backup failed: {e}", code=500, success=False)


@backup_bp.route("/restore", methods=["POST"])
def restore_backup():
    """Restore database from uploaded .zip backup (master password auth)."""
    ip = request.remote_addr or "unknown"

    if _rate_limit_check(ip):
        return _api_response(
            message="Trop de tentatives. Réessayez dans 15 minutes.",
            code=429, success=False,
        )

    if not _check_master_password():
        _rate_limit_record(ip)
        return _api_response(
            message="Mot de passe maître invalide",
            code=401, success=False,
        )

    if "file" not in request.files:
        return _api_response(
            message="Aucun fichier envoyé",
            code=400, success=False,
        )

    file = request.files["file"]
    if not file.filename or not file.filename.endswith(".zip"):
        return _api_response(
            message="Le fichier doit être un .zip",
            code=400, success=False,
        )

    zip_bytes = file.read()
    max_size = 500 * 1024 * 1024
    if len(zip_bytes) > max_size:
        return _api_response(
            message="Le fichier est trop volumineux (max 500 MB)",
            code=400, success=False,
        )

    try:
        result = _restore_from_zip(zip_bytes)
        logger.info("Database restored successfully from %s", file.filename)
        return _api_response(
            data=result,
            message="Base de données restaurée avec succès",
        )
    except (ValueError, RuntimeError) as e:
        logger.error("Restore failed: %s", e)
        return _api_response(message=str(e), code=400, success=False)
    except Exception as e:
        logger.error("Restore error: %s", e)
        return _api_response(
            message=f"Erreur de restauration: {e}",
            code=500, success=False,
        )


@backup_bp.route("/info", methods=["GET"])
def db_info():
    """Get database info (table counts, size). Requires master password."""
    if not _check_master_password():
        return _api_response(
            message="Mot de passe maître invalide",
            code=401, success=False,
        )

    counts = _get_table_counts()
    db_size = _get_db_size()

    return _api_response(data={
        "tables": counts,
        "total_records": sum(v for v in counts.values() if v > 0),
        "database_size": db_size,
    })


# ---------------------------------------------------------------------------
# Auto-backup config endpoints (admin JWT)
# ---------------------------------------------------------------------------

@backup_bp.route("/config", methods=["GET"])
@jwt_or_api_key_required
@role_required("admin")
def get_backup_config():
    """Get auto-backup configuration and status."""
    cfg = _load_config()
    files = _list_backup_files()
    return _api_response(data={
        **cfg,
        "backup_dir": BACKUP_DIR,
        "backups": files,
        "scheduler_running": _scheduler_thread is not None and _scheduler_thread.is_alive(),
    })


@backup_bp.route("/config", methods=["PUT"])
@jwt_or_api_key_required
@role_required("admin")
def update_backup_config():
    """Update auto-backup configuration."""
    data = request.get_json(silent=True) or {}
    cfg = _load_config()

    if "enabled" in data:
        cfg["enabled"] = bool(data["enabled"])
    if "frequency_hours" in data:
        val = int(data["frequency_hours"])
        if val < 1:
            return _api_response(message="La fréquence doit être >= 1 heure", code=400, success=False)
        cfg["frequency_hours"] = val
    if "retention_count" in data:
        val = int(data["retention_count"])
        if val < 1:
            return _api_response(message="La rétention doit être >= 1", code=400, success=False)
        cfg["retention_count"] = val

    # Recalculate next backup
    if cfg["enabled"] and cfg.get("last_backup_at"):
        try:
            last_dt = datetime.fromisoformat(cfg["last_backup_at"])
            if last_dt.tzinfo is None:
                last_dt = last_dt.replace(tzinfo=timezone.utc)
            cfg["next_backup_at"] = (
                last_dt + timedelta(hours=cfg["frequency_hours"])
            ).isoformat()
        except (ValueError, TypeError):
            cfg["next_backup_at"] = datetime.now(timezone.utc).isoformat()
    elif cfg["enabled"]:
        cfg["next_backup_at"] = datetime.now(timezone.utc).isoformat()
    else:
        cfg["next_backup_at"] = None

    _save_config(cfg)

    # Start/stop scheduler
    if cfg["enabled"]:
        start_backup_scheduler(current_app._get_current_object())
    else:
        stop_backup_scheduler()

    return _api_response(data=cfg, message="Configuration mise à jour")


@backup_bp.route("/trigger", methods=["POST"])
@jwt_or_api_key_required
@role_required("admin")
def trigger_backup():
    """Manually trigger an auto-backup (saves to backup dir)."""
    try:
        app = current_app._get_current_object()
        started = _start_manual_backup(app)
        cfg = _load_config()
        files = _list_backup_files()
        if not started:
            return _api_response(
                data={**cfg, "backups": files, "backup_running": True},
                message="Une sauvegarde est déjà en cours",
                code=409,
                success=False,
            )
        return _api_response(data={
            **cfg,
            "backups": files,
            "backup_running": True,
        }, message="Sauvegarde lancée")
    except Exception as e:
        logger.error("Manual backup trigger failed: %s", e)
        return _api_response(message=str(e), code=500, success=False)


@backup_bp.route("/files/<filename>", methods=["GET"])
@jwt_or_api_key_required
@role_required("admin")
def download_backup_file(filename):
    """Download a specific backup file from the backup directory."""
    if ".." in filename or "/" in filename:
        return _api_response(message="Nom de fichier invalide", code=400, success=False)

    filepath = os.path.join(BACKUP_DIR, filename)
    if not os.path.isfile(filepath):
        return _api_response(message="Fichier introuvable", code=404, success=False)

    with open(filepath, "rb") as f:
        data = f.read()

    return Response(
        data,
        mimetype="application/zip",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@backup_bp.route("/files/<filename>", methods=["DELETE"])
@jwt_or_api_key_required
@role_required("admin")
def delete_backup_file(filename):
    """Delete a specific backup file."""
    if ".." in filename or "/" in filename:
        return _api_response(message="Nom de fichier invalide", code=400, success=False)

    filepath = os.path.join(BACKUP_DIR, filename)
    if not os.path.isfile(filepath):
        return _api_response(message="Fichier introuvable", code=404, success=False)

    os.remove(filepath)
    return _api_response(message="Fichier supprimé")


def stop_backup_scheduler():
    """Stop the scheduler thread."""
    _scheduler_stop.set()
    if _scheduler_thread:
        _scheduler_thread.join(timeout=5)


# ---------------------------------------------------------------------------
# CLI commands
# ---------------------------------------------------------------------------

def register_backup_cli(app):
    """Register flask backup CLI group."""

    @app.cli.group("backup")
    def backup_cli():
        """Database backup & restore commands."""
        pass

    @backup_cli.command("create")
    @click.option("--output", "-o", default=None, help="Output file path")
    def create_cmd(output):
        """Create a database backup .zip file."""
        if not output:
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            output = f"referamu_backup_{ts}.zip"

        click.echo("Creating backup...")
        buf = _create_backup_zip()
        with open(output, "wb") as f:
            f.write(buf.getvalue())
        size_mb = len(buf.getvalue()) / (1024 * 1024)
        click.echo(f"Backup saved to {output} ({size_mb:.1f} MB)")

    @backup_cli.command("restore")
    @click.argument("filepath")
    @click.confirmation_option(prompt="This will overwrite the current database. Continue?")
    def restore_cmd(filepath):
        """Restore database from a backup .zip file."""
        if not os.path.isfile(filepath):
            click.echo(f"File not found: {filepath}", err=True)
            raise SystemExit(1)

        with open(filepath, "rb") as f:
            zip_bytes = f.read()

        click.echo(f"Restoring from {filepath}...")
        result = _restore_from_zip(zip_bytes)
        click.echo(f"Restore complete. Total records: {result['total_records']}")
        for table, count in result["post_restore_counts"].items():
            if count > 0:
                click.echo(f"  {table}: {count}")
