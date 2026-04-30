from flask import Blueprint, current_app, g, jsonify, request

from backend.services.admin_service import serialize_patient
from backend.services.auth_service import login_user, register_patient
from backend.services.cache_service import invalidate_prefix
from backend.utils.decorators import role_required
from backend.utils.validators import require_fields


auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.post("/register")
def register():
    data = request.get_json(silent=True) or {}
    missing_fields = require_fields(data, ["full_name", "username", "password"])
    if missing_fields:
        return jsonify({"message": f"Missing fields: {', '.join(missing_fields)}"}), 400

    user, message = register_patient(data)
    if user is None:
        return jsonify({"message": message}), 400

    invalidate_prefix(current_app.config["REDIS_URL"], "admin_dashboard_stats")
    return jsonify({"message": message, "patient": serialize_patient(user.patient_profile)}), 201


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    missing_fields = require_fields(data, ["username", "password"])
    if missing_fields:
        return jsonify({"message": f"Missing fields: {', '.join(missing_fields)}"}), 400

    user, result = login_user(data.get("username"), data.get("password"))
    if user is None:
        return jsonify({"message": result}), 401

    return jsonify(
        {
            "message": "Login successful.",
            "token": result,
            "user": {
                "id": user.id,
                "username": user.username,
                "full_name": user.full_name,
                "role": user.role,
            },
        }
    )


@auth_bp.get("/me")
@role_required("admin", "doctor", "patient")
def me():
    return jsonify(
        {
            "user": {
                "id": g.current_user.id,
                "username": g.current_user.username,
                "full_name": g.current_user.full_name,
                "email": g.current_user.email,
                "phone": g.current_user.phone,
                "role": g.current_user.role,
                "is_blacklisted": g.current_user.is_blacklisted,
            }
        }
    )
