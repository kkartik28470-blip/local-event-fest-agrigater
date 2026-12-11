# EventHub — Local Events & Festival Aggregator

EventHub is a responsive Flask application for discovering local events and learning about cultural festivals. The default development database is SQLite; the same SQLAlchemy models can use PostgreSQL. Event and festival demonstration records are explicitly labelled as samples and do not claim to be real event announcements. Event times are entered and displayed in India Standard Time and stored in UTC.

## Features

- Database-backed event discovery with title, city, venue, category, date, free/paid and popularity filters; pagination and list/grid/map views.
- Event details, reviews, saved events, festival guides, recently viewed events and in-app reminders.
- Registration, login, password hashing, CSRF protection, profile editing and timed password-reset links.
- Organizer submissions that remain private until an administrator approves them.
- Admin tools for events, categories, member roles, festival guides, featured listings, source verification, analytics and submission review.
- Contact-form messages are stored in the administrator's contact inbox.
- Secure image upload validation (5 MB request limit; JPG/JPEG, PNG and WebP image content only).
- Optional Leaflet/OpenStreetMap map markers for listings that have administrator- or organizer-provided coordinates. The app does not guess coordinates.
- Optional SMTP delivery for password reset links. Newsletter signups are saved, but no newsletter email is sent without a configured delivery integration.
- Optional authorized JSON event-source adapter. It fetches only exact URLs explicitly listed in `EVENT_API_URLS`; no website scraping is performed.

## Requirements

- Python 3.10+
- pip
- For production: PostgreSQL 13+ (SQLite is suitable for local development and demos)

## Install and run locally

From the project directory in PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Set a private `SECRET_KEY` in `.env` before using real accounts. Generate one with:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Initialize the database and add sample data:

```powershell
python -m flask --app app init-db
python -m flask --app app seed
```

Sample event start dates are generated relative to the day the seed command runs. They are illustrative demo data, not verified event listings. Festival guides intentionally have no fabricated annual dates.

Create the first administrator interactively (the password is prompted securely):

```powershell
python -m flask --app app create-admin
```

Run the local development server:

```powershell
python app.py
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000).

## Tests

```powershell
python -m pytest
```

The test suite uses a temporary in-memory SQLite database and disables CSRF only in the isolated test configuration.

## Configuration

Copy `.env.example` and configure only the integrations you plan to use:

- **PostgreSQL:** set `DATABASE_URL`, for example `postgresql+psycopg://eventhub:password@localhost:5432/eventhub`.
- **Password reset email:** configure `MAIL_SERVER`, `MAIL_PORT`, `MAIL_USE_TLS`, `MAIL_USERNAME`, `MAIL_PASSWORD` and (if needed) `MAIL_DEFAULT_SENDER`. Without SMTP, the app still returns an account-neutral reset response but cannot deliver the link.
- **External JSON APIs:** set `EVENT_API_URLS` to a comma-separated allowlist of public JSON endpoints for which you have permission to integrate. Provider-specific mapping and credentials belong in a dedicated adapter; API failure does not affect the local event database.
- **Geolocation:** the browser prompts for permission only after a visitor clicks the location button. Coordinates are used in that browser session to ask OpenStreetMap's Nominatim reverse-geocoder for a city; EventHub stores only the resulting city filter and does not save precise coordinates.
- **Map coordinates:** add coordinates to a listing only when supplied by the organizer or another reliable source. Events without coordinates remain visible and link to an OpenStreetMap venue search.

## In-app reminders and newsletter signups

When a signed-in user requests a reminder, EventHub stores a due time (one day before the event, or immediately if it is sooner). To turn due reminders into in-app notification history, run this command periodically with Windows Task Scheduler or your hosting scheduler:

```powershell
python -m flask --app app send-due-reminders
```

The command is idempotent for each reminder. Notifications appear in the user's dashboard; email or push delivery is not claimed. Newsletter addresses are stored for a future, provider-backed campaign and no marketing email is sent by this application. Contact messages are available to admins in the contact inbox.

## Production deployment

1. Provision PostgreSQL and a persistent/private location for user uploads.
2. Set `APP_ENV=production`, a randomly generated `SECRET_KEY`, `DATABASE_URL`, mail settings if needed, `SESSION_COOKIE_SECURE=true`, and `DEBUG=false` in the hosting environment. Never commit `.env`.
3. Install dependencies with `pip install -r requirements.txt`.
4. Run `python -m flask --app app init-db` once, then `python -m flask --app app create-admin` to create the first administrator.
5. Serve the WSGI application behind an HTTPS reverse proxy. On Windows or a small deployment, `waitress-serve --listen=127.0.0.1:8080 app:app` is available; use the platform's supported WSGI server for Linux deployments.
6. Configure a persistent upload directory and scheduled invocation of `send-due-reminders`. Use managed backups for PostgreSQL and uploaded images.
7. Point any authorized event API adapter at documented public endpoints, and verify sources manually before marking listings verified.

`init-db` creates missing tables but is not a schema migration system. Back up the database before model changes and use a migration tool/process before upgrading a live deployment.

## Project layout

```text
app.py                  Flask app factory and CLI commands
config.py               Environment-based app and database settings
extensions.py           SQLAlchemy, login and CSRF extensions
models.py                Relational SQLAlchemy models
routes/                  Auth, discovery, festival, admin and user blueprints
services/                Search, input validation, notifications and data-source adapter
templates/               Responsive Jinja pages and shared components
static/                  CSS, JavaScript and uploaded event images
tests/                   Authentication, event and admin workflow tests
instance/eventhub.db     Local SQLite database (generated; ignored by Git)
```
