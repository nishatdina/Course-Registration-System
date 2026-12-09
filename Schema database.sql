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
