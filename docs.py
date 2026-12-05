"""
DBMS Viva Reference & Live Schema Metadata API.
Exposes the SQL Queries catalog and live table/view metadata across SQLite and MySQL.
"""

from flask import Blueprint, jsonify

from db.connection import DatabaseError, get_db_type, query_all, query_one
from db.queries import SQL_VIVA_CATALOG
from routes.auth import login_required

docs_bp = Blueprint("docs", __name__, url_prefix="/api/docs")


@docs_bp.get("/queries")
@login_required
def get_sql_viva_docs():
    tables = []
    indexes = []
    try:
        if get_db_type() == "sqlite":
            raw_objs = query_all(
                "SELECT name AS TABLE_NAME, UPPER(type) AS TABLE_TYPE "
                "FROM sqlite_master "
                "WHERE type IN ('table', 'view') AND name NOT LIKE 'sqlite_%' "
                "ORDER BY type, name"
            )
            for obj in raw_objs:
                row_count = None
                if obj["TABLE_TYPE"] == "TABLE":
                    cnt = query_one(f'SELECT COUNT(*) AS c FROM "{obj["TABLE_NAME"]}"')
                    row_count = cnt["c"] if cnt else 0
                tables.append({
                    "TABLE_NAME": obj["TABLE_NAME"],
                    "TABLE_TYPE": "BASE TABLE" if obj["TABLE_TYPE"] == "TABLE" else "VIEW",
                    "ENGINE": "SQLite3",
                    "TABLE_ROWS": row_count,
                })
                if obj["TABLE_TYPE"] == "TABLE":
                    idx_rows = query_all(f'PRAGMA index_list("{obj["TABLE_NAME"]}")')
                    for ix in idx_rows:
                        cols = query_all(f'PRAGMA index_info("{ix["name"]}")')
                        for c in cols:
                            indexes.append({
                                "TABLE_NAME": obj["TABLE_NAME"],
                                "INDEX_NAME": ix["name"],
                                "COLUMN_NAME": c["name"],
                                "NON_UNIQUE": 0 if ix["unique"] else 1,
                            })
        else:
            tables = query_all(
                "SELECT TABLE_NAME, TABLE_TYPE, ENGINE, TABLE_ROWS "
                "FROM information_schema.TABLES "
                "WHERE TABLE_SCHEMA = DATABASE() "
                "ORDER BY TABLE_TYPE, TABLE_NAME"
            )
            indexes = query_all(
                "SELECT TABLE_NAME, INDEX_NAME, COLUMN_NAME, NON_UNIQUE "
                "FROM information_schema.STATISTICS "
                "WHERE TABLE_SCHEMA = DATABASE() "
                "ORDER BY TABLE_NAME, INDEX_NAME, SEQ_IN_INDEX"
            )
    except DatabaseError:
        tables = []
        indexes = []

    return jsonify({
        "db_type": get_db_type(),
        "queries": SQL_VIVA_CATALOG,
        "schema_objects": tables,
        "indexes": indexes,
    })
