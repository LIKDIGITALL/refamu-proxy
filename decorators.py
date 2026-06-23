"""
Authentication and authorization decorators.
Provides JWT + API key dual auth, role-based access control, and key generation.
"""

import secrets
import hashlib
import logging
from functools import wraps
from datetime import datetime

from flask import request, jsonify, g
from flask_jwt_extended import verify_jwt_in_request, get_jwt_identity

from extensions import db
from models import User, ApiKey

logger = logging.getLogger(__name__)


def _error_response(message, code):
    return jsonify(
        success=False,
        message=message,
        code=code,
        timestamp=datetime.utcnow().isoformat() + "Z",
    ), code


def _authenticate_api_key():
    """
    Try to authenticate via X-API-Key header.
    Returns (user, api_key) on success, (None, None) if no key present.
    Raises ValueError on auth failure.
    """
    key = request.headers.get("X-API-Key")
    if not key:
        return None, None

    if not key.startswith("sk_live_") or len(key) != 40:
        raise ValueError("Invalid API key format")

    lookup_prefix = key[:16]

    api_key = ApiKey.query.filter_by(prefix=lookup_prefix, is_active=True).first()
    if not api_key:
        raise ValueError("Invalid API key")

    key_hash = hashlib.sha256(key.encode()).hexdigest()
    if key_hash != api_key.key_hash:
        raise ValueError("Invalid API key")

    if api_key.expires_at and api_key.expires_at < datetime.utcnow():
        raise ValueError("API key expired")

    user = User.query.filter_by(id=api_key.user_id, is_active=True).first()
    if not user:
        raise ValueError("API key owner is inactive")

    api_key.last_used_at = datetime.utcnow()
    db.session.commit()

    return user, api_key


def jwt_or_api_key_required(f):
    """
    Accepts either a valid JWT or a valid API key.
    Sets g.current_user and g.auth_method ('jwt' or 'api_key').
    API key auth is READ-ONLY (only GET/HEAD/OPTIONS allowed).
    """
    @wraps(f)
    def decorated(*args, **kwargs):
        # Try API key first
        try:
            user, api_key = _authenticate_api_key()
        except ValueError as e:
            return _error_response(str(e), 401)

        if user and api_key:
            if request.method not in ("GET", "HEAD", "OPTIONS"):
                return _error_response("API keys only allow read access", 403)
            g.current_user = user
            g.auth_method = "api_key"
            g.api_key = api_key
            return f(*args, **kwargs)

        # Fallback to JWT
        try:
            verify_jwt_in_request()
            user_id = get_jwt_identity()
        except Exception as exc:
            logger.warning("JWT authentication failed: %s", exc, exc_info=True)
            return _error_response("Authentication required (JWT or API key)", 401)

        user = User.query.filter_by(id=int(user_id), is_active=True).first()
        if not user:
            return _error_response("User not found or inactive", 401)
        g.current_user = user
        g.auth_method = "jwt"
        return f(*args, **kwargs)

    return decorated


def role_required(*required_roles):
    """
    Check the current user has at least one of the required roles.
    Must be used AFTER jwt_or_api_key_required or jwt_required.
    """
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            user = getattr(g, "current_user", None)
            if not user:
                return _error_response("Authentication required", 401)
            if not user.has_any_role(*required_roles):
                return _error_response(
                    f"Insufficient permissions. Required: {', '.join(required_roles)}",
                    403,
                )
            return f(*args, **kwargs)
        return decorated
    return decorator


def generate_api_key():
    """
    Generate a new API key.
    Returns (plain_key, key_hash, prefix).
    The plain_key is shown to the user ONCE; only the hash is stored.
    """
    random_hex = secrets.token_hex(16)  # 32 hex chars
    plain_key = f"sk_live_{random_hex}"
    key_hash = hashlib.sha256(plain_key.encode()).hexdigest()
    prefix = plain_key[:16]  # "sk_live_" + first 8 hex
    return plain_key, key_hash, prefix


def apply_publish_filter(query, Model):
    """
    Filter records by publish_status for public API access.
    - API key auth → always published only
    - JWT + include_drafts=true + internal role → no filter (all statuses)
    - JWT without param → published only
    """
    auth_method = getattr(g, "auth_method", "jwt")
    include_drafts = request.args.get("include_drafts", "false").lower() == "true"

    if auth_method == "api_key":
        return query.filter(Model.publish_status == "published")

    if include_drafts:
        user = getattr(g, "current_user", None)
        if user and user.has_any_role("admin", "manager", "user"):
            return query
    return query.filter(Model.publish_status == "published")
