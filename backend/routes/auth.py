import secrets

from flask import Blueprint, current_app, jsonify, request, session
from werkzeug.security import check_password_hash
import psycopg
from psycopg.rows import dict_row

from ..database import get_db_connection

bp = Blueprint("auth", __name__)


@bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    username = str(data.get("username", "")).strip()
    password = str(data.get("password", ""))
    selected_role = str(data.get("role", "")).strip().lower()

    if selected_role not in {"", "admin", "member", "coach"}:
        response = jsonify(error="Invalid login role")
        return response, 400

    if not username or not password:
        return jsonify(error="Username and password are required"), 400
    if not current_app.secret_key:
        return jsonify(error="Authentication is not configured"), 503

    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                account = None

                if selected_role in {"", "admin"}:
                    cursor.execute(
                        """
                        SELECT admin_id AS account_id, username, email, password_hash,
                               'admin' AS role
                        FROM admins
                        WHERE username = %s OR email = %s
                        LIMIT 1
                        """,
                        (username, username),
                    )
                    account = cursor.fetchone()

                if not account and selected_role in {"", "member"}:
                    cursor.execute(
                        """
                        SELECT member_id AS account_id, email AS username, email,
                               password_hash, 'member' AS role
                        FROM members
                        WHERE (email = %s
                           OR LOWER(first_name) = %s
                           OR LOWER(last_name) = %s
                           OR CAST(member_id AS TEXT) = %s)
                          AND status = 'active'
                          AND password_hash IS NOT NULL
                        LIMIT 1
                        """,
                        (username.lower(), username.lower(), username.lower(), username),
                    )
                    account = cursor.fetchone()

                if not account and selected_role in {"", "coach"}:
                    cursor.execute(
                        """
                        SELECT trainer_id AS account_id, email AS username, email,
                               password_hash, 'coach' AS role
                        FROM trainers
                        WHERE (email = %s
                           OR LOWER(first_name) = %s
                           OR LOWER(last_name) = %s)
                          AND status = 'active'
                          AND password_hash IS NOT NULL
                        LIMIT 1
                        """,
                        (username.lower(), username.lower(), username.lower()),
                    )
                    account = cursor.fetchone()
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    if not account or not check_password_hash(account["password_hash"], password):
        return jsonify(error="Invalid username or password"), 401

    session.clear()
    session["role"] = account["role"]
    session["account_id"] = account["account_id"]
    session["username"] = account["username"]
    session["csrf_token"] = secrets.token_urlsafe(32)
    return jsonify(
        message="Login successful",
        role=account["role"],
        user={
            "account_id": account["account_id"],
            "username": account["username"],
            "email": account["email"],
        },
        csrf_token=session["csrf_token"],
    )


@bp.post("/logout")
def logout():
    session.clear()
    return jsonify(message="Logout successful")


@bp.get("/me")
def current_admin():
    if "role" not in session:
        return jsonify(error="Authentication required"), 401

    return jsonify(
        role=session["role"],
        account_id=session["account_id"],
        username=session["username"],
        csrf_token=session.get("csrf_token"),
    )
