# BloodBridge
**Connecting donors. Saving lives.**

A portfolio project by [SathwikReddyMaddi](https://github.com/SathwikReddyMaddi). This work in progress uses fictional cases in Hyderabad to explore how people can coordinate donor responses without publishing a volunteer contact directory.

**Demo only.** Use fictional data. Seek care through hospitals, blood banks and emergency services. No live deployment or outbound emergency broadcast.

## What works locally
- Register with an email code, sign in, configure availability and create a case.
- Screen possible donors using configurable demo rules. Match the exact requested group within an expanding search area.
- Review approximate distance, accept, decline or withdraw. Request owners separately confirm completed donations.
- Review activity, notices and case progress. Django admin exposes records and rules.

## Architecture
```mermaid
graph LR
 React --> Django --> PostGIS
 Django --> Redis --> Celery
 Celery --> Channels --> React
```

Vite, React Router, Axios and TanStack Query power the browser client. Django REST Framework and Simple JWT serve same-origin APIs. Each match connects a donor to one request. PostgreSQL transactions protect commitments. See [architecture](docs/ARCHITECTURE.md), [database](docs/DATABASE_DESIGN.md), [API](docs/API_REFERENCE.md) and [interview guide](docs/INTERVIEW_GUIDE.md).

## Start on Windows
Use Python 3.11 and Node 24. From the repository root in PowerShell

```powershell
py -3.11 -m venv .venv
.venv/Scripts/python -m pip install -r backend/requirements.txt
Set-Location backend
../.venv/Scripts/python manage.py migrate
../.venv/Scripts/python manage.py seed
../.venv/Scripts/python -m uvicorn config.asgi:application
```

In another root terminal

```powershell
Set-Location frontend
npm.cmd ci
npm.cmd run dev -- --host 127.0.0.1
```

Open http://127.0.0.1:5173 and register a fictional address at example.invalid. Copy the code from the backend console, set a unique demo password and sign in. Seed accounts have no login password. Run seed once on a fresh database. For staff use manage.py createsuperuser locally. [Swagger](http://127.0.0.1:8000/docs/) uses generated schema with incomplete request models.

The quick start uses SQLite, eager tasks, dashboard-triggered sweeps and in-process channels. Run from backend so the database path is consistent. For PostgreSQL and Redis use Docker Compose instead.

```powershell
Copy-Item .env.example .env
# Set random local secrets in .env before starting
docker compose up --build -d
docker compose exec api python manage.py seed
docker compose logs -f api
```

Visit http://localhost:8080. See [deployment](docs/DEPLOYMENT.md) for environment variables and [security](docs/SECURITY.md) for limitations.

## Verification
Run `.venv/Scripts/python -m pytest backend --cov=bridge` from root and `npm test`, `npm run build` from frontend. See [test setup](docs/TESTING.md).

## Remaining work
PostGIS and distributed execution need verification. Organization and admin workflows are partial. Session management, deletion, restricted contact sharing, analytics, queue monitoring, provider integration, accessibility review, concurrency tests and deployment remain open. Do not use this build with real health data.

## Screenshots
[Desktop](docs/home-1440.png) · [Tablet](docs/home-768.png) · [Mobile](docs/home-390.png)
