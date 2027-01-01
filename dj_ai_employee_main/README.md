# Project Configuration (`dj_ai_employee_main/`)

This package contains the root Django configuration, top-level URL dispatcher, and WSGI/ASGI entrypoints for CoolBraze-AI.

## Directory Structure

```text
dj_ai_employee_main/
├── __init__.py
├── asgi.py        # ASGI application entrypoint
├── settings.py    # Core Django settings, environment variables, and middleware
├── urls.py        # Root URL routing table
└── wsgi.py        # WSGI callable used by Gunicorn in production
```

## File-to-File Connections

### `settings.py`
Loaded by `manage.py`, `wsgi.py`, and `asgi.py`, and imported by `support/agents.py` for Anthropic API credentials (`settings.ANTHROPIC_API_KEY` and `settings.ANTHROPIC_MODEL`).

- **Environment Loading:** Uses `decouple.config` to read `SECRET_KEY`, `DEBUG` (defaults to `False`), `ALLOWED_HOSTS` (comma-separated list), `ANTHROPIC_API_KEY`, and `ANTHROPIC_MODEL`.
- **Installed Apps:** Registers Django's built-in admin, auth, contenttypes, sessions, messages, and staticfiles apps alongside the two local apps: `orders` and `support`.
- **Middleware:** Includes `whitenoise.middleware.WhiteNoiseMiddleware` directly after `SecurityMiddleware` so collected static files in `STATIC_ROOT` (`static/`) are served directly in production via `whitenoise.storage.StaticFilesStorage`.
- **Templates:** Configures project-level `templates/` directory (`DIRS: ["templates"]`) with `APP_DIRS: True`.
- **Database:** Uses `django.db.backends.sqlite3` pointing to `BASE_DIR / 'db.sqlite3'` by default. (`PyMySQL` is installed in `requirements.txt` if switching to MySQL.)
- **Authentication Redirects:**
  - `LOGIN_URL = '/login/'`
  - `LOGIN_REDIRECT_URL = '/orders/'`
  - `LOGOUT_REDIRECT_URL = '/login/'`
- **CSRF Configuration:** Trusts `https://djangoaiemployees-production.up.railway.app` in `CSRF_TRUSTED_ORIGINS` for Railway deployments.

### `urls.py`
Routes incoming HTTP requests to authentication views, Django admin, or app-specific URL modules:

| Route Pattern | Target | Connected File |
| :--- | :--- | :--- |
| `/admin/` | Django Admin Site | `orders/admin.py`, `support/admin.py` |
| `/` | `RedirectView(url='/orders/')` | Redirects to `orders/urls.py` |
| `/login/` | `auth_views.LoginView(template_name="login.html")` | `templates/login.html` |
| `/logout/` | `auth_views.LogoutView` | Redirects to `LOGOUT_REDIRECT_URL` |
| `/orders/` | `include('orders.urls')` | `orders/urls.py` |
| `/support/` | `include('support.urls')` | `support/urls.py` |

### Production Process (`Procfile` and `wsgi.py`)
The root `Procfile` launches the WSGI application on Railway using:

```text
web: gunicorn dj_ai_employee_main.wsgi --bind 0.0.0.0:$PORT --workers 1 --threads 4 --timeout 300
```

- **`--workers 1` is architecturally important:** `support/event_queue.py` stores SSE subscriber queues in an in-memory Python dictionary (`subscribers`). Running a single worker process with multiple threads (`--threads 4`) ensures that the thread handling `POST /support/chat/<order_id>/` publishes events to the same in-memory dictionary read by the thread streaming `GET /support/dashboard/stream/<conversation_id>/`.
- **`--timeout 300`:** Accommodates multi-step Claude tool-use chains (Maya -> Manager -> Risk) and long-lived SSE connections.
