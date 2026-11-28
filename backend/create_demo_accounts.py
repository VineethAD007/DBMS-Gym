"""Create or update the Gym Management System demo accounts without hardcoding passwords."""

from pathlib import Path
import os

from dotenv import load_dotenv
from werkzeug.security import generate_password_hash

load_dotenv(Path(__file__).resolve().parent / ".env")

from .database import get_db_connection


COACHES = (
    ("coach1", "DEMO_COACH1_PASSWORD"),
    ("coach2", "DEMO_COACH2_PASSWORD"),
    ("coach3", "DEMO_COACH3_PASSWORD"),
)

MEMBERS = (
    ("member1", "DEMO_MEMBER1_PASSWORD"),
    ("member2", "DEMO_MEMBER2_PASSWORD"),
    ("member3", "DEMO_MEMBER3_PASSWORD"),
    ("member4", "DEMO_MEMBER4_PASSWORD"),
    ("member5", "DEMO_MEMBER5_PASSWORD"),
)

ASSIGNMENTS = (
    ("member1", "coach1"),
    ("member2", "coach1"),
    ("member3", "coach2"),
    ("member4", "coach3"),
)


def require_passwords():
    missing = []
    passwords = {}
    required = [
        "DEMO_ADMIN_PASSWORD",
        *(environment_name for _, environment_name in COACHES),
        *(environment_name for _, environment_name in MEMBERS),
    ]

    for environment_name in required:
        password = os.getenv(environment_name)
        if not password:
            missing.append(environment_name)
        else:
            passwords[environment_name] = password

    if missing:
        raise ValueError(
            "Missing demo password environment variables: " + ", ".join(missing)
        )
    return passwords


def upsert_coaches(connection, passwords):
    created = 0
    updated = 0
    with connection.cursor() as cursor:
        for index, (name, environment_name) in enumerate(COACHES, start=1):
            email = f"{name}@gym.local"
            cursor.execute(
                """
                SELECT trainer_id
                FROM trainers
                WHERE LOWER(email) = %s OR LOWER(first_name) = %s
                LIMIT 1
                """,
                (email, name),
            )
            existing = cursor.fetchone()

            values = (
                name,
                "Demo Coach",
                email,
                f"+91-900001{index:04d}",
                "General fitness",
                generate_password_hash(passwords[environment_name]),
            )

            if existing:
                cursor.execute(
                    """
                    UPDATE trainers
                    SET first_name = %s,
                        last_name = %s,
                        email = %s,
                        phone = %s,
                        specialization = %s,
                        status = 'active',
                        password_hash = %s
                    WHERE trainer_id = %s
                    """,
                    (*values, existing[0]),
                )
                updated += 1
            else:
                cursor.execute(
                    """
                    INSERT INTO trainers
                        (first_name, last_name, email, phone, specialization,
                         salary, joining_date, status, password_hash)
                    VALUES (%s, %s, %s, %s, %s, 30000, CURRENT_DATE, 'active', %s)
                    """,
                    values,
                )
                created += 1
    return created, updated


def upsert_members(connection, passwords):
    created = 0
    updated = 0
    with connection.cursor() as cursor:
        for index, (name, environment_name) in enumerate(MEMBERS, start=1):
            email = f"{name}@gym.local"
            cursor.execute(
                """
                SELECT member_id
                FROM members
                WHERE LOWER(email) = %s OR LOWER(first_name) = %s
                LIMIT 1
                """,
                (email, name),
            )
            existing = cursor.fetchone()

            values = (
                name,
                "Demo Member",
                email,
                f"+91-900002{index:04d}",
                generate_password_hash(passwords[environment_name]),
            )

            if existing:
                cursor.execute(
                    """
                    UPDATE members
                    SET first_name = %s,
                        last_name = %s,
                        email = %s,
                        phone = %s,
                        status = 'active',
                        password_hash = %s
                    WHERE member_id = %s
                    """,
                    (*values, existing[0]),
                )
                updated += 1
            else:
                cursor.execute(
                    """
                    INSERT INTO members
                        (first_name, last_name, email, phone, joining_date,
                         status, password_hash)
                    VALUES (%s, %s, %s, %s, CURRENT_DATE, 'active', %s)
                    """,
                    values,
                )
                created += 1
    return created, updated


def create_or_update_admin(connection, password):
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT admin_id
            FROM admins
            WHERE LOWER(username) = 'admin1' OR LOWER(email) = 'admin1@gym.local'
            LIMIT 1
            """,
        )
        existing = cursor.fetchone()
        password_hash = generate_password_hash(password)

        if existing:
            cursor.execute(
                """
                UPDATE admins
                SET username = 'admin1',
                    email = 'admin1@gym.local',
                    password_hash = %s
                WHERE admin_id = %s
                """,
                (password_hash, existing[0]),
            )
        else:
            cursor.execute(
                """
                INSERT INTO admins (username, email, password_hash)
                VALUES ('admin1', 'admin1@gym.local', %s)
                """,
                (password_hash,),
            )


def assign_members(connection):
    assigned = 0
    with connection.cursor() as cursor:
        for member_name, coach_name in ASSIGNMENTS:
            cursor.execute(
                """
                SELECT member_id
                FROM members
                WHERE LOWER(first_name) = %s OR LOWER(email) = %s
                LIMIT 1
                """,
                (member_name, f"{member_name}@gym.local"),
            )
            member = cursor.fetchone()

            cursor.execute(
                """
                SELECT trainer_id
                FROM trainers
                WHERE LOWER(first_name) = %s OR LOWER(email) = %s
                LIMIT 1
                """,
                (coach_name, f"{coach_name}@gym.local"),
            )
            coach = cursor.fetchone()

            if not member or not coach:
                raise LookupError(
                    f"Could not find both {member_name} and {coach_name}."
                )

            cursor.execute(
                """
                SELECT membership_id
                FROM memberships
                WHERE member_id = %s
                ORDER BY start_date DESC, membership_id DESC
                LIMIT 1
                """,
                (member[0],),
            )
            membership = cursor.fetchone()

            if membership:
                cursor.execute(
                    """
                    UPDATE memberships
                    SET trainer_id = %s
                    WHERE membership_id = %s
                    """,
                    (coach[0], membership[0]),
                )
            else:
                cursor.execute(
                    """
                    INSERT INTO memberships
                        (member_id, plan_id, start_date, end_date, status, trainer_id)
                    VALUES (%s, 1, CURRENT_DATE, CURRENT_DATE + 30, 'active', %s)
                    """,
                    (member[0], coach[0]),
                )
            assigned += 1
    return assigned


def main():
    try:
        passwords = require_passwords()
        with get_db_connection() as connection:
            coaches_created, coaches_updated = upsert_coaches(connection, passwords)
            members_created, members_updated = upsert_members(connection, passwords)
            create_or_update_admin(connection, passwords["DEMO_ADMIN_PASSWORD"])
            assigned = assign_members(connection)
            connection.commit()
    except (LookupError, ValueError) as error:
        print(f"Error: {error}")
        return 1
    except Exception as error:
        print(f"Error: {error}")
        return 1

    print(
        f"Coaches: {coaches_created} created, {coaches_updated} updated; "
        f"Members: {members_created} created, {members_updated} updated; "
        f"Assignments: {assigned}; admin1 created or updated."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
