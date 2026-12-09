
-- PART 5: INDEX
-- In our University Registration System, an index helps find records faster.
-- We add an index to columns that are searched frequently.
-- Primary and foreign keys already have indexes.
-- Indexes are especially useful when our tables contain many records.
Use university_reg ;
-- Before creating the index: look at the "key" column of EXPLAIN (NULL = no index used)
EXPLAIN SELECT * FROM student WHERE full_name = 'Rahim Uddin';

CREATE INDEX idx_student_name ON student(full_name);

-- After creating the index: "possible_keys" / "key" now show idx_student_name
EXPLAIN SELECT * FROM student WHERE full_name = 'Rahim Uddin';

-- List the indexes on student
SHOW INDEX FROM student;
