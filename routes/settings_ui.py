"""Settings UI: edit keywords and enable/disable sources."""
from flask import Blueprint, redirect, render_template, request, session, url_for

from models import settings as settings_model
from models import sources as sources_model

settings_bp = Blueprint("settings_ui", __name__)


def login_required(f):
    from functools import wraps
    @wraps(f)
    def inner(*args, **kwargs):
        if not session.get("user_id"):
            return redirect(url_for("auth.login"))
        return f(*args, **kwargs)
    return inner


@settings_bp.route("", methods=["GET", "POST"])
@login_required
def settings_page():
    if request.method == "POST":
        keywords_str = request.form.get("keywords", "")
        keywords = [k.strip() for k in keywords_str.replace(",", "\n").split() if k.strip()]
        if keywords:
            settings_model.set("keywords", keywords)
        geo = (request.form.get("geo") or "").strip() or "US"
        settings_model.set("geo", geo)
        # Source toggles: checkbox name source_<id>, checked = on
        all_sources = sources_model.get_all()
        for s in all_sources:
            sources_model.set_enabled(s["id"], request.form.get(f"source_{s['id']}") == "on")
        return redirect(url_for("settings_ui.settings_page"))
    all_settings = settings_model.get_all()
    sources = sources_model.get_all()
    keywords = all_settings.get("keywords", [])
    if isinstance(keywords, list):
        keywords_str = "\n".join(keywords)
    else:
        keywords_str = str(keywords)
    return render_template(
        "settings.html",
        keywords=keywords_str,
        geo=all_settings.get("geo", "US"),
        sources=sources,
    )
