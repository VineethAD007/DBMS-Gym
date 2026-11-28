from backend.app import create_app
from unittest.mock import MagicMock, patch
from werkzeug.security import generate_password_hash


def test_health_endpoint_returns_ok():
    response = create_app().test_client().get("/api/health")

    assert response.status_code == 200
    assert response.get_json() == {
        "service": "gym-management-api",
        "status": "ok",
    }


def test_unknown_api_route_returns_json_404():
    response = create_app().test_client().get("/api/not-a-route")

    assert response.status_code == 404
    assert response.get_json() == {"error": "Not found"}


@patch("backend.routes.members.get_db_connection")
def test_members_endpoint_returns_database_rows(mock_get_connection):
    members = [
        {
            "member_id": 1,
            "first_name": "Aarav",
            "last_name": "Sharma",
            "email": "aarav.sharma@example.com",
            "phone": "+91-9876501001",
            "date_of_birth": "1995-03-14",
            "gender": "male",
            "address": "12 Lake View Road, Pune",
            "emergency_contact": "Meera Sharma +91-9876502001",
            "joining_date": "2026-06-01",
            "status": "active",
        }
    ]

    cursor = MagicMock()
    cursor.fetchall.return_value = members
    connection = MagicMock()
    connection.__enter__.return_value = connection
    connection.cursor.return_value.__enter__.return_value = cursor
    mock_get_connection.return_value = connection

    app = create_app()
    client = app.test_client()
    with client.session_transaction() as user_session:
        user_session["role"] = "admin"
        user_session["account_id"] = 1
        user_session["username"] = "admin"
        user_session["csrf_token"] = "test-csrf"

    response = client.get("/api/members")

    assert response.status_code == 200
    assert response.get_json() == members


def test_all_api_blueprints_register_routes():
    app = create_app()
    rules = {rule.rule for rule in app.url_map.iter_rules()}

    assert "/api/health" in rules
    assert "/api/auth/login" in rules
    assert "/api/auth/logout" in rules
    assert "/api/auth/me" in rules
    assert "/api/members" in rules
    assert "/api/trainers" in rules
    assert "/api/memberships" in rules
    assert "/api/memberships/plans" in rules
    assert "/api/payments" in rules
    assert "/api/attendance" in rules
    assert "/api/workouts" in rules


def test_frontend_is_served_by_flask():
    client = create_app().test_client()

    index = client.get("/")
    styles = client.get("/style.css")
    script = client.get("/app.js")

    assert index.status_code == 200
    assert b"id=\"app\"" in index.data
    assert styles.status_code == 200
    assert script.status_code == 200


def test_management_endpoint_requires_login():
    response = create_app().test_client().get("/api/members")

    assert response.status_code == 401
    assert response.get_json() == {"error": "Authentication required"}


def test_member_role_cannot_access_admin_members():
    client = create_app().test_client()
    with client.session_transaction() as user_session:
        user_session["role"] = "member"
        user_session["account_id"] = 1
        user_session["username"] = "member@example.com"
        user_session["csrf_token"] = "test-csrf"

    response = client.get("/api/members")

    assert response.status_code == 403
    assert response.get_json() == {"error": "Forbidden"}


def test_session_mutation_requires_csrf_token():
    client = create_app().test_client()
    with client.session_transaction() as user_session:
        user_session["role"] = "admin"
        user_session["account_id"] = 1
        user_session["username"] = "admin"
        user_session["csrf_token"] = "expected-csrf"

    response = client.post(
        "/api/auth/logout",
        headers={"X-CSRF-Token": "wrong-csrf"},
    )

    assert response.status_code == 403
    assert response.get_json() == {"error": "Invalid or missing CSRF token"}


def test_member_portal_profile_requires_member_role():
    client = create_app().test_client()
    response = client.get("/api/members/me/profile")

    assert response.status_code == 401

    with client.session_transaction() as user_session:
        user_session["role"] = "coach"
        user_session["account_id"] = 1
        user_session["csrf_token"] = "test-csrf"

    response = client.get("/api/members/me/profile")
    assert response.status_code == 403


def test_coach_cannot_access_member_profile():
    client = create_app().test_client()
    with client.session_transaction() as user_session:
        user_session["role"] = "coach"
        user_session["account_id"] = 1
        user_session["csrf_token"] = "test-csrf"

    response = client.get("/api/members/me/profile")

    assert response.status_code == 403


def test_login_rejects_invalid_role():
    response = create_app().test_client().post(
        "/api/auth/login",
        json={"username": "admin", "password": "secret", "role": "owner"},
    )

    assert response.status_code == 400
    assert response.get_json() == {"error": "Invalid login role"}


def test_logout_clears_session():
    client = create_app().test_client()
    with client.session_transaction() as user_session:
        user_session["role"] = "admin"
        user_session["account_id"] = 1
        user_session["username"] = "admin"
        user_session["csrf_token"] = "test-csrf"

    response = client.post("/api/auth/logout", headers={"X-CSRF-Token": "test-csrf"})
    assert response.status_code == 200

    me_response = client.get("/api/auth/me")
    assert me_response.status_code == 401


def test_expired_or_missing_session_cannot_access_me():
    response = create_app().test_client().get("/api/auth/me")

    assert response.status_code == 401
    assert response.get_json() == {"error": "Authentication required"}


def test_member_check_in_route_requires_member_role():
    client = create_app().test_client()
    with client.session_transaction() as user_session:
        user_session["role"] = "coach"
        user_session["account_id"] = 1
        user_session["csrf_token"] = "test-csrf"

    response = client.post(
        "/api/attendance/me/check-in",
        headers={"X-CSRF-Token": "test-csrf"},
    )

    assert response.status_code == 403


@patch("backend.routes.auth.get_db_connection")
def test_member_role_login_accepts_member_account(mock_get_connection):
    password_hash = generate_password_hash("valid-member-password")
    cursor = MagicMock()
    cursor.fetchone.return_value = {
        "account_id": 7,
        "username": "member@example.com",
        "email": "member@example.com",
        "password_hash": password_hash,
        "role": "member",
    }
    connection = MagicMock()
    connection.__enter__.return_value = connection
    connection.cursor.return_value.__enter__.return_value = cursor
    mock_get_connection.return_value = connection

    response = create_app().test_client().post(
        "/api/auth/login",
        json={
            "username": "member@example.com",
            "password": "valid-member-password",
            "role": "member",
        },
    )

    assert response.status_code == 200
    assert response.get_json()["role"] == "member"


@patch("backend.routes.auth.get_db_connection")
def test_wrong_role_login_is_rejected(mock_get_connection):
    cursor = MagicMock()
    cursor.fetchone.return_value = None
    connection = MagicMock()
    connection.__enter__.return_value = connection
    connection.cursor.return_value.__enter__.return_value = cursor
    mock_get_connection.return_value = connection

    response = create_app().test_client().post(
        "/api/auth/login",
        json={
            "username": "admin@example.com",
            "password": "wrong-password",
            "role": "coach",
        },
    )

    assert response.status_code == 401
    assert response.get_json() == {"error": "Invalid username or password"}


@patch("backend.routes.attendance.get_db_connection")
def test_member_duplicate_check_in_is_rejected(mock_get_connection):
    cursor = MagicMock()
    cursor.fetchone.return_value = {"attendance_id": 123}
    connection = MagicMock()
    connection.__enter__.return_value = connection
    connection.cursor.return_value.__enter__.return_value = cursor
    mock_get_connection.return_value = connection

    client = create_app().test_client()
    with client.session_transaction() as user_session:
        user_session["role"] = "member"
        user_session["account_id"] = 1
        user_session["csrf_token"] = "test-csrf"

    response = client.post(
        "/api/attendance/me/check-in",
        headers={"X-CSRF-Token": "test-csrf"},
    )

    assert response.status_code == 409
    assert response.get_json() == {"error": "You already have an active check-in"}


@patch("backend.routes.trainers.get_db_connection")
def test_coach_cannot_read_unassigned_member(mock_get_connection):
    cursor = MagicMock()
    cursor.fetchone.return_value = {"is_assigned": False}
    connection = MagicMock()
    connection.__enter__.return_value = connection
    connection.cursor.return_value.__enter__.return_value = cursor
    mock_get_connection.return_value = connection

    client = create_app().test_client()
    with client.session_transaction() as user_session:
        user_session["role"] = "coach"
        user_session["account_id"] = 1
        user_session["csrf_token"] = "test-csrf"

    response = client.get(
        "/api/trainers/me/members/999/attendance",
        headers={"X-CSRF-Token": "test-csrf"},
    )

    assert response.status_code == 403
    assert response.get_json() == {"error": "Forbidden"}


@patch("backend.routes.attendance.get_db_connection")
def test_member_check_out_without_active_visit_is_rejected(mock_get_connection):
    cursor = MagicMock()
    cursor.fetchone.return_value = None
    connection = MagicMock()
    connection.__enter__.return_value = connection
    connection.cursor.return_value.__enter__.return_value = cursor
    mock_get_connection.return_value = connection

    client = create_app().test_client()
    with client.session_transaction() as user_session:
        user_session["role"] = "member"
        user_session["account_id"] = 1
        user_session["csrf_token"] = "test-csrf"

    response = client.post(
        "/api/attendance/me/check-out",
        headers={"X-CSRF-Token": "test-csrf"},
    )

    assert response.status_code == 409
    assert response.get_json() == {"error": "No active check-in found"}


@patch("backend.app.get_db_connection")
def test_admin_dashboard_requires_admin_role(mock_get_connection):
    client = create_app().test_client()

    unauthenticated = client.get("/api/admin/dashboard")
    assert unauthenticated.status_code == 401

    with client.session_transaction() as user_session:
        user_session["role"] = "member"
        user_session["account_id"] = 1
        user_session["csrf_token"] = "test-csrf"

    forbidden = client.get("/api/admin/dashboard")
    assert forbidden.status_code == 403


@patch("backend.routes.memberships.get_db_connection")
def test_admin_can_remove_coach_assignment(mock_get_connection):
    cursor = MagicMock()
    cursor.fetchone.return_value = {
        "membership_id": 1,
        "member_id": 1,
        "plan_id": 1,
        "start_date": "2026-01-01",
        "end_date": "2026-02-01",
        "status": "active",
        "trainer_id": None,
    }
    connection = MagicMock()
    connection.__enter__.return_value = connection
    connection.cursor.return_value.__enter__.return_value = cursor
    mock_get_connection.return_value = connection

    client = create_app().test_client()
    with client.session_transaction() as user_session:
        user_session["role"] = "admin"
        user_session["account_id"] = 1
        user_session["csrf_token"] = "test-csrf"

    response = client.patch(
        "/api/memberships/1",
        headers={"X-CSRF-Token": "test-csrf"},
        json={"trainer_id": None},
    )

    assert response.status_code == 200
    assert response.get_json()["trainer_id"] is None
