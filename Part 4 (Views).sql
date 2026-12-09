-- =====================================================================
-- PART 4: VIEWS  (saved queries that behave like tables)
-- =====================================================================
Use univerity_reg ;
-- View 1: results with a calculated grade (grade is derived, not stored)
CREATE VIEW v_student_results AS
SELECT st.student_id, st.full_name, c.course_code, c.title, sem.semester_name, res.marks,
       CASE WHEN res.marks >= 80 THEN 'A+'
            WHEN res.marks >= 70 THEN 'A'
            WHEN res.marks >= 60 THEN 'B'
            WHEN res.marks >= 50 THEN 'C'
            WHEN res.marks >= 40 THEN 'D'
            ELSE 'F' END AS grade
FROM result res
JOIN registration r ON res.reg_id      = r.reg_id
JOIN student st     ON r.student_id    = st.student_id
JOIN course c       ON r.course_id     = c.course_id
JOIN semester sem   ON r.semester_id   = sem.semester_id;

-- View 2: number of students registered in each course
CREATE VIEW v_course_enrollment AS
SELECT c.course_code, c.title, d.dept_name, COUNT(r.reg_id) AS total_students
FROM course c
JOIN department d ON c.dept_id = d.dept_id
LEFT JOIN registration r ON c.course_id = r.course_id
GROUP BY c.course_id, c.course_code, c.title, d.dept_name;

-- View 3: department overview
CREATE VIEW v_department_overview AS
SELECT d.dept_name,
       (SELECT COUNT(*) FROM student    s WHERE s.dept_id = d.dept_id) AS students,
       (SELECT COUNT(*) FROM instructor i WHERE i.dept_id = d.dept_id) AS instructors,
       (SELECT COUNT(*) FROM course     c WHERE c.dept_id = d.dept_id) AS courses
FROM department d;

-- Using the views
SELECT * FROM v_student_results WHERE student_id = 1 ORDER BY semester_name;
SELECT * FROM v_course_enrollment ORDER BY total_students DESC;
SELECT * FROM v_department_overview;

-- Grade distribution built on top of a view
SELECT grade, COUNT(*) AS how_many FROM v_student_results GROUP BY grade ORDER BY grade;

