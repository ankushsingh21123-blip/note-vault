# Note Vault

Token-authenticated notes API built with Django and SQLite.

## Features
- Register / login with PBKDF2-hashed passwords (60k iterations, per-user salt)
- Bearer-token auth (`Authorization: Bearer <token>`), tokens stored server-side
- Per-user notes: create, list, read, update, delete — strict ownership isolation
- Full-text-ish search (`?q=`) across title and body, plus tag filter (`?tag=`)
- Small dashboard page that exercises the API end to end

## API
| Method | Path | Auth | Purpose |
| --- | --- | --- | --- |
| GET | `/api/health` | no | liveness |
| POST | `/api/register` | no | create account, returns token |
| POST | `/api/login` | no | returns a fresh token |
| GET | `/api/notes` | yes | list own notes (`?q=`, `?tag=`) |
| POST | `/api/notes` | yes | create note `{title, body, tags[]}` |
| GET/PUT/DELETE | `/api/notes/<id>` | yes | owner-only detail ops |

## Tests
13 unit and API tests: `python manage.py test`

## Deploy
Configured for Vercel's Python runtime (SQLite at `DB_PATH`, migrations run on cold start from `config/wsgi.py`).
