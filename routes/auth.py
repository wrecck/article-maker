"""Auth: login and logout (session-based)."""
from flask import Blueprint, redirect, render_template, request, session, url_for

from models import users as users_model

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        if session.get("user_id"):
            return redirect(url_for("dashboard.dashboard"))
        return render_template("login.html")
    username = (request.form.get("username") or "").strip()
    password = request.form.get("password") or ""
    if not username or not password:
        return render_template("login.html", error="Username and password required."), 400
    user = users_model.get_by_username(username)
    if not user or not users_model.check_password(password, user["password_hash"]):
        return render_template("login.html", error="Invalid username or password."), 401
    session["user_id"] = user["id"]
    session["username"] = user["username"]
    return redirect(url_for("dashboard.dashboard"))


@auth_bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("auth.login"))
