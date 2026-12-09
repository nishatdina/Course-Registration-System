-- =====================================================================
-- PART 5: INDEX
-- An index works like the index of a book: MySQL jumps straight to the rows
-- instead of reading the whole table. Primary and foreign key columns are
-- already indexed automatically, so we index a column we search by often.
-- NOTE: with only a handful of rows MySQL may still choose a full scan;
-- the benefit shows clearly on large tables.
-- =====================================================================
Use university_reg ;
-- Before creating the index: look at the "key" column of EXPLAIN (NULL = no index used)
EXPLAIN SELECT * FROM student WHERE full_name = 'Rahim Uddin';

CREATE INDEX idx_student_name ON student(full_name);

-- After creating the index: "possible_keys" / "key" now show idx_student_name
EXPLAIN SELECT * FROM student WHERE full_name = 'Rahim Uddin';

-- List the indexes on student
SHOW INDEX FROM student;
