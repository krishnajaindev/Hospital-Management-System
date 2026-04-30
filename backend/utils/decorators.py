from functools import wraps

from flask import g, jsonify
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request

from backend.extensions import db
from backend.models import User


def role_required(*roles):
    def decorator(function):
        @wraps(function)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()

            user_id = int(get_jwt_identity())
            user = db.session.get(User, user_id)

            if user is None:
                return jsonify({"message": "User not found."}), 404

            if user.is_blacklisted:
                return jsonify({"message": "Your account is blacklisted."}), 403

            if roles and user.role not in roles:
                return jsonify({"message": "You do not have access to this action."}), 403

            g.current_user = user
            return function(*args, **kwargs)

        return wrapper

    return decorator
