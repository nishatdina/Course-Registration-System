"""
Flask entry point for the University Course Registration System.
Serves the REST JSON API and the plain HTML/CSS/JS frontend.
Automatically initializes and seeds `university_reg.db` when DB_TYPE=sqlite.
"""

import os
from dotenv import load_dotenv
from flask import Flask, jsonify, render_template

from db.connection import DatabaseError, get_connection, get_db_type
from routes.admin import admin_bp
from routes.auth import auth_bp
from routes.docs import docs_bp
from routes.faculty import faculty_bp
from routes.student import student_bp

load_dotenv()


def create_app() -> Flask:
    app = Flask(__name__, static_folder="static", template_folder="templates")
    app.secret_key = os.getenv("SECRET_KEY", "dev-secret-key-change-me")
    app.config["JSON_SORT_KEYS"] = False

    # Initialize built-in SQLite database immediately on startup if selected
    if get_db_type() == "sqlite":
        conn = get_connection()
        conn.close()

    # Register API blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(student_bp)
    app.register_blueprint(faculty_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(docs_bp)

    @app.errorhandler(DatabaseError)
    def handle_db_error(exc: DatabaseError):
        return jsonify({"error": exc.message, "db_code": exc.db_code}), exc.status_code

    @app.errorhandler(404)
    def handle_404(_):
        return jsonify({"error": "Endpoint not found."}), 404

    @app.errorhandler(500)
    def handle_500(exc):
        return jsonify({"error": f"Internal server error: {exc}"}), 500

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/health")
    def health():
        db_type = get_db_type()
        try:
            conn = get_connection()
            conn.close()
            return jsonify({"status": "ok", "db_type": db_type, "db_connected": True})
        except DatabaseError as exc:
            return jsonify({"status": "degraded", "db_type": db_type, "db_connected": False, "error": exc.message}), 503

    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    debug = os.getenv("FLASK_DEBUG", "true").lower() == "true"
    app.run(host="127.0.0.1", port=port, debug=debug)
