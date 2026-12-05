"""
Authentication & Account Registration Blueprint.
Supports email + password login (Student, Faculty, Admin) backed by `app_accounts`
with Werkzeug password hashing, plus self-service account creation (`POST /api/auth/register-account`).
"""

import os
from datetime import date
from functools import wraps
from flask import Blueprint, jsonify, request, session
from werkzeug.security import check_password_hash, generate_password_hash

from db.connection import DatabaseError, query_all, query_one, transaction
from db.queries import (
    SQL_INSTRUCTOR_BY_EMAIL,
    SQL_INSTRUCTOR_BY_ID,
    SQL_STUDENT_BY_EMAIL,
    SQL_STUDENT_BY_ID,
)

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def login_required(fn):
    """Ensure the request has an authenticated Flask session."""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("role") or session.get("user_id") is None:
            return jsonify({"error": "Authentication required. Please log in."}), 401
        return fn(*args, **kwargs)
    return wrapper


def role_required(*allowed_roles):
    """Ensure the authenticated user holds one of the allowed roles."""
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            role = session.get("role")
            if not role or session.get("user_id") is None:
                return jsonify({"error": "Authentication required. Please log in."}), 401
            if role not in allowed_roles:
                return jsonify({"error": f"Access denied for role '{role}'."}), 403
            return fn(*args, **kwargs)
        return wrapper
    return decorator


def _set_user_session(role: str, user_id: int, full_name: str, email: str) -> None:
    session.clear()
    session["role"] = role
    session["user_id"] = user_id
    session["full_name"] = full_name
    session["email"] = email


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    role = (data.get("role") or "student").strip().lower()
    identifier = str(data.get("identifier") or "").strip()
    password = data.get("password") or ""

    if not identifier:
        return jsonify({"error": "Please enter your email address (or ID)."}), 400
    if not password:
        return jsonify({"error": "Please enter your password."}), 400

    if role not in ("student", "faculty", "admin"):
        return jsonify({"error": "Invalid role. Choose student, faculty, or admin."}), 400

    # Resolve account from `app_accounts`
    account = None
    if role in ("student", "faculty") and identifier.isdigit():
        account = query_one(
            "SELECT account_id, email, password_hash, role, ref_id, full_name "
            "FROM app_accounts WHERE role = %s AND ref_id = %s",
            (role, int(identifier)),
        )
    else:
        lookup_email = identifier.lower()
        if role == "admin" and lookup_email == "admin":
            lookup_email = os.getenv("ADMIN_EMAIL", "admin@uni.edu").strip().lower()
        account = query_one(
            "SELECT account_id, email, password_hash, role, ref_id, full_name "
            "FROM app_accounts WHERE LOWER(email) = LOWER(%s) AND role = %s",
            (lookup_email, role),
        )

    if not account:
        return jsonify({"error": f"No {role} account found for '{identifier}'."}), 401

    if not check_password_hash(account["password_hash"], password):
        return jsonify({"error": "Incorrect password. Please try again."}), 401

    if role == "student":
        student = query_one(SQL_STUDENT_BY_ID, (account["ref_id"],))
        if not student:
            return jsonify({"error": "Linked student profile not found."}), 404
        _set_user_session("student", student["student_id"], student["full_name"], student["email"])
        return jsonify({
            "message": f"Welcome back, {student['full_name']}!",
            "user": {
                "role": "student",
                "user_id": student["student_id"],
                "full_name": student["full_name"],
                "email": student["email"],
                "status": student["status"],
                "dept_name": student["dept_name"],
            },
        })

    if role == "faculty":
        instructor = query_one(SQL_INSTRUCTOR_BY_ID, (account["ref_id"],))
        if not instructor:
            return jsonify({"error": "Linked instructor profile not found."}), 404
        _set_user_session("faculty", instructor["instructor_id"], instructor["full_name"], instructor["email"])
        return jsonify({
            "message": f"Welcome, {instructor['full_name']}!",
            "user": {
                "role": "faculty",
                "user_id": instructor["instructor_id"],
                "full_name": instructor["full_name"],
                "email": instructor["email"],
                "dept_name": instructor["dept_name"],
            },
        })

    # Admin
    _set_user_session("admin", 0, account["full_name"], account["email"])
    return jsonify({
        "message": f"Signed in as {account['full_name']}.",
        "user": {
            "role": "admin",
            "user_id": 0,
            "full_name": account["full_name"],
            "email": account["email"],
        },
    })


@auth_bp.post("/register-account")
def register_account():
    """Create a new Student or Faculty account with email + password in an ACID transaction."""
    data = request.get_json(silent=True) or {}
    role = (data.get("role") or "student").strip().lower()
    full_name = (data.get("full_name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    dept_id = data.get("dept_id")
    phone = (data.get("phone") or "").strip() or None

    if role not in ("student", "faculty"):
        return jsonify({"error": "Account creation is supported for Student or Faculty roles."}), 400
    if not full_name or not email or not dept_id:
        return jsonify({"error": "Full name, email, and department are required."}), 400
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters long."}), 400

    pw_hash = generate_password_hash(password)
    today_str = date.today().isoformat()

    with transaction() as (_, cursor):
        cursor.execute("SELECT account_id FROM app_accounts WHERE LOWER(email) = LOWER(%s)", (email,))
        if cursor.fetchone():
            raise DatabaseError("An account with this email already exists.", 409)

        if role == "student":
            cursor.execute(
                "INSERT INTO student (full_name, email, phone, admission_date, status, dept_id) "
                "VALUES (%s, %s, %s, %s, 'Active', %s)",
                (full_name, email, phone, today_str, int(dept_id)),
            )
            ref_id = cursor.lastrowid

            # Auto-enroll new active student into the latest open semester so they can register right away
            cursor.execute(
                "SELECT semester_id FROM semester WHERE end_date >= %s ORDER BY start_date DESC LIMIT 1",
                (today_str,),
            )
            open_sem = cursor.fetchone()
            if open_sem:
                cursor.execute(
                    "INSERT INTO enrollment (student_id, semester_id, enrollment_date, status) "
                    "VALUES (%s, %s, %s, 'Enrolled')",
                    (ref_id, open_sem["semester_id"], today_str),
                )
        else:
            cursor.execute(
                "INSERT INTO instructor (full_name, email, hire_date, dept_id) VALUES (%s, %s, %s, %s)",
                (full_name, email, today_str, int(dept_id)),
            )
            ref_id = cursor.lastrowid

        cursor.execute(
            "INSERT INTO app_accounts (email, password_hash, role, ref_id, full_name) "
            "VALUES (%s, %s, %s, %s, %s)",
            (email, pw_hash, role, ref_id, full_name),
        )

    _set_user_session(role, ref_id, full_name, email)
    return jsonify({
        "message": f"Account created! Welcome, {full_name}.",
        "user": {
            "role": role,
            "user_id": ref_id,
            "full_name": full_name,
            "email": email,
        },
    }), 201


@auth_bp.get("/departments")
def public_departments():
    """Public department list for the Create Account form."""
    departments = query_all("SELECT dept_id, dept_name, building FROM department ORDER BY dept_name")
    return jsonify({"departments": departments})


@auth_bp.post("/logout")
def logout():
    session.clear()
    return jsonify({"message": "Logged out successfully."})


@auth_bp.get("/me")
def me():
    max_credits = int(os.getenv("MAX_CREDITS_PER_SEMESTER", "18"))
    role = session.get("role")
    if not role or session.get("user_id") is None:
        return jsonify({"authenticated": False, "max_credits_per_semester": max_credits})

    user_info = {
        "role": role,
        "user_id": session["user_id"],
        "full_name": session.get("full_name"),
        "email": session.get("email"),
    }

    if role == "student":
        student = query_one(SQL_STUDENT_BY_ID, (session["user_id"],))
        if student:
            user_info.update({
                "status": student["status"],
                "dept_name": student["dept_name"],
                "building": student["building"],
            })
    elif role == "faculty":
        inst = query_one(SQL_INSTRUCTOR_BY_ID, (session["user_id"],))
        if inst:
            user_info.update({
                "dept_name": inst["dept_name"],
                "building": inst["building"],
            })

    return jsonify({
        "authenticated": True,
        "user": user_info,
        "max_credits_per_semester": max_credits,
    })


@auth_bp.get("/demo-accounts")
def demo_accounts():
    """Provide the 3 featured demo credentials (Admin, Faculty, Student) + sample records."""
    admin_email = os.getenv("ADMIN_EMAIL", "admin@uni.edu").strip().lower()
    admin_pw = os.getenv("ADMIN_PASSWORD", "admin123")

    students = query_all(
        "SELECT s.student_id, s.full_name, s.email, s.status, d.dept_name "
        "FROM student s JOIN department d ON s.dept_id = d.dept_id "
        "WHERE s.student_id IN (1, 12, 4) ORDER BY s.student_id"
    )
    instructors = query_all(
        "SELECT i.instructor_id, i.full_name, i.email, d.dept_name "
        "FROM instructor i JOIN department d ON i.dept_id = d.dept_id "
        "WHERE i.instructor_id IN (1, 2) ORDER BY i.instructor_id"
    )

    featured_three = [
        {
            "role": "student",
            "label": "Demo Student",
            "email": students[0]["email"] if students else "rahim.uddin@student.uni.edu",
            "password": "student123",
            "note": f"{students[0]['full_name']} ({students[0]['dept_name']})" if students else "Rahim Uddin",
        },
        {
            "role": "faculty",
            "label": "Demo Faculty",
            "email": instructors[0]["email"] if instructors else "karim.hossain@uni.edu",
            "password": "faculty123",
            "note": f"{instructors[0]['full_name']} ({instructors[0]['dept_name']})" if instructors else "Dr. Karim Hossain",
        },
        {
            "role": "admin",
            "label": "Demo Admin",
            "email": admin_email,
            "password": admin_pw,
            "note": "System Administrator",
        },
    ]

    return jsonify({
        "featured": featured_three,
        "students": [{**s, "password": "student123"} for s in students],
        "instructors": [{**i, "password": "faculty123"} for i in instructors],
    })
