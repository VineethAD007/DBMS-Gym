from flask import Blueprint, jsonify, request, session
import psycopg
from psycopg.rows import dict_row
from werkzeug.security import generate_password_hash

from ..database import get_db_connection
from ..authz import require_admin, login_required

bp = Blueprint("members", __name__)


@bp.get("")
@require_admin
def list_members():
    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    SELECT m.member_id, m.first_name, m.last_name, m.email, m.phone,
                           m.date_of_birth::text AS date_of_birth, m.gender,
                           m.address, m.emergency_contact,
                           m.joining_date::text AS joining_date, m.status,
                           mb.membership_id,
                           mb.status AS membership_status,
                           mb.trainer_id,
                           t.first_name AS coach_first_name,
                           t.last_name AS coach_last_name
                    FROM members m
                    LEFT JOIN LATERAL (
                        SELECT membership_id, status, trainer_id
                        FROM memberships
                        WHERE member_id = m.member_id
                        ORDER BY start_date DESC, membership_id DESC
                        LIMIT 1
                    ) mb ON TRUE
                    LEFT JOIN trainers t ON t.trainer_id = mb.trainer_id
                    ORDER BY m.last_name, m.first_name
                    """
                )
                members = cursor.fetchall()
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    return jsonify(members)


@bp.get("/<int:member_id>")
@require_admin
def get_member(member_id):
    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    SELECT member_id, first_name, last_name, email, phone,
                           date_of_birth::text AS date_of_birth, gender,
                           address, emergency_contact,
                           joining_date::text AS joining_date, status
                    FROM members
                    WHERE member_id = %s
                    """,
                    (member_id,),
                )
                member = cursor.fetchone()
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    if not member:
        return jsonify(error="Member not found"), 404
    return jsonify(member)


@bp.post("")
@require_admin
def create_member():
    data = request.get_json(silent=True) or {}
    required = ("first_name", "last_name", "email", "phone", "password")
    if any(not str(data.get(field, "")).strip() for field in required):
        return jsonify(error="first_name, last_name, email, phone, and password are required"), 400
    if len(str(data["password"])) < 8:
        return jsonify(error="Password must be at least 8 characters"), 400

    password_hash = generate_password_hash(str(data["password"]))
    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    INSERT INTO members
                        (first_name, last_name, email, phone, date_of_birth, gender,
                         address, emergency_contact, joining_date, status, password_hash)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s,
                            COALESCE(%s, CURRENT_DATE), %s, %s)
                    RETURNING member_id, first_name, last_name, email, phone,
                              date_of_birth::text AS date_of_birth, gender,
                              address, emergency_contact,
                              joining_date::text AS joining_date, status
                    """,
                    (
                        data["first_name"].strip(),
                        data["last_name"].strip(),
                        str(data["email"]).strip().lower(),
                        data["phone"].strip(),
                        data.get("date_of_birth"),
                        data.get("gender"),
                        data.get("address"),
                        data.get("emergency_contact"),
                        data.get("joining_date"),
                        data.get("status", "active"),
                        password_hash,
                    ),
                )
                member = cursor.fetchone()
    except psycopg.errors.UniqueViolation:
        return jsonify(error="A member with this email already exists"), 409
    except psycopg.errors.CheckViolation:
        return jsonify(error="Invalid member data"), 400
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    return jsonify(member), 201


@bp.post("/<int:member_id>/password")
@require_admin
def reset_member_password(member_id):
    data = request.get_json(silent=True) or {}
    password = str(data.get("password", ""))
    if len(password) < 8:
        return jsonify(error="Password must be at least 8 characters"), 400

    try:
        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE members
                    SET password_hash = %s
                    WHERE member_id = %s
                    RETURNING member_id
                    """,
                    (generate_password_hash(password), member_id),
                )
                updated = cursor.fetchone()
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    if not updated:
        return jsonify(error="Member not found"), 404
    return jsonify(message="Member password reset successfully")


@bp.patch("/<int:member_id>")
@require_admin
def update_member(member_id):
    data = request.get_json(silent=True) or {}
    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    UPDATE members
                    SET first_name = COALESCE(%s, first_name),
                        last_name = COALESCE(%s, last_name),
                        email = COALESCE(%s, email),
                        phone = COALESCE(%s, phone),
                        date_of_birth = COALESCE(%s, date_of_birth),
                        gender = COALESCE(%s, gender),
                        address = COALESCE(%s, address),
                        emergency_contact = COALESCE(%s, emergency_contact),
                        status = COALESCE(%s, status)
                    WHERE member_id = %s
                    RETURNING member_id, first_name, last_name, email, phone,
                              date_of_birth::text AS date_of_birth, gender,
                              address, emergency_contact,
                              joining_date::text AS joining_date, status
                    """,
                    (
                        data.get("first_name"),
                        data.get("last_name"),
                        str(data["email"]).strip().lower() if data.get("email") else None,
                        data.get("phone"),
                        data.get("date_of_birth"),
                        data.get("gender"),
                        data.get("address"),
                        data.get("emergency_contact"),
                        data.get("status"),
                        member_id,
                    ),
                )
                member = cursor.fetchone()
    except psycopg.errors.UniqueViolation:
        return jsonify(error="A member with this email already exists"), 409
    except psycopg.errors.CheckViolation:
        return jsonify(error="Invalid member data"), 400
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    if not member:
        return jsonify(error="Member not found"), 404
    return jsonify(member)


@bp.get("/me/profile")
@login_required("member")
def member_profile():
    member_id = session["account_id"]
    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    SELECT member_id, first_name, last_name, email, phone,
                           date_of_birth::text AS date_of_birth, gender,
                           address, emergency_contact,
                           joining_date::text AS joining_date, status
                    FROM members
                    WHERE member_id = %s
                    """,
                    (member_id,),
                )
                member = cursor.fetchone()
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    if not member:
        return jsonify(error="Member not found"), 404
    return jsonify(member)


@bp.get("/me/membership")
@login_required("member")
def member_membership():
    member_id = session["account_id"]
    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    SELECT mb.membership_id, mb.status,
                           mb.start_date::text AS start_date,
                           mb.end_date::text AS end_date,
                           p.plan_name, p.duration_months, p.price::text AS price,
                           mb.trainer_id,
                           t.first_name AS coach_first_name,
                           t.last_name AS coach_last_name
                    FROM memberships mb
                    JOIN membership_plans p ON p.plan_id = mb.plan_id
                    LEFT JOIN trainers t ON t.trainer_id = mb.trainer_id
                    WHERE mb.member_id = %s
                    ORDER BY mb.start_date DESC, mb.membership_id DESC
                    LIMIT 1
                    """,
                    (member_id,),
                )
                membership = cursor.fetchone()
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    return jsonify(membership or {})


@bp.get("/me/payments")
@login_required("member")
def member_payments():
    member_id = session["account_id"]
    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    SELECT payment_id, membership_id, amount::text AS amount,
                           payment_method, payment_date::text AS payment_date,
                           payment_status, transaction_reference
                    FROM payments
                    WHERE member_id = %s
                    ORDER BY payment_date DESC
                    """,
                    (member_id,),
                )
                payments = cursor.fetchall()
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    return jsonify(payments)


@bp.get("/me/attendance")
@login_required("member")
def member_attendance():
    member_id = session["account_id"]
    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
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


@bp.get("/me/workouts")
@login_required("member")
def member_workouts():
    member_id = session["account_id"]
    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    SELECT w.workout_id, w.title, w.description,
                           w.created_at::text AS created_at,
                           t.trainer_id,
                           t.first_name AS coach_first_name,
                           t.last_name AS coach_last_name
                    FROM workout_plans w
                    JOIN trainers t ON t.trainer_id = w.trainer_id
                    WHERE w.member_id = %s
                    ORDER BY w.created_at DESC
                    """,
                    (member_id,),
                )
                plans = cursor.fetchall()

                for plan in plans:
                    cursor.execute(
                        """
                        SELECT exercise_id, exercise_name, sets, repetitions,
                               duration_minutes, notes
                        FROM workout_exercises
                        WHERE workout_id = %s
                        ORDER BY exercise_id
                        """,
                        (plan["workout_id"],),
                    )
                    plan["exercises"] = cursor.fetchall()
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    return jsonify(plans)
