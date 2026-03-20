"""REST API: list and get articles (optional API key)."""
from flask import Blueprint, jsonify, request

from config import API_KEY
from models import articles as articles_model

api_bp = Blueprint("api", __name__)


def _require_api_key():
    if not API_KEY:
        return None
    key = request.headers.get("X-API-Key") or request.args.get("api_key")
    if key != API_KEY:
        return jsonify({"error": "Invalid or missing API key"}), 401
    return None


@api_bp.route("/articles", methods=["GET"])
def list_articles():
    err = _require_api_key()
    if err:
        return err
    limit = min(50, max(1, int(request.args.get("limit", 20))))
    offset = max(0, int(request.args.get("offset", 0)))
    topic_id = request.args.get("topic_id", type=int)
    since = request.args.get("since")
    items = articles_model.list_paginated(limit=limit, offset=offset, topic_id=topic_id, status="published", since=since)
    total = articles_model.count(topic_id=topic_id, status="published")
    return jsonify({"articles": items, "total": total})


@api_bp.route("/articles/<id_or_slug>", methods=["GET"])
def get_article(id_or_slug):
    err = _require_api_key()
    if err:
        return err
    article = articles_model.get_by_id_or_slug(id_or_slug)
    if not article:
        return jsonify({"error": "Not found"}), 404
    if article["status"] != "published":
        return jsonify({"error": "Not found"}), 404
    return jsonify(article)
