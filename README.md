# Article Maker

A settings-driven Python bot that collects trending topics from Google Trends, Reddit, and other sources; stores them in SQLite; and a cron job generates articles from those topics. A Flask web app provides login and a dashboard to view topics; a REST API exposes published articles.

## Local setup

### 1. Python and venv

- Python 3.8+ recommended (Hostgator often has 3.6–3.9; avoid syntax that requires 3.10+).
- Create and activate a virtual environment (run these as **two separate commands**):

```powershell
cd c:\xampp\htdocs\projects\article-maker
python -m venv venv
```

Then activate the venv:

```powershell
venv\Scripts\activate
```

If PowerShell says "running scripts is disabled", either:

- **Option A (recommended):** Allow scripts for your user (one-time):
  ```powershell
  Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
  ```
  Then run `venv\Scripts\activate` again.

- **Option B:** Use Command Prompt (cmd) instead of PowerShell for this project. In cmd, run:
  ```bat
  venv\Scripts\activate.bat
  ```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Database and seed

```bash
python scripts/migrate.py
python scripts/seed.py
```

This creates the SQLite DB in `instance/article_maker.db`, default settings, and an admin user. Default login: **admin** / **admin**. Set `ADMIN_PASSWORD` in the environment before running seed if you want a secure password.

### 4. Run the web app

```bash
set FLASK_APP=app.py
flask run
```

Or:

```bash
python -m flask run
```

Open http://127.0.0.1:5000 and log in. Use **Dashboard** to view trending topics and **Settings** to edit keywords and enable/disable sources.

### 5. Run the topic collection bot

From the project root with venv activated:

```bash
python run_bot.py
```

For Reddit data, set env vars (create an app at https://www.reddit.com/prefs/apps):

- `REDDIT_CLIENT_ID`
- `REDDIT_CLIENT_SECRET`
- `REDDIT_USER_AGENT` (e.g. `article_maker_bot/1.0`)

You can also put these in Settings → Sources (config) or in the `sources` table after seeding.

### 6. Generate articles (cron)

Run the generator script so topics get articles (template-based by default):

```bash
python scripts/generate_articles.py
```

Generated articles are saved with status **draft**. To expose them via the REST API, set `status` to **published** (e.g. `UPDATE articles SET status='published' WHERE id=?` in SQLite, or add a "Publish" action in the UI later).

**Windows Task Scheduler:** Create a task that runs daily (or at your preferred interval):

- Program: `c:\xampp\htdocs\projects\article-maker\venv\Scripts\python.exe`
- Arguments: `scripts/generate_articles.py`
- Start in: `c:\xampp\htdocs\projects\article-maker`

Repeat for `run_bot.py` if you want automated topic collection.

### 7. REST API

- `GET /api/articles` – List published articles (query params: `limit`, `offset`, `topic_id`, `since`).
- `GET /api/articles/<id_or_slug>` – Single article by numeric id or slug.

If you set `API_KEY` in the environment, requests must include header `X-API-Key: <API_KEY>` or query param `api_key=<API_KEY>`; otherwise the API is open for local use.

---

## Hostgator deployment

### Constraints

- **Python version:** Use the same major/minor as Hostgator (often 3.6–3.9). Avoid dependencies that require a compiler (prefer pure-Python packages).
- **Process model:** Shared hosting does not run long-running processes. Run the **topic bot** and **article generator** elsewhere (e.g. your local machine or a VPS) and have the Hostgator app read from the same DB, or use Hostgator’s MySQL and point both the app and your local scripts at it (would require a small DB adapter change from SQLite to MySQL).
- **WSGI:** Point the document root / Passenger (or recommended WSGI config) to your app’s **WSGI entry point**: `wsgi.py` with `application = app` (see `wsgi.py` in this repo).

### Steps

1. Upload the project (or clone) into your hosting account (e.g. `public_html/article_maker` or a subdomain folder).
2. Create a virtual environment on the server (if allowed) and install dependencies: `pip install -r requirements.txt`. Prefer pure-Python packages; if something needs compilation, use a pre-built wheel or an alternative (e.g. PyMySQL instead of mysqlclient if you switch to MySQL).
3. Set environment variables in the Hostgator/cPanel interface (or a config file outside the web root):
   - `SECRET_KEY` – required for sessions.
   - `DATABASE_URI` – path to SQLite file in a non-public directory, or MySQL URL if you switch.
   - Optional: `API_KEY` if you want to protect the REST API.
4. Run migrations and seed once (via SSH or a one-off script): `python scripts/migrate.py`, `python scripts/seed.py`.
5. Configure the web server to use `wsgi.py` as the application entry point (e.g. Passenger or mod_wsgi with `application`).
6. **Do not** run the bot or article generator as cron on Hostgator shared hosting; run them on your local machine or another server and, if needed, sync or use a shared MySQL DB so the Hostgator app can serve the same data.

### Env vars summary (Hostgator and local)

| Variable           | Description |
|-------------------|-------------|
| `DATABASE_URI`    | SQLite path or MySQL URL |
| `SECRET_KEY`      | Flask secret for sessions |
| `API_KEY`         | Optional; if set, REST API requires this key |
| `ADMIN_USERNAME`  | Optional; used by seed for first user |
| `ADMIN_PASSWORD`  | Optional; used by seed for first user |
| `REDDIT_*`        | For bot; can also be stored in `sources.config` |

---

## Project layout

- `app.py` – Flask app factory; registers blueprints.
- `config.py` – Config from environment.
- `wsgi.py` – WSGI entry for production/Hostgator.
- `database/` – Schema and connection helper.
- `models/` – Settings, sources, topics, articles, users.
- `bot/` – Google Trends and Reddit fetchers; `run_bot.py` runs collection.
- `generator/` – Article generator interface and template implementation.
- `scripts/` – `migrate.py`, `seed.py`, `generate_articles.py`.
- `routes/` – Auth, dashboard, settings UI, API.
- `templates/`, `static/` – Web UI assets.
