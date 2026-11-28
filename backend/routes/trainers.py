from flask import Blueprint, jsonify, request, session
import psycopg
from psycopg.rows import dict_row
from werkzeug.security import generate_password_hash

from ..database import get_db_connection
from ..authz import require_admin, login_required

bp = Blueprint("trainers", __name__)


@bp.get("")
@require_admin
def list_trainers():
    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    SELECT t.trainer_id, t.first_name, t.last_name, t.email, t.phone,
                           t.specialization, t.salary::text AS salary,
                           t.joining_date::text AS joining_date, t.status,
                           COUNT(DISTINCT mb.member_id) AS assigned_members
                    FROM trainers t
                    LEFT JOIN memberships mb ON mb.trainer_id = t.trainer_id
                    GROUP BY t.trainer_id, t.first_name, t.last_name, t.email, t.phone,
                             t.specialization, t.salary, t.joining_date, t.status
                    ORDER BY t.last_name, t.first_name
                    """
                )
                trainers = cursor.fetchall()
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    return jsonify(trainers)


@bp.get("/<int:trainer_id>")
@require_admin
def get_trainer(trainer_id):
    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    SELECT trainer_id, first_name, last_name, email, phone,
                           specialization, salary::text AS salary,
                           joining_date::text AS joining_date, status
                    FROM trainers
                    WHERE trainer_id = %s
                    """,
                    (trainer_id,),
                )
                trainer = cursor.fetchone()
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    if not trainer:
        return jsonify(error="Trainer not found"), 404
    return jsonify(trainer)


@bp.post("")
@require_admin
def create_trainer():
    data = request.get_json(silent=True) or {}
    required = ("first_name", "last_name", "email", "phone", "specialization", "salary", "password")
    if any(data.get(field) is None or str(data.get(field, "")).strip() == "" for field in required):
        return jsonify(error="first_name, last_name, email, phone, specialization, salary, and password are required"), 400
    if len(str(data["password"])) < 8:
        return jsonify(error="Password must be at least 8 characters"), 400

    password_hash = generate_password_hash(str(data["password"]))
    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    INSERT INTO trainers
                        (first_name, last_name, email, phone, specialization, salary,
                         joining_date, status, password_hash)
                    VALUES (%s, %s, %s, %s, %s, %s,
                            COALESCE(%s, CURRENT_DATE), %s, %s)
                    RETURNING trainer_id, first_name, last_name, email, phone,
                              specialization, salary::text AS salary,
                              joining_date::text AS joining_date, status
                    """,
                    (
                        data["first_name"].strip(),
                        data["last_name"].strip(),
                        str(data["email"]).strip().lower(),
                        data["phone"].strip(),
                        data["specialization"].strip(),
                        data["salary"],
                        data.get("joining_date"),
                        data.get("status", "active"),
                        password_hash,
                    ),
                )
                trainer = cursor.fetchone()
    except psycopg.errors.UniqueViolation:
        return jsonify(error="A trainer with this email already exists"), 409
    except psycopg.errors.CheckViolation:
        return jsonify(error="Invalid trainer data"), 400
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    return jsonify(trainer), 201


@bp.post("/<int:trainer_id>/password")
@require_admin
def reset_trainer_password(trainer_id):
    data = request.get_json(silent=True) or {}
    password = str(data.get("password", ""))
    if len(password) < 8:
        return jsonify(error="Password must be at least 8 characters"), 400

    try:
        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE trainers
                    SET password_hash = %s
                    WHERE trainer_id = %s
                    RETURNING trainer_id
                    """,
                    (generate_password_hash(password), trainer_id),
                )
                updated = cursor.fetchone()
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    if not updated:
        return jsonify(error="Trainer not found"), 404
    return jsonify(message="Trainer password reset successfully")


@bp.patch("/<int:trainer_id>")
@require_admin
def update_trainer(trainer_id):
    data = request.get_json(silent=True) or {}
    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    UPDATE trainers
                    SET first_name = COALESCE(%s, first_name),
                        last_name = COALESCE(%s, last_name),
                        email = COALESCE(%s, email),
                        phone = COALESCE(%s, phone),
                        specialization = COALESCE(%s, specialization),
                        salary = COALESCE(%s, salary),
                        status = COALESCE(%s, status)
                    WHERE trainer_id = %s
                    RETURNING trainer_id, first_name, last_name, email, phone,
                              specialization, salary::text AS salary,
                              joining_date::text AS joining_date, status
                    """,
                    (
                        data.get("first_name"),
                        data.get("last_name"),
                        str(data["email"]).strip().lower() if data.get("email") else None,
                        data.get("phone"),
                        data.get("specialization"),
                        data.get("salary"),
                        data.get("status"),
                        trainer_id,
                    ),
                )
                trainer = cursor.fetchone()
    except psycopg.errors.UniqueViolation:
        return jsonify(error="A trainer with this email already exists"), 409
    except psycopg.errors.CheckViolation:
        return jsonify(error="Invalid trainer data"), 400
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    if not trainer:
        return jsonify(error="Trainer not found"), 404
    return jsonify(trainer)


@bp.get("/me/profile")
@login_required("coach")
def coach_profile():
    trainer_id = session["account_id"]
    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    SELECT trainer_id, first_name, last_name, email, phone,
                           specialization, salary::text AS salary,
                           joining_date::text AS joining_date, status
                    FROM trainers
                    WHERE trainer_id = %s
                    """,
                    (trainer_id,),
                )
                trainer = cursor.fetchone()
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    if not trainer:
        return jsonify(error="Coach not found"), 404
    return jsonify(trainer)


@bp.get("/me/members")
@login_required("coach")
def assigned_members():
    trainer_id = session["account_id"]
    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    SELECT DISTINCT m.member_id, m.first_name, m.last_name,
                           m.email, m.phone, m.status,
                           mb.membership_id, mb.status AS membership_status,
                           mb.start_date::text AS start_date,
                           mb.end_date::text AS end_date
                    FROM memberships mb
                    JOIN members m ON m.member_id = mb.member_id
                    WHERE mb.trainer_id = %s
                    ORDER BY m.last_name, m.first_name
                    """,
                    (trainer_id,),
                )
                members = cursor.fetchall()
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    return jsonify(members)


@bp.get("/me/members/<int:member_id>/attendance")
@login_required("coach")
def assigned_member_attendance(member_id):
    trainer_id = session["account_id"]
    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    SELECT EXISTS (
                        SELECT 1
                        FROM memberships
                        WHERE member_id = %s AND trainer_id = %s
                    ) AS is_assigned
                    """,
                    (member_id, trainer_id),
                )
                assignment = cursor.fetchone()
                if not assignment or not assignment["is_assigned"]:
                    return jsonify(error="Forbidden"), 403

                cursor.execute(
                    """
                    SELECT attendance_id, check_in::text AS check_in,
                           check_out::text AS check_out
                    FROM attendance
                    WHERE member_id = %s
                    ORDER BY check_in DESC
                    """,
                    (member_id,),
                )
                attendance = cursor.fetchall()
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    return jsonify(attendance)


@bp.get("/me/members/<int:member_id>")
@login_required("coach")
def assigned_member_profile(member_id):
    trainer_id = session["account_id"]
    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    SELECT EXISTS (
                        SELECT 1
                        FROM memberships
                        WHERE member_id = %s AND trainer_id = %s
                    ) AS is_assigned
                    """,
                    (member_id, trainer_id),
                )
                assignment = cursor.fetchone()
                if not assignment or not assignment["is_assigned"]:
                    return jsonify(error="Forbidden"), 403

                cursor.execute(
                    """
                    SELECT m.member_id, m.first_name, m.last_name, m.email,
                           m.phone, m.date_of_birth::text AS date_of_birth,
                           m.gender, m.status,
                           mb.membership_id, mb.status AS membership_status,
                           mb.start_date::text AS start_date,
                           mb.end_date::text AS end_date,
                           p.plan_name
                    FROM members m
                    LEFT JOIN LATERAL (
                        SELECT membership_id, status, start_date, end_date, plan_id
                        FROM memberships
                        WHERE member_id = m.member_id
                        ORDER BY start_date DESC, membership_id DESC
                        LIMIT 1
                    ) mb ON TRUE
                    LEFT JOIN membership_plans p ON p.plan_id = mb.plan_id
                    WHERE m.member_id = %s
                    """,
                    (member_id,),
                )
                member = cursor.fetchone()
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    if not member:
        return jsonify(error="Member not found"), 404
    return jsonify(member)
