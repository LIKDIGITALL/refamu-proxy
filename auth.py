from flask import Blueprint, request, jsonify
from flask_jwt_extended import (
    create_access_token, create_refresh_token,
    jwt_required, get_jwt_identity,
)
from werkzeug.security import generate_password_hash, check_password_hash

from extensions import db, jwt
from models import User
from decorators import jwt_or_api_key_required, role_required

auth_bp = Blueprint("auth", __name__, url_prefix="/api/v1/auth")


# ---------------------------------------------------------------------------
# JWT callbacks — match the API response envelope
# ---------------------------------------------------------------------------

@jwt.user_lookup_loader
def user_lookup_callback(_jwt_header, jwt_data):
    return User.query.filter_by(id=int(jwt_data["sub"]), is_active=True).first()


@jwt.expired_token_loader
def expired_token_callback(jwt_header, jwt_data):
    return jsonify(success=False, message="Token has expired", code=401), 401


@jwt.invalid_token_loader
def invalid_token_callback(error):
    return jsonify(success=False, message="Invalid token", code=401), 401


@jwt.unauthorized_loader
def missing_token_callback(error):
    return jsonify(success=False, message="Authorization token required", code=401), 401


# ---------------------------------------------------------------------------
# Auth routes
# ---------------------------------------------------------------------------

@auth_bp.route("/login", methods=["POST"])
def login():
    """Authenticate and receive JWT tokens."""
    data = request.get_json(silent=True) or {}
    username = data.get("username", "").strip()
    password = data.get("password", "")

    if not username or not password:
        return jsonify(success=False, message="Username and password required", code=400), 400

    user = User.query.filter_by(username=username, is_active=True).first()
    if not user or not check_password_hash(user.password_hash, password):
        return jsonify(success=False, message="Invalid credentials", code=401), 401

    access_token = create_access_token(identity=str(user.id))
    refresh_token = create_refresh_token(identity=str(user.id))

    return jsonify(
        success=True,
        message="Login successful",
        data={
            "access_token": access_token,
            "refresh_token": refresh_token,
            "username": user.username,
            "roles": user.get_roles(),
            "permissions": user.get_permissions(),
        },
    ), 200


@auth_bp.route("/refresh", methods=["POST"])
@jwt_required(refresh=True)
def refresh():
    """Get a new access token using a refresh token."""
    access_token = create_access_token(identity=get_jwt_identity())
    return jsonify(
        success=True,
        message="Token refreshed",
        data={"access_token": access_token},
    ), 200


@auth_bp.route("/register", methods=["POST"])
@jwt_or_api_key_required
@role_required("admin")
def register():
    """Create a new API consumer account (admin only)."""
    data = request.get_json(silent=True) or {}
    username = data.get("username", "").strip()
    password = data.get("password", "")
    roles = data.get("roles", "user")

    if not username or not password:
        return jsonify(success=False, message="Username and password required", code=400), 400

    if len(password) < 8:
        return jsonify(success=False, message="Password must be at least 8 characters", code=400), 400

    valid_roles = {"admin", "manager", "user", "prestataire"}
    requested_roles = [r.strip() for r in roles.split(",") if r.strip()]
    if not all(r in valid_roles for r in requested_roles):
        return jsonify(success=False, message=f"Invalid role(s). Valid: {', '.join(valid_roles)}", code=400), 400

    if User.query.filter_by(username=username).first():
        return jsonify(success=False, message="Username already exists", code=409), 409

    user = User(
        username=username,
        password_hash=generate_password_hash(password),
        roles=",".join(requested_roles),
    )
    db.session.add(user)
    db.session.commit()

    return jsonify(
        success=True,
        message="User created",
        data=user.to_dict(),
    ), 201


@auth_bp.route("/me", methods=["GET"])
@jwt_or_api_key_required
def me():
    """Get current user info."""
    from flask import g
    user = g.current_user
    return jsonify(
        success=True,
        message="Current user",
        data=user.to_dict(),
    ), 200
