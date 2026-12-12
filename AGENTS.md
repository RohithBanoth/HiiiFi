# HiiiFi Messenger

## 1. Project Objective

Build a WhatsApp-like messenger application from scratch while learning Python backend development, software architecture and production-grade development practices.

## 2. Technology Stack

- Backend: Python, FastAPI
- Frontend: React, Vite, JavaScript, CSS
- Database: PostgreSQL, SQLAlchemy
- Authentication: JWT
- Real-time communication: WebSockets
- Audio calling: WebRTC
- Version control: Git and GitHub

## 3. Project Structure

Maintain separate backend and frontend directories.

The backend/app/ directory will gradually contain the following Python modules:

- main.py
- database.py
- models.py
- schemas.py
- auth.py
- security.py
- users.py
- chat.py
- realtime.py

Maintain the React + Vite application inside frontend/.

Create files only when required by the corresponding feature. Do not generate the entire application at once.

## 4. Git Development Workflow

- Always keep the main branch stable.
- Create a separate feature branch from the updated main branch for every feature.
- Follow the naming convention feature/feature-name.
- Never implement application features directly on main.
- Implement only the requested feature.
- Review and test the implementation.
- Commit changes after my approval.
- Push the feature branch to GitHub.
- Create a pull request.
- Merge into main after my approval.
- Switch back to main and pull the latest changes before starting the next feature.

## 5. Architecture-Driven Development

Starting from the Sign In feature, follow this process for every feature:

1. Requirement analysis.
2. High-Level Design (HLD).
3. Low-Level Design (LLD).
4. Architecture review and approval.
5. Feature branch creation.
6. Code implementation.
7. Code explanation.
8. Functional and edge-case testing.
9. Code review.
10. Git commit and push.
11. Pull request and merge.
12. Documentation and revision.

## 6. High-Level Design Requirements

- Feature objective.
- Overall architecture diagram.
- Components involved.
- Component responsibilities.
- Communication between frontend, backend, database and external services.
- Overall data flow.
- Technology selection and reasons.

## 7. Low-Level Design Requirements

- API endpoints and HTTP methods.
- Request and response structures.
- Database table design.
- Columns, constraints and relationships.
- Python files, functions and classes.
- Detailed execution flow.
- Sequence diagrams and flowcharts.
- Input validations.
- Authentication and authorization.
- Exception handling.
- Success and failure scenarios.

Maintain feature-wise architecture documentation inside docs/architecture/.

Update the architecture documents to match the actual implementation.

## 8. Coding and Security Rules

- Maintain clean and modular code.
- Avoid unnecessary complexity and dependencies.
- Never hardcode credentials.
- Use environment variables for sensitive configuration.
- Never commit .env, venv, node_modules, **pycache**, generated certificates, sensitive uploads or build artifacts.
- Implement appropriate input validation and error handling.

## 9. Learning Rules

- My primary focus is backend development.
- Generate a modern and user-friendly frontend using React and Vite.
- Explain the implementation approach before writing code.
- Explain every backend file created or modified.
- Explain important functions and classes in simple English.
- Explain the complete backend execution flow.
- Teach one concept at a time.
- Provide a revision summary with filenames and execution steps.
- Provide a fluent English explanation for feature demonstrations.
- Do not proceed to the next feature without my approval.
- Do not commit, push or merge without my approval.

## Current Task

Create only the AGENTS.md file using these instructions.

Do not create application directories, install dependencies, create feature branches, implement application code or commit any changes.

After creating the file, confirm its location and summarize the instructions.