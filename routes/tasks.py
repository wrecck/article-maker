"""Background tasks endpoints for triggering cron jobs.

This lets Render Cron (or your own cron) call a URL to generate articles.
"""

import os
import subprocess
import sys
import threading
from pathlib import Path
from typing import Optional

from flask import Blueprint, jsonify, request

from config import API_KEY


tasks_bp = Blueprint("tasks", __name__)
_run_lock = threading.Lock()


def _require_api_key() -> Optional[tuple]:
    """If API_KEY is set, require X-API-Key header or api_key query param."""
    if not API_KEY:
        return None
    key = request.headers.get("X-API-Key") or request.args.get("api_key")
    if key != API_KEY:
        return jsonify({"error": "Invalid or missing API key"}), 401
    return None


def _run_generate_articles() -> None:
    project_root = Path(__file__).resolve().parent.parent
    cmd = [sys.executable, str(project_root / "scripts" / "generate_articles.py")]
    subprocess.run(cmd, cwd=str(project_root), check=False, env=os.environ.copy())


@tasks_bp.route("/tasks/generate-articles", methods=["POST"])
def generate_articles_task():
    err = _require_api_key()
    if err:
        return err

    # Avoid overlapping runs (cron can fire multiple times).
    if not _run_lock.acquire(blocking=False):
        return jsonify({"status": "already_running"}), 409

    def _worker():
        try:
            _run_generate_articles()
        finally:
            _run_lock.release()

    threading.Thread(target=_worker, daemon=True).start()
    return jsonify({"status": "started"}), 202

