-- =====================================================================
-- PART 6: TRANSACTIONS  (need InnoDB)
-- COMMIT   = make the changes permanent
-- ROLLBACK = undo everything since START TRANSACTION
-- =====================================================================

-- Confirm all tables use InnoDB
SELECT TABLE_NAME, ENGINE
FROM information_schema.TABLES
WHERE TABLE_SCHEMA = 'university_reg' AND TABLE_TYPE = 'BASE TABLE';

-- ---- Demo 1: COMMIT -------------------------------------------------
-- Student 12 (enrolled in Fall 2026, no courses yet) registers for two courses.
-- Both inserts succeed together or not at all.
START TRANSACTION;
INSERT INTO registration (student_id, course_id, semester_id, reg_date) VALUES (12, 1, 10, '2026-08-19');
INSERT INTO registration (student_id, course_id, semester_id, reg_date) VALUES (12, 8, 10, '2026-08-19');
COMMIT;
SELECT * FROM registration WHERE student_id = 12;

-- ---- Demo 2: ROLLBACK (a mistake that is undone) --------------------
SELECT COUNT(*) AS registrations_before FROM registration;
START TRANSACTION;
DELETE FROM registration WHERE semester_id = 2;      -- oops: whole semester deleted
SELECT COUNT(*) AS registrations_inside_transaction FROM registration;
ROLLBACK;                                            -- undo the mistake
SELECT COUNT(*) AS registrations_after_rollback FROM registration;
SELECT COUNT(*) AS results_still_present FROM result;

-- ---- Demo 3: SAVEPOINT (undo only part of a transaction) ------------
START TRANSACTION;
UPDATE result SET marks = marks + 2 WHERE result_id = 1;
SAVEPOINT after_first_update;
UPDATE result SET marks = 0 WHERE result_id = 2;      -- wrong change
ROLLBACK TO SAVEPOINT after_first_update;             -- undo only the wrong change
COMMIT;
SELECT result_id, marks FROM result WHERE result_id IN (1, 2);

SET SQL_SAFE_UPDATES = 1;
-- End of script
