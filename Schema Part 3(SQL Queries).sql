-- =====================================================================
-- PART 3: SQL QUERIES  (22 queries, each showing a different concept)
-- =====================================================================
Use university_reg ;
-- Q1  SELECT + WHERE : students admitted on or after 1 Jan 2025
SELECT student_id, full_name, admission_date
FROM student
WHERE admission_date >= '2025-01-01';

-- Q2  WHERE with LIKE and IN : CSE courses, or courses worth 2 or 4 credits
SELECT course_code, title, credit_hours
FROM course
WHERE course_code LIKE 'CSE%' OR credit_hours IN (2, 4);

-- Q3  ORDER BY : courses sorted by credit hours (high to low), then title
SELECT course_code, title, credit_hours
FROM course
ORDER BY credit_hours DESC, title ASC;

-- Q4  Aggregate functions : overall summary of marks
SELECT COUNT(*)  AS total_results,
       ROUND(AVG(marks),2) AS average_marks,
       MIN(marks) AS lowest_marks,
       MAX(marks) AS highest_marks,
       SUM(marks) AS sum_of_marks
FROM result;

-- Q5  GROUP BY : number of students in each department
--     (LEFT JOIN keeps departments that have zero students)
SELECT d.dept_name, COUNT(s.student_id) AS num_students
FROM department d
LEFT JOIN student s ON d.dept_id = s.dept_id
GROUP BY d.dept_id, d.dept_name
ORDER BY num_students DESC, d.dept_name;

-- Q6  GROUP BY + HAVING : courses with 5 or more registrations
SELECT c.course_code, c.title, COUNT(r.reg_id) AS total_registrations
FROM course c
INNER JOIN registration r ON c.course_id = r.course_id
GROUP BY c.course_id, c.course_code, c.title
HAVING COUNT(r.reg_id) >= 5
ORDER BY total_registrations DESC;

-- Q7  INNER JOIN  (Requirement 8): registered courses of one student
--     Change the student_id to try other students.
SELECT st.full_name, c.course_code, c.title, sem.semester_name
FROM registration r
INNER JOIN student  st  ON r.student_id  = st.student_id
INNER JOIN course   c   ON r.course_id   = c.course_id
INNER JOIN semester sem ON r.semester_id = sem.semester_id
WHERE r.student_id = 1
ORDER BY sem.start_date;

-- Q8  INNER JOIN  (Requirement 9): students enrolled in "Database Systems"
SELECT st.student_id, st.full_name, st.email, sem.semester_name
FROM registration r
INNER JOIN student  st  ON r.student_id  = st.student_id
INNER JOIN course   c   ON r.course_id   = c.course_id
INNER JOIN semester sem ON r.semester_id = sem.semester_id
WHERE c.title = 'Database Systems'
ORDER BY sem.start_date, st.full_name;

-- Q9  LEFT JOIN : every student with the number of courses taken
--     (a student with no registrations shows 0)
SELECT st.student_id, st.full_name, COUNT(r.reg_id) AS courses_taken
FROM student st
LEFT JOIN registration r ON st.student_id = r.student_id
GROUP BY st.student_id, st.full_name
ORDER BY courses_taken, st.full_name;

-- Q10 RIGHT JOIN : courses that nobody has registered for
SELECT c.course_code, c.title, r.reg_id
FROM registration r
RIGHT JOIN course c ON r.course_id = c.course_id
WHERE r.reg_id IS NULL;

-- Q11 Multi-table JOIN (Requirement 10): semester-wise student results
SELECT sem.semester_name, st.full_name, c.course_code, c.title, res.marks
FROM result res
JOIN registration r ON res.reg_id      = r.reg_id
JOIN student      st ON r.student_id   = st.student_id
JOIN course       c  ON r.course_id    = c.course_id
JOIN semester     sem ON r.semester_id = sem.semester_id
ORDER BY sem.start_date, st.full_name, c.course_code;

-- Q12 Multi-table JOIN : each course with its instructor and department
--     (LEFT JOIN on instructor so unassigned courses still appear)
SELECT c.course_code, c.title, d.dept_name,
       COALESCE(i.full_name, 'Not assigned') AS instructor
FROM course c
JOIN department d ON c.dept_id = d.dept_id
LEFT JOIN instructor i ON c.instructor_id = i.instructor_id
ORDER BY c.course_code;

-- Q13 Subquery : results above the overall average marks
SELECT st.full_name, c.course_code, res.marks
FROM result res
JOIN registration r ON res.reg_id    = r.reg_id
JOIN student st     ON r.student_id  = st.student_id
JOIN course c       ON r.course_id   = c.course_id
WHERE res.marks > (SELECT AVG(marks) FROM result)
ORDER BY res.marks DESC;

-- Q14 Subquery with NOT IN : instructors who teach no course
SELECT instructor_id, full_name, email
FROM instructor
WHERE instructor_id NOT IN (SELECT instructor_id
                            FROM course
                            WHERE instructor_id IS NOT NULL);

-- Q15 GROUP BY + aggregate on a join : top 5 students by average marks
SELECT st.full_name, COUNT(res.result_id) AS results_count,
       ROUND(AVG(res.marks),2) AS avg_marks
FROM student st
JOIN registration r ON st.student_id = r.student_id
JOIN result res     ON r.reg_id      = res.reg_id
GROUP BY st.student_id, st.full_name
ORDER BY avg_marks DESC
LIMIT 5;

-- Q16 Conditional aggregation : passed / failed students per course (pass = 40)
SELECT c.course_code,
       SUM(res.marks >= 40) AS passed,
       SUM(res.marks <  40) AS failed
FROM result res
JOIN registration r ON res.reg_id = r.reg_id
JOIN course c       ON r.course_id = c.course_id
GROUP BY c.course_id, c.course_code
ORDER BY failed DESC, c.course_code;

-- Q17 Total credit hours registered by each student
SELECT st.full_name, SUM(c.credit_hours) AS total_credit_hours
FROM student st
JOIN registration r ON st.student_id = r.student_id
JOIN course c       ON r.course_id   = c.course_id
GROUP BY st.student_id, st.full_name
ORDER BY total_credit_hours DESC;

-- Q18 INSERT : add a new student (temporary row used for Q19 and Q20)
INSERT INTO student (full_name, email, phone, admission_date, dept_id)
VALUES ('Test Student', 'test.student@student.uni.edu', '01999999999', '2026-09-01', 2);
SELECT * FROM student WHERE email = 'test.student@student.uni.edu';

-- Q19 UPDATE : change that student's phone number
UPDATE student
SET phone = '01888888888'
WHERE email = 'test.student@student.uni.edu';
SELECT student_id, full_name, phone FROM student WHERE email = 'test.student@student.uni.edu';

-- Q20 DELETE : remove the temporary student (always use WHERE!)
DELETE FROM student
WHERE email = 'test.student@student.uni.edu';
SELECT COUNT(*) AS students_after_delete FROM student;

-- Q21 (NEW) GROUP BY on the enrollment table : students per semester and status
SELECT sem.semester_name, e.status, COUNT(*) AS students
FROM enrollment e
JOIN semester sem ON e.semester_id = sem.semester_id
GROUP BY sem.semester_id, sem.semester_name, e.status
ORDER BY sem.start_date, e.status;

-- Q22 (NEW) Correlated subquery with NOT EXISTS :
--     students enrolled in a semester who registered for no course in it
SELECT st.full_name, sem.semester_name, e.status
FROM enrollment e
JOIN student  st  ON e.student_id  = st.student_id
JOIN semester sem ON e.semester_id = sem.semester_id
WHERE NOT EXISTS (SELECT 1
                  FROM registration r
                  WHERE r.student_id  = e.student_id
                    AND r.semester_id = e.semester_id);