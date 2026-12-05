"""Create the demo login accounts when running on MySQL.

The SQLite mode seeds `app_accounts` by itself. On MySQL the SQL files only
create the (empty) table, so this module fills it the first time the app starts:
one account per student, one per instructor, plus the admin from `.env`.
Passwords are stored as Werkzeug hashes, never as plain text.
"""

import os

from werkzeug.security import generate_password_hash

from db.connection import execute_write, query_all, query_one


def seed_accounts_if_empty() -> int:
    """Insert demo accounts when `app_accounts` is empty. Returns rows added."""
    row = query_one("SELECT COUNT(*) AS n FROM app_accounts")
    if row and row["n"] > 0:
        return 0

    added = 0
    student_hash = generate_password_hash("student123")
    faculty_hash = generate_password_hash("faculty123")

    for st in query_all("SELECT student_id, full_name, email FROM student"):
        execute_write(
            "INSERT INTO app_accounts (email, password_hash, role, ref_id, full_name) "
            "VALUES (%s, %s, 'student', %s, %s)",
            (st["email"].lower(), student_hash, st["student_id"], st["full_name"]),
        )
        added += 1

    for inst in query_all("SELECT instructor_id, full_name, email FROM instructor"):
        execute_write(
            "INSERT INTO app_accounts (email, password_hash, role, ref_id, full_name) "
            "VALUES (%s, %s, 'faculty', %s, %s)",
            (inst["email"].lower(), faculty_hash, inst["instructor_id"], inst["full_name"]),
        )
        added += 1

    admin_email = os.getenv("ADMIN_EMAIL", "admin@uni.edu").strip().lower()
    admin_name = os.getenv("ADMIN_NAME", "System Administrator")
    admin_hash = generate_password_hash(os.getenv("ADMIN_PASSWORD", "admin123"))
    execute_write(
        "INSERT INTO app_accounts (email, password_hash, role, ref_id, full_name) "
        "VALUES (%s, %s, 'admin', NULL, %s)",
        (admin_email, admin_hash, admin_name),
    )
    return added + 1
