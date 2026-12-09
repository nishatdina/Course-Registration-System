
-- PART 2: SAMPLE DATA  (insert parents first, then children)
-- Deliberate "gaps" are included so LEFT / RIGHT JOIN have something to show:
--   * Student 12 (Sumaiya Khan) has no registrations
--     (she is enrolled in Fall 2026 but has not chosen courses yet)
--   * Course ARC101 has no registrations and no instructor
--   * Instructor 11 (Ar. Mizanur Rahman) teaches no course
--   * Fall 2026 registrations have no result yet (semester in progress)
--   * Student 4 enrolled in Fall 2024 and dropped (no registrations that term)

Use university_reg ;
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
  (1, 1, 1, '2023-08-23'),
  (1, 8, 1, '2023-08-23'),
  (1, 3, 2, '2024-01-18'),
  (1, 6, 2, '2024-01-18'),
  (1, 2, 4, '2024-08-21'),
  (1, 10, 5, '2025-01-17'),
  (1, 5, 8, '2026-01-15'),
  (1, 10, 10, '2026-08-19'),
  (2, 1, 1, '2023-08-23'),
  (2, 8, 1, '2023-08-23'),
  (2, 3, 2, '2024-01-18'),
  (2, 2, 4, '2024-08-21'),
  (2, 6, 5, '2025-01-17'),
  (2, 5, 8, '2026-01-15'),
  (2, 10, 10, '2026-08-19'),
  (3, 1, 2, '2024-01-18'),
  (3, 8, 2, '2024-01-18'),
  (3, 3, 4, '2024-08-21'),
  (3, 2, 5, '2025-01-17'),
  (3, 7, 8, '2026-01-15'),
  (3, 6, 10, '2026-08-19'),
  (4, 4, 1, '2023-08-23'),
  (4, 8, 1, '2023-08-23'),
  (4, 7, 2, '2024-01-18'),
  (4, 6, 2, '2024-01-18'),
  (5, 5, 2, '2024-01-18'),
  (5, 10, 2, '2024-01-18'),
  (5, 6, 4, '2024-08-21'),
  (5, 8, 5, '2025-01-17'),
  (5, 3, 10, '2026-08-19'),
  (6, 6, 2, '2024-01-18'),
  (6, 10, 4, '2024-08-21'),
  (6, 5, 5, '2025-01-17'),
  (7, 7, 4, '2024-08-21'),
  (7, 8, 4, '2024-08-21'),
  (7, 6, 5, '2025-01-17'),
  (7, 10, 7, '2025-08-20'),
  (7, 2, 8, '2026-01-15'),
  (8, 8, 4, '2024-08-21'),
  (8, 1, 4, '2024-08-21'),
  (8, 3, 5, '2025-01-17'),
  (8, 7, 5, '2025-01-17'),
  (8, 10, 8, '2026-01-15'),
  (8, 2, 10, '2026-08-19'),
  (9, 9, 5, '2025-01-17'),
  (9, 8, 5, '2025-01-17'),
  (9, 6, 7, '2025-08-20'),
  (9, 7, 7, '2025-08-20'),
  (9, 2, 8, '2026-01-15'),
  (10, 10, 5, '2025-01-17'),
  (10, 5, 5, '2025-01-17'),
  (10, 8, 7, '2025-08-20'),
  (10, 6, 8, '2026-01-15'),
  (10, 1, 8, '2026-01-15'),
  (10, 2, 10, '2026-08-19'),
  (11, 11, 7, '2025-08-20'),
  (11, 6, 7, '2025-08-20'),
  (11, 10, 8, '2026-01-15'),
  (11, 8, 8, '2026-01-15'),
  (11, 6, 10, '2026-08-19'),
  (11, 11, 10, '2026-08-19'),
  (6, 6, 10, '2026-08-19');

-- Part 1: INSERT ... SELECT builds one enrollment row for every student/semester
-- pair that already has registrations (date = semester start date).
-- Fall 2026 (semester 10) is still running, so its status is 'Enrolled';
-- all earlier semesters are 'Completed'.
INSERT INTO enrollment (student_id, semester_id, enrollment_date, status)
SELECT r.student_id, r.semester_id, sem.start_date,
       CASE WHEN r.semester_id = 10 THEN 'Enrolled' ELSE 'Completed' END
FROM registration r
JOIN semester sem ON r.semester_id = sem.semester_id
GROUP BY r.student_id, r.semester_id, sem.start_date;

-- Part 2: two enrollments with no registrations (for the "gap" demonstrations)
INSERT INTO enrollment (student_id, semester_id, enrollment_date, status) VALUES
  (4, 4, '2024-08-18', 'Dropped'),
  (12, 10, '2026-08-16', 'Enrolled');

INSERT INTO result (reg_id, marks) VALUES
  (1, 69.29),
  (2, 83.5),
  (3, 74.27),
  (4, 72.35),
  (5, 88.61),
  (6, 59.03),
  (7, 95.81),
  (9, 73.39),
  (10, 52.84),
  (11, 84.16),
  (12, 59.19),
  (13, 39.19),
  (14, 81.5),
  (16, 57.95),
  (17, 95.18),
  (18, 63.78),
  (19, 94.71),
  (20, 48.3),
  (22, 62.6),
  (23, 78.7),
  (24, 61.57),
  (25, 64.42),
  (26, 29.2),
  (27, 77.68),
  (28, 89.5),
  (29, 62.94),
  (31, 80.94),
  (32, 74.1),
  (33, 82.26),
  (34, 96.77),
  (35, 74.35),
  (36, 65.86),
  (37, 71.41),
  (38, 82.91),
  (39, 39.48),
  (40, 96.2),
  (41, 62.86),
  (42, 52.65),
  (43, 94.44),
  (45, 58.06),
  (46, 81.39),
  (47, 55.17),
  (48, 72.59),
  (49, 83.48),
  (50, 94.68),
  (51, 65.59),
  (52, 32.89),
  (53, 87.52),
  (54, 73.38),
  (56, 53.31),
  (57, 64.64),
  (58, 59.72),
  (59, 85.12);


-- Check row counts
SELECT 'department' AS tbl, COUNT(*) AS total_rows FROM department
UNION ALL SELECT 'instructor',   COUNT(*) FROM instructor
UNION ALL SELECT 'student',      COUNT(*) FROM student
UNION ALL SELECT 'course',       COUNT(*) FROM course
UNION ALL SELECT 'semester',     COUNT(*) FROM semester
UNION ALL SELECT 'enrollment',   COUNT(*) FROM enrollment
UNION ALL SELECT 'registration', COUNT(*) FROM registration
UNION ALL SELECT 'result',       COUNT(*) FROM result;
