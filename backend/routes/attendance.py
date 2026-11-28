from flask import Blueprint, jsonify, request, session
import psycopg
from psycopg.rows import dict_row

from ..database import get_db_connection
from ..authz import require_admin, login_required

bp = Blueprint("attendance", __name__)


@bp.get("")
@require_admin
def list_attendance():
    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    SELECT a.attendance_id, a.member_id,
                           m.first_name, m.last_name,
                           a.check_in::text AS check_in,
                           a.check_out::text AS check_out
                    FROM attendance a
                    JOIN members m ON m.member_id = a.member_id
                    ORDER BY a.check_in DESC
                    """
                )
                attendance = cursor.fetchall()
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    return jsonify(attendance)


@bp.post("")
@require_admin
def check_in():
    data = request.get_json(silent=True) or {}
    if data.get("member_id") is None:
        return jsonify(error="member_id is required"), 400

    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    INSERT INTO attendance (member_id, check_in)
                    VALUES (%s, COALESCE(%s, CURRENT_TIMESTAMP))
                    RETURNING attendance_id, member_id, check_in, check_out
                    """,
                    (data["member_id"], data.get("check_in")),
                )
                attendance = cursor.fetchone()
    except psycopg.errors.ForeignKeyViolation:
        return jsonify(error="Member does not exist"), 400
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    return jsonify(attendance), 201


@bp.patch("/<int:attendance_id>/check-out")
@require_admin
def check_out(attendance_id):
    data = request.get_json(silent=True) or {}
    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    UPDATE attendance
                    SET check_out = COALESCE(%s, CURRENT_TIMESTAMP)
                    WHERE attendance_id = %s
                    RETURNING attendance_id, member_id, check_in, check_out
                    """,
                    (data.get("check_out"), attendance_id),
                )
                attendance = cursor.fetchone()
    except psycopg.errors.CheckViolation:
        return jsonify(error="Check-out cannot be before check-in"), 400
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    if not attendance:
        return jsonify(error="Attendance record not found"), 404
    return jsonify(attendance)


@bp.post("/me/check-in")
@login_required("member")
def member_check_in():
    member_id = session["account_id"]
    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    SELECT attendance_id
                    FROM attendance
                    WHERE member_id = %s AND check_out IS NULL
                    LIMIT 1
                    """,
                    (member_id,),
                )
                if cursor.fetchone():
                    return jsonify(error="You already have an active check-in"), 409

                cursor.execute(
                    """
                    INSERT INTO attendance (member_id, check_in)
                    VALUES (%s, CURRENT_TIMESTAMP)
                    RETURNING attendance_id, member_id,
                              check_in::text AS check_in, check_out
                    """,
                    (member_id,),
                )
                attendance = cursor.fetchone()
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    return jsonify(attendance), 201


@bp.post("/me/check-out")
@login_required("member")
def member_check_out():
    member_id = session["account_id"]
    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    UPDATE attendance
                    SET check_out = CURRENT_TIMESTAMP
                    WHERE attendance_id = (
                        SELECT attendance_id
                        FROM attendance
                        WHERE member_id = %s AND check_out IS NULL
                        ORDER BY check_in DESC
                        LIMIT 1
                    )
                    RETURNING attendance_id, member_id,
                              check_in::text AS check_in,
                              check_out::text AS check_out
                    """,
                    (member_id,),
                )
                attendance = cursor.fetchone()
    except psycopg.errors.CheckViolation:
        return jsonify(error="Check-out cannot be before check-in"), 400
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    if not attendance:
        return jsonify(error="No active check-in found"), 409
    return jsonify(attendance)
