# ConnectPro Backend (FastAPI)

FastAPI backend for the ConnectPro networking platform (PostgreSQL, Celery/Redis, WebSockets, PayPal).

## Quickstart

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # adjust secrets, DB, PayPal, Google
uvicorn app.main:app --reload
```

Celery worker (notifications):

```bash
celery -A app.tasks.celery_app.celery_app worker -l info
```

## Key URLs

- REST API: `http://localhost:8000/api`
- WebSocket chat: `ws://localhost:8000/api/messages/ws?token=<JWT>`
- Auth token endpoint (password): `POST /api/auth/login`
- Google login: `POST /api/auth/google` (requires `GOOGLE_CLIENT_ID`)
- PayPal checkout: `POST /api/memberships/checkout` (requires PayPal creds)

## Features covered

- Email/password auth with JWT + optional Google sign-in
- User roles (client/developer) with discovery limited to opposite role
- Profiles (bio, skills, experience, location, avatar, goals)
- Connection limits by membership (Free 2/day, Plus 5/day, Pro unlimited)
- Messaging with conversations + WebSocket realtime delivery
- Membership plans + PayPal order creation
- Celery + Redis scaffold for async notifications

Tables are auto-created on startup for local dev; use Alembic for production migrations.
