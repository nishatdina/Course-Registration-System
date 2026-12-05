"""
Faculty (Instructor) REST API:
- View courses assigned to the logged-in instructor
- View enrolled student roster per course/semester
- Enter or update student marks (grades derived in 3NF via v_student_results)
"""

from flask import Blueprint, jsonify, request, session

from db.connection import DatabaseError, query_all, transaction
from db.queries import SQL_FACULTY_COURSES, SQL_FACULTY_ROSTER, SQL_UPSERT_RESULT
from routes.auth import role_required

faculty_bp = Blueprint("faculty", __name__, url_prefix="/api/faculty")


def _derive_grade(marks: float) -> str:
    if marks >= 80:
        return "A+"
    if marks >= 70:
        return "A"
    if marks >= 60:
        return "B"
    if marks >= 50:
        return "C"
    if marks >= 40:
        return "D"
    return "F"


@faculty_bp.get("/courses")
@role_required("faculty")
def list_assigned_courses():
    instructor_id = session["user_id"]
    semester_id = request.args.get("semester_id", type=int)

    courses = query_all(
        SQL_FACULTY_COURSES,
        (semester_id, semester_id, instructor_id),
    )
    semesters = query_all(
        "SELECT semester_id, semester_name, start_date, end_date "
        "FROM semester ORDER BY start_date DESC"
    )
    return jsonify({
        "courses": courses,
        "semesters": semesters,
        "selected_semester_id": semester_id,
    })


@faculty_bp.get("/courses/<int:course_id>/roster")
@role_required("faculty")
def course_roster(course_id: int):
    instructor_id = session["user_id"]
    semester_id = request.args.get("semester_id", type=int)

    roster = query_all(
        SQL_FACULTY_ROSTER,
        (instructor_id, course_id, semester_id, semester_id),
    )
    return jsonify({"roster": roster, "course_id": course_id})


@faculty_bp.put("/results")
@role_required("faculty")
def update_marks():
    instructor_id = session["user_id"]
    data = request.get_json(silent=True) or {}
    reg_id = data.get("reg_id")
    raw_marks = data.get("marks")

    if reg_id is None or raw_marks is None or raw_marks == "":
        return jsonify({"error": "Both reg_id and marks are required."}), 400

    try:
        marks = round(float(raw_marks), 2)
    except (TypeError, ValueError):
        return jsonify({"error": "Marks must be a valid number between 0 and 100."}), 400

    if marks < 0 or marks > 100:
        return jsonify({"error": "Marks must be between 0 and 100."}), 400

    with transaction() as (_, cursor):
        cursor.execute(
            "SELECT r.reg_id, c.course_code, c.instructor_id, st.full_name "
            "FROM registration r "
            "JOIN course c ON r.course_id = c.course_id "
            "JOIN student st ON r.student_id = st.student_id "
            "WHERE r.reg_id = %s FOR UPDATE",
            (int(reg_id),),
        )
        reg = cursor.fetchone()
        if not reg:
            raise DatabaseError("Registration record not found.", 404)
        if reg["instructor_id"] != instructor_id:
            raise DatabaseError(
                f"Access denied: you are not the assigned instructor for {reg['course_code']}.",
                403,
            )

        cursor.execute("SELECT result_id FROM result WHERE reg_id = %s FOR UPDATE", (int(reg_id),))
        existing_res = cursor.fetchone()
        if existing_res:
            cursor.execute("UPDATE result SET marks = %s WHERE reg_id = %s", (marks, int(reg_id)))
        else:
            cursor.execute("INSERT INTO result (reg_id, marks) VALUES (%s, %s)", (int(reg_id), marks))

    grade = _derive_grade(marks)
    return jsonify({
        "message": f"Saved marks ({marks} / {grade}) for {reg['full_name']} in {reg['course_code']}.",
        "reg_id": int(reg_id),
        "marks": marks,
        "grade": grade,
    })
