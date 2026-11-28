from flask import Blueprint, jsonify, request
import psycopg
from psycopg.rows import dict_row

from ..database import get_db_connection
from ..authz import require_admin

bp = Blueprint("memberships", __name__)


@bp.get("")
@require_admin
def list_memberships():
    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    SELECT mb.membership_id, mb.member_id,
                           m.first_name, m.last_name,
                           mb.plan_id, p.plan_name,
                           mb.start_date::text AS start_date,
                           mb.end_date::text AS end_date,
                           mb.status, mb.trainer_id,
                           t.first_name AS coach_first_name,
                           t.last_name AS coach_last_name
                    FROM memberships mb
                    JOIN members m ON m.member_id = mb.member_id
                    JOIN membership_plans p ON p.plan_id = mb.plan_id
                    LEFT JOIN trainers t ON t.trainer_id = mb.trainer_id
                    ORDER BY mb.start_date DESC, mb.membership_id DESC
                    """
                )
                memberships = cursor.fetchall()
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    return jsonify(memberships)


@bp.get("/plans")
@require_admin
def list_membership_plans():
    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    SELECT plan_id, plan_name, duration_months,
                           price::text AS price, description
                    FROM membership_plans
                    ORDER BY duration_months, price
                    """
                )
                plans = cursor.fetchall()
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    return jsonify(plans)


@bp.get("/<int:membership_id>")
@require_admin
def get_membership(membership_id):
    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    SELECT mb.membership_id, mb.member_id,
                           m.first_name, m.last_name,
                           mb.plan_id, p.plan_name,
                           mb.start_date::text AS start_date,
                           mb.end_date::text AS end_date,
                           mb.status, mb.trainer_id,
                           t.first_name AS coach_first_name,
                           t.last_name AS coach_last_name
                    FROM memberships mb
                    JOIN members m ON m.member_id = mb.member_id
                    JOIN membership_plans p ON p.plan_id = mb.plan_id
                    LEFT JOIN trainers t ON t.trainer_id = mb.trainer_id
                    WHERE mb.membership_id = %s
                    """,
                    (membership_id,),
                )
                membership = cursor.fetchone()
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    if not membership:
        return jsonify(error="Membership not found"), 404
    return jsonify(membership)


@bp.post("")
@require_admin
def create_membership():
    data = request.get_json(silent=True) or {}
    required = ("member_id", "plan_id", "start_date", "end_date")
    if any(data.get(field) is None for field in required):
        return jsonify(error="member_id, plan_id, start_date, and end_date are required"), 400

    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    INSERT INTO memberships
                        (member_id, plan_id, start_date, end_date, status, trainer_id)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    RETURNING membership_id, member_id, plan_id,
                              start_date::text AS start_date,
                              end_date::text AS end_date, status, trainer_id
                    """,
                    (
                        data["member_id"],
                        data["plan_id"],
                        data["start_date"],
                        data["end_date"],
                        data.get("status", "active"),
                        data.get("trainer_id"),
                    ),
                )
                membership = cursor.fetchone()
    except psycopg.errors.ForeignKeyViolation:
        return jsonify(error="Member or plan does not exist"), 400
    except psycopg.errors.CheckViolation:
        return jsonify(error="Invalid membership dates or status"), 400
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    return jsonify(membership), 201


@bp.post("/plans")
@require_admin
def create_membership_plan():
    data = request.get_json(silent=True) or {}
    required = ("plan_name", "duration_months", "price")
    if any(data.get(field) is None or str(data.get(field, "")).strip() == "" for field in required):
        return jsonify(error="plan_name, duration_months, and price are required"), 400

    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    INSERT INTO membership_plans
                        (plan_name, duration_months, price, description)
                    VALUES (%s, %s, %s, %s)
                    RETURNING plan_id, plan_name, duration_months,
                              price::text AS price, description
                    """,
                    (
                        data["plan_name"].strip(),
                        data["duration_months"],
                        data["price"],
                        data.get("description"),
                    ),
                )
                plan = cursor.fetchone()
    except psycopg.errors.UniqueViolation:
        return jsonify(error="A plan with this name already exists"), 409
    except psycopg.errors.CheckViolation:
        return jsonify(error="Invalid plan duration or price"), 400
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    return jsonify(plan), 201


@bp.patch("/plans/<int:plan_id>")
@require_admin
def update_membership_plan(plan_id):
    data = request.get_json(silent=True) or {}
    if not data:
        return jsonify(error="No plan updates supplied"), 400

    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    UPDATE membership_plans
                    SET plan_name = COALESCE(%s, plan_name),
                        duration_months = COALESCE(%s, duration_months),
                        price = COALESCE(%s, price),
                        description = COALESCE(%s, description)
                    WHERE plan_id = %s
                    RETURNING plan_id, plan_name, duration_months,
                              price::text AS price, description
                    """,
                    (
                        data.get("plan_name"),
                        data.get("duration_months"),
                        data.get("price"),
                        data.get("description"),
                        plan_id,
                    ),
                )
                plan = cursor.fetchone()
    except psycopg.errors.UniqueViolation:
        return jsonify(error="A plan with this name already exists"), 409
    except psycopg.errors.CheckViolation:
        return jsonify(error="Invalid plan duration or price"), 400
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    if not plan:
        return jsonify(error="Membership plan not found"), 404
    return jsonify(plan)


@bp.patch("/<int:membership_id>")
@require_admin
def update_membership(membership_id):
    data = request.get_json(silent=True) or {}
    if not data:
        return jsonify(error="No membership updates supplied"), 400

    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    UPDATE memberships
                    SET plan_id = COALESCE(%s, plan_id),
                        start_date = COALESCE(%s, start_date),
                        end_date = COALESCE(%s, end_date),
                        status = COALESCE(%s, status),
                        trainer_id = CASE WHEN %s THEN %s ELSE trainer_id END
                    WHERE membership_id = %s
                    RETURNING membership_id, member_id, plan_id,
                              start_date::text AS start_date,
                              end_date::text AS end_date,
                              status, trainer_id
                    """,
                    (
                        data.get("plan_id"),
                        data.get("start_date"),
                        data.get("end_date"),
                        data.get("status"),
                        "trainer_id" in data,
                        data.get("trainer_id"),
                        membership_id,
                    ),
                )
                membership = cursor.fetchone()
    except psycopg.errors.ForeignKeyViolation:
        return jsonify(error="Member, plan, or coach does not exist"), 400
    except psycopg.errors.CheckViolation:
        return jsonify(error="Invalid membership dates or status"), 400
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    if not membership:
        return jsonify(error="Membership not found"), 404
    return jsonify(membership)
