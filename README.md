 
<div align="center">

# 🎓 UNIVERSITY COURSE REGISTRATION SYSTEM

### ✨ DBMS PROJECT — MYSQL 8.0 ✨

<img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=22&pause=1000&color=00D9FF&center=true&vCenter=true&width=650&lines=Welcome+to+Our+DBMS+Project!;Smart+Academic+Database+Management;Manage+Students%2C+Courses+%26+Results;Built+with+MySQL+8.0" alt="Typing Animation" />

<br>

![MySQL](https://img.shields.io/badge/MySQL-8.0-00758F?style=for-the-badge&logo=mysql&logoColor=white)
![SQL](https://img.shields.io/badge/Language-SQL-4479A1?style=for-the-badge&logo=database&logoColor=white)
![InnoDB](https://img.shields.io/badge/Engine-InnoDB-blue?style=for-the-badge)
![Status](https://img.shields.io/badge/Project-Academic-success?style=for-the-badge)

**University of Development Alternative (UODA)**  
Department of Computer Science and Engineering

---

</div>

## 📌 01. Project Overview

The **University Course Registration System** is an academic Database Management System (DBMS) project developed using **MySQL 8.0**.

This system is designed to efficiently manage university academic information, including students, departments, instructors, courses, semesters, course registrations, and examination results.

It provides an organized database structure that helps manage course registration, prevent duplicate entries, calculate student grades and GPA, and generate academic reports using SQL queries.

> 💡 **Our Goal:** To make university academic data management more organized, accurate, and efficient through relational database technology.

## 🎯 02. Project Objectives

- Design and develop a relational university database.
- Store and manage student information.
- Maintain department and instructor information.
- Manage courses and semester information.
- Handle student course registrations.
- Store examination marks and generate results.
- Calculate letter grades and student GPA.
- Generate useful academic reports using SQL.
- Maintain data consistency and referential integrity.
- Apply database normalization up to Third Normal Form (3NF).

## 🛠️ 03. Technologies Used

| Technology | Purpose |
|---|---|
| MySQL 8.0 | Database Management |
| SQL | Database Query Language |
| InnoDB | Storage Engine |
| MySQL Workbench | Database Development Platform |

## 🗂️ 04. Database Tables

Our database implementation contains **8 main tables**:

| No. | Table Name | Description |
|:---:|---|---|
| 01 | `Department` | Stores department information. |
| 02 | `Student` | Stores student information. |
| 03 | `Instructor` | Stores instructor information. |
| 04 | `Course` | Stores course details and credit hours. |
| 05 | `Semester` | Stores semester information. |
| 06 | `Enrollment` | Manages student semester enrollment. |
| 07 | `Registration` | Stores student course registration records. |
| 08 | `Result` | Stores student examination marks. |

## ✨ 05. Main Features

<details>
<summary><b>👨‍🎓 Student & Academic Management</b></summary>

- Student information management
- Department management
- Instructor management
- Course and credit hour management
- Semester management
- Student semester enrollment

</details>

<details>
<summary><b>📝 Course Registration Management</b></summary>

- Course registration and course drop
- Duplicate registration prevention
- Registration history tracking
- Course drop history tracking

</details>

<details>
<summary><b>📊 Result & Academic Reports</b></summary>

- Examination result management
- Automatic letter grade calculation
- Student GPA calculation
- Student transcript generation
- Popular course analysis
- Pass and fail summary
- Semester-wise academic reports

</details>

<details>
<summary><b>🔍 Database Analysis</b></summary>

- Unregistered course detection
- Instructor without assigned courses detection
- Registration and course drop history tracking

</details>

## 📊 06. SQL Concepts Used

This project demonstrates important DBMS and SQL concepts:

| Category | SQL Concepts |
|---|---|
| Database Operations | `CREATE DATABASE`, `CREATE TABLE`, `INSERT`, `SELECT`, `UPDATE`, `DELETE` |
| Constraints | `PRIMARY KEY`, `FOREIGN KEY`, `UNIQUE`, `CHECK` |
| Joins | `INNER JOIN`, `LEFT JOIN`, `RIGHT JOIN` |
| Aggregate Functions | `COUNT()`, `SUM()`, `AVG()`, `ROUND()` |
| Grouping & Sorting | `GROUP BY`, `HAVING`, `ORDER BY` |
| Subqueries | `NOT IN`, `NOT EXISTS` |
| Advanced SQL | Views, Triggers, Stored Procedures |
| Transactions | `START TRANSACTION`, `COMMIT`, `ROLLBACK` |
| Locking | `SELECT ... FOR UPDATE` |
| Normalization | 1NF, 2NF, 3NF |

## 🧩 07. Database Design & Relationships

The database follows relational database design principles to maintain data consistency and reduce redundancy.

**Database Relationships:**

| Relationship | Type |
|---|---|
| Department – Student | 1:N |
| Department – Instructor | 1:N |
| Department – Course | 1:N |
| Instructor – Course | 1:N |
| Student – Course | M:N |
| Semester – Registration | 1:N |
| Registration – Result | 1:1 |

**Important Design Decisions:**

- The Student–Course many-to-many relationship is managed through the `Registration` junction table.
- The `Enrollment` table manages student semester enrollment.
- Unique constraints help prevent duplicate enrollment and registration records.
- The database is normalized up to Third Normal Form (3NF).

## 👁️ 08. Database Views

The project includes the following database views:

| View Name | Description |
|---|---|
| `v_student_results` | Displays student results and calculated letter grades. |
| `v_course_enrollment` | Shows course enrollment information. |
| `v_department_overview` | Displays department-wise student, instructor, and course information. |
| `v_student_gpa` | Calculates credit-weighted student GPA. |
| `v_registration_details` | Displays registration details. |
| `v_semester_summary` | Generates semester summary information. |

## ⚡ 09. Triggers & Stored Procedure

**🔹 Triggers**

| Trigger Name | Function |
|---|---|
| `trg_registration_after_insert` | Automatically records registration events. |
| `trg_registration_after_delete` | Automatically records course drop events. |

**🔹 Stored Procedure**

`sp_get_student_transcript`

Generates a chronological academic transcript for a particular student.

## 🔐 10. Transaction Management

The project uses database transactions to maintain data consistency during course registration and course drop operations.

| SQL Command | Purpose |
|---|---|
| `START TRANSACTION` | Starts a transaction. |
| `FOR UPDATE` | Locks selected rows during transaction processing. |
| `COMMIT` | Saves transaction changes permanently. |
| `ROLLBACK` | Cancels transaction changes when an error occurs. |

These operations help maintain database reliability and prevent inconsistent updates.

## 🚀 11. How to Run the Project

Follow these steps to run the database project:

1. Install **MySQL 8.0** on your computer.
2. Open **MySQL Workbench**.
3. Connect to your MySQL Server.
4. Open the project SQL files.
5. Execute the database schema SQL script.
6. Execute the additional database objects SQL script, if provided.
7. Insert or execute the sample data SQL script, if provided.
8. Run the SQL queries to view and manage the database information.

## 🎓 12. Project Information

| Information | Details |
|---|---|
| Project Name | University Course Registration System |
| Project Type | Database Management System (DBMS) Project |
| Course Title | Database And Management System |
| Course Code | CSE-205 |
| Department | Computer Science and Engineering (CSE) |
| University | University of Development Alternative (UODA) |
| Batch | 66 |
| Semester | 6 |
| Database | MySQL 8.0 |
| Project Group | Group 1 |

## 👥 13. Project Team Members

<div align="center">

| Team Member | Student ID |
|---|:---:|
| 👩‍💻 Nishat Jahan Dina | 251013 |
| 👩‍💻 Ayesha Akter Jame | 251109 |
| 👩‍💻 Ronita Sarkar | 251012 |

### 🧑‍🏫 Submitted To

**Md. Al-Amin**  
Junior Lecturer  
Department of Computer Science and Engineering  
University of Development Alternative (UODA)

</div>

## 🏁 14. Conclusion

The **University Course Registration System** provides practical experience in relational database design, SQL queries, database normalization, relationships, transactions, views, triggers, and stored procedures.

It helps organize university academic information efficiently, reduces duplicate data, and maintains accurate student registration and result records.

Through this project, we gained practical knowledge of database development and learned how SQL concepts can be applied to solve real-world academic management problems.

---

<div align="center">

### 💙 THANK YOU FOR VISITING OUR PROJECT! 🎓

<img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=20&pause=1000&color=55DFFF&center=true&vCenter=true&width=500&lines=University+Course+Registration+System;Designed+with+SQL+%26+MySQL+8.0;Learning+Today%2C+Building+Tomorrow!" alt="Footer Animation" />

**University of Development Alternative (UODA)**  
*Department of Computer Science and Engineering*

</div>
