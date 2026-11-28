from flask import Blueprint, jsonify, request
import psycopg
from psycopg.rows import dict_row

from ..database import get_db_connection
from ..authz import require_admin

bp = Blueprint("payments", __name__)


@bp.get("")
@require_admin
def list_payments():
    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    SELECT p.payment_id, p.member_id,
                           m.first_name, m.last_name,
                           p.membership_id, p.amount::text AS amount,
                           p.payment_method, p.payment_date::text AS payment_date,
                           p.payment_status, p.transaction_reference
                    FROM payments p
                    JOIN members m ON m.member_id = p.member_id
                    ORDER BY p.payment_date DESC
                    """
                )
                payments = cursor.fetchall()
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    return jsonify(payments)


@bp.post("")
@require_admin
def create_payment():
    data = request.get_json(silent=True) or {}
    required = ("member_id", "membership_id", "amount", "payment_method")
    if any(data.get(field) is None for field in required):
        return jsonify(error="member_id, membership_id, amount, and payment_method are required"), 400

    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    INSERT INTO payments
                        (member_id, membership_id, amount, payment_method,
                         payment_status, transaction_reference)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    RETURNING payment_id, member_id, membership_id,
                              amount::text AS amount, payment_method,
                              payment_status, transaction_reference
                    """,
                    (
                        data["member_id"],
                        data["membership_id"],
                        data["amount"],
                        data["payment_method"],
                        data.get("payment_status", "pending"),
                        data.get("transaction_reference"),
                    ),
                )
                payment = cursor.fetchone()
    except psycopg.errors.ForeignKeyViolation:
        return jsonify(error="Member or membership does not exist"), 400
    except psycopg.errors.UniqueViolation:
        return jsonify(error="Transaction reference already exists"), 409
    except psycopg.errors.CheckViolation:
        return jsonify(error="Invalid payment amount, method, or status"), 400
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    return jsonify(payment), 201


@bp.patch("/<int:payment_id>")
@require_admin
def update_payment(payment_id):
    data = request.get_json(silent=True) or {}
    if not data:
        return jsonify(error="No payment updates supplied"), 400

    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    UPDATE payments
                    SET amount = COALESCE(%s, amount),
                        payment_method = COALESCE(%s, payment_method),
                        payment_status = COALESCE(%s, payment_status),
                        transaction_reference = COALESCE(%s, transaction_reference)
                    WHERE payment_id = %s
                    RETURNING payment_id, member_id, membership_id,
                              amount::text AS amount, payment_method,
                              payment_date::text AS payment_date,
                              payment_status, transaction_reference
                    """,
                    (
                        data.get("amount"),
                        data.get("payment_method"),
                        data.get("payment_status"),
                        data.get("transaction_reference"),
                        payment_id,
                    ),
                )
                payment = cursor.fetchone()
    except psycopg.errors.UniqueViolation:
        return jsonify(error="Transaction reference already exists"), 409
    except psycopg.errors.CheckViolation:
        return jsonify(error="Invalid payment data"), 400
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    if not payment:
        return jsonify(error="Payment not found"), 404
    return jsonify(payment)
