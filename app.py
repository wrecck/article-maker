"""Flask app factory."""
import os
from pathlib import Path

from flask import Flask

from config import DATABASE_URI, INSTANCE_DIR, SECRET_KEY


def create_app():
    app = Flask(__name__, instance_path=str(INSTANCE_DIR), static_folder="static", template_folder="templates")
    app.config["SECRET_KEY"] = SECRET_KEY
    app.config["DATABASE_URI"] = DATABASE_URI
    os.makedirs(os.path.dirname(DATABASE_URI), exist_ok=True)

    from routes.auth import auth_bp
    from routes.dashboard import dashboard_bp
    from routes.settings_ui import settings_bp
    from routes.articles import articles_bp
    from routes.tasks import tasks_bp
    from routes.api.articles import api_bp

    app.register_blueprint(auth_bp, url_prefix="")
    app.register_blueprint(dashboard_bp, url_prefix="")
    app.register_blueprint(settings_bp, url_prefix="/settings")
    app.register_blueprint(articles_bp)
    app.register_blueprint(tasks_bp)
    app.register_blueprint(api_bp, url_prefix="/api")

    @app.route("/")
    def index():
        from flask import redirect, session, url_for
        if session.get("user_id"):
            return redirect(url_for("dashboard.dashboard"))
        return redirect(url_for("auth.login"))

    return app


app = create_app()
