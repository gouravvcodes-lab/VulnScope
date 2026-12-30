# VulnScope

A full-stack security assessment and vulnerability management application demonstrating secure authentication, structured assessment workflows, remediation tracking, and PDF reporting.

## Features

- User registration and secure password hashing using PBKDF2.
- Session-based authentication with expiring and revocable tokens.
- User-specific target and assessment management.
- Modular fixture-based security assessment engine.
- Severity classification, evidence, security references and remediation guidance.
- Interactive dashboard and assessment history.
- Remediation status tracking and history.
- Downloadable PDF assessment reports.
- Login and registration rate limiting.
- Security response headers.
- 35 passing automated backend tests.

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | Next.js, React, TypeScript, Tailwind CSS |
| Backend | Python, FastAPI |
| Database | PostgreSQL 16 |
| ORM | SQLAlchemy |
| Database Driver | pg8000 |
| Migrations | Alembic |
| Infrastructure | Docker, Docker Compose, WSL 2 |
| Authentication | PBKDF2, opaque session tokens, HttpOnly cookies |
| Reporting | ReportLab |
| Testing | unittest, FastAPI TestClient |
| Version Control | Git |

## Architecture

```mermaid
flowchart TD
    U["Browser"] --> N["Next.js Frontend"]
    N -->|"Authenticated API requests"| F["FastAPI Backend"]
    F -->|"SQLAlchemy + pg8000"| P["PostgreSQL"]
    F --> S["Fixture Assessment Engine"]
    F --> R["ReportLab PDF Generator"]
    R --> D["Protected Local Report Storage"]
```

## Project Structure

```text
vulnscope/
├── backend/
│   ├── scanner/
│   ├── migrations/
│   ├── tests/
│   ├── auth.py
│   ├── security.py
│   ├── rate_limit.py
│   ├── dependencies.py
│   ├── database.py
│   ├── models.py
│   ├── targets.py
│   ├── scans.py
│   ├── findings.py
│   ├── dashboard.py
│   ├── reports.py
│   ├── main.py
│   └── requirements.txt
├── frontend/
│   └── src/
├── compose.yaml
├── .env.example
├── .gitignore
└── README.md
```

## Local Installation

### Prerequisites

- Python 3
- Node.js and npm
- Docker Desktop with WSL 2 on Windows
- Git

### 1. Configure the environment

For a fresh installation only:

```powershell
Copy-Item .env.example .env
notepad .env
```

Configure a strong local POSTGRES_PASSWORD. Never commit the real .env file.

### 2. Start PostgreSQL

```powershell
docker compose up -d
```

### 3. Start the backend

```powershell
cd backend

python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

### 4. Start the frontend

In a separate terminal:

```powershell
cd frontend
npm.cmd ci
npm.cmd run dev
```

### Local Services

| Service | Address |
|---|---|
| Frontend | http://localhost:3000 |
| Backend API | http://127.0.0.1:8000 |
| Process liveness | http://127.0.0.1:8000/health |
| Database readiness | http://127.0.0.1:8000/ready |
| Swagger documentation | http://127.0.0.1:8000/docs |
| PostgreSQL host port | 55432 |

## Demonstration Workflow

1. Create a test user account.
2. Register a demonstration target such as https://example.invalid/.
3. Confirm the assessment authorization checkbox.
4. Run the needs_review or hardened fixture.
5. Review findings and severity counts.
6. Update the remediation status.
7. Generate and download a PDF report.
8. Log out.

## Automated Testing

With PostgreSQL and the backend running:

```powershell
cd backend
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Latest verified result: 35 tests passed in 7.682 seconds.

Frontend verification:

```powershell
cd frontend
npm.cmd exec -- tsc --noEmit
npm.cmd run lint
npm.cmd run build
```

TypeScript, linting and production build completed successfully.

## Security Design

- Passwords are salted and hashed, not stored in plaintext.
- Session tokens are randomly generated and stored as hashes.
- Access requires a valid, unexpired session.
- Backend ownership checks protect user-specific records.
- Login and registration requests are rate-limited.
- Report downloads require authorization.
- Sensitive API responses use no-store caching directives.
- Security headers are configured at frontend and backend layers.

## Scope and Limitations

VulnScope is an educational and portfolio project. A separate, bounded cloud guest mode is supported; see the [deployment guide](docs/DEPLOYMENT.md). **Live Demo:** [Launch VulnScope](https://vulnscope-yi3y.onrender.com)

The assessment engine evaluates controlled fixture observations. It does not perform live website scanning or confirm real-world vulnerabilities.

Production deployment would require additional measures, including HTTPS, centralized rate limiting, email verification, password recovery, session maintenance, production-grade report storage, isolated test infrastructure, and a comprehensive security review.

## Learning Outcomes

This project demonstrates full-stack development, relational database design, REST API development, authentication, access control, automated testing, defensive security practices, and technical documentation.

## Application Screenshots

### Authentication
![Login](docs/screenshots/login.png)

### Vulnerability Dashboard
![Dashboard](docs/screenshots/dashboard.png)

### Assessment Findings
![Findings](docs/screenshots/findings.png)

### Finding Details and Remediation
![Remediation](docs/screenshots/remediation.png)

### Report Generation and History
![Reports](docs/screenshots/reports.png)

### PDF Security Report
![Report](docs/screenshots/report.png)


## Dependency Security Audit

Audit conducted on December 30, 2026.

- Frontend npm audit: zero known vulnerabilities reported.
- Backend pinned dependency audit: one known vulnerability in Pillow 13.0.0 (CVE-2026-137940), a dependency of ReportLab.
- No patched release was listed at the time of the audit.
- VulnScope does not directly use the affected ImageMath operations or accept user-uploaded images.
- The advisory will be monitored for a compatible security update.


