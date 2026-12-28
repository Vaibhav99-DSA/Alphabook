# Alphabook

**Connect. Share. Discover.**

Alphabook is a Django-based social platform with profiles, posts, follows, comments, likes, bookmarks, notifications, and 24-hour Stories. Logged-out visitors can browse the clearly labelled demo community; account actions require sign-in.

## Features

- Account registration, login, logout, profile editing, password change, and account deletion.
- Login brute-force protection using django-axes (5 failed attempts; 1-hour cool-off).
- Profiles, follower/following relationships, and profile avatars.
- Text/image posts, hashtags, feed, Explore, and search.
- Likes, comments, saved posts, and notifications.
- 24-hour Stories with upload validation, viewer tracking, and expiry cleanup.
- Public read-only landing-page preview using explicitly marked demo accounts.
- PostgreSQL in production, SQLite for local development, Cloudinary for production uploads, and WhiteNoise for static files.

## Tech stack

- Python 3.13
- Django 5.2
- PostgreSQL (production) / SQLite (local development)
- Pillow, django-axes, WhiteNoise, Cloudinary
- Django templates, CSS, and vanilla JavaScript

## Local setup (Windows PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
python manage.py migrate
python manage.py runserver
```

Open http://127.0.0.1:8000/.

For local development, leave `DATABASE_URL` empty to use SQLite. Keep real secrets and production connection strings out of Git.

## Environment variables

| Variable | Purpose |
|---|---|
| `DJANGO_SECRET_KEY` | Long, random secret; required when DEBUG is false |
| `DJANGO_DEBUG` | Set to `False` in production |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated hostnames |
| `CSRF_TRUSTED_ORIGINS` | Comma-separated full HTTPS origins |
| `DATABASE_URL` | PostgreSQL connection URL; omit locally to use SQLite |
| `CLOUDINARY_URL` | Cloudinary credentials for production media storage |
| `PYTHON_VERSION` | Render runtime version (currently `3.13.17`) |

Never commit `.env`, credentials, database dumps, or user-uploaded media.

## Render deployment

Create a **Web Service** connected to this repository.

**Build command**
```bash
pip install -r requirements.txt && python manage.py collectstatic --noinput
```

**Start command**
```bash
gunicorn alphabook.wsgi:application
```

Set the production environment variables listed above, including `DJANGO_DEBUG=False`, `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, `DATABASE_URL`, and `CLOUDINARY_URL`.

### Database migrations

Do not run `migrate` as part of the Render build command. Apply reviewed migrations deliberately against the intended database, using a secure shell/session where the production `DATABASE_URL` is configured:

```bash
python manage.py migrate --plan
python manage.py migrate
```

The login protection package (django-axes) requires its database migrations before login traffic is enabled. Back up production data before schema changes. Do not run production migrations using the isolated test settings.

## Tests and checks

Use the isolated test settings. They point to a separate SQLite test database and local file storage; they do not use the production database or Cloudinary.

```powershell
python manage.py check --settings=alphabook.test_settings
python manage.py makemigrations --check --dry-run --settings=alphabook.test_settings
python manage.py test --settings=alphabook.test_settings
```

A passing automated suite does not replace browser testing, security review, accessibility checks, or load testing.

## Demo community

Demo profiles and generated demo posts/Stories are seeded only when an administrator deliberately runs the management commands. Do not run seed commands against production unless that is explicitly intended. Demo accounts must remain clearly labelled as demo/automated accounts.

## Current production limitations

- The current Render free database is suitable for demonstration/testing only; confirm its current retention and expiry terms before relying on it for real users.
- Email verification and password-reset email delivery require a configured email provider.
- Reporting, blocking, moderation queues, and privacy controls are not yet a complete trust-and-safety system.
- Responsiveness must be verified on actual devices and browsers; CSS breakpoints alone are not proof.
- No load/performance test has been completed for real traffic.
