"""
Automatic SQLite initializer & seeder for `university_reg.db`.
Mirrors the exact 8 tables, constraints, sample data, views, index, and triggers
from `schema.sql` + `extra_db_objects.sql`, plus `app_accounts` with Werkzeug-hashed passwords.
"""

import os
import sqlite3
from werkzeug.security import generate_password_hash


SQLITE_SCHEMA_AND_SEED = """
PRAGMA foreign_keys = ON;

-- ---------- 1. department ----------
CREATE TABLE IF NOT EXISTS department (
  dept_id    INTEGER PRIMARY KEY AUTOINCREMENT,
  dept_name  VARCHAR(100) NOT NULL UNIQUE,
  building   VARCHAR(50)
);

-- ---------- 2. student ----------
CREATE TABLE IF NOT EXISTS student (
  student_id     INTEGER PRIMARY KEY AUTOINCREMENT,
  full_name      VARCHAR(100) NOT NULL,
  email          VARCHAR(100) NOT NULL UNIQUE,
  phone          VARCHAR(15),
  admission_date DATE NOT NULL,
  status         VARCHAR(10) NOT NULL DEFAULT 'Active',
  dept_id        INTEGER NOT NULL,
  CONSTRAINT chk_student_status CHECK (status IN ('Active','Graduated','Suspended')),
  CONSTRAINT chk_student_email  CHECK (email LIKE '%_@_%._%'),
  CONSTRAINT fk_student_dept FOREIGN KEY (dept_id) REFERENCES department(dept_id)
);

-- ---------- 3. instructor ----------
CREATE TABLE IF NOT EXISTS instructor (
  instructor_id INTEGER PRIMARY KEY AUTOINCREMENT,
  full_name     VARCHAR(100) NOT NULL,
  email         VARCHAR(100) NOT NULL UNIQUE,
  hire_date     DATE,
  dept_id       INTEGER NOT NULL,
  CONSTRAINT fk_instructor_dept FOREIGN KEY (dept_id) REFERENCES department(dept_id)
);

-- ---------- 4. course ----------
CREATE TABLE IF NOT EXISTS course (
  course_id     INTEGER PRIMARY KEY AUTOINCREMENT,
  course_code   VARCHAR(10) NOT NULL UNIQUE,
  title         VARCHAR(150) NOT NULL,
  credit_hours  INTEGER NOT NULL DEFAULT 3,
  dept_id       INTEGER NOT NULL,
  instructor_id INTEGER NULL,
  CONSTRAINT chk_course_credits CHECK (credit_hours BETWEEN 1 AND 6),
  CONSTRAINT fk_course_dept FOREIGN KEY (dept_id) REFERENCES department(dept_id),
  CONSTRAINT fk_course_instructor FOREIGN KEY (instructor_id)
    REFERENCES instructor(instructor_id) ON DELETE SET NULL
);

-- ---------- 5. semester ----------
CREATE TABLE IF NOT EXISTS semester (
  semester_id   INTEGER PRIMARY KEY AUTOINCREMENT,
  semester_name VARCHAR(30) NOT NULL UNIQUE,
  start_date    DATE NOT NULL,
  end_date      DATE NOT NULL,
  CONSTRAINT chk_semester_dates CHECK (end_date > start_date)
);

-- ---------- 6. enrollment ----------
CREATE TABLE IF NOT EXISTS enrollment (
  enrollment_id   INTEGER PRIMARY KEY AUTOINCREMENT,
  student_id      INTEGER NOT NULL,
  semester_id     INTEGER NOT NULL,
  enrollment_date DATE NOT NULL,
  status          VARCHAR(10) NOT NULL DEFAULT 'Enrolled',
  CONSTRAINT chk_enrollment_status CHECK (status IN ('Enrolled','Completed','Dropped')),
  CONSTRAINT uq_enrollment UNIQUE (student_id, semester_id),
  CONSTRAINT fk_enroll_student  FOREIGN KEY (student_id)  REFERENCES student(student_id),
  CONSTRAINT fk_enroll_semester FOREIGN KEY (semester_id) REFERENCES semester(semester_id)
);

-- ---------- 7. registration ----------
CREATE TABLE IF NOT EXISTS registration (
  reg_id      INTEGER PRIMARY KEY AUTOINCREMENT,
  student_id  INTEGER NOT NULL,
  course_id   INTEGER NOT NULL,
  semester_id INTEGER NOT NULL,
  reg_date    DATE NOT NULL,
  CONSTRAINT uq_registration UNIQUE (student_id, course_id, semester_id),
  CONSTRAINT fk_reg_student  FOREIGN KEY (student_id)  REFERENCES student(student_id),
  CONSTRAINT fk_reg_course   FOREIGN KEY (course_id)   REFERENCES course(course_id),
  CONSTRAINT fk_reg_semester FOREIGN KEY (semester_id) REFERENCES semester(semester_id)
);

-- ---------- 8. result ----------
CREATE TABLE IF NOT EXISTS result (
  result_id INTEGER PRIMARY KEY AUTOINCREMENT,
  reg_id    INTEGER NOT NULL UNIQUE,
  marks     DECIMAL(5,2) NOT NULL,
  CONSTRAINT chk_result_marks CHECK (marks BETWEEN 0 AND 100),
  CONSTRAINT fk_result_reg FOREIGN KEY (reg_id) REFERENCES registration(reg_id)
    ON DELETE CASCADE
);

-- ---------- 9. registration_audit (extra_db_objects.sql) ----------
CREATE TABLE IF NOT EXISTS registration_audit (
  audit_id    INTEGER PRIMARY KEY AUTOINCREMENT,
  reg_id      INTEGER NOT NULL,
  student_id  INTEGER NOT NULL,
  course_id   INTEGER NOT NULL,
  semester_id INTEGER NOT NULL,
  action_type VARCHAR(10) NOT NULL,
  action_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT chk_audit_action CHECK (action_type IN ('REGISTER', 'DROP'))
);

-- ---------- 10. app_accounts (Email + Password auth for Student/Faculty/Admin) ----------
CREATE TABLE IF NOT EXISTS app_accounts (
  account_id    INTEGER PRIMARY KEY AUTOINCREMENT,
  email         VARCHAR(100) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  role          VARCHAR(10) NOT NULL CHECK (role IN ('student', 'faculty', 'admin')),
  ref_id        INTEGER NULL,
  full_name     VARCHAR(100) NOT NULL,
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- ---------- Index ----------
CREATE INDEX IF NOT EXISTS idx_student_name ON student(full_name);

-- ---------- Triggers ----------
CREATE TRIGGER IF NOT EXISTS trg_registration_after_insert
AFTER INSERT ON registration
FOR EACH ROW
BEGIN
  INSERT INTO registration_audit (reg_id, student_id, course_id, semester_id, action_type)
  VALUES (NEW.reg_id, NEW.student_id, NEW.course_id, NEW.semester_id, 'REGISTER');
END;

CREATE TRIGGER IF NOT EXISTS trg_registration_after_delete
AFTER DELETE ON registration
FOR EACH ROW
BEGIN
  INSERT INTO registration_audit (reg_id, student_id, course_id, semester_id, action_type)
  VALUES (OLD.reg_id, OLD.student_id, OLD.course_id, OLD.semester_id, 'DROP');
END;

-- ---------- Views (from schema.sql & extra_db_objects.sql) ----------
CREATE VIEW IF NOT EXISTS v_student_results AS
SELECT st.student_id, st.full_name, c.course_code, c.title, sem.semester_name, res.marks,
       CASE WHEN res.marks >= 80 THEN 'A+'
            WHEN res.marks >= 70 THEN 'A'
            WHEN res.marks >= 60 THEN 'B'
            WHEN res.marks >= 50 THEN 'C'
            WHEN res.marks >= 40 THEN 'D'
            ELSE 'F' END AS grade
FROM result res
JOIN registration r ON res.reg_id    = r.reg_id
JOIN student st     ON r.student_id  = st.student_id
JOIN course c       ON r.course_id   = c.course_id
JOIN semester sem   ON r.semester_id = sem.semester_id;

CREATE VIEW IF NOT EXISTS v_course_enrollment AS
SELECT c.course_code, c.title, d.dept_name, COUNT(r.reg_id) AS total_students
FROM course c
JOIN department d ON c.dept_id = d.dept_id
LEFT JOIN registration r ON c.course_id = r.course_id
GROUP BY c.course_id, c.course_code, c.title, d.dept_name;

CREATE VIEW IF NOT EXISTS v_department_overview AS
SELECT d.dept_name,
       (SELECT COUNT(*) FROM student    s WHERE s.dept_id = d.dept_id) AS students,
       (SELECT COUNT(*) FROM instructor i WHERE i.dept_id = d.dept_id) AS instructors,
       (SELECT COUNT(*) FROM course     c WHERE c.dept_id = d.dept_id) AS courses
FROM department d;

CREATE VIEW IF NOT EXISTS v_registration_details AS
SELECT r.reg_id,
       r.reg_date,
       st.student_id,
       st.full_name AS student_name,
       st.email AS student_email,
       st.status AS student_status,
       sd.dept_name AS student_dept,
       c.course_id,
       c.course_code,
       c.title AS course_title,
       c.credit_hours,
       cd.dept_name AS course_dept,
       COALESCE(i.full_name, 'Not assigned') AS instructor_name,
       i.instructor_id,
       sem.semester_id,
       sem.semester_name,
       sem.start_date,
       sem.end_date,
       res.result_id,
       res.marks,
       CASE WHEN res.marks IS NULL THEN NULL
            WHEN res.marks >= 80 THEN 'A+'
            WHEN res.marks >= 70 THEN 'A'
            WHEN res.marks >= 60 THEN 'B'
            WHEN res.marks >= 50 THEN 'C'
            WHEN res.marks >= 40 THEN 'D'
            ELSE 'F' END AS grade,
       CASE WHEN res.marks IS NULL THEN NULL
            WHEN res.marks >= 80 THEN 4.00
            WHEN res.marks >= 70 THEN 3.50
            WHEN res.marks >= 60 THEN 3.00
            WHEN res.marks >= 50 THEN 2.50
            WHEN res.marks >= 40 THEN 2.00
            ELSE 0.00 END AS grade_point
FROM registration r
JOIN student st      ON r.student_id  = st.student_id
JOIN department sd   ON st.dept_id    = sd.dept_id
JOIN course c        ON r.course_id   = c.course_id
JOIN department cd   ON c.dept_id     = cd.dept_id
LEFT JOIN instructor i ON c.instructor_id = i.instructor_id
JOIN semester sem    ON r.semester_id = sem.semester_id
LEFT JOIN result res ON r.reg_id      = res.reg_id;

CREATE VIEW IF NOT EXISTS v_student_gpa AS
SELECT st.student_id,
       st.full_name,
       d.dept_name,
       COUNT(res.result_id) AS graded_courses,
       COALESCE(SUM(CASE WHEN res.marks >= 40 THEN c.credit_hours ELSE 0 END), 0) AS earned_credits,
       COALESCE(SUM(CASE WHEN res.result_id IS NOT NULL THEN c.credit_hours ELSE 0 END), 0) AS attempted_credits,
       ROUND(AVG(res.marks), 2) AS avg_marks,
       ROUND(
         CASE WHEN COALESCE(SUM(CASE WHEN res.result_id IS NOT NULL THEN c.credit_hours ELSE 0 END), 0) = 0
              THEN NULL
              ELSE SUM(
                CASE WHEN res.marks >= 80 THEN 4.00
                     WHEN res.marks >= 70 THEN 3.50
                     WHEN res.marks >= 60 THEN 3.00
                     WHEN res.marks >= 50 THEN 2.50
                     WHEN res.marks >= 40 THEN 2.00
                     ELSE 0.00 END * c.credit_hours * 1.0
              ) / SUM(CASE WHEN res.result_id IS NOT NULL THEN c.credit_hours ELSE 0 END)
         END, 2
       ) AS gpa
FROM student st
JOIN department d ON st.dept_id = d.dept_id
LEFT JOIN registration r ON st.student_id = r.student_id
LEFT JOIN course c ON r.course_id = c.course_id
LEFT JOIN result res ON r.reg_id = res.reg_id
GROUP BY st.student_id, st.full_name, d.dept_name;

CREATE VIEW IF NOT EXISTS v_semester_summary AS
SELECT sem.semester_id,
       sem.semester_name,
       sem.start_date,
       sem.end_date,
       (SELECT COUNT(*) FROM enrollment e WHERE e.semester_id = sem.semester_id) AS enrolled_students,
       (SELECT COUNT(*) FROM registration r WHERE r.semester_id = sem.semester_id) AS course_registrations,
       COALESCE((SELECT SUM(c.credit_hours)
                 FROM registration r
                 JOIN course c ON r.course_id = c.course_id
                 WHERE r.semester_id = sem.semester_id), 0) AS total_credits_registered
FROM semester sem;
"""

SAMPLE_DATA_SQL = """
INSERT INTO department (dept_name, building) VALUES
  ('Computer Science', 'Block A'),
  ('Electrical Engineering', 'Block B'),
  ('Business Administration', 'Block C'),
  ('English', 'Block D'),
  ('Physics', 'Block E'),
  ('Mathematics', 'Block E'),
  ('Chemistry', 'Block F'),
  ('Economics', 'Block C'),
  ('Law', 'Block G'),
  ('Architecture', 'Block H');

INSERT INTO instructor (full_name, email, hire_date, dept_id) VALUES
  ('Dr. Karim Hossain', 'karim.hossain@uni.edu', '2015-08-01', 1),
  ('Dr. Nasrin Akter', 'nasrin.akter@uni.edu', '2018-02-15', 1),
  ('Prof. Imran Ali', 'imran.ali@uni.edu', '2012-06-10', 2),
  ('Dr. Shamima Begum', 'shamima.begum@uni.edu', '2016-09-01', 3),
  ('Ms. Farzana Rahman', 'farzana.rahman@uni.edu', '2019-01-20', 4),
  ('Dr. Abdul Malek', 'abdul.malek@uni.edu', '2010-03-12', 5),
  ('Dr. Tahmina Sultana', 'tahmina.sultana@uni.edu', '2014-07-05', 6),
  ('Prof. Rezaul Karim', 'rezaul.karim@uni.edu', '2009-11-30', 7),
  ('Dr. Salma Khatun', 'salma.khatun@uni.edu', '2017-04-18', 8),
  ('Barrister Hasan Mahmud', 'hasan.mahmud@uni.edu', '2020-08-10', 9),
  ('Ar. Mizanur Rahman', 'mizanur.rahman@uni.edu', '2021-02-01', 10);

INSERT INTO student (full_name, email, phone, admission_date, dept_id, status) VALUES
  ('Rahim Uddin', 'rahim.uddin@student.uni.edu', '01711000001', '2023-08-20', 1, 'Active'),
  ('Sadia Islam', 'sadia.islam@student.uni.edu', '01711000002', '2023-08-20', 1, 'Active'),
  ('Tanvir Ahmed', 'tanvir.ahmed@student.uni.edu', '01811000003', '2024-01-15', 1, 'Active'),
  ('Nusrat Jahan', 'nusrat.jahan@student.uni.edu', '01911000004', '2023-08-20', 2, 'Suspended'),
  ('Imran Hossain', 'imran.hossain@student.uni.edu', '01711000005', '2024-01-15', 3, 'Active'),
  ('Farhana Akter', 'farhana.akter@student.uni.edu', '01611000006', '2024-01-15', 4, 'Active'),
  ('Mehedi Hasan', 'mehedi.hasan@student.uni.edu', '01511000007', '2024-08-18', 5, 'Active'),
  ('Ayesha Siddiqua', 'ayesha.siddiqua@student.uni.edu', '01711000008', '2024-08-18', 6, 'Active'),
  ('Kamal Hossain', 'kamal.hossain@student.uni.edu', '01811000009', '2025-01-14', 7, 'Active'),
  ('Tasnim Rahman', 'tasnim.rahman@student.uni.edu', '01911000010', '2025-01-14', 8, 'Active'),
  ('Rafiq Chowdhury', 'rafiq.chowdhury@student.uni.edu', '01711000011', '2025-08-17', 9, 'Active'),
  ('Sumaiya Khan', 'sumaiya.khan@student.uni.edu', '01611000012', '2025-08-17', 10, 'Active');

INSERT INTO course (course_code, title, credit_hours, dept_id, instructor_id) VALUES
  ('CSE101', 'Introduction to Programming', 3, 1, 1),
  ('CSE205', 'Database Systems', 3, 1, 2),
  ('CSE220', 'Data Structures', 3, 1, 1),
  ('EEE101', 'Basic Electrical Circuits', 3, 2, 3),
  ('BBA101', 'Principles of Management', 3, 3, 4),
  ('ENG101', 'English Composition', 3, 4, 5),
  ('PHY101', 'Physics I', 4, 5, 6),
  ('MAT101', 'Calculus I', 3, 6, 7),
  ('CHE101', 'General Chemistry', 4, 7, 8),
  ('ECO101', 'Microeconomics', 3, 8, 9),
  ('LAW101', 'Introduction to Law', 2, 9, 10),
  ('ARC101', 'Architectural Drawing', 4, 10, NULL);

INSERT INTO semester (semester_name, start_date, end_date) VALUES
  ('Fall 2023', '2023-08-20', '2023-12-20'),
  ('Spring 2024', '2024-01-15', '2024-05-15'),
  ('Summer 2024', '2024-05-25', '2024-08-10'),
  ('Fall 2024', '2024-08-18', '2024-12-20'),
  ('Spring 2025', '2025-01-14', '2025-05-15'),
  ('Summer 2025', '2025-05-25', '2025-08-10'),
  ('Fall 2025', '2025-08-17', '2025-12-20'),
  ('Spring 2026', '2026-01-12', '2026-05-14'),
  ('Summer 2026', '2026-05-24', '2026-08-08'),
  ('Fall 2026', '2026-08-16', '2026-12-19');

INSERT INTO registration (student_id, course_id, semester_id, reg_date) VALUES
  (1, 1, 1, '2023-08-23'), (1, 8, 1, '2023-08-23'),
  (1, 3, 2, '2024-01-18'), (1, 6, 2, '2024-01-18'),
  (1, 2, 4, '2024-08-21'), (1, 10, 5, '2025-01-17'),
  (1, 5, 8, '2026-01-15'), (1, 10, 10, '2026-08-19'),
  (2, 1, 1, '2023-08-23'), (2, 8, 1, '2023-08-23'),
  (2, 3, 2, '2024-01-18'), (2, 2, 4, '2024-08-21'),
  (2, 6, 5, '2025-01-17'), (2, 5, 8, '2026-01-15'), (2, 10, 10, '2026-08-19'),
  (3, 1, 2, '2024-01-18'), (3, 8, 2, '2024-01-18'),
  (3, 3, 4, '2024-08-21'), (3, 2, 5, '2025-01-17'),
  (3, 7, 8, '2026-01-15'), (3, 6, 10, '2026-08-19'),
  (4, 4, 1, '2023-08-23'), (4, 8, 1, '2023-08-23'),
  (4, 7, 2, '2024-01-18'), (4, 6, 2, '2024-01-18'),
  (5, 5, 2, '2024-01-18'), (5, 10, 2, '2024-01-18'),
  (5, 6, 4, '2024-08-21'), (5, 8, 5, '2025-01-17'), (5, 3, 10, '2026-08-19'),
  (6, 6, 2, '2024-01-18'), (6, 10, 4, '2024-08-21'), (6, 5, 5, '2025-01-17'),
  (7, 7, 4, '2024-08-21'), (7, 8, 4, '2024-08-21'),
  (7, 6, 5, '2025-01-17'), (7, 10, 7, '2025-08-20'), (7, 2, 8, '2026-01-15'),
  (8, 8, 4, '2024-08-21'), (8, 1, 4, '2024-08-21'),
  (8, 3, 5, '2025-01-17'), (8, 7, 5, '2025-01-17'),
  (8, 10, 8, '2026-01-15'), (8, 2, 10, '2026-08-19'),
  (9, 9, 5, '2025-01-17'), (9, 8, 5, '2025-01-17'),
  (9, 6, 7, '2025-08-20'), (9, 7, 7, '2025-08-20'), (9, 2, 8, '2026-01-15'),
  (10, 10, 5, '2025-01-17'), (10, 5, 5, '2025-01-17'),
  (10, 8, 7, '2025-08-20'), (10, 6, 8, '2026-01-15'),
  (10, 1, 8, '2026-01-15'), (10, 2, 10, '2026-08-19'),
  (11, 11, 7, '2025-08-20'), (11, 6, 7, '2025-08-20'),
  (11, 10, 8, '2026-01-15'), (11, 8, 8, '2026-01-15'),
  (11, 6, 10, '2026-08-19'), (11, 11, 10, '2026-08-19'),
  (6, 6, 10, '2026-08-19');

INSERT INTO enrollment (student_id, semester_id, enrollment_date, status)
SELECT r.student_id, r.semester_id, sem.start_date,
       CASE WHEN r.semester_id = 10 THEN 'Enrolled' ELSE 'Completed' END
FROM registration r
JOIN semester sem ON r.semester_id = sem.semester_id
GROUP BY r.student_id, r.semester_id, sem.start_date;

INSERT INTO enrollment (student_id, semester_id, enrollment_date, status) VALUES
  (4, 4, '2024-08-18', 'Dropped'),
  (12, 10, '2026-08-16', 'Enrolled');

INSERT INTO result (reg_id, marks) VALUES
  (1, 69.29), (2, 83.5), (3, 74.27), (4, 72.35), (5, 88.61), (6, 59.03), (7, 95.81),
  (9, 73.39), (10, 52.84), (11, 84.16), (12, 59.19), (13, 39.19), (14, 81.5),
  (16, 57.95), (17, 95.18), (18, 63.78), (19, 94.71), (20, 48.3),
  (22, 62.6), (23, 78.7), (24, 61.57), (25, 64.42), (26, 29.2), (27, 77.68), (28, 89.5), (29, 62.94),
  (31, 80.94), (32, 74.1), (33, 82.26), (34, 96.77), (35, 74.35), (36, 65.86), (37, 71.41), (38, 82.91),
  (39, 39.48), (40, 96.2), (41, 62.86), (42, 52.65), (43, 94.44),
  (45, 58.06), (46, 81.39), (47, 55.17), (48, 72.59), (49, 83.48),
  (50, 94.68), (51, 65.59), (52, 32.89), (53, 87.52), (54, 73.38),
  (56, 53.31), (57, 64.64), (58, 59.72), (59, 85.12);
"""


def ensure_sqlite_initialized(db_path: str) -> None:
    """Create and seed the SQLite database file if it does not yet exist or lacks tables."""
    abs_path = os.path.abspath(db_path)
    parent_dir = os.path.dirname(abs_path)
    if parent_dir:
        os.makedirs(parent_dir, exist_ok=True)

    conn = sqlite3.connect(abs_path)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        has_dept = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='department'"
        ).fetchone()
        if not has_dept:
            conn.executescript(SQLITE_SCHEMA_AND_SEED)
            conn.executescript(SAMPLE_DATA_SQL)
            # Clear initial sample-data audit rows so audit_log highlights live user actions cleanly
            conn.execute("DELETE FROM registration_audit;")

        # Ensure app_accounts table exists & is seeded for all sample users + admin
        has_accounts = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='app_accounts'"
        ).fetchone()
        if not has_accounts:
            conn.executescript(SQLITE_SCHEMA_AND_SEED)

        account_count = conn.execute("SELECT COUNT(*) FROM app_accounts").fetchone()[0]
        if account_count == 0:
            student_hash = generate_password_hash("student123")
            faculty_hash = generate_password_hash("faculty123")
            admin_email = os.getenv("ADMIN_EMAIL", "admin@uni.edu").strip().lower()
            admin_name = os.getenv("ADMIN_NAME", "System Administrator")
            admin_hash = generate_password_hash(os.getenv("ADMIN_PASSWORD", "admin123"))

            students = conn.execute("SELECT student_id, full_name, email FROM student").fetchall()
            for st in students:
                conn.execute(
                    "INSERT OR IGNORE INTO app_accounts (email, password_hash, role, ref_id, full_name) "
                    "VALUES (?, ?, 'student', ?, ?)",
                    (st["email"].lower(), student_hash, st["student_id"], st["full_name"]),
                )

            instructors = conn.execute("SELECT instructor_id, full_name, email FROM instructor").fetchall()
            for inst in instructors:
                conn.execute(
                    "INSERT OR IGNORE INTO app_accounts (email, password_hash, role, ref_id, full_name) "
                    "VALUES (?, ?, 'faculty', ?, ?)",
                    (inst["email"].lower(), faculty_hash, inst["instructor_id"], inst["full_name"]),
                )

            conn.execute(
                "INSERT OR IGNORE INTO app_accounts (email, password_hash, role, ref_id, full_name) "
                "VALUES (?, ?, 'admin', NULL, ?)",
                (admin_email, admin_hash, admin_name),
            )

        conn.commit()
    finally:
        conn.close()
