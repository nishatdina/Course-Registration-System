"""
Admin REST API:
- Full CRUD for departments, students, instructors, courses, semesters, enrollments, registrations
- Assign instructors & credit hours to courses
- Comprehensive DBMS analytics & Chart.js report data
"""

from flask import Blueprint, jsonify, request
from werkzeug.security import generate_password_hash

from db.connection import DatabaseError, execute_write, query_all, query_one, transaction
from db.queries import (
    SQL_REPORT_AUDIT_LOG,
    SQL_REPORT_COURSE_ENROLLMENT,
    SQL_REPORT_DEPT_OVERVIEW,
    SQL_REPORT_ENROLLED_WITHOUT_COURSES,
    SQL_REPORT_GRADE_DISTRIBUTION,
    SQL_REPORT_PASS_FAIL_BY_COURSE,
    SQL_REPORT_POPULAR_COURSES_HAVING,
    SQL_REPORT_SEMESTER_SUMMARY,
    SQL_REPORT_TOP_STUDENTS,
    SQL_REPORT_UNASSIGNED_INSTRUCTORS,
    SQL_REPORT_UNREGISTERED_COURSES,
)
from routes.auth import role_required
from routes.student import register_student_in_course

admin_bp = Blueprint("admin", __name__, url_prefix="/api/admin")


# ---------------------------------------------------------------------------
# Departments CRUD
# ---------------------------------------------------------------------------
@admin_bp.get("/departments")
@role_required("admin")
def list_departments():
    rows = query_all(
        "SELECT d.dept_id, d.dept_name, d.building, "
        "  (SELECT COUNT(*) FROM student s WHERE s.dept_id = d.dept_id) AS student_count, "
        "  (SELECT COUNT(*) FROM instructor i WHERE i.dept_id = d.dept_id) AS instructor_count, "
        "  (SELECT COUNT(*) FROM course c WHERE c.dept_id = d.dept_id) AS course_count "
        "FROM department d ORDER BY d.dept_name"
    )
    return jsonify({"departments": rows})


@admin_bp.post("/departments")
@role_required("admin")
def create_department():
    data = request.get_json(silent=True) or {}
    dept_name = (data.get("dept_name") or "").strip()
    building = (data.get("building") or "").strip() or None
    if not dept_name:
        return jsonify({"error": "Department name is required."}), 400
    res = execute_write(
        "INSERT INTO department (dept_name, building) VALUES (%s, %s)",
        (dept_name, building),
    )
    return jsonify({"message": "Department created.", "dept_id": res["lastrowid"]}), 201


@admin_bp.put("/departments/<int:dept_id>")
@role_required("admin")
def update_department(dept_id: int):
    data = request.get_json(silent=True) or {}
    dept_name = (data.get("dept_name") or "").strip()
    building = (data.get("building") or "").strip() or None
    if not dept_name:
        return jsonify({"error": "Department name is required."}), 400
    res = execute_write(
        "UPDATE department SET dept_name = %s, building = %s WHERE dept_id = %s",
        (dept_name, building, dept_id),
    )
    if res["rowcount"] == 0 and not query_one("SELECT dept_id FROM department WHERE dept_id = %s", (dept_id,)):
        return jsonify({"error": "Department not found."}), 404
    return jsonify({"message": "Department updated."})


@admin_bp.delete("/departments/<int:dept_id>")
@role_required("admin")
def delete_department(dept_id: int):
    res = execute_write("DELETE FROM department WHERE dept_id = %s", (dept_id,))
    if res["rowcount"] == 0:
        return jsonify({"error": "Department not found."}), 404
    return jsonify({"message": "Department deleted."})


# ---------------------------------------------------------------------------
# Students CRUD
# ---------------------------------------------------------------------------
@admin_bp.get("/students")
@role_required("admin")
def list_students():
    dept_id = request.args.get("dept_id", type=int)
    status = (request.args.get("status") or "").strip()
    q = (request.args.get("q") or "").strip()
    like_q = f"%{q.lower()}%"

    rows = query_all(
        "SELECT s.student_id, s.full_name, s.email, s.phone, s.admission_date, s.status, "
        "       s.dept_id, d.dept_name, "
        "       COUNT(DISTINCT r.reg_id) AS courses_registered "
        "FROM student s "
        "JOIN department d ON s.dept_id = d.dept_id "
        "LEFT JOIN registration r ON s.student_id = r.student_id "
        "WHERE (%s IS NULL OR s.dept_id = %s) "
        "  AND (%s = '' OR s.status = %s) "
        "  AND (%s = '' OR LOWER(s.full_name) LIKE %s "
        "               OR LOWER(s.email) LIKE %s) "
        "GROUP BY s.student_id, s.full_name, s.email, s.phone, s.admission_date, s.status, s.dept_id, d.dept_name "
        "ORDER BY s.student_id DESC",
        (dept_id, dept_id, status, status, q, like_q, like_q),
    )
    return jsonify({"students": rows})


@admin_bp.post("/students")
@role_required("admin")
def create_student():
    data = request.get_json(silent=True) or {}
    full_name = (data.get("full_name") or "").strip()
    email = (data.get("email") or "").strip()
    phone = (data.get("phone") or "").strip() or None
    admission_date = (data.get("admission_date") or "").strip()
    status = (data.get("status") or "Active").strip()
    dept_id = data.get("dept_id")

    if not full_name or not email or not admission_date or not dept_id:
        return jsonify({"error": "full_name, email, admission_date, and dept_id are required."}), 400

    with transaction() as (_, cursor):
        cursor.execute(
            "INSERT INTO student (full_name, email, phone, admission_date, status, dept_id) "
            "VALUES (%s, %s, %s, %s, %s, %s)",
            (full_name, email, phone, admission_date, status, int(dept_id)),
        )
        student_id = cursor.lastrowid
        cursor.execute(
            "INSERT INTO app_accounts (email, password_hash, role, ref_id, full_name) "
            "VALUES (%s, %s, 'student', %s, %s)",
            (email.lower(), generate_password_hash("student123"), student_id, full_name),
        )
    return jsonify({
        "message": "Student created (default portal password: student123).",
        "student_id": student_id,
    }), 201


@admin_bp.put("/students/<int:student_id>")
@role_required("admin")
def update_student(student_id: int):
    data = request.get_json(silent=True) or {}
    full_name = (data.get("full_name") or "").strip()
    email = (data.get("email") or "").strip()
    phone = (data.get("phone") or "").strip() or None
    admission_date = (data.get("admission_date") or "").strip()
    status = (data.get("status") or "Active").strip()
    dept_id = data.get("dept_id")

    if not full_name or not email or not admission_date or not dept_id:
        return jsonify({"error": "full_name, email, admission_date, and dept_id are required."}), 400

    execute_write(
        "UPDATE student SET full_name=%s, email=%s, phone=%s, admission_date=%s, status=%s, dept_id=%s "
        "WHERE student_id=%s",
        (full_name, email, phone, admission_date, status, int(dept_id), student_id),
    )
    return jsonify({"message": "Student updated."})


@admin_bp.delete("/students/<int:student_id>")
@role_required("admin")
def delete_student(student_id: int):
    res = execute_write("DELETE FROM student WHERE student_id = %s", (student_id,))
    if res["rowcount"] == 0:
        return jsonify({"error": "Student not found."}), 404
    return jsonify({"message": "Student deleted."})


# ---------------------------------------------------------------------------
# Instructors CRUD
# ---------------------------------------------------------------------------
@admin_bp.get("/instructors")
@role_required("admin")
def list_instructors():
    rows = query_all(
        "SELECT i.instructor_id, i.full_name, i.email, i.hire_date, i.dept_id, d.dept_name, "
        "       COUNT(c.course_id) AS assigned_courses "
        "FROM instructor i "
        "JOIN department d ON i.dept_id = d.dept_id "
        "LEFT JOIN course c ON i.instructor_id = c.instructor_id "
        "GROUP BY i.instructor_id, i.full_name, i.email, i.hire_date, i.dept_id, d.dept_name "
        "ORDER BY i.instructor_id DESC"
    )
    return jsonify({"instructors": rows})


@admin_bp.post("/instructors")
@role_required("admin")
def create_instructor():
    data = request.get_json(silent=True) or {}
    full_name = (data.get("full_name") or "").strip()
    email = (data.get("email") or "").strip()
    hire_date = (data.get("hire_date") or "").strip() or None
    dept_id = data.get("dept_id")

    if not full_name or not email or not dept_id:
        return jsonify({"error": "full_name, email, and dept_id are required."}), 400

    with transaction() as (_, cursor):
        cursor.execute(
            "INSERT INTO instructor (full_name, email, hire_date, dept_id) VALUES (%s, %s, %s, %s)",
            (full_name, email, hire_date, int(dept_id)),
        )
        instructor_id = cursor.lastrowid
        cursor.execute(
            "INSERT INTO app_accounts (email, password_hash, role, ref_id, full_name) "
            "VALUES (%s, %s, 'faculty', %s, %s)",
            (email.lower(), generate_password_hash("faculty123"), instructor_id, full_name),
        )
    return jsonify({
        "message": "Instructor created (default portal password: faculty123).",
        "instructor_id": instructor_id,
    }), 201


@admin_bp.put("/instructors/<int:instructor_id>")
@role_required("admin")
def update_instructor(instructor_id: int):
    data = request.get_json(silent=True) or {}
    full_name = (data.get("full_name") or "").strip()
    email = (data.get("email") or "").strip()
    hire_date = (data.get("hire_date") or "").strip() or None
    dept_id = data.get("dept_id")

    if not full_name or not email or not dept_id:
        return jsonify({"error": "full_name, email, and dept_id are required."}), 400

    execute_write(
        "UPDATE instructor SET full_name=%s, email=%s, hire_date=%s, dept_id=%s WHERE instructor_id=%s",
        (full_name, email, hire_date, int(dept_id), instructor_id),
    )
    return jsonify({"message": "Instructor updated."})


@admin_bp.delete("/instructors/<int:instructor_id>")
@role_required("admin")
def delete_instructor(instructor_id: int):
    res = execute_write("DELETE FROM instructor WHERE instructor_id = %s", (instructor_id,))
    if res["rowcount"] == 0:
        return jsonify({"error": "Instructor not found."}), 404
    return jsonify({"message": "Instructor deleted (any assigned courses now have instructor_id = NULL)."})


# ---------------------------------------------------------------------------
# Courses CRUD (includes instructor assignment)
# ---------------------------------------------------------------------------
@admin_bp.get("/courses")
@role_required("admin")
def list_courses():
    rows = query_all(
        "SELECT c.course_id, c.course_code, c.title, c.credit_hours, c.dept_id, d.dept_name, "
        "       c.instructor_id, COALESCE(i.full_name, 'Not assigned') AS instructor_name, "
        "       COUNT(r.reg_id) AS total_registrations "
        "FROM course c "
        "JOIN department d ON c.dept_id = d.dept_id "
        "LEFT JOIN instructor i ON c.instructor_id = i.instructor_id "
        "LEFT JOIN registration r ON c.course_id = r.course_id "
        "GROUP BY c.course_id, c.course_code, c.title, c.credit_hours, c.dept_id, d.dept_name, "
        "         c.instructor_id, i.full_name "
        "ORDER BY c.course_code ASC"
    )
    return jsonify({"courses": rows})


@admin_bp.post("/courses")
@role_required("admin")
def create_course():
    data = request.get_json(silent=True) or {}
    course_code = (data.get("course_code") or "").strip().upper()
    title = (data.get("title") or "").strip()
    credit_hours = data.get("credit_hours", 3)
    dept_id = data.get("dept_id")
    instructor_id = data.get("instructor_id") or None

    if not course_code or not title or not dept_id:
        return jsonify({"error": "course_code, title, and dept_id are required."}), 400

    res = execute_write(
        "INSERT INTO course (course_code, title, credit_hours, dept_id, instructor_id) "
        "VALUES (%s, %s, %s, %s, %s)",
        (course_code, title, int(credit_hours), int(dept_id), int(instructor_id) if instructor_id else None),
    )
    return jsonify({"message": "Course created.", "course_id": res["lastrowid"]}), 201


@admin_bp.put("/courses/<int:course_id>")
@role_required("admin")
def update_course(course_id: int):
    data = request.get_json(silent=True) or {}
    course_code = (data.get("course_code") or "").strip().upper()
    title = (data.get("title") or "").strip()
    credit_hours = data.get("credit_hours", 3)
    dept_id = data.get("dept_id")
    instructor_id = data.get("instructor_id") or None

    if not course_code or not title or not dept_id:
        return jsonify({"error": "course_code, title, and dept_id are required."}), 400

    execute_write(
        "UPDATE course SET course_code=%s, title=%s, credit_hours=%s, dept_id=%s, instructor_id=%s "
        "WHERE course_id=%s",
        (course_code, title, int(credit_hours), int(dept_id), int(instructor_id) if instructor_id else None, course_id),
    )
    return jsonify({"message": "Course updated."})


@admin_bp.delete("/courses/<int:course_id>")
@role_required("admin")
def delete_course(course_id: int):
    res = execute_write("DELETE FROM course WHERE course_id = %s", (course_id,))
    if res["rowcount"] == 0:
        return jsonify({"error": "Course not found."}), 404
    return jsonify({"message": "Course deleted."})


# ---------------------------------------------------------------------------
# Semesters CRUD
# ---------------------------------------------------------------------------
@admin_bp.get("/semesters")
@role_required("admin")
def list_semesters():
    rows = query_all(
        "SELECT sem.semester_id, sem.semester_name, sem.start_date, sem.end_date, "
        "       (SELECT COUNT(*) FROM enrollment e WHERE e.semester_id = sem.semester_id) AS enrollment_count, "
        "       (SELECT COUNT(*) FROM registration r WHERE r.semester_id = sem.semester_id) AS registration_count "
        "FROM semester sem ORDER BY sem.start_date DESC"
    )
    return jsonify({"semesters": rows})


@admin_bp.post("/semesters")
@role_required("admin")
def create_semester():
    data = request.get_json(silent=True) or {}
    semester_name = (data.get("semester_name") or "").strip()
    start_date = (data.get("start_date") or "").strip()
    end_date = (data.get("end_date") or "").strip()

    if not semester_name or not start_date or not end_date:
        return jsonify({"error": "semester_name, start_date, and end_date are required."}), 400

    res = execute_write(
        "INSERT INTO semester (semester_name, start_date, end_date) VALUES (%s, %s, %s)",
        (semester_name, start_date, end_date),
    )
    return jsonify({"message": "Semester created.", "semester_id": res["lastrowid"]}), 201


@admin_bp.put("/semesters/<int:semester_id>")
@role_required("admin")
def update_semester(semester_id: int):
    data = request.get_json(silent=True) or {}
    semester_name = (data.get("semester_name") or "").strip()
    start_date = (data.get("start_date") or "").strip()
    end_date = (data.get("end_date") or "").strip()

    if not semester_name or not start_date or not end_date:
        return jsonify({"error": "semester_name, start_date, and end_date are required."}), 400

    execute_write(
        "UPDATE semester SET semester_name=%s, start_date=%s, end_date=%s WHERE semester_id=%s",
        (semester_name, start_date, end_date, semester_id),
    )
    return jsonify({"message": "Semester updated."})


@admin_bp.delete("/semesters/<int:semester_id>")
@role_required("admin")
def delete_semester(semester_id: int):
    res = execute_write("DELETE FROM semester WHERE semester_id = %s", (semester_id,))
    if res["rowcount"] == 0:
        return jsonify({"error": "Semester not found."}), 404
    return jsonify({"message": "Semester deleted."})


# ---------------------------------------------------------------------------
# Enrollments CRUD (Student M:N Semester)
# ---------------------------------------------------------------------------
@admin_bp.get("/enrollments")
@role_required("admin")
def list_enrollments():
    semester_id = request.args.get("semester_id", type=int)
    student_id = request.args.get("student_id", type=int)
    status = (request.args.get("status") or "").strip()

    rows = query_all(
        "SELECT e.enrollment_id, e.student_id, st.full_name AS student_name, st.email AS student_email, "
        "       e.semester_id, sem.semester_name, e.enrollment_date, e.status, "
        "       COUNT(r.reg_id) AS course_count "
        "FROM enrollment e "
        "JOIN student st   ON e.student_id  = st.student_id "
        "JOIN semester sem ON e.semester_id = sem.semester_id "
        "LEFT JOIN registration r ON r.student_id = e.student_id AND r.semester_id = e.semester_id "
        "WHERE (%s IS NULL OR e.semester_id = %s) "
        "  AND (%s IS NULL OR e.student_id = %s) "
        "  AND (%s = '' OR e.status = %s) "
        "GROUP BY e.enrollment_id, e.student_id, st.full_name, st.email, e.semester_id, "
        "         sem.semester_name, e.enrollment_date, e.status "
        "ORDER BY sem.start_date DESC, st.full_name ASC",
        (semester_id, semester_id, student_id, student_id, status, status),
    )
    return jsonify({"enrollments": rows})


@admin_bp.post("/enrollments")
@role_required("admin")
def create_enrollment():
    data = request.get_json(silent=True) or {}
    student_id = data.get("student_id")
    semester_id = data.get("semester_id")
    enrollment_date = (data.get("enrollment_date") or "").strip()
    status = (data.get("status") or "Enrolled").strip()

    if not student_id or not semester_id or not enrollment_date:
        return jsonify({"error": "student_id, semester_id, and enrollment_date are required."}), 400

    res = execute_write(
        "INSERT INTO enrollment (student_id, semester_id, enrollment_date, status) VALUES (%s, %s, %s, %s)",
        (int(student_id), int(semester_id), enrollment_date, status),
    )
    return jsonify({"message": "Enrollment created.", "enrollment_id": res["lastrowid"]}), 201


@admin_bp.put("/enrollments/<int:enrollment_id>")
@role_required("admin")
def update_enrollment(enrollment_id: int):
    data = request.get_json(silent=True) or {}
    status = (data.get("status") or "").strip()
    if not status:
        return jsonify({"error": "status is required."}), 400

    res = execute_write(
        "UPDATE enrollment SET status = %s WHERE enrollment_id = %s",
        (status, enrollment_id),
    )
    if res["rowcount"] == 0 and not query_one("SELECT enrollment_id FROM enrollment WHERE enrollment_id = %s", (enrollment_id,)):
        return jsonify({"error": "Enrollment not found."}), 404
    return jsonify({"message": "Enrollment status updated."})


@admin_bp.delete("/enrollments/<int:enrollment_id>")
@role_required("admin")
def delete_enrollment(enrollment_id: int):
    res = execute_write("DELETE FROM enrollment WHERE enrollment_id = %s", (enrollment_id,))
    if res["rowcount"] == 0:
        return jsonify({"error": "Enrollment not found."}), 404
    return jsonify({"message": "Enrollment deleted."})


# ---------------------------------------------------------------------------
# Registrations Overview & Admin Actions
# ---------------------------------------------------------------------------
@admin_bp.get("/registrations")
@role_required("admin")
def list_registrations():
    semester_id = request.args.get("semester_id", type=int)
    course_id = request.args.get("course_id", type=int)
    student_id = request.args.get("student_id", type=int)
    q = (request.args.get("q") or "").strip()
    like_q = f"%{q.lower()}%"

    rows = query_all(
        "SELECT r.reg_id, r.reg_date, "
        "       st.student_id, st.full_name AS student_name, st.email AS student_email, "
        "       c.course_id, c.course_code, c.title AS course_title, c.credit_hours, "
        "       sem.semester_id, sem.semester_name, "
        "       res.marks, "
        "       CASE WHEN res.marks IS NULL THEN NULL "
        "            WHEN res.marks >= 80 THEN 'A+' "
        "            WHEN res.marks >= 70 THEN 'A' "
        "            WHEN res.marks >= 60 THEN 'B' "
        "            WHEN res.marks >= 50 THEN 'C' "
        "            WHEN res.marks >= 40 THEN 'D' "
        "            ELSE 'F' END AS grade "
        "FROM registration r "
        "JOIN student st   ON r.student_id  = st.student_id "
        "JOIN course c     ON r.course_id   = c.course_id "
        "JOIN semester sem ON r.semester_id = sem.semester_id "
        "LEFT JOIN result res ON r.reg_id   = res.reg_id "
        "WHERE (%s IS NULL OR r.semester_id = %s) "
        "  AND (%s IS NULL OR r.course_id   = %s) "
        "  AND (%s IS NULL OR r.student_id  = %s) "
        "  AND (%s = '' OR LOWER(st.full_name) LIKE %s "
        "               OR LOWER(c.course_code) LIKE %s "
        "               OR LOWER(c.title) LIKE %s) "
        "ORDER BY sem.start_date DESC, r.reg_id DESC",
        (semester_id, semester_id, course_id, course_id, student_id, student_id, q, like_q, like_q, like_q),
    )
    return jsonify({"registrations": rows})


@admin_bp.post("/registrations")
@role_required("admin")
def admin_register_student():
    data = request.get_json(silent=True) or {}
    student_id = data.get("student_id")
    course_id = data.get("course_id")
    semester_id = data.get("semester_id")
    if not student_id or not course_id or not semester_id:
        return jsonify({"error": "student_id, course_id, and semester_id are required."}), 400
    result = register_student_in_course(int(student_id), int(course_id), int(semester_id))
    return jsonify({"message": "Registration added.", "registration": result}), 201


@admin_bp.delete("/registrations/<int:reg_id>")
@role_required("admin")
def admin_delete_registration(reg_id: int):
    res = execute_write("DELETE FROM registration WHERE reg_id = %s", (reg_id,))
    if res["rowcount"] == 0:
        return jsonify({"error": "Registration not found."}), 404
    return jsonify({"message": "Registration deleted (cascaded any linked result)."})


# ---------------------------------------------------------------------------
# Analytics & Reports (Views, GROUP BY, HAVING, Subqueries, LEFT/RIGHT JOINs)
# ---------------------------------------------------------------------------
@admin_bp.get("/reports")
@role_required("admin")
def reports():
    semester_id = request.args.get("semester_id", type=int)
    min_reg = request.args.get("min_registrations", default=5, type=int)

    course_enrollments = query_all(SQL_REPORT_COURSE_ENROLLMENT, (semester_id, semester_id))
    popular_courses = query_all(SQL_REPORT_POPULAR_COURSES_HAVING, (min_reg,))
    department_overview = query_all(SQL_REPORT_DEPT_OVERVIEW)
    grade_distribution = query_all(SQL_REPORT_GRADE_DISTRIBUTION)
    unregistered_courses = query_all(SQL_REPORT_UNREGISTERED_COURSES)
    unassigned_instructors = query_all(SQL_REPORT_UNASSIGNED_INSTRUCTORS)
    enrolled_without_courses = query_all(SQL_REPORT_ENROLLED_WITHOUT_COURSES)
    pass_fail_by_course = query_all(SQL_REPORT_PASS_FAIL_BY_COURSE)

    # Extra DB objects (gracefully handled if extra_db_objects.sql is not yet applied)
    try:
        top_students = query_all(SQL_REPORT_TOP_STUDENTS)
        semester_summary = query_all(SQL_REPORT_SEMESTER_SUMMARY)
        audit_log = query_all(SQL_REPORT_AUDIT_LOG)
    except DatabaseError:
        top_students = query_all(
            "SELECT st.student_id, st.full_name, d.dept_name, "
            "       COUNT(res.result_id) AS results_count, ROUND(AVG(res.marks), 2) AS avg_marks "
            "FROM student st "
            "JOIN department d ON st.dept_id = d.dept_id "
            "JOIN registration r ON st.student_id = r.student_id "
            "JOIN result res ON r.reg_id = res.reg_id "
            "GROUP BY st.student_id, st.full_name, d.dept_name "
            "ORDER BY avg_marks DESC LIMIT 5"
        )
        semester_summary = []
        audit_log = []

    return jsonify({
        "semester_id": semester_id,
        "min_registrations": min_reg,
        "course_enrollments": course_enrollments,
        "popular_courses": popular_courses,
        "department_overview": department_overview,
        "grade_distribution": grade_distribution,
        "unregistered_courses": unregistered_courses,
        "unassigned_instructors": unassigned_instructors,
        "enrolled_without_courses": enrolled_without_courses,
        "top_students": top_students,
        "pass_fail_by_course": pass_fail_by_course,
        "semester_summary": semester_summary,
        "audit_log": audit_log,
    })
