"""Users model for web login."""
import hashlib
import hmac
import os
from database.connection import get_cursor


def _hash_password(password: str) -> str:
    salt = os.urandom(16).hex()
    p = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100000)
    return f"{salt}${p.hex()}"


def check_password(password: str, password_hash: str) -> bool:
    if not password_hash or "$" not in password_hash:
        return False
    salt, stored = password_hash.split("$", 1)
    p = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100000)
    return hmac.compare_digest(p.hex(), stored)


def get_by_username(username: str):
    with get_cursor() as cur:
        cur.execute("SELECT id, username, password_hash, created_at FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
    if row is None:
        return None
    return {"id": row[0], "username": row[1], "password_hash": row[2], "created_at": row[3]}


def create_user(username: str, password: str):
    with get_cursor() as cur:
        cur.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            (username, _hash_password(password)),
        )
        return cur.lastrowid


def ensure_admin(username: str, password: str):
    """Create admin user if not exists (e.g. from env ADMIN_USERNAME / ADMIN_PASSWORD)."""
    if get_by_username(username):
        return
    create_user(username, password)
