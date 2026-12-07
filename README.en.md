# Lettermusic

[Leia em português](README.md)

A social music journal for discovering albums, logging listening
activity, rating releases, writing reviews and sharing lists.
Inspired by Album of the Year and Letterboxd. **Not a streaming service.**

**Status:** V1 completed, deployed and validated in production on December 6, 2026.
Frontend hosted on Vercel, backend on Render and PostgreSQL on Neon.
See the [V1 completion notes (Portuguese)](docs/ENCERRAMENTO_V1.md).

## Features

- Album, artist and track discovery with real artwork and discographies.
- Listening history, listened markers, ratings from 0.5 to 5 and reviews.
- Private favorites and listen-later collection.
- Public and private lists with owner-controlled ordering.
- Public profiles with up to four selected favorite albums.
- Community activity, review feed and discovery.
- Account management, authentication, email verification and password recovery.

## Stack

Next.js, React, TypeScript, CSS Modules; Python, FastAPI, Pydantic,
JWT, Argon2; PostgreSQL, SQLAlchemy, Psycopg and Alembic.
MusicBrainz and Cover Art Archive provide music metadata and artwork,
with optional ListenBrainz popularity data.
Quality checks use pytest, ESLint, TypeScript and GitHub Actions.

The browser interacts with Next.js, whose server calls the FastAPI
backend. Business rules, authorization and persistence belong to
the backend. Searches do not persist albums; interactions do.
Each user has one listened marker, one rating and one review per
album, while listening events may repeat. Creating a rating or
review logs a play; editing does not.

## Local setup

Install Python 3.14, PostgreSQL and Node.js 24. Create a development
database. From the repository root in PowerShell:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Copy `.env.example` to `.env`, configure the database and set
a strong random `JWT_SECRET` of at least 32 characters.
Do not commit credentials.

```powershell
python -m alembic upgrade head
python -m uvicorn backend.app.main:app --reload
```

API: http://127.0.0.1:8000  
OpenAPI: http://127.0.0.1:8000/docs

In a separate terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Frontend: http://localhost:3000. Server-side `BACKEND_URL`
defaults to `http://127.0.0.1:8000`.

## Validation

```powershell
python -m pip check
python -m pytest backend/tests -q
cd frontend
npm run lint
npx next typegen
npx tsc --noEmit
npm run build
```

PostgreSQL integration tests require a separate test database.

## Technical documentation (Portuguese)

- [Architecture and domain](docs/arquitetura.md)
- [API and interface](docs/api.md)
- [Security](docs/seguranca.md)
- [Quality and performance](docs/qualidade.md)
- [Operations and deployment](docs/operacao.md)
- [Visual identity](docs/interface.md)

Production requires HTTPS, trusted ingress, secure configuration,
email delivery, scheduled cleanup, backups, monitoring and end-to-end
validation. See the operations guide for the publication checklist.
