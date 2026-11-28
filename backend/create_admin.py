"""Create the first Gym Management System administrator securely."""

from getpass import getpass
from pathlib import Path
import re

import psycopg
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash

load_dotenv(Path(__file__).resolve().parent / ".env")

from .database import get_db_connection


EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


def ask_for_admin():
    username = input("Admin username: ").strip()
    email = input("Admin email: ").strip().lower()
    password = getpass("Admin password: ")
    password_confirmation = getpass("Confirm admin password: ")

    if not username:
        raise ValueError("Username is required.")
    if not EMAIL_PATTERN.fullmatch(email):
        raise ValueError("Enter a valid email address.")
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters.")
    if password != password_confirmation:
        raise ValueError("Passwords do not match.")

    return username, email, password


def create_admin(username, email, password):
    password_hash = generate_password_hash(password)

    try:
        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT admin_id
                    FROM admins
                    WHERE username = %s OR email = %s
                    LIMIT 1
                    """,
                    (username, email),
                )
                if cursor.fetchone():
                    raise ValueError("An admin with this username or email already exists.")

                cursor.execute(
                    """
                    INSERT INTO admins (username, email, password_hash)
                    VALUES (%s, %s, %s)
                    RETURNING admin_id
                    """,
                    (username, email, password_hash),
                )
                admin_id = cursor.fetchone()[0]
    except psycopg.errors.UniqueViolation as error:
        raise ValueError("An admin with this username or email already exists.") from error
    except (RuntimeError, psycopg.Error) as error:
        raise RuntimeError(f"Could not connect to PostgreSQL: {error}") from error

    return admin_id


def main():
    try:
        username, email, password = ask_for_admin()
        admin_id = create_admin(username, email, password)
    except ValueError as error:
        print(f"Error: {error}")
        return 1
    except RuntimeError as error:
        print(f"Error: {error}")
        return 1

    print(f"Admin created successfully (admin_id={admin_id}).")
    print(f"Log in using username '{username}' or email '{email}'.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
