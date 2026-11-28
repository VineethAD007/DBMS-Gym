from functools import wraps

from flask import jsonify, session


def get_authenticated_role():
    return session.get("role")


def login_required(allowed_roles=None):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            role = get_authenticated_role()
            if role is None:
                return jsonify(error="Authentication required"), 401

            if allowed_roles is not None:
                allowed = (
                    set(allowed_roles)
                    if not isinstance(allowed_roles, str)
                    else {allowed_roles}
                )
                if role not in allowed:
                    return jsonify(error="Forbidden"), 403

            return view(*args, **kwargs)
        return wrapped
    return decorator


def require_admin(view):
    return login_required("admin")(view)
