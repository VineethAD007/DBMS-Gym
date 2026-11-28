"""Set or reset a password for an existing admin, member, or coach account."""

import argparse
from getpass import getpass
from pathlib import Path

from dotenv import load_dotenv
from werkzeug.security import generate_password_hash

load_dotenv(Path(__file__).resolve().parent / ".env")

from .database import get_db_connection


def parse_args():
    parser = argparse.ArgumentParser(description="Provision an existing role account")
    parser.add_argument("--role", choices=("admin", "member", "coach"), required=True)
    parser.add_argument("--identifier", required=True, help="Admin username/email, or member/coach email")
    return parser.parse_args()


def provision(role, identifier, password):
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters.")

    password_hash = generate_password_hash(password)
    identifier = identifier.strip().lower()

    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            if role == "admin":
                cursor.execute(
                    """
                    UPDATE admins
                    SET password_hash = %s
                    WHERE lower(username) = %s OR lower(email) = %s
                    RETURNING admin_id
                    """,
                    (password_hash, identifier, identifier),
                )
                updated = cursor.fetchone()
            elif role == "member":
                cursor.execute(
                    """
                    UPDATE members
                    SET password_hash = %s
                    WHERE lower(email) = %s OR CAST(member_id AS TEXT) = %s
                    RETURNING member_id
                    """,
                    (password_hash, identifier, identifier),
                )
                updated = cursor.fetchone()
            else:
                cursor.execute(
                    """
                    UPDATE trainers
                    SET password_hash = %s
                    WHERE lower(email) = %s
                    RETURNING trainer_id
                    """,
                    (password_hash, identifier),
                )
                updated = cursor.fetchone()

    if not updated:
        raise LookupError(f"No existing {role} account matched '{identifier}'.")

    return updated[0]


def main():
    args = parse_args()
    password = getpass("Password: ")
    confirmation = getpass("Confirm password: ")
    if password != confirmation:
        print("Error: passwords do not match.")
        return 1

    try:
        account_id = provision(args.role, args.identifier, password)
    except (ValueError, LookupError, RuntimeError) as error:
        print(f"Error: {error}")
        return 1

    print(f"{args.role.capitalize()} account password updated (account_id={account_id}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
