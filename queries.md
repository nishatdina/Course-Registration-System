# SQL Queries & DBMS Viva Reference (`university_reg`)

This document lists the core SQL queries, views, triggers, stored procedures, and transaction controls used by the **University Course Registration System** so you can explain every DBMS concept clearly during your viva.

---

## 1. Schema & Normalization (3NF)
- **8 base tables** in `schema.sql`: `department`, `student`, `instructor`, `course`, `semester`, `enrollment`, `registration`, `result`.
- **M:N Resolution**:
  - `student` M:N `semester` &rarr; resolved by `enrollment` (`UNIQUE(student_id, semester_id)`).
  - `student` M:N `course` (per semester) &rarr; resolved by `registration` (`UNIQUE(student_id, course_id, semester_id)`).
- **1:1 Relationship & 3NF**:
  - `result` stores only `marks` (`DECIMAL(5,2)` with `CHECK (marks BETWEEN 0 AND 100)`), linked 1:1 to `registration(reg_id)` via `UNIQUE` + `ON DELETE CASCADE`.
  - Letter grades (`A+` to `F`) are **not stored** in `result` (which would create a transitive dependency and violate 3NF); instead, they are derived dynamically in `v_student_results` and `v_student_gpa`.
- **Referential Integrity**:
  - `course.instructor_id` uses `ON DELETE SET NULL` so deleting an instructor keeps the course intact.
  - `result.reg_id` uses `ON DELETE CASCADE` so deleting a registration automatically cleans up its result.

---

## 2. Transactions & Concurrency Control (`START TRANSACTION` / `FOR UPDATE` / `COMMIT` / `ROLLBACK`)

### A. Transactional Course Registration (`POST /api/student/register`)
Prevents race conditions (such as concurrent requests exceeding the semester credit limit or creating duplicate registrations) using InnoDB row-level locks (`SELECT ... FOR UPDATE`):

```sql
START TRANSACTION;

-- 1. Lock student row & verify Active status
SELECT student_id, full_name, status FROM student WHERE student_id = %s FOR UPDATE;

-- 2. Lock course row
SELECT course_id, course_code, title, credit_hours FROM course WHERE course_id = %s FOR UPDATE;

-- 3. Verify semester is still open (end_date >= CURDATE())
SELECT semester_id, semester_name, start_date, end_date FROM semester WHERE semester_id = %s;

-- 4. Lock enrollment row; auto-create if absent (reject if Dropped/Completed)
SELECT enrollment_id, status FROM enrollment WHERE student_id = %s AND semester_id = %s FOR UPDATE;

-- 5. Lock existing registrations in this semester to prevent duplicate or credit-limit races
SELECT r.reg_id, r.course_id, c.credit_hours
FROM registration r
JOIN course c ON r.course_id = c.course_id
WHERE r.student_id = %s AND r.semester_id = %s
FOR UPDATE;

-- 6. Insert registration (also fires trg_registration_after_insert)
INSERT INTO registration (student_id, course_id, semester_id, reg_date)
VALUES (%s, %s, %s, CURDATE());

COMMIT; -- or ROLLBACK on any validation failure or constraint violation
```

### B. Transactional Course Drop (`DELETE /api/student/registrations/<reg_id>`)
```sql
START TRANSACTION;

SELECT r.reg_id, r.student_id, sem.end_date, res.result_id
FROM registration r
JOIN semester sem ON r.semester_id = sem.semester_id
LEFT JOIN result res ON r.reg_id = res.reg_id
WHERE r.reg_id = %s
FOR UPDATE;

-- Only allowed if student owns the row, term hasn't ended, and result_id IS NULL
DELETE FROM registration WHERE reg_id = %s;

COMMIT;
```

---

## 3. JOINs Used Across the Application

### Multi-Table `INNER JOIN` + `LEFT JOIN` (Course Catalog)
Used in `GET /api/student/courses`. `LEFT JOIN` ensures courses without an assigned instructor (e.g., `ARC101`) still appear, while a derived subquery computes per-semester enrollment counts:

```sql
SELECT c.course_id, c.course_code, c.title, c.credit_hours,
       d.dept_name, d.building,
       COALESCE(i.full_name, 'Not assigned') AS instructor_name,
       COALESCE(sem_reg.semester_enrolled, 0) AS semester_enrolled_count,
       CASE WHEN my_reg.reg_id IS NOT NULL THEN 1 ELSE 0 END AS is_registered_by_me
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
ORDER BY c.course_code ASC;
```

### `RIGHT JOIN` Gap Detection (Unregistered Courses)
Used in `GET /api/admin/reports` (mirrors Q10 in `schema.sql`):

```sql
SELECT c.course_id, c.course_code, c.title, d.dept_name
FROM registration r
RIGHT JOIN course c ON r.course_id = c.course_id
JOIN department d ON c.dept_id = d.dept_id
WHERE r.reg_id IS NULL;
```

---

## 4. `GROUP BY`, `HAVING`, and Aggregate Functions

### Popular Courses (`GROUP BY` + `HAVING`)
```sql
SELECT c.course_code, c.title, d.dept_name, COUNT(r.reg_id) AS total_registrations
FROM course c
JOIN department d ON c.dept_id = d.dept_id
INNER JOIN registration r ON c.course_id = r.course_id
GROUP BY c.course_id, c.course_code, c.title, d.dept_name
HAVING COUNT(r.reg_id) >= %s
ORDER BY total_registrations DESC, c.course_code ASC;
```

### Conditional Aggregation (Pass / Fail Summary per Course)
```sql
SELECT c.course_code, c.title,
       SUM(CASE WHEN res.marks >= 40 THEN 1 ELSE 0 END) AS passed,
       SUM(CASE WHEN res.marks <  40 THEN 1 ELSE 0 END) AS failed,
       ROUND(AVG(res.marks), 2) AS avg_marks
FROM result res
JOIN registration r ON res.reg_id = r.reg_id
JOIN course c       ON r.course_id = c.course_id
GROUP BY c.course_id, c.course_code, c.title
ORDER BY failed DESC, c.course_code ASC;
```

---

## 5. Subqueries (`NOT IN`, `NOT EXISTS`, Scalar Subqueries)

### Instructors Teaching No Course (`NOT IN`)
```sql
SELECT i.instructor_id, i.full_name, i.email, d.dept_name
FROM instructor i
JOIN department d ON i.dept_id = d.dept_id
WHERE i.instructor_id NOT IN (
    SELECT instructor_id FROM course WHERE instructor_id IS NOT NULL
);
```

### Enrolled Students With Zero Registrations (`NOT EXISTS`)
```sql
SELECT st.student_id, st.full_name, st.email, sem.semester_name, e.status
FROM enrollment e
JOIN student st   ON e.student_id  = st.student_id
JOIN semester sem ON e.semester_id = sem.semester_id
WHERE NOT EXISTS (
    SELECT 1 FROM registration r
    WHERE r.student_id = e.student_id AND r.semester_id = e.semester_id
);
```

---

## 6. Views, Triggers & Stored Procedure

### Existing Views (`schema.sql`)
- `v_student_results`: Joins `result`, `registration`, `student`, `course`, `semester` and derives letter grade (`A+` to `F`) via `CASE`.
- `v_course_enrollment`: Course enrollment totals using `LEFT JOIN`.
- `v_department_overview`: Correlated subqueries counting students, instructors, and courses per department.

### Additive DBMS Objects (`extra_db_objects.sql`)
- `v_student_gpa`: Computes credit-weighted GPA on a 4.00 scale per student.
- `v_registration_details` & `v_semester_summary`: Reporting views.
- `registration_audit` + Triggers `trg_registration_after_insert` and `trg_registration_after_delete`: Automatically log `REGISTER` and `DROP` events whenever rows are inserted into or deleted from `registration`.
- `sp_get_student_transcript(IN p_student_id INT)`: Stored procedure invoked with `CALL sp_get_student_transcript(%s)` to generate a chronological student transcript.
