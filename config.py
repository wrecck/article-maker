"""Load config from environment."""
import os
from pathlib import Path

# Load .env from project root so os.environ is populated
try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parent / ".env")
except ImportError:
    pass

BASE_DIR = Path(__file__).resolve().parent
INSTANCE_DIR = BASE_DIR / "instance"
DATABASE_URI = os.environ.get("DATABASE_URI", str(INSTANCE_DIR / "article_maker.db"))
SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-change-in-production")

# Optional API key for REST API (if set, API requires X-API-Key header or api_key query param)
API_KEY = os.environ.get("API_KEY", "")

# Reddit (for bot; set in .env or environment)
REDDIT_CLIENT_ID = os.environ.get("REDDIT_CLIENT_ID", "")
REDDIT_CLIENT_SECRET = os.environ.get("REDDIT_CLIENT_SECRET", "")
REDDIT_USER_AGENT = os.environ.get("REDDIT_USER_AGENT", "article_maker_bot/1.0")

# Optional: first admin user from env (ADMIN_USERNAME, ADMIN_PASSWORD)
ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")
