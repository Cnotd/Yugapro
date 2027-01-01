"""Flask application factory for the thesis-aligned REST backend."""

from __future__ import annotations

import os
from pathlib import Path

from flask import Flask, jsonify
from flask_cors import CORS

from config.settings import VIDEO_CONFIG
from src.auth import hash_password, verify_password
from src.web_api.context import ApiContext, build_context


def create_app(context: ApiContext | None = None) -> Flask:
    """Create the Flask API app without binding it to a port."""
    frontend = Path(__file__).resolve().parents[2] / "js_frontend"
    app = Flask(__name__, static_folder=str(frontend), static_url_path="/ui")
    # Bound the whole multipart request, including 1 MiB for form metadata.
    app.config["MAX_CONTENT_LENGTH"] = (VIDEO_CONFIG["max_size_mb"] + 1) * 1024**2
    origins = [s.strip() for s in os.getenv("YOGA_CORS_ORIGINS", "").split(",") if s.strip()]
    if origins:
        CORS(app, resources={r"/api/.*": {"origins": origins}})

    @app.get("/")
    def home():
        return app.send_static_file("index.html")

    @app.errorhandler(413)
    def too_large(_error):
        return jsonify(error="Upload exceeds the request size limit"), 413

    app.config["YOGA_CONTEXT"] = context or build_context(Path(__file__).resolve().parents[2])

    with app.app_context():
        ensure_default_admin(app.config["YOGA_CONTEXT"])

    from src.web_api.routes.assessment import assessment_bp
    from src.web_api.routes.auth import auth_bp
    from src.web_api.routes.system import system_bp
    from src.web_api.routes.users import users_bp

    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(users_bp, url_prefix="/api")
    app.register_blueprint(assessment_bp, url_prefix="/api/assessment")
    app.register_blueprint(system_bp, url_prefix="/api")
    return app


def ensure_default_admin(context: ApiContext) -> None:
    """Bootstrap only on request. Never promote a registered learner."""
    password = os.getenv("DEFAULT_ADMIN_PASSWORD", "")
    if password and (len(password) < 12 or password != password.strip()):
        raise ValueError("DEFAULT_ADMIN_PASSWORD needs 12+ characters and no outer whitespace")
    admin = context.db.get_user_by_username("admin")
    if not admin:
        if password:
            context.db.create_user("admin", hash_password(password), role="admin")
        return
    if admin["role"] != "admin":
        return
    stored = admin["password"]
    if stored == "admin123" or verify_password("admin123", stored):
        if password:
            context.db.update_user_password(admin["id"], hash_password(password))
        else:
            raise RuntimeError("Legacy admin password detected. Set DEFAULT_ADMIN_PASSWORD to rotate it.")
