-- =====================================================================
-- University Course Registration System  (DBMS CSE 205, Group 1)
-- MySQL 8.0.16+  |  Run the WHOLE file in MySQL Workbench (lightning bolt)
-- This version adds the ENROLLMENT table.
-- =====================================================================

DROP DATABASE IF EXISTS university_reg;

CREATE DATABASE university_reg
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE university_reg;

-- Workbench Safe Update Mode (Error 1175) off
SET SQL_SAFE_UPDATES = 0;

-- =====================================================================
-- PART 1: TABLES  (parents first, children after)
-- =====================================================================

-- ---------- 1. department ----------
CREATE TABLE department (
  dept_id    INT AUTO_INCREMENT PRIMARY KEY,
  dept_name  VARCHAR(100) NOT NULL UNIQUE,
  building   VARCHAR(50)
) ENGINE=InnoDB;

-- ---------- 2. student ----------
CREATE TABLE student (
  student_id     INT AUTO_INCREMENT PRIMARY KEY,
  full_name      VARCHAR(100) NOT NULL,
  email          VARCHAR(100) NOT NULL UNIQUE,
  phone          VARCHAR(15),
  admission_date DATE NOT NULL,
  status         VARCHAR(10) NOT NULL DEFAULT 'Active',
  dept_id        INT NOT NULL,
  CONSTRAINT chk_student_status CHECK (status IN ('Active','Graduated','Suspended')),
  CONSTRAINT chk_student_email  CHECK (email LIKE '%_@_%._%'),
  CONSTRAINT fk_student_dept FOREIGN KEY (dept_id) REFERENCES department(dept_id)
) ENGINE=InnoDB;

-- ---------- 3. instructor ----------
CREATE TABLE instructor (
  instructor_id INT AUTO_INCREMENT PRIMARY KEY,
  full_name     VARCHAR(100) NOT NULL,
  email         VARCHAR(100) NOT NULL UNIQUE,
  hire_date     DATE,
  dept_id       INT NOT NULL,
  CONSTRAINT fk_instructor_dept FOREIGN KEY (dept_id) REFERENCES department(dept_id)
) ENGINE=InnoDB;

-- ---------- 4. course ----------
-- instructor_id may be NULL (course not yet assigned). If an instructor is
-- deleted, the course stays and its instructor_id becomes NULL.
CREATE TABLE course (
  course_id     INT AUTO_INCREMENT PRIMARY KEY,
  course_code   VARCHAR(10) NOT NULL UNIQUE,
  title         VARCHAR(150) NOT NULL,
  credit_hours  TINYINT NOT NULL DEFAULT 3,
  dept_id       INT NOT NULL,
  instructor_id INT NULL,
  CONSTRAINT chk_course_credits CHECK (credit_hours BETWEEN 1 AND 6),
  CONSTRAINT fk_course_dept FOREIGN KEY (dept_id) REFERENCES department(dept_id),
  CONSTRAINT fk_course_instructor FOREIGN KEY (instructor_id)
    REFERENCES instructor(instructor_id) ON DELETE SET NULL
) ENGINE=InnoDB;

-- ---------- 5. semester ----------
CREATE TABLE semester (
  semester_id   INT AUTO_INCREMENT PRIMARY KEY,
  semester_name VARCHAR(30) NOT NULL UNIQUE,
  start_date    DATE NOT NULL,
  end_date      DATE NOT NULL,
  CONSTRAINT chk_semester_dates CHECK (end_date > start_date)
) ENGINE=InnoDB;

-- ---------- 6. enrollment (NEW) ----------
-- A student ENROLLS in a semester (admitted to the term), then REGISTERS
-- for courses inside that semester.
-- Student M:N Semester is resolved by this table.
-- The composite UNIQUE key allows only one enrollment per student per semester.
CREATE TABLE enrollment (
  enrollment_id   INT AUTO_INCREMENT PRIMARY KEY,
  student_id      INT NOT NULL,
  semester_id     INT NOT NULL,
  enrollment_date DATE NOT NULL,
  status          VARCHAR(10) NOT NULL DEFAULT 'Enrolled',
  CONSTRAINT chk_enrollment_status CHECK (status IN ('Enrolled','Completed','Dropped')),
  CONSTRAINT uq_enrollment UNIQUE (student_id, semester_id),
  CONSTRAINT fk_enroll_student  FOREIGN KEY (student_id)  REFERENCES student(student_id),
  CONSTRAINT fk_enroll_semester FOREIGN KEY (semester_id) REFERENCES semester(semester_id)
) ENGINE=InnoDB;

-- ---------- 7. registration (junction table for Student M:N Course) ----------
-- The composite UNIQUE key stops a student taking the same course twice
-- in the same semester.
-- (reg_date has no DEFAULT (CURRENT_DATE) so it works on old MySQL versions too;
--  every INSERT below supplies reg_date.)
CREATE TABLE registration (
  reg_id      INT AUTO_INCREMENT PRIMARY KEY,
  student_id  INT NOT NULL,
  course_id   INT NOT NULL,
  semester_id INT NOT NULL,
  reg_date    DATE NOT NULL,
  CONSTRAINT uq_registration UNIQUE (student_id, course_id, semester_id),
  CONSTRAINT fk_reg_student  FOREIGN KEY (student_id)  REFERENCES student(student_id),
  CONSTRAINT fk_reg_course   FOREIGN KEY (course_id)   REFERENCES course(course_id),
  CONSTRAINT fk_reg_semester FOREIGN KEY (semester_id) REFERENCES semester(semester_id)
) ENGINE=InnoDB;

-- ---------- 8. result (1:1 with registration) ----------
-- Only marks are stored. Grade is derived in a view (keeps the design in 3NF).
-- ON DELETE CASCADE: deleting a registration also deletes its result.
CREATE TABLE result (
  result_id INT AUTO_INCREMENT PRIMARY KEY,
  reg_id    INT NOT NULL UNIQUE,
  marks     DECIMAL(5,2) NOT NULL,
  CONSTRAINT chk_result_marks CHECK (marks BETWEEN 0 AND 100),
  CONSTRAINT fk_result_reg FOREIGN KEY (reg_id) REFERENCES registration(reg_id)
    ON DELETE CASCADE
) ENGINE=InnoDB;

-- Check the structure (take screenshots for the report)
SHOW TABLES;
DESCRIBE student;
DESCRIBE enrollment;
DESCRIBE registration;

