from pathlib import Path
import os
import secrets

from flask import Flask, jsonify, send_from_directory, request, session
from dotenv import load_dotenv
import psycopg

from .config import Config
from .routes import API_BLUEPRINTS
from .authz import require_admin
from .database import get_db_connection
from psycopg.rows import dict_row


def create_app():
    backend_folder = Path(__file__).resolve().parent
    load_dotenv(backend_folder / ".env")

    app = Flask(__name__)
    app.config.from_object(Config)
    app.config["SECRET_KEY"] = os.getenv("FLASK_SECRET_KEY") or app.config.get("SECRET_KEY")

    frontend_folder = Path(__file__).resolve().parent.parent / "frontend"
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["SESSION_COOKIE_SECURE"] = os.getenv("SESSION_COOKIE_SECURE", "false").lower() == "true"

    @app.before_request
    def protect_session_mutations():
        if request.method not in {"POST", "PUT", "PATCH", "DELETE"}:
            return None
        if request.path == "/api/auth/login":
            return None
        if "role" not in session:
            return None

        supplied_token = request.headers.get("X-CSRF-Token", "")
        session_token = session.get("csrf_token", "")
        if not session_token or not supplied_token or not secrets.compare_digest(supplied_token, session_token):
            return jsonify(error="Invalid or missing CSRF token"), 403
        return None

    @app.get("/")
    def frontend():
        return send_from_directory(frontend_folder, "index.html")

    @app.get("/style.css")
    def frontend_styles():
        return send_from_directory(frontend_folder, "style.css")

    @app.get("/app.js")
    def frontend_script():
        return send_from_directory(frontend_folder, "app.js")

    for blueprint in API_BLUEPRINTS:
        app.register_blueprint(blueprint, url_prefix=f"/api/{blueprint.name}")

    @app.get("/api/health")
    def health_check():
        return jsonify(status="ok", service="gym-management-api")

    @app.get("/api/admin/dashboard")
    @require_admin
    def admin_dashboard():
        try:
            with get_db_connection() as connection:
                with connection.cursor(row_factory=dict_row) as cursor:
                    cursor.execute(
                        """
                        SELECT
                            (SELECT COUNT(*) FROM members) AS total_members,
                            (SELECT COUNT(*) FROM members WHERE status = 'active') AS active_members,
                            (SELECT COUNT(*) FROM trainers) AS total_coaches,
                            (SELECT COUNT(*) FROM trainers WHERE status = 'active') AS active_coaches,
                            (SELECT COUNT(*) FROM memberships) AS total_memberships,
                            (SELECT COUNT(*) FROM memberships
                             WHERE status = 'active'
                               AND start_date <= CURRENT_DATE
                               AND end_date >= CURRENT_DATE) AS active_memberships,
                            (SELECT COUNT(*) FROM payments
                             WHERE payment_status = 'paid') AS paid_payments,
                            (SELECT COUNT(*) FROM attendance) AS attendance_records,
                            (SELECT COALESCE(SUM(amount), 0)
                             FROM payments
                             WHERE payment_status = 'paid')::text AS paid_revenue
                        """
                    )
                    stats = cursor.fetchone()

                    cursor.execute(
                        """
                        SELECT t.trainer_id, t.first_name, t.last_name,
                               COUNT(DISTINCT mb.member_id) AS assigned_members
                        FROM trainers t
                        LEFT JOIN memberships mb ON mb.trainer_id = t.trainer_id
                        GROUP BY t.trainer_id, t.first_name, t.last_name
                        ORDER BY assigned_members DESC, t.last_name, t.first_name
                        """
                    )
                    coach_counts = cursor.fetchall()
        except (RuntimeError, psycopg.Error):
            app.logger.exception("Could not load admin dashboard")
            return jsonify(error="Database unavailable"), 503

        return jsonify(stats=stats, coach_assignment_counts=coach_counts)

    @app.errorhandler(404)
    def not_found(_error):
        return jsonify(error="Not found"), 404

    @app.errorhandler(500)
    def internal_server_error(_error):
        app.logger.exception("Unhandled server error")
        return jsonify(error="Internal server error"), 500

    return app


if __name__ == "__main__":
    create_app().run()
