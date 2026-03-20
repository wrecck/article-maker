"""Dashboard: list trending topics (protected)."""
from flask import Blueprint, redirect, render_template, request, session, url_for

from models import topics as topics_model
from models import sources as sources_model

dashboard_bp = Blueprint("dashboard", __name__)


def login_required(f):
    from functools import wraps
    @wraps(f)
    def inner(*args, **kwargs):
        if not session.get("user_id"):
            return redirect(url_for("auth.login"))
        return f(*args, **kwargs)
    return inner


@dashboard_bp.route("/dashboard")
@login_required
def dashboard():
    page = max(1, int(request.args.get("page", 1)))
    per_page = min(50, max(10, int(request.args.get("per_page", 20))))
    source_id = request.args.get("source_id", type=int)
    offset = (page - 1) * per_page
    order_by = request.args.get("order_by", "created_at")
    if order_by not in ("created_at", "score"):
        order_by = "created_at"
    items = topics_model.list_paginated(limit=per_page, offset=offset, source_id=source_id, order_by=order_by, order_desc=True)
    total = topics_model.count(source_id=source_id)
    sources = sources_model.get_all()
    return render_template(
        "dashboard.html",
        topics=items,
        total=total,
        page=page,
        per_page=per_page,
        source_id=source_id,
        order_by=order_by,
        sources=sources,
    )
