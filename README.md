# ALPHABOOK

**Connect. Share. Discover.**

A modern, responsive full-stack social media web application built with **Python**, **Django**, **HTML5**, **CSS3**, and **JavaScript**.

## Features

- **Authentication & Accounts:** Registration, login, logout, password change, profile editing, and account deletion with confirmation.
- **Profiles & Follow System:** Customizable user profiles (avatar, bio, location, website), auto-created on signup, with follow/unfollow and follower/following counts.
- **Posts & Media Uploads:** Create text, image, or combined posts with live image preview, automatic `#hashtag` extraction, editing, and owner-only deletion.
- **Home Feed & Explore:** Three-column desktop dashboard showing followed users' posts newest-first with pagination, plus a public Explore grid.
- **Search:** Search users by username/name, posts by caption, and hashtags using `#tag`.
- **Social Interactions:** AJAX-powered likes, comments (add, edit, delete), and saved/bookmarked posts.
- **Notifications:** Real-time unread count badge and dedicated notifications page for likes, comments, and follows.
- **Responsive Design:** Clean teal (`#087E83`), deep teal (`#145C60`), beige (`#D9C7A3`), and warm cream (`#F6F1E8`) UI that adapts across desktop, tablet, and mobile.

## Tech Stack

- **Backend:** Python 3.13, Django 5.2
- **Database:** SQLite (development), PostgreSQL via `DATABASE_URL` (production)
- **Static Files:** WhiteNoise
- **Media Validation:** Pillow + extension/size checks (5 MB max)
- **Frontend:** Django Templates, modular CSS3, vanilla JavaScript, Lucide Icons

## Folder Structure

```
ALPHABOOK/
├── alphabook/          # Project settings, URLs, WSGI/ASGI
├── accounts/           # Auth, registration, account settings
├── profiles/           # User profiles, follow system, signals
├── posts/              # Posts, feed, explore, search
├── interactions/       # Likes, comments, saved posts
├── notifications/      # Notifications and unread badge
├── templates/          # Base layout, partials, and app templates
├── static/
│   ├── css/            # Modular stylesheets
│   └── js/             # AJAX interaction scripts
├── requirements.txt
├── .env.example
├── .gitignore
└── manage.py
```

## Local Setup (Windows PowerShell)

```powershell
# 1. Create and activate virtual environment
python -m venv .venv
.venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt

# 3. Copy environment template (optional for local SQLite)
Copy-Item .env.example .env

# 4. Run database migrations
python manage.py migrate

# 5. Start the development server
python manage.py runserver
```

Visit `http://127.0.0.1:8000/` in your browser.

## Environment Variables

| Variable | Description | Default |
|---|---|---|
| `DJANGO_SECRET_KEY` | Django cryptographic secret key | Generated if unset |
| `DJANGO_DEBUG` | Enable debug mode (`True`/`False`) | `True` |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated allowed hostnames | `localhost,127.0.0.1` |
| `DATABASE_URL` | PostgreSQL connection URL (production) | SQLite locally |
| `CSRF_TRUSTED_ORIGINS` | Comma-separated trusted HTTPS origins | Empty |

## Deployment (Render)

1. Push the repository to GitHub (ensure `.env`, `.venv`, and `db.sqlite3` are ignored).
2. Create a new **Web Service** on Render and connect the repository.
3. Set **Build Command:**
   ```bash
   pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate
   ```
4. Set **Start Command:**
   ```bash
   gunicorn alphabook.wsgi:application
   ```
5. Add environment variables: `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=False`, `DATABASE_URL`, and `CSRF_TRUSTED_ORIGINS`.

## Running Tests

```powershell
python manage.py check
python manage.py test
```
