"""
Student portal REST API:
- Dashboard (profile, active semester, enrollments, registered courses, credits, GPA)
- Course catalog search/filter (department, instructor, semester, keyword)
- Transactional course registration & drop with FOR UPDATE row locking
- Term enrollment, results/GPA, stored procedure transcript, and printable registration slip
"""

import os
from datetime import date
from flask import Blueprint, jsonify, request, session

from db.connection import DatabaseError, call_procedure, query_all, query_one, transaction
from db.queries import (
    SQL_COURSE_CATALOG,
    SQL_DELETE_REGISTRATION,
    SQL_INSERT_ENROLLMENT,
    SQL_INSERT_REGISTRATION,
    SQL_LOCK_COURSE,
    SQL_LOCK_ENROLLMENT,
    SQL_LOCK_REGISTRATION_FOR_DROP,
    SQL_LOCK_SEMESTER,
    SQL_LOCK_STUDENT,
    SQL_LOCK_STUDENT_SEM_CREDITS,
    SQL_STUDENT_BY_ID,
    SQL_STUDENT_ENROLLMENTS,
    SQL_STUDENT_GPA_SUMMARY,
    SQL_STUDENT_REGISTRATIONS,
    SQL_STUDENT_RESULTS_VIEW,
)
from routes.auth import role_required

student_bp = Blueprint("student", __name__, url_prefix="/api/student")


def _get_max_credits() -> int:
    return int(os.getenv("MAX_CREDITS_PER_SEMESTER", "18"))


def _parse_date(val) -> date:
    if isinstance(val, date):
        return val
    return date.fromisoformat(str(val)[:10])


def _get_active_semester() -> dict | None:
    """Return the currently running semester (today between start_date and end_date), or latest semester."""
    today_str = date.today().isoformat()
    current = query_one(
        "SELECT semester_id, semester_name, start_date, end_date "
        "FROM semester "
        "WHERE %s BETWEEN start_date AND end_date "
        "ORDER BY start_date DESC LIMIT 1",
        (today_str,),
    )
    if current:
        return current
    return query_one(
        "SELECT semester_id, semester_name, start_date, end_date "
        "FROM semester ORDER BY start_date DESC LIMIT 1"
    )


def register_student_in_course(student_id: int, course_id: int, semester_id: int) -> dict:
    """
    Execute an ACID transaction with InnoDB row-level locking (SELECT ... FOR UPDATE)
    to register a student for a course in a semester.
    """
    max_credits = _get_max_credits()

    with transaction() as (_, cursor):
        # 1. Lock student row and validate status
        cursor.execute(SQL_LOCK_STUDENT, (student_id,))
        student = cursor.fetchone()
        if not student:
            raise DatabaseError("Student account not found.", 404)
        if student["status"] != "Active":
            raise DatabaseError(
                f"Registration denied: student status is '{student['status']}' (must be 'Active').",
                403,
            )

        # 2. Lock course row
        cursor.execute(SQL_LOCK_COURSE, (course_id,))
        course = cursor.fetchone()
        if not course:
            raise DatabaseError("Selected course does not exist.", 404)

        # 3. Validate semester & registration window
        cursor.execute(SQL_LOCK_SEMESTER, (semester_id,))
        semester = cursor.fetchone()
        if not semester:
            raise DatabaseError("Selected semester does not exist.", 404)
        sem_end = _parse_date(semester["end_date"])
        if sem_end < date.today():
            raise DatabaseError(
                f"Registration closed: {semester['semester_name']} ended on {sem_end.isoformat()}.",
                400,
            )

        # 4. Lock enrollment record for (student, semester)
        today_str = date.today().isoformat()
        cursor.execute(SQL_LOCK_ENROLLMENT, (student_id, semester_id))
        enrollment = cursor.fetchone()
        auto_enrolled = False
        if enrollment:
            if enrollment["status"] == "Dropped":
                raise DatabaseError(
                    f"Cannot register: your enrollment for {semester['semester_name']} is marked as 'Dropped'.",
                    403,
                )
            if enrollment["status"] == "Completed":
                raise DatabaseError(
                    f"Cannot register: your enrollment for {semester['semester_name']} is already 'Completed'.",
                    400,
                )
        else:
            cursor.execute(SQL_INSERT_ENROLLMENT, (student_id, semester_id, today_str))
            auto_enrolled = True

        # 5. Lock student's existing registrations in this semester to prevent duplicate / credit-limit races
        cursor.execute(SQL_LOCK_STUDENT_SEM_CREDITS, (student_id, semester_id))
        existing_regs = cursor.fetchall()
        for reg in existing_regs:
            if reg["course_id"] == course_id:
                raise DatabaseError(
                    f"Duplicate registration: already registered for {course['course_code']} in {semester['semester_name']}.",
                    409,
                )

        current_credits = sum(int(r["credit_hours"]) for r in existing_regs)
        new_total = current_credits + int(course["credit_hours"])
        if new_total > max_credits:
            raise DatabaseError(
                f"Credit limit exceeded: adding {course['course_code']} ({course['credit_hours']} cr) "
                f"brings {semester['semester_name']} total to {new_total}/{max_credits} credits.",
                400,
            )

        # 6. Insert registration (also triggers trg_registration_after_insert if installed)
        cursor.execute(SQL_INSERT_REGISTRATION, (student_id, course_id, semester_id, today_str))
        reg_id = cursor.lastrowid

        return {
            "reg_id": reg_id,
            "student_id": student_id,
            "course_id": course_id,
            "course_code": course["course_code"],
            "title": course["title"],
            "credit_hours": int(course["credit_hours"]),
            "semester_id": semester_id,
            "semester_name": semester["semester_name"],
            "total_semester_credits": new_total,
            "max_credits_per_semester": max_credits,
            "auto_enrolled": auto_enrolled,
        }


@student_bp.get("/dashboard")
@role_required("student")
def dashboard():
    student_id = session["user_id"]
    semester_id_arg = request.args.get("semester_id", type=int)

    profile = query_one(SQL_STUDENT_BY_ID, (student_id,))
    if not profile:
        return jsonify({"error": "Student profile not found."}), 404

    semesters = query_all(
        "SELECT semester_id, semester_name, start_date, end_date "
        "FROM semester ORDER BY start_date DESC"
    )
    active_semester = _get_active_semester()
    selected_semester_id = semester_id_arg or (active_semester["semester_id"] if active_semester else None)

    enrollments = query_all(SQL_STUDENT_ENROLLMENTS, (student_id,))
    registrations = query_all(
        SQL_STUDENT_REGISTRATIONS,
        (student_id, selected_semester_id, selected_semester_id),
    )

    try:
        gpa_summary = query_one(SQL_STUDENT_GPA_SUMMARY, (student_id,))
    except DatabaseError:
        gpa_summary = None

    total_credits = sum(int(r["credit_hours"]) for r in registrations)

    return jsonify({
        "profile": profile,
        "active_semester": active_semester,
        "selected_semester_id": selected_semester_id,
        "semesters": semesters,
        "enrollments": enrollments,
        "registrations": registrations,
        "total_credits": total_credits,
        "max_credits_per_semester": _get_max_credits(),
        "gpa_summary": gpa_summary,
    })


@student_bp.get("/courses")
@role_required("student")
def browse_courses():
    student_id = session["user_id"]
    active_semester = _get_active_semester()
    semester_id = request.args.get("semester_id", type=int) or (
        active_semester["semester_id"] if active_semester else 0
    )
    dept_id = request.args.get("dept_id", type=int)
    instructor_id = request.args.get("instructor_id", type=int)
    q = (request.args.get("q") or "").strip()
    like_q = f"%{q.lower()}%"

    courses = query_all(
        SQL_COURSE_CATALOG,
        (
            semester_id,
            semester_id,
            student_id,
            dept_id,
            dept_id,
            instructor_id,
            instructor_id,
            q,
            like_q,
            like_q,
            like_q,
        ),
    )

    departments = query_all("SELECT dept_id, dept_name, building FROM department ORDER BY dept_name")
    instructors = query_all("SELECT instructor_id, full_name, dept_id FROM instructor ORDER BY full_name")
    semesters = query_all(
        "SELECT semester_id, semester_name, start_date, end_date FROM semester ORDER BY start_date DESC"
    )

    return jsonify({
        "courses": courses,
        "selected_semester_id": semester_id,
        "departments": departments,
        "instructors": instructors,
        "semesters": semesters,
    })


@student_bp.post("/enroll")
@role_required("student")
def enroll_semester():
    student_id = session["user_id"]
    data = request.get_json(silent=True) or {}
    semester_id = data.get("semester_id")
    if not semester_id:
        return jsonify({"error": "semester_id is required."}), 400

    with transaction() as (_, cursor):
        cursor.execute(SQL_LOCK_STUDENT, (student_id,))
        student = cursor.fetchone()
        if not student or student["status"] != "Active":
            raise DatabaseError("Only Active students can enroll in a semester.", 403)

        cursor.execute(SQL_LOCK_SEMESTER, (int(semester_id),))
        semester = cursor.fetchone()
        if not semester:
            raise DatabaseError("Semester not found.", 404)
        if _parse_date(semester["end_date"]) < date.today():
            raise DatabaseError(f"{semester['semester_name']} has already ended.", 400)

        cursor.execute(SQL_LOCK_ENROLLMENT, (student_id, int(semester_id)))
        existing = cursor.fetchone()
        if existing:
            raise DatabaseError(
                f"You already have an enrollment record ({existing['status']}) for {semester['semester_name']}.",
                409,
            )

        cursor.execute(SQL_INSERT_ENROLLMENT, (student_id, int(semester_id), date.today().isoformat()))
        return jsonify({
            "message": f"Enrolled in {semester['semester_name']} successfully.",
            "enrollment_id": cursor.lastrowid,
        }), 201


@student_bp.post("/register")
@role_required("student")
def register_course():
    student_id = session["user_id"]
    data = request.get_json(silent=True) or {}
    course_id = data.get("course_id")
    semester_id = data.get("semester_id")

    if not course_id or not semester_id:
        return jsonify({"error": "Both course_id and semester_id are required."}), 400

    result = register_student_in_course(student_id, int(course_id), int(semester_id))
    return jsonify({
        "message": f"Registered for {result['course_code']} ({result['semester_name']}) successfully.",
        "registration": result,
    }), 201


@student_bp.delete("/registrations/<int:reg_id>")
@role_required("student")
def drop_course(reg_id: int):
    student_id = session["user_id"]

    with transaction() as (_, cursor):
        cursor.execute(SQL_LOCK_REGISTRATION_FOR_DROP, (reg_id,))
        reg = cursor.fetchone()
        if not reg:
            raise DatabaseError("Registration record not found.", 404)
        if reg["student_id"] != student_id:
            raise DatabaseError("You can only drop your own course registrations.", 403)
        if reg["result_id"] is not None:
            raise DatabaseError(
                f"Cannot drop {reg['course_code']}: a grade/result has already been recorded.",
                400,
            )
        if _parse_date(reg["end_date"]) < date.today():
            raise DatabaseError(
                f"Cannot drop {reg['course_code']}: {reg['semester_name']} has already ended.",
                400,
            )

        cursor.execute(SQL_DELETE_REGISTRATION, (reg_id,))
        return jsonify({
            "message": f"Dropped {reg['course_code']} from {reg['semester_name']}.",
            "dropped_reg_id": reg_id,
        })


@student_bp.get("/results")
@role_required("student")
def view_results():
    student_id = session["user_id"]
    results_view = query_all(SQL_STUDENT_RESULTS_VIEW, (student_id,))

    try:
        gpa_summary = query_one(SQL_STUDENT_GPA_SUMMARY, (student_id,))
    except DatabaseError:
        gpa_summary = None

    try:
        transcript = call_procedure("sp_get_student_transcript", (student_id,))
    except DatabaseError:
        transcript = query_all(SQL_STUDENT_REGISTRATIONS, (student_id, None, None))

    return jsonify({
        "results": results_view,
        "gpa_summary": gpa_summary,
        "transcript": transcript,
    })


@student_bp.get("/slip")
@role_required("student")
def registration_slip():
    student_id = session["user_id"]
    active_semester = _get_active_semester()
    semester_id = request.args.get("semester_id", type=int) or (
        active_semester["semester_id"] if active_semester else None
    )

    profile = query_one(SQL_STUDENT_BY_ID, (student_id,))
    if not profile:
        return jsonify({"error": "Student not found."}), 404

    semester = query_one(
        "SELECT semester_id, semester_name, start_date, end_date FROM semester WHERE semester_id = %s",
        (semester_id,),
    )
    enrollment = query_one(
        "SELECT enrollment_id, enrollment_date, status FROM enrollment "
        "WHERE student_id = %s AND semester_id = %s",
        (student_id, semester_id),
    )
    courses = query_all(SQL_STUDENT_REGISTRATIONS, (student_id, semester_id, semester_id))
    total_credits = sum(int(c["credit_hours"]) for c in courses)

    return jsonify({
        "student": profile,
        "semester": semester,
        "enrollment": enrollment,
        "courses": courses,
        "total_credits": total_credits,
        "max_credits_per_semester": _get_max_credits(),
        "generated_on": date.today().isoformat(),
    })
