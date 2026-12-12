# HiiiFi Messenger

**Current status** — Initial repository setup. No application features have been implemented yet.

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
