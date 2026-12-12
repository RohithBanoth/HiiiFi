# HiiiFi Messenger

**Current status** — React welcome page, FastAPI health checks and PostgreSQL connection setup. No user tables or authentication flows yet.

## Run locally

Use Python 3.12, PostgreSQL and Node.js 22.12+ with npm. Open two PowerShell terminals at the repository root.

### Terminal 1 — Backend setup

```powershell
cd backend
if (!(Test-Path venv)) { python -m venv venv }
.\venv\Scripts\python.exe -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

1. Start PostgreSQL on `localhost:5432`. In pgAdmin, connect as `postgres`. Check the database list and run `CREATE DATABASE hifi_project_db;` from the postgres database only if the target is missing.
2. Keep the local `DATABASE_URL` from the template. Put your PostgreSQL password in `DATABASE_PASSWORD` in `backend/.env`, using single quotes. SQLAlchemy handles URL special characters. System environment variables take precedence.
3. For a new installation, generate a local secret with the command below. It fills an empty key without displaying it. Keep the file private. Never put actual credentials in `.env.example`.
4. The template sets `JWT_ALGORITHM` to HS256, `ACCESS_TOKEN_EXPIRE_MINUTES` to 30 and `OTP_EXPIRY_MINUTES` to 10. These are placeholders for future features. Leave SMTP host, user, password and sender blank for now. Port 587 is a placeholder.

```powershell
.\venv\Scripts\python.exe -c "from pathlib import Path; import secrets; p=Path('.env'); s=p.read_text(encoding='utf8'); p.write_text(s.replace('JWT_SECRET_KEY=\n','JWT_SECRET_KEY='+secrets.token_urlsafe(48)+'\n'), encoding='utf8')"
```

### Verification and migrations

From `backend/`, run the isolated tests and check the current database revision.

```powershell
.\venv\Scripts\python.exe -m pytest -q
.\venv\Scripts\python.exe -m alembic current
```

An empty revision list is expected initially. Alembic uses the same engine and metadata as FastAPI. When migrations exist, review the history with `.\venv\Scripts\python.exe -m alembic history` and apply approved revisions with `.\venv\Scripts\python.exe -m alembic upgrade head`.

### Start FastAPI

```powershell
.\venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

[Application health](http://127.0.0.1:8000/health) checks the API independently. [Database health](http://127.0.0.1:8000/health/db) runs `SELECT 1` and returns HTTP 200 on success or 503 if PostgreSQL is unavailable.

### Terminal 2 — React

```powershell
cd frontend
npm.cmd ci
npm.cmd run dev
```

Run `npm.cmd ci` on first setup and when the lockfile changes. Open the URL printed by Vite (normally http://localhost:5173). The page checks the backend on load. Select **Check connection** to repeat the check. Stop each server with Ctrl+C.

### Production build

Run `npm.cmd run build` inside `frontend/` to generate `dist/`. Run `npm.cmd run preview` to preview it locally. Vite proxies `/health` to FastAPI at `127.0.0.1:8000` during development and preview. A production web server must also forward `/health` to FastAPI.

## Project objective

Build a WhatsApp-like messenger from scratch while learning Python backend development, software architecture and production-grade development practices. Develop one feature at a time and keep the backend and frontend separate.

## Planned technology stack

| Area | Technologies |
| --- | --- |
| Backend | Python, FastAPI |
| Frontend | React, Vite, JavaScript, CSS |
| Database and data access | PostgreSQL, SQLAlchemy |
| Authentication | JSON Web Tokens (JWT) |
| Real-time messaging | WebSockets |
| Audio calling | WebRTC |
| Version control and collaboration | Git, GitHub |

## Feature branch workflow

1. Define the feature requirements. Starting with Sign In, review and approve both designs below before creating a branch.
2. Switch to `main`, pull the latest changes and create a branch named `feature/feature-name`. Keep `main` stable by developing only on the feature branch.
3. Explain the approach, implement only the requested feature and walk through the backend files, functions and execution flow.
4. Test normal use and edge cases, then review the code.
5. Get approval before committing and before pushing the feature branch to GitHub. Open a pull request and merge into `main` only after approval.
6. Update the architecture documents to match the implementation. Prepare a revision summary and a short demo explanation. Wait for approval before starting the next feature.

## Architecture and design

Starting with Sign In, keep each feature's designs together under `docs/architecture/<feature-name>/`.

### High-Level Design (HLD)

Explain what the feature does and why the chosen technologies fit. Draw an architecture diagram showing each component's responsibilities and how data moves between the frontend, backend, database and any external services.

### Low-Level Design (LLD)

Describe how a request is processed step by step. Specify API endpoints, HTTP methods, requests, responses, database tables, constraints and relationships. Map each step to Python files, classes and functions. Use sequence diagrams and flowcharts to show validation, authentication, authorization, successful results and error handling.
