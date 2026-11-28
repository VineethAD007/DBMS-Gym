from flask import Blueprint, jsonify, request, session
import psycopg
from psycopg.rows import dict_row

from ..database import get_db_connection
from ..authz import require_admin, login_required

bp = Blueprint("workouts", __name__)


@bp.get("")
@require_admin
def list_workouts():
    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    SELECT w.workout_id, w.member_id,
                           m.first_name, m.last_name,
                           w.trainer_id,
                           t.first_name AS trainer_first_name,
                           t.last_name AS trainer_last_name,
                           w.title, w.description,
                           w.created_at::text AS created_at
                    FROM workout_plans w
                    JOIN members m ON m.member_id = w.member_id
                    JOIN trainers t ON t.trainer_id = w.trainer_id
                    ORDER BY w.created_at DESC
                    """
                )
                workouts = cursor.fetchall()
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    return jsonify(workouts)


@bp.get("/<int:workout_id>")
@require_admin
def get_workout(workout_id):
    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    SELECT w.workout_id, w.member_id, w.trainer_id,
                           w.title, w.description, w.created_at
                    FROM workout_plans w
                    WHERE w.workout_id = %s
                    """,
                    (workout_id,),
                )
                workout = cursor.fetchone()
                if workout:
                    cursor.execute(
                        """
                        SELECT exercise_id, exercise_name, sets, repetitions,
                               duration_minutes, notes
                        FROM workout_exercises
                        WHERE workout_id = %s
                        ORDER BY exercise_id
                        """,
                        (workout_id,),
                    )
                    workout["exercises"] = cursor.fetchall()
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    if not workout:
        return jsonify(error="Workout plan not found"), 404
    return jsonify(workout)


@bp.post("")
@require_admin
def create_workout():
    data = request.get_json(silent=True) or {}
    required = ("member_id", "trainer_id", "title")
    if any(data.get(field) is None for field in required):
        return jsonify(error="member_id, trainer_id, and title are required"), 400

    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    INSERT INTO workout_plans
                        (member_id, trainer_id, title, description)
                    VALUES (%s, %s, %s, %s)
                    RETURNING workout_id, member_id, trainer_id,
                              title, description, created_at
                    """,
                    (
                        data["member_id"],
                        data["trainer_id"],
                        data["title"],
                        data.get("description"),
                    ),
                )
                workout = cursor.fetchone()
    except psycopg.errors.ForeignKeyViolation:
        return jsonify(error="Member or trainer does not exist"), 400
    except psycopg.errors.CheckViolation:
        return jsonify(error="Workout title is required"), 400
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    return jsonify(workout), 201


@bp.post("/<int:workout_id>/exercises")
@require_admin
def create_exercise(workout_id):
    data = request.get_json(silent=True) or {}
    if not data.get("exercise_name"):
        return jsonify(error="exercise_name is required"), 400

    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    INSERT INTO workout_exercises
                        (workout_id, exercise_name, sets, repetitions,
                         duration_minutes, notes)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    RETURNING exercise_id, workout_id, exercise_name,
                              sets, repetitions, duration_minutes, notes
                    """,
                    (
                        workout_id,
                        data["exercise_name"],
                        data.get("sets"),
                        data.get("repetitions"),
                        data.get("duration_minutes"),
                        data.get("notes"),
                    ),
                )
                exercise = cursor.fetchone()
    except psycopg.errors.ForeignKeyViolation:
        return jsonify(error="Workout plan does not exist"), 400
    except psycopg.errors.CheckViolation:
        return jsonify(error="Invalid exercise sets, repetitions, or duration"), 400
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    return jsonify(exercise), 201


@bp.post("/me/progress")
@login_required("member")
def log_member_progress():
    member_id = session["account_id"]
    data = request.get_json(silent=True) or {}
    workout_id = data.get("workout_id")
    if workout_id is None:
        return jsonify(error="workout_id is required"), 400

    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    SELECT workout_id
                    FROM workout_plans
                    WHERE workout_id = %s AND member_id = %s
                    """,
                    (workout_id, member_id),
                )
                if not cursor.fetchone():
                    return jsonify(error="Forbidden"), 403

                exercise_id = data.get("exercise_id")
                if exercise_id is not None:
                    cursor.execute(
                        """
                        SELECT exercise_id
                        FROM workout_exercises
                        WHERE exercise_id = %s AND workout_id = %s
                        """,
                        (exercise_id, workout_id),
                    )
                    if not cursor.fetchone():
                        return jsonify(error="Exercise does not belong to this workout"), 400

                cursor.execute(
                    """
                    INSERT INTO workout_progress
                        (workout_id, member_id, exercise_id,
                         repetitions_completed, duration_seconds, notes)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    RETURNING progress_id, workout_id, exercise_id,
                              completed_at::text AS completed_at,
                              repetitions_completed, duration_seconds, notes
                    """,
                    (
                        workout_id,
                        member_id,
                        exercise_id,
                        data.get("repetitions_completed"),
                        data.get("duration_seconds"),
                        data.get("notes"),
                    ),
                )
                progress = cursor.fetchone()
    except psycopg.errors.UndefinedTable:
        return jsonify(error="Workout progress migration is not applied"), 503
    except psycopg.errors.CheckViolation:
        return jsonify(error="Invalid progress values"), 400
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    return jsonify(progress), 201


@bp.get("/me/progress")
@login_required("member")
def member_progress():
    member_id = session["account_id"]
    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    SELECT progress_id, workout_id, exercise_id,
                           completed_at::text AS completed_at,
                           repetitions_completed, duration_seconds, notes
                    FROM workout_progress
                    WHERE member_id = %s
                    ORDER BY completed_at DESC
                    """,
                    (member_id,),
                )
                progress = cursor.fetchall()
    except psycopg.errors.UndefinedTable:
        return jsonify(progress=[]), 200
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    return jsonify(progress)


@bp.get("/me/members/<int:member_id>/progress")
@login_required("coach")
def coach_member_progress(member_id):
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
                    SELECT progress_id, workout_id, exercise_id,
                           completed_at::text AS completed_at,
                           repetitions_completed, duration_seconds, notes
                    FROM workout_progress
                    WHERE member_id = %s
                    ORDER BY completed_at DESC
                    """,
                    (member_id,),
                )
                progress = cursor.fetchall()
    except psycopg.errors.UndefinedTable:
        return jsonify(progress=[]), 200
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    return jsonify(progress)


@bp.post("/me/plans")
@login_required("coach")
def coach_create_workout():
    trainer_id = session["account_id"]
    data = request.get_json(silent=True) or {}
    if data.get("member_id") is None or not str(data.get("title", "")).strip():
        return jsonify(error="member_id and title are required"), 400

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
                    (data["member_id"], trainer_id),
                )
                assignment = cursor.fetchone()
                if not assignment or not assignment["is_assigned"]:
                    return jsonify(error="Forbidden: member is not assigned to you"), 403

                cursor.execute(
                    """
                    INSERT INTO workout_plans
                        (member_id, trainer_id, title, description)
                    VALUES (%s, %s, %s, %s)
                    RETURNING workout_id, member_id, trainer_id,
                              title, description, created_at::text AS created_at
                    """,
                    (
                        data["member_id"],
                        trainer_id,
                        data["title"].strip(),
                        data.get("description"),
                    ),
                )
                workout = cursor.fetchone()
    except psycopg.errors.CheckViolation:
        return jsonify(error="Invalid workout data"), 400
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    return jsonify(workout), 201


@bp.get("/me/plans")
@login_required("coach")
def coach_workouts():
    trainer_id = session["account_id"]
    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    SELECT w.workout_id, w.member_id,
                           m.first_name, m.last_name,
                           w.title, w.description,
                           w.created_at::text AS created_at
                    FROM workout_plans w
                    JOIN members m ON m.member_id = w.member_id
                    WHERE w.trainer_id = %s
                    ORDER BY w.created_at DESC
                    """,
                    (trainer_id,),
                )
                workouts = cursor.fetchall()
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    return jsonify(workouts)


@bp.post("/me/plans/<int:workout_id>/exercises")
@login_required("coach")
def coach_add_exercise(workout_id):
    trainer_id = session["account_id"]
    data = request.get_json(silent=True) or {}
    if not str(data.get("exercise_name", "")).strip():
        return jsonify(error="exercise_name is required"), 400

    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    SELECT workout_id
                    FROM workout_plans
                    WHERE workout_id = %s AND trainer_id = %s
                    """,
                    (workout_id, trainer_id),
                )
                if not cursor.fetchone():
                    return jsonify(error="Forbidden"), 403

                cursor.execute(
                    """
                    INSERT INTO workout_exercises
                        (workout_id, exercise_name, sets, repetitions,
                         duration_minutes, notes)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    RETURNING exercise_id, workout_id, exercise_name,
                              sets, repetitions, duration_minutes, notes
                    """,
                    (
                        workout_id,
                        data["exercise_name"].strip(),
                        data.get("sets"),
                        data.get("repetitions"),
                        data.get("duration_minutes"),
                        data.get("notes"),
                    ),
                )
                exercise = cursor.fetchone()
    except psycopg.errors.CheckViolation:
        return jsonify(error="Invalid exercise data"), 400
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    return jsonify(exercise), 201


@bp.patch("/me/plans/<int:workout_id>")
@login_required("coach")
def coach_update_workout(workout_id):
    trainer_id = session["account_id"]
    data = request.get_json(silent=True) or {}
    if not data:
        return jsonify(error="No workout updates supplied"), 400

    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    UPDATE workout_plans
                    SET title = COALESCE(%s, title),
                        description = COALESCE(%s, description)
                    WHERE workout_id = %s AND trainer_id = %s
                    RETURNING workout_id, member_id, trainer_id,
                              title, description,
                              created_at::text AS created_at
                    """,
                    (data.get("title"), data.get("description"), workout_id, trainer_id),
                )
                workout = cursor.fetchone()
    except psycopg.errors.CheckViolation:
        return jsonify(error="Invalid workout data"), 400
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    if not workout:
        return jsonify(error="Workout plan not found or not owned by this coach"), 404
    return jsonify(workout)


@bp.delete("/me/plans/<int:workout_id>")
@login_required("coach")
def coach_delete_workout(workout_id):
    trainer_id = session["account_id"]
    try:
        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    DELETE FROM workout_plans
                    WHERE workout_id = %s AND trainer_id = %s
                    RETURNING workout_id
                    """,
                    (workout_id, trainer_id),
                )
                deleted = cursor.fetchone()
    except (RuntimeError, psycopg.Error):
        return jsonify(error="Database unavailable"), 503

    if not deleted:
        return jsonify(error="Workout plan not found or not owned by this coach"), 404
    return jsonify(message="Workout plan deleted")
