"""
Centralized parameterized SQL queries and DBMS viva catalog.
All queries target the exact 8 tables in `schema.sql` plus additive views/tables in `extra_db_objects.sql`.
"""

# ---------------------------------------------------------------------------
# Authentication & Lookup Queries
# ---------------------------------------------------------------------------
SQL_STUDENT_BY_ID = """
SELECT s.student_id, s.full_name, s.email, s.phone, s.admission_date, s.status,
       s.dept_id, d.dept_name, d.building
FROM student s
JOIN department d ON s.dept_id = d.dept_id
WHERE s.student_id = %s
"""

SQL_STUDENT_BY_EMAIL = """
SELECT s.student_id, s.full_name, s.email, s.phone, s.admission_date, s.status,
       s.dept_id, d.dept_name, d.building
FROM student s
JOIN department d ON s.dept_id = d.dept_id
WHERE LOWER(s.email) = LOWER(%s)
"""

SQL_INSTRUCTOR_BY_ID = """
SELECT i.instructor_id, i.full_name, i.email, i.hire_date,
       i.dept_id, d.dept_name, d.building
FROM instructor i
JOIN department d ON i.dept_id = d.dept_id
WHERE i.instructor_id = %s
"""

SQL_INSTRUCTOR_BY_EMAIL = """
SELECT i.instructor_id, i.full_name, i.email, i.hire_date,
       i.dept_id, d.dept_name, d.building
FROM instructor i
JOIN department d ON i.dept_id = d.dept_id
WHERE LOWER(i.email) = LOWER(%s)
"""

# ---------------------------------------------------------------------------
# Student Portal Queries
# ---------------------------------------------------------------------------
SQL_STUDENT_ENROLLMENTS = """
SELECT e.enrollment_id, e.student_id, e.semester_id, e.enrollment_date, e.status,
       sem.semester_name, sem.start_date, sem.end_date,
       COUNT(r.reg_id) AS course_count,
       COALESCE(SUM(c.credit_hours), 0) AS total_credits
FROM enrollment e
JOIN semester sem ON e.semester_id = sem.semester_id
LEFT JOIN registration r
       ON r.student_id = e.student_id AND r.semester_id = e.semester_id
LEFT JOIN course c ON r.course_id = c.course_id
WHERE e.student_id = %s
GROUP BY e.enrollment_id, e.student_id, e.semester_id, e.enrollment_date, e.status,
         sem.semester_name, sem.start_date, sem.end_date
ORDER BY sem.start_date DESC
"""

SQL_STUDENT_REGISTRATIONS = """
SELECT r.reg_id, r.student_id, r.course_id, r.semester_id, r.reg_date,
       c.course_code, c.title, c.credit_hours,
       d.dept_name,
       COALESCE(i.full_name, 'Not assigned') AS instructor_name,
       sem.semester_name, sem.start_date, sem.end_date,
       res.result_id, res.marks,
       CASE WHEN res.marks IS NULL THEN NULL
            WHEN res.marks >= 80 THEN 'A+'
            WHEN res.marks >= 70 THEN 'A'
            WHEN res.marks >= 60 THEN 'B'
            WHEN res.marks >= 50 THEN 'C'
            WHEN res.marks >= 40 THEN 'D'
            ELSE 'F' END AS grade
FROM registration r
JOIN course c       ON r.course_id   = c.course_id
JOIN department d   ON c.dept_id     = d.dept_id
LEFT JOIN instructor i ON c.instructor_id = i.instructor_id
JOIN semester sem   ON r.semester_id = sem.semester_id
LEFT JOIN result res ON r.reg_id     = res.reg_id
WHERE r.student_id = %s
  AND (%s IS NULL OR r.semester_id = %s)
ORDER BY sem.start_date DESC, c.course_code ASC
"""

SQL_COURSE_CATALOG = """
SELECT c.course_id, c.course_code, c.title, c.credit_hours,
       c.dept_id, d.dept_name, d.building,
       c.instructor_id, COALESCE(i.full_name, 'Not assigned') AS instructor_name,
       i.email AS instructor_email,
       (SELECT COUNT(*) FROM registration r2 WHERE r2.course_id = c.course_id) AS total_historical_registrations,
       COALESCE(sem_reg.semester_enrolled, 0) AS semester_enrolled_count,
       CASE WHEN my_reg.reg_id IS NOT NULL THEN 1 ELSE 0 END AS is_registered_by_me,
       my_reg.reg_id AS my_reg_id
FROM course c
JOIN department d ON c.dept_id = d.dept_id
LEFT JOIN instructor i ON c.instructor_id = i.instructor_id
LEFT JOIN (
    SELECT course_id, COUNT(*) AS semester_enrolled
    FROM registration
    WHERE semester_id = %s
    GROUP BY course_id
) sem_reg ON sem_reg.course_id = c.course_id
LEFT JOIN registration my_reg
       ON my_reg.course_id = c.course_id
      AND my_reg.semester_id = %s
      AND my_reg.student_id = %s
WHERE (%s IS NULL OR c.dept_id = %s)
  AND (%s IS NULL OR c.instructor_id = %s)
  AND (%s = '' OR LOWER(c.course_code) LIKE %s
               OR LOWER(c.title) LIKE %s
               OR LOWER(COALESCE(i.full_name, '')) LIKE %s)
ORDER BY c.course_code ASC
"""

SQL_STUDENT_GPA_SUMMARY = """
SELECT * FROM v_student_gpa WHERE student_id = %s
"""

SQL_STUDENT_RESULTS_VIEW = """
SELECT * FROM v_student_results
WHERE student_id = %s
ORDER BY semester_name, course_code
"""

# ---------------------------------------------------------------------------
# Transactional Registration & Drop SQL (with FOR UPDATE row locking)
# ---------------------------------------------------------------------------
SQL_LOCK_STUDENT = """
SELECT student_id, full_name, status
FROM student
WHERE student_id = %s
FOR UPDATE
"""

SQL_LOCK_COURSE = """
SELECT course_id, course_code, title, credit_hours
FROM course
WHERE course_id = %s
FOR UPDATE
"""

SQL_LOCK_SEMESTER = """
SELECT semester_id, semester_name, start_date, end_date
FROM semester
WHERE semester_id = %s
"""

SQL_LOCK_ENROLLMENT = """
SELECT enrollment_id, status
FROM enrollment
WHERE student_id = %s AND semester_id = %s
FOR UPDATE
"""

SQL_LOCK_STUDENT_SEM_CREDITS = """
SELECT r.reg_id, r.course_id, c.credit_hours
FROM registration r
JOIN course c ON r.course_id = c.course_id
WHERE r.student_id = %s AND r.semester_id = %s
FOR UPDATE
"""

SQL_INSERT_ENROLLMENT = """
INSERT INTO enrollment (student_id, semester_id, enrollment_date, status)
VALUES (%s, %s, %s, 'Enrolled')
"""

SQL_INSERT_REGISTRATION = """
INSERT INTO registration (student_id, course_id, semester_id, reg_date)
VALUES (%s, %s, %s, %s)
"""

SQL_LOCK_REGISTRATION_FOR_DROP = """
SELECT r.reg_id, r.student_id, r.course_id, r.semester_id,
       c.course_code, c.title,
       sem.semester_name, sem.end_date,
       res.result_id
FROM registration r
JOIN course c     ON r.course_id   = c.course_id
JOIN semester sem ON r.semester_id = sem.semester_id
LEFT JOIN result res ON r.reg_id   = res.reg_id
WHERE r.reg_id = %s
FOR UPDATE
"""

SQL_DELETE_REGISTRATION = """
DELETE FROM registration WHERE reg_id = %s
"""

# ---------------------------------------------------------------------------
# Faculty Queries
# ---------------------------------------------------------------------------
SQL_FACULTY_COURSES = """
SELECT c.course_id, c.course_code, c.title, c.credit_hours,
       d.dept_name,
       COUNT(r.reg_id) AS total_registrations,
       COUNT(res.result_id) AS graded_count
FROM course c
JOIN department d ON c.dept_id = d.dept_id
LEFT JOIN registration r ON c.course_id = r.course_id
  AND (%s IS NULL OR r.semester_id = %s)
LEFT JOIN result res ON r.reg_id = res.reg_id
WHERE c.instructor_id = %s
GROUP BY c.course_id, c.course_code, c.title, c.credit_hours, d.dept_name
ORDER BY c.course_code
"""

SQL_FACULTY_ROSTER = """
SELECT r.reg_id, r.reg_date,
       st.student_id, st.full_name, st.email, st.status AS student_status,
       sd.dept_name AS student_dept,
       sem.semester_id, sem.semester_name,
       c.course_id, c.course_code, c.title, c.credit_hours,
       res.result_id, res.marks,
       CASE WHEN res.marks IS NULL THEN 'Not Graded'
            WHEN res.marks >= 80 THEN 'A+'
            WHEN res.marks >= 70 THEN 'A'
            WHEN res.marks >= 60 THEN 'B'
            WHEN res.marks >= 50 THEN 'C'
            WHEN res.marks >= 40 THEN 'D'
            ELSE 'F' END AS grade
FROM registration r
JOIN course c     ON r.course_id   = c.course_id
JOIN student st   ON r.student_id  = st.student_id
JOIN department sd ON st.dept_id   = sd.dept_id
JOIN semester sem ON r.semester_id = sem.semester_id
LEFT JOIN result res ON r.reg_id   = res.reg_id
WHERE c.instructor_id = %s
  AND c.course_id = %s
  AND (%s IS NULL OR r.semester_id = %s)
ORDER BY sem.start_date DESC, st.full_name ASC
"""

SQL_UPSERT_RESULT = """
INSERT INTO result (reg_id, marks)
VALUES (%s, %s)
ON DUPLICATE KEY UPDATE marks = VALUES(marks)
"""

# ---------------------------------------------------------------------------
# Admin Reports (Views, GROUP BY, HAVING, Subqueries, LEFT/RIGHT JOINs)
# ---------------------------------------------------------------------------
SQL_REPORT_COURSE_ENROLLMENT = """
SELECT c.course_id, c.course_code, c.title, c.credit_hours,
       d.dept_name,
       COALESCE(i.full_name, 'Not assigned') AS instructor_name,
       COUNT(r.reg_id) AS total_registrations
FROM course c
JOIN department d ON c.dept_id = d.dept_id
LEFT JOIN instructor i ON c.instructor_id = i.instructor_id
LEFT JOIN registration r ON c.course_id = r.course_id
  AND (%s IS NULL OR r.semester_id = %s)
GROUP BY c.course_id, c.course_code, c.title, c.credit_hours, d.dept_name, i.full_name
ORDER BY total_registrations DESC, c.course_code ASC
"""

SQL_REPORT_POPULAR_COURSES_HAVING = """
SELECT c.course_code, c.title, d.dept_name, COUNT(r.reg_id) AS total_registrations
FROM course c
JOIN department d ON c.dept_id = d.dept_id
INNER JOIN registration r ON c.course_id = r.course_id
GROUP BY c.course_id, c.course_code, c.title, d.dept_name
HAVING COUNT(r.reg_id) >= %s
ORDER BY total_registrations DESC, c.course_code ASC
"""

SQL_REPORT_DEPT_OVERVIEW = """
SELECT * FROM v_department_overview ORDER BY students DESC, dept_name ASC
"""

SQL_REPORT_GRADE_DISTRIBUTION = """
SELECT grade, COUNT(*) AS total
FROM v_student_results
GROUP BY grade
ORDER BY CASE grade
  WHEN 'A+' THEN 1
  WHEN 'A'  THEN 2
  WHEN 'B'  THEN 3
  WHEN 'C'  THEN 4
  WHEN 'D'  THEN 5
  ELSE 6 END
"""

SQL_REPORT_UNREGISTERED_COURSES = """
SELECT c.course_id, c.course_code, c.title, d.dept_name
FROM registration r
RIGHT JOIN course c ON r.course_id = c.course_id
JOIN department d ON c.dept_id = d.dept_id
WHERE r.reg_id IS NULL
"""

SQL_REPORT_UNASSIGNED_INSTRUCTORS = """
SELECT i.instructor_id, i.full_name, i.email, d.dept_name
FROM instructor i
JOIN department d ON i.dept_id = d.dept_id
WHERE i.instructor_id NOT IN (
    SELECT instructor_id FROM course WHERE instructor_id IS NOT NULL
)
ORDER BY i.full_name
"""

SQL_REPORT_ENROLLED_WITHOUT_COURSES = """
SELECT st.student_id, st.full_name, st.email, sem.semester_name, e.status
FROM enrollment e
JOIN student st   ON e.student_id  = st.student_id
JOIN semester sem ON e.semester_id = sem.semester_id
WHERE NOT EXISTS (
    SELECT 1 FROM registration r
    WHERE r.student_id = e.student_id AND r.semester_id = e.semester_id
)
ORDER BY sem.start_date DESC, st.full_name
"""

SQL_REPORT_TOP_STUDENTS = """
SELECT st.student_id, st.full_name, d.dept_name,
       COUNT(res.result_id) AS results_count,
       ROUND(AVG(res.marks), 2) AS avg_marks,
       v.gpa
FROM student st
JOIN department d ON st.dept_id = d.dept_id
JOIN registration r ON st.student_id = r.student_id
JOIN result res ON r.reg_id = res.reg_id
LEFT JOIN v_student_gpa v ON st.student_id = v.student_id
GROUP BY st.student_id, st.full_name, d.dept_name, v.gpa
ORDER BY avg_marks DESC
LIMIT 5
"""

SQL_REPORT_PASS_FAIL_BY_COURSE = """
SELECT c.course_code, c.title,
       SUM(CASE WHEN res.marks >= 40 THEN 1 ELSE 0 END) AS passed,
       SUM(CASE WHEN res.marks <  40 THEN 1 ELSE 0 END) AS failed,
       ROUND(AVG(res.marks), 2) AS avg_marks
FROM result res
JOIN registration r ON res.reg_id = r.reg_id
JOIN course c       ON r.course_id = c.course_id
GROUP BY c.course_id, c.course_code, c.title
ORDER BY failed DESC, c.course_code ASC
"""

SQL_REPORT_SEMESTER_SUMMARY = """
SELECT * FROM v_semester_summary ORDER BY start_date DESC
"""

SQL_REPORT_AUDIT_LOG = """
SELECT a.audit_id, a.reg_id, a.action_type, a.action_time,
       st.full_name AS student_name,
       c.course_code, c.title AS course_title,
       sem.semester_name
FROM registration_audit a
LEFT JOIN student st   ON a.student_id  = st.student_id
LEFT JOIN course c     ON a.course_id   = c.course_id
LEFT JOIN semester sem ON a.semester_id = sem.semester_id
ORDER BY a.audit_id DESC
LIMIT 50
"""

# ---------------------------------------------------------------------------
# Viva Reference Catalog (served to the "SQL Queries Used" tab & docs)
# ---------------------------------------------------------------------------
SQL_VIVA_CATALOG = [
    {
        "id": "Q-TX-REG",
        "title": "Transactional Course Registration with Row Locking",
        "concept": "ACID Transaction (START TRANSACTION / SELECT ... FOR UPDATE / COMMIT / ROLLBACK)",
        "used_in": "POST /api/student/register",
        "explanation": (
            "Locks the student row, course row, enrollment row, and the student's existing registrations "
            "for that semester using FOR UPDATE. Validates Active status, semester end date, enrollment status, "
            "duplicate registration (UNIQUE uq_registration), and max credit hours per semester before inserting "
            "the registration. Rolls back automatically on any rule violation or MySQL constraint error."
        ),
        "sql": (
            "START TRANSACTION;\n"
            "SELECT student_id, status FROM student WHERE student_id = %s FOR UPDATE;\n"
            "SELECT course_id, credit_hours FROM course WHERE course_id = %s FOR UPDATE;\n"
            "SELECT COALESCE(SUM(c.credit_hours), 0) AS current_credits\n"
            "FROM registration r JOIN course c ON r.course_id = c.course_id\n"
            "WHERE r.student_id = %s AND r.semester_id = %s FOR UPDATE;\n"
            "INSERT INTO registration (student_id, course_id, semester_id, reg_date)\n"
            "VALUES (%s, %s, %s, CURDATE());\n"
            "COMMIT;"
        ),
    },
    {
        "id": "Q-TX-DROP",
        "title": "Transactional Course Drop with Grade Guard",
        "concept": "ACID Transaction + LEFT JOIN + ON DELETE Trigger",
        "used_in": "DELETE /api/student/registrations/<reg_id>",
        "explanation": (
            "Locks the registration row and joins result to ensure a graded course cannot be dropped accidentally "
            "and past semesters cannot be altered. Deleting the row fires trg_registration_after_delete to log "
            "the DROP event in registration_audit."
        ),
        "sql": (
            "START TRANSACTION;\n"
            "SELECT r.reg_id, sem.end_date, res.result_id\n"
            "FROM registration r\n"
            "JOIN semester sem ON r.semester_id = sem.semester_id\n"
            "LEFT JOIN result res ON r.reg_id = res.reg_id\n"
            "WHERE r.reg_id = %s FOR UPDATE;\n"
            "DELETE FROM registration WHERE reg_id = %s;\n"
            "COMMIT;"
        ),
    },
    {
        "id": "Q-JOIN-CATALOG",
        "title": "Course Catalog with Multi-Table JOIN & Subquery",
        "concept": "INNER JOIN + LEFT JOIN + Derived Subquery + Parameterized LIKE",
        "used_in": "GET /api/student/courses",
        "explanation": (
            "Joins course, department, and instructor (LEFT JOIN so unassigned courses such as ARC101 still appear), "
            "uses a derived table subquery for per-semester registration counts, and a correlated LEFT JOIN to mark "
            "courses already registered by the logged-in student."
        ),
        "sql": SQL_COURSE_CATALOG.strip(),
    },
    {
        "id": "Q-GROUP-HAVING",
        "title": "Popular Courses Report (GROUP BY + HAVING)",
        "concept": "INNER JOIN + GROUP BY + HAVING + Aggregate COUNT()",
        "used_in": "GET /api/admin/reports",
        "explanation": (
            "Aggregates registrations per course and filters groups with HAVING COUNT(r.reg_id) >= threshold "
            "(default 5, matching Q6 in schema.sql)."
        ),
        "sql": SQL_REPORT_POPULAR_COURSES_HAVING.strip(),
    },
    {
        "id": "Q-VIEW-GPA",
        "title": "3NF Derived Grades & Weighted GPA View",
        "concept": "SQL VIEW + CASE Expression + Weighted Aggregate",
        "used_in": "GET /api/student/dashboard & /api/student/results",
        "explanation": (
            "Marks are stored in 3NF inside `result`; letter grades (`v_student_results`) and credit-weighted GPA "
            "(`v_student_gpa`) are derived dynamically using SQL CASE expressions and views."
        ),
        "sql": (
            "SELECT * FROM v_student_gpa WHERE student_id = %s;\n"
            "SELECT * FROM v_student_results WHERE student_id = %s;"
        ),
    },
    {
        "id": "Q-RIGHT-JOIN",
        "title": "Unregistered Courses (RIGHT JOIN Gap Detection)",
        "concept": "RIGHT JOIN + IS NULL Filter",
        "used_in": "GET /api/admin/reports",
        "explanation": (
            "Mirrors Q10 from schema.sql: performs a RIGHT JOIN from registration to course so courses with zero "
            "registrations (like ARC101) are detected."
        ),
        "sql": SQL_REPORT_UNREGISTERED_COURSES.strip(),
    },
    {
        "id": "Q-SUBQUERY-NOTIN",
        "title": "Unassigned Instructors (NOT IN Subquery)",
        "concept": "Non-correlated Subquery with NOT IN",
        "used_in": "GET /api/admin/reports",
        "explanation": (
            "Mirrors Q14 from schema.sql: finds instructors who are not currently assigned to any course "
            "(filtering NULLs inside the subquery so NOT IN behaves correctly)."
        ),
        "sql": SQL_REPORT_UNASSIGNED_INSTRUCTORS.strip(),
    },
    {
        "id": "Q-NOT-EXISTS",
        "title": "Enrolled Students Without Course Registrations",
        "concept": "Correlated Subquery with NOT EXISTS",
        "used_in": "GET /api/admin/reports",
        "explanation": (
            "Mirrors Q22 from schema.sql: detects students who have an enrollment record for a semester "
            "but have not registered for any course in that semester."
        ),
        "sql": SQL_REPORT_ENROLLED_WITHOUT_COURSES.strip(),
    },
    {
        "id": "Q-PROC-TRANSCRIPT",
        "title": "Stored Procedure: Student Transcript",
        "concept": "Stored Procedure (CALL sp_get_student_transcript)",
        "used_in": "GET /api/student/transcript",
        "explanation": (
            "Defined in extra_db_objects.sql; returns chronological semester-by-semester courses, marks, "
            "derived letter grades, and grade points for a student."
        ),
        "sql": "CALL sp_get_student_transcript(%s);",
    },
]
