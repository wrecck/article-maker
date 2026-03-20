"""Article management routes: queue, settings, editor, list."""
from flask import Blueprint, redirect, render_template, request, session, url_for, flash

from models import article_queue as queue_model
from models import articles as articles_model
from models import settings as settings_model

articles_bp = Blueprint("articles", __name__, url_prefix="/articles")


def login_required(f):
    from functools import wraps
    @wraps(f)
    def inner(*args, **kwargs):
        if not session.get("user_id"):
            return redirect(url_for("auth.login"))
        return f(*args, **kwargs)
    return inner


@articles_bp.route("/queue", methods=["GET", "POST"])
@login_required
def queue():
    """Article queue: paste titles, website, internal pages."""
    if request.method == "POST":
        titles_text = request.form.get("titles", "").strip()
        website = request.form.get("website", "").strip()
        internal_pages_text = request.form.get("internal_pages", "").strip()
        
        if not titles_text:
            flash("Please enter at least one title.", "error")
            return redirect(url_for("articles.queue"))
        
        titles = [t.strip() for t in titles_text.split("\n") if t.strip()]
        internal_pages = [p.strip() for p in internal_pages_text.split("\n") if p.strip()] if internal_pages_text else []
        
        queue_model.insert_batch(titles, website=website if website else None, internal_pages=internal_pages if internal_pages else None)
        flash(f"Added {len(titles)} title(s) to queue.", "success")
        return redirect(url_for("articles.queue"))
    
    queue_items = queue_model.list_all(limit=50)
    return render_template("articles/queue.html", queue_items=queue_items)


@articles_bp.route("/settings", methods=["GET", "POST"])
@login_required
def article_settings():
    """Article generation settings."""
    if request.method == "POST":
        articles_per_day = max(1, int(request.form.get("articles_per_day", 1)))
        days_interval = max(1, int(request.form.get("days_interval", 1)))
        word_count = max(100, int(request.form.get("word_count", 700)))
        
        settings_model.set("articles_per_day", articles_per_day)
        settings_model.set("days_interval", days_interval)
        settings_model.set("word_count", word_count)
        
        flash("Settings saved.", "success")
        return redirect(url_for("articles.article_settings"))
    
    all_settings = settings_model.get_all()
    return render_template("articles/settings.html",
        articles_per_day=all_settings.get("articles_per_day", 1),
        days_interval=all_settings.get("days_interval", 1),
        word_count=all_settings.get("word_count", 700),
    )


@articles_bp.route("")
@login_required
def list_articles():
    """List all articles with status and publish_date."""
    page = max(1, int(request.args.get("page", 1)))
    per_page = min(50, max(10, int(request.args.get("per_page", 20))))
    status_filter = request.args.get("status", "")
    offset = (page - 1) * per_page
    
    status = status_filter if status_filter in ("draft", "published", "queued") else None
    items = articles_model.list_paginated(limit=per_page, offset=offset, status=status)
    total = articles_model.count(status=status)
    
    return render_template("articles/list.html",
        articles=items,
        total=total,
        page=page,
        per_page=per_page,
        status_filter=status_filter,
    )


@articles_bp.route("/create", methods=["GET", "POST"])
@login_required
def create():
    """Create a new article manually."""
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        body = request.form.get("body", "").strip()
        status = request.form.get("status", "draft")
        publish_date = request.form.get("publish_date", "").strip() or None
        website = request.form.get("website", "").strip() or None
        image_url = request.form.get("image_url", "").strip() or None
        
        if not title or not body:
            flash("Title and body are required.", "error")
            return redirect(url_for("articles.create"))
        
        article_id = articles_model.insert(
            title=title,
            body=body,
            status=status,
            publish_date=publish_date,
            website=website,
            image_url=image_url,
        )
        flash("Article created.", "success")
        return redirect(url_for("articles.edit", article_id=article_id))
    
    return render_template("articles/create.html")


@articles_bp.route("/<int:article_id>/edit", methods=["GET", "POST"])
@login_required
def edit(article_id):
    """Edit article with WYSIWYG editor."""
    article = articles_model.get_by_id(article_id)
    if not article:
        flash("Article not found.", "error")
        return redirect(url_for("articles.list_articles"))
    
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        body = request.form.get("body", "").strip()
        status = request.form.get("status", "draft")
        publish_date = request.form.get("publish_date", "").strip() or None
        website = request.form.get("website", "").strip() or None
        image_url = request.form.get("image_url", "").strip() or None
        
        if not title or not body:
            flash("Title and body are required.", "error")
            return redirect(url_for("articles.edit", article_id=article_id))
        
        articles_model.update(article_id, title=title, body=body, status=status, 
                             publish_date=publish_date, website=website, image_url=image_url)
        flash("Article updated.", "success")
        return redirect(url_for("articles.edit", article_id=article_id))
    
    return render_template("articles/edit.html", article=article)
