# HiiiFi Messenger

**Current status** — Initial setup includes a FastAPI health check and a React welcome page.

## Run locally

Use Python 3.12 and a recent Node.js release (22.12+ recommended) with npm. Open two PowerShell terminals at the repository root.

### Terminal 1 — FastAPI

```powershell
cd backend
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Skip environment creation and installation on subsequent runs unless dependencies change.
Open [the health endpoint](http://127.0.0.1:8000/health) to check for `{"app":"HiiiFi Messenger","status":"ok"}`.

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
