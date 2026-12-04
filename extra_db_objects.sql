-- =====================================================================
-- Extra DBMS Objects for University Course Registration Web App
-- Additive only: does NOT alter any of the 8 existing tables in schema.sql
-- Run AFTER schema.sql has been imported into `university_reg`.
-- =====================================================================

USE university_reg;

-- ---------- 1. Audit Log Table + Triggers on `registration` ----------
-- Tracks every course registration and drop event automatically at the DB level.
DROP TABLE IF EXISTS registration_audit;

CREATE TABLE registration_audit (
  audit_id    INT AUTO_INCREMENT PRIMARY KEY,
  reg_id      INT NOT NULL,
  student_id  INT NOT NULL,
  course_id   INT NOT NULL,
  semester_id INT NOT NULL,
  action_type VARCHAR(10) NOT NULL,
  action_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT chk_audit_action CHECK (action_type IN ('REGISTER', 'DROP'))
) ENGINE=InnoDB;

DROP TRIGGER IF EXISTS trg_registration_after_insert;
DROP TRIGGER IF EXISTS trg_registration_after_delete;

DELIMITER $$

CREATE TRIGGER trg_registration_after_insert
AFTER INSERT ON registration
FOR EACH ROW
BEGIN
  INSERT INTO registration_audit (reg_id, student_id, course_id, semester_id, action_type)
  VALUES (NEW.reg_id, NEW.student_id, NEW.course_id, NEW.semester_id, 'REGISTER');
END$$

CREATE TRIGGER trg_registration_after_delete
AFTER DELETE ON registration
FOR EACH ROW
BEGIN
  INSERT INTO registration_audit (reg_id, student_id, course_id, semester_id, action_type)
  VALUES (OLD.reg_id, OLD.student_id, OLD.course_id, OLD.semester_id, 'DROP');
END$$

DELIMITER ;

-- ---------- 2. Additional Reporting Views ----------

-- View 4: Full registration details (denormalized read-only view for UI/reports)
CREATE OR REPLACE VIEW v_registration_details AS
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

-- View 5: Weighted GPA per student (derived from marks and credit_hours)
CREATE OR REPLACE VIEW v_student_gpa AS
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
                     ELSE 0.00 END * c.credit_hours
              ) / SUM(CASE WHEN res.result_id IS NOT NULL THEN c.credit_hours ELSE 0 END)
         END, 2
       ) AS gpa
FROM student st
JOIN department d ON st.dept_id = d.dept_id
LEFT JOIN registration r ON st.student_id = r.student_id
LEFT JOIN course c ON r.course_id = c.course_id
LEFT JOIN result res ON r.reg_id = res.reg_id
GROUP BY st.student_id, st.full_name, d.dept_name;

-- View 6: Semester enrollment & registration summary
CREATE OR REPLACE VIEW v_semester_summary AS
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

-- ---------- 4. Application Auth Accounts (Email + Password Hash) ----------
-- Stores hashed passwords for Student, Faculty, and Admin without altering
-- the original 8 academic tables.
CREATE TABLE IF NOT EXISTS app_accounts (
  account_id    INT AUTO_INCREMENT PRIMARY KEY,
  email         VARCHAR(100) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  role          VARCHAR(10) NOT NULL,
  ref_id        INT NULL,
  full_name     VARCHAR(100) NOT NULL,
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT chk_account_role CHECK (role IN ('student', 'faculty', 'admin'))
) ENGINE=InnoDB;

-- ---------- 3. Stored Procedure ----------
DROP PROCEDURE IF EXISTS sp_get_student_transcript;

DELIMITER $$

CREATE PROCEDURE sp_get_student_transcript(IN p_student_id INT)
BEGIN
  SELECT sem.semester_id,
         sem.semester_name,
         sem.start_date,
         c.course_code,
         c.title,
         c.credit_hours,
         COALESCE(i.full_name, 'Not assigned') AS instructor_name,
         res.marks,
         CASE WHEN res.marks IS NULL THEN 'In Progress'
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
  JOIN semester sem ON r.semester_id = sem.semester_id
  JOIN course c     ON r.course_id   = c.course_id
  LEFT JOIN instructor i ON c.instructor_id = i.instructor_id
  LEFT JOIN result res   ON r.reg_id        = res.reg_id
  WHERE r.student_id = p_student_id
  ORDER BY sem.start_date ASC, c.course_code ASC;
END$$

DELIMITER ;
