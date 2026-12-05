"""
Dual-backend Database Layer (SQLite built-in by default, or MySQL 8.0 via .env).
Uses raw parameterized SQL (no ORM) with explicit ACID transactions and friendly error mapping.
"""

import os
import re
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime
from decimal import Decimal

import mysql.connector
from dotenv import load_dotenv
from mysql.connector import Error as MySQLError
from mysql.connector import pooling

from db.sqlite_init import ensure_sqlite_initialized

load_dotenv()

_pool = None
_sqlite_ready_path = None


class DatabaseError(Exception):
    """Application-level database error with user-friendly message and HTTP status."""

    def __init__(self, message: str, status_code: int = 400, db_code: int | str | None = None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.db_code = db_code


def get_db_type() -> str:
    """Return active database engine ('sqlite' or 'mysql')."""
    load_dotenv(override=False)
    return os.getenv("DB_TYPE", "sqlite").strip().lower()


def _get_sqlite_path() -> str:
    raw = os.getenv("SQLITE_PATH", "university_reg.db")
    if os.path.isabs(raw):
        return raw
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    return os.path.join(base_dir, raw)


def _ensure_sqlite():
    global _sqlite_ready_path
    path = _get_sqlite_path()
    if _sqlite_ready_path != path or not os.path.exists(path):
        ensure_sqlite_initialized(path)
        _sqlite_ready_path = path
    return path


def _get_pool() -> pooling.MySQLConnectionPool:
    """Lazily initialize the MySQL connection pool from environment variables."""
    global _pool
    if _pool is None:
        load_dotenv(override=True)
        _pool = pooling.MySQLConnectionPool(
            pool_name="university_reg_pool",
            pool_size=int(os.getenv("DB_POOL_SIZE", "8")),
            pool_reset_session=True,
            host=os.getenv("DB_HOST", "127.0.0.1"),
            port=int(os.getenv("DB_PORT", "3306")),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD", ""),
            database=os.getenv("DB_NAME", "university_reg"),
            charset="utf8mb4",
            collation="utf8mb4_unicode_ci",
            autocommit=False,
        )
    return _pool


def reset_pool() -> None:
    """Reset the connection pool and SQLite init cache."""
    global _pool, _sqlite_ready_path
    _pool = None
    _sqlite_ready_path = None


def _adapt_sql_for_sqlite(sql: str) -> str:
    """Adapt MySQL parameterized SQL placeholders and row-lock clause to SQLite."""
    adapted = re.sub(r"\s+FOR\s+UPDATE\b", "", sql, flags=re.IGNORECASE)
    adapted = adapted.replace("%s", "?")
    return adapted


class SQLiteDictCursor:
    """Cursor adapter giving sqlite3 dict rows and `%s` placeholder compatibility."""

    def __init__(self, raw_cursor: sqlite3.Cursor):
        self._cur = raw_cursor
        self.lastrowid = None
        self.rowcount = 0

    def execute(self, sql: str, params=()):
        adapted = _adapt_sql_for_sqlite(sql)
        self._cur.execute(adapted, tuple(params or ()))
        self.lastrowid = self._cur.lastrowid
        self.rowcount = self._cur.rowcount
        return self

    def fetchone(self):
        row = self._cur.fetchone()
        return dict(row) if row is not None else None

    def fetchall(self):
        return [dict(r) for r in self._cur.fetchall()]

    def close(self):
        self._cur.close()


def translate_sqlite_error(exc: sqlite3.Error) -> DatabaseError:
    msg = str(exc)
    lower = msg.lower()
    if "unique constraint failed" in lower:
        if "registration.student_id" in lower or "uq_registration" in lower:
            return DatabaseError("You are already registered for this course in the selected semester.", 409, "UNIQUE")
        if "enrollment.student_id" in lower or "uq_enrollment" in lower:
            return DatabaseError("Student is already enrolled in this semester.", 409, "UNIQUE")
        if "email" in lower:
            return DatabaseError("That email address is already in use.", 409, "UNIQUE")
        if "course_code" in lower:
            return DatabaseError("That course code already exists.", 409, "UNIQUE")
        if "dept_name" in lower:
            return DatabaseError("That department name already exists.", 409, "UNIQUE")
        if "semester_name" in lower:
            return DatabaseError("That semester name already exists.", 409, "UNIQUE")
        return DatabaseError("Duplicate record violates a UNIQUE constraint.", 409, "UNIQUE")
    if "foreign key constraint failed" in lower:
        return DatabaseError(
            "Operation violates a FOREIGN KEY constraint (referenced or dependent records exist).",
            409,
            "FK",
        )
    if "check constraint failed" in lower:
        if "chk_student_email" in lower:
            return DatabaseError("Invalid email format (must match name@domain.tld).", 400, "CHECK")
        if "chk_student_status" in lower:
            return DatabaseError("Student status must be Active, Graduated, or Suspended.", 400, "CHECK")
        if "chk_course_credits" in lower:
            return DatabaseError("Credit hours must be between 1 and 6.", 400, "CHECK")
        if "chk_semester_dates" in lower:
            return DatabaseError("Semester end date must be after start date.", 400, "CHECK")
        if "chk_enrollment_status" in lower:
            return DatabaseError("Enrollment status must be Enrolled, Completed, or Dropped.", 400, "CHECK")
        if "chk_result_marks" in lower:
            return DatabaseError("Marks must be between 0 and 100.", 400, "CHECK")
        return DatabaseError("Value violates a table CHECK constraint.", 400, "CHECK")
    return DatabaseError(f"SQLite error: {msg}", 500, "SQLITE")


def translate_mysql_error(exc: MySQLError) -> DatabaseError:
    """Map MySQL constraint/engine error codes to clear, user-friendly messages."""
    code = exc.errno
    msg = exc.msg or str(exc)
    lower_msg = msg.lower()

    if code == 1062:
        if "uq_registration" in lower_msg:
            return DatabaseError("You are already registered for this course in the selected semester.", 409, code)
        if "uq_enrollment" in lower_msg:
            return DatabaseError("Student is already enrolled in this semester.", 409, code)
        if "email" in lower_msg:
            return DatabaseError("That email address is already in use.", 409, code)
        if "course_code" in lower_msg:
            return DatabaseError("That course code already exists.", 409, code)
        if "dept_name" in lower_msg:
            return DatabaseError("That department name already exists.", 409, code)
        if "semester_name" in lower_msg:
            return DatabaseError("That semester name already exists.", 409, code)
        return DatabaseError("Duplicate record violates a UNIQUE constraint.", 409, code)

    if code == 1451:
        return DatabaseError(
            "Cannot delete this record because other records depend on it (FOREIGN KEY constraint).",
            409,
            code,
        )

    if code == 1452:
        return DatabaseError(
            "Referenced parent record does not exist (FOREIGN KEY constraint failed).",
            400,
            code,
        )

    if code == 3819:
        if "chk_student_email" in lower_msg:
            return DatabaseError("Invalid email format (must match name@domain.tld).", 400, code)
        if "chk_student_status" in lower_msg:
            return DatabaseError("Student status must be Active, Graduated, or Suspended.", 400, code)
        if "chk_course_credits" in lower_msg:
            return DatabaseError("Credit hours must be between 1 and 6.", 400, code)
        if "chk_semester_dates" in lower_msg:
            return DatabaseError("Semester end date must be after start date.", 400, code)
        if "chk_enrollment_status" in lower_msg:
            return DatabaseError("Enrollment status must be Enrolled, Completed, or Dropped.", 400, code)
        if "chk_result_marks" in lower_msg:
            return DatabaseError("Marks must be between 0 and 100.", 400, code)
        return DatabaseError("Value violates a table CHECK constraint.", 400, code)

    if code == 1205:
        return DatabaseError("Database lock wait timeout; please retry your request.", 503, code)

    if code == 1213:
        return DatabaseError("Concurrent transaction deadlock detected; please retry.", 503, code)

    return DatabaseError(f"Database error: {msg}", 500, code)


def serialize_row(row: dict | None) -> dict | None:
    """Convert Decimal and date/datetime objects to JSON-safe primitives."""
    if row is None:
        return None
    clean = {}
    for key, val in row.items():
        if isinstance(val, Decimal):
            clean[key] = float(val)
        elif isinstance(val, (date, datetime)):
            clean[key] = val.isoformat()
        else:
            clean[key] = val
    return clean


def serialize_rows(rows: list[dict]) -> list[dict]:
    """Serialize a list of dictionary rows for JSON responses."""
    return [serialize_row(r) for r in rows]


def get_connection():
    """Return a database connection for the configured engine."""
    if get_db_type() == "sqlite":
        path = _ensure_sqlite()
        conn = sqlite3.connect(path, timeout=15.0, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    try:
        conn = _get_pool().get_connection()
        conn.autocommit = False
        return conn
    except MySQLError as exc:
        raise DatabaseError(
            f"Unable to connect to MySQL database: {exc.msg}",
            status_code=503,
            db_code=exc.errno,
        ) from exc


@contextmanager
def transaction():
    """
    Explicit ACID transaction context manager.
    On MySQL: START TRANSACTION + SELECT ... FOR UPDATE + COMMIT/ROLLBACK.
    On SQLite: BEGIN IMMEDIATE (write lock) + COMMIT/ROLLBACK.
    """
    db_type = get_db_type()
    conn = get_connection()
    if db_type == "sqlite":
        cursor = SQLiteDictCursor(conn.cursor())
        try:
            conn.execute("BEGIN IMMEDIATE;")
            yield conn, cursor
            conn.execute("COMMIT;")
        except DatabaseError:
            conn.execute("ROLLBACK;")
            raise
        except sqlite3.Error as exc:
            conn.execute("ROLLBACK;")
            raise translate_sqlite_error(exc) from exc
        except Exception:
            conn.execute("ROLLBACK;")
            raise
        finally:
            cursor.close()
            conn.close()
    else:
        cursor = conn.cursor(dictionary=True)
        try:
            conn.start_transaction()
            yield conn, cursor
            conn.commit()
        except DatabaseError:
            conn.rollback()
            raise
        except MySQLError as exc:
            conn.rollback()
            raise translate_mysql_error(exc) from exc
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()


def query_all(sql: str, params: tuple | list | None = None) -> list[dict]:
    """Run a parameterized SELECT query and return all rows as JSON-ready dicts."""
    db_type = get_db_type()
    conn = get_connection()
    if db_type == "sqlite":
        cursor = SQLiteDictCursor(conn.cursor())
        try:
            cursor.execute(sql, params or ())
            return serialize_rows(cursor.fetchall())
        except sqlite3.Error as exc:
            raise translate_sqlite_error(exc) from exc
        finally:
            cursor.close()
            conn.close()
    else:
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(sql, params or ())
            return serialize_rows(cursor.fetchall())
        except MySQLError as exc:
            raise translate_mysql_error(exc) from exc
        finally:
            cursor.close()
            conn.close()


def query_one(sql: str, params: tuple | list | None = None) -> dict | None:
    """Run a parameterized SELECT query and return the first row or None."""
    db_type = get_db_type()
    conn = get_connection()
    if db_type == "sqlite":
        cursor = SQLiteDictCursor(conn.cursor())
        try:
            cursor.execute(sql, params or ())
            return serialize_row(cursor.fetchone())
        except sqlite3.Error as exc:
            raise translate_sqlite_error(exc) from exc
        finally:
            cursor.close()
            conn.close()
    else:
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(sql, params or ())
            return serialize_row(cursor.fetchone())
        except MySQLError as exc:
            raise translate_mysql_error(exc) from exc
        finally:
            cursor.close()
            conn.close()


def execute_write(sql: str, params: tuple | list | None = None) -> dict:
    """Run a single parameterized INSERT/UPDATE/DELETE inside an explicit transaction."""
    with transaction() as (_, cursor):
        cursor.execute(sql, params or ())
        return {"lastrowid": cursor.lastrowid, "rowcount": cursor.rowcount}


def call_procedure(proc_name: str, args: tuple | list = ()) -> list[dict]:
    """Invoke a stored procedure on MySQL or run its equivalent query on SQLite."""
    if get_db_type() == "sqlite":
        if proc_name == "sp_get_student_transcript":
            student_id = args[0]
            return query_all(
                "SELECT sem.semester_id, sem.semester_name, sem.start_date, "
                "       c.course_code, c.title, c.credit_hours, "
                "       COALESCE(i.full_name, 'Not assigned') AS instructor_name, "
                "       res.marks, "
                "       CASE WHEN res.marks IS NULL THEN 'In Progress' "
                "            WHEN res.marks >= 80 THEN 'A+' "
                "            WHEN res.marks >= 70 THEN 'A' "
                "            WHEN res.marks >= 60 THEN 'B' "
                "            WHEN res.marks >= 50 THEN 'C' "
                "            WHEN res.marks >= 40 THEN 'D' "
                "            ELSE 'F' END AS grade, "
                "       CASE WHEN res.marks IS NULL THEN NULL "
                "            WHEN res.marks >= 80 THEN 4.00 "
                "            WHEN res.marks >= 70 THEN 3.50 "
                "            WHEN res.marks >= 60 THEN 3.00 "
                "            WHEN res.marks >= 50 THEN 2.50 "
                "            WHEN res.marks >= 40 THEN 2.00 "
                "            ELSE 0.00 END AS grade_point "
                "FROM registration r "
                "JOIN semester sem ON r.semester_id = sem.semester_id "
                "JOIN course c     ON r.course_id   = c.course_id "
                "LEFT JOIN instructor i ON c.instructor_id = i.instructor_id "
                "LEFT JOIN result res   ON r.reg_id        = res.reg_id "
                "WHERE r.student_id = %s "
                "ORDER BY sem.start_date ASC, c.course_code ASC",
                (student_id,),
            )
        raise DatabaseError(f"Unsupported procedure on SQLite: {proc_name}", 500)

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.callproc(proc_name, list(args))
        rows = []
        for result_set in cursor.stored_results():
            cols = result_set.column_names
            for raw_row in result_set.fetchall():
                rows.append(serialize_row(dict(zip(cols, raw_row))))
        return rows
    except MySQLError as exc:
        raise translate_mysql_error(exc) from exc
    finally:
        cursor.close()
        conn.close()
