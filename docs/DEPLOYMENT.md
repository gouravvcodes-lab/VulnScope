# Deploy the VulnScope public demo

This is an educational deployment, not a production vulnerability scanner.
Use a NEW PostgreSQL database with synthetic data; never connect the deployed
demo to your personal/local database.

## Architecture

Browser → Next.js on Vercel (HTTPS) → FastAPI on Render (HTTPS) → PostgreSQL on Neon (verified TLS).

Next.js holds the backend proxy key server-side, never in a NEXT_PUBLIC variable.
Each guest receives an isolated 30-minute session with a fixed synthetic target
and a completed sample assessment. Guests can run the two fixture profiles,
view findings, change remediation statuses and download reports. Account
registration, arbitrary targets and free-text notes are disabled in demo mode.
The database stores demo PDF bytes so Render filesystem restarts do not lose them.
Expired guest data is removed during subsequent guest creation, not by a timer.
The limits are 40 guest records, 10 guest launches/minute per backend process,
8 assessments (including the seeded sample), 8 reports and 40 updates per guest.
The existing local authenticated workflows and file-based reports are unchanged.

## 1. Local verification

From your Windows repository, make sure the local database is running. Stop the
old backend and run the migration from the backend directory:

```powershell
cd backend
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
```

In a separate terminal, run the suite (Day 2/3 tests use the running API):

```powershell
cd backend
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
cd ..\frontend
npm.cmd exec -- tsc --noEmit
npm.cmd run lint
npm.cmd run build
```

Do not set cloud variables during these tests. Review the changes, commit and push.
Review the dependency audit before making a public deployment.

## 2. Create the cloud database

Sign in to https://console.neon.tech/ with your chosen account. Create a new
project named VulnScope Demo on the Free plan if available. Choose a nearby
region and create a fresh database. From Connect, select a direct connection
(not a pooled one), and copy its PostgreSQL connection URL into Render's secret
environment variable later. Do not put the URL in Git, screenshots, frontend
config or chat. The backend converts libpq URL options to pg8000 settings and
requires verified TLS. Neon offers monthly quotas and idle compute suspension;
check current limits before choosing the plan.

## 3. Generate a proxy key

In your local PowerShell terminal, from the repository root:

```powershell
$proxyKey = & .\backend\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
$proxyKey | Set-Clipboard
```

Keep the same value for Render and Vercel. Paste directly into the dashboards;
don't share it. Keep the terminal open until both are configured.

## 4. Render backend

Open https://dashboard.render.com/ and create a Web Service from the GitHub
VulnScope repository. Select branch master, root directory backend, and
runtime Python 3. Use a region near the database. Choose the Free instance
if available (do not select paid without reviewing costs).

- Build Command: `pip install -r requirements.txt`
- Start Command: `alembic upgrade head && uvicorn main:app --host 0.0.0.0 --port $PORT`
- Health Check Path: `/ready`
- Environment variable: `DATABASE_URL` = direct Neon database URL
- Environment variable: `VULNSCOPE_DEMO_MODE` = `true`
- Environment variable: `VULNSCOPE_PROXY_KEY` = generated key
- Optional Python version: set `PYTHON_VERSION` to the fully qualified version
  you tested locally, or use Render's supported runtime after testing the build.

Use one Uvicorn worker (the existing in-memory rate limiter is process-local).
Wait until deployed. Open the Render service's HTTPS URL plus /ready; expect
a JSON response indicating that the database is connected. /dashboard without
the proxy key must return 403. Do not distribute the backend URL as the demo.

## 5. Vercel frontend

Open https://vercel.com/new and import the same GitHub repository. Set root
directory to frontend, framework Next.js, Node.js 24.x, branch master. Use
Vercel's standard Next.js build and install settings.

Before deploying, set Production environment variables:

- `VULNSCOPE_API_URL` = Render's HTTPS origin, no path or trailing slash
- `VULNSCOPE_DEMO_MODE` = `true`
- `VULNSCOPE_PROXY_KEY` = exactly the same key as Render

Never prefix the proxy key with NEXT_PUBLIC_. Keep preview deployments private
or separately configured. Deploy, then copy the actual Vercel production URL.
After configuring both services, clear the clipboard and remove the PowerShell
variable with `Remove-Variable proxyKey; Set-Clipboard -Value ""`.

## 6. Public smoke test before sharing

- Open the Vercel URL in an incognito window, choose Launch interactive demo.
- Check the initial findings, run both fixture profiles, edit a remediation
  status, open its history and generate/download a PDF.
- Open a different browser profile; verify it receives a new isolated workspace.
- Log out; confirm the prior session cannot access protected resources.
- Verify the Render API returns 403 without the server proxy key.
- Check provider logs, build status, plan limits and the latest dependency audit.
- Add the verified live-demo URL to README and LinkedIn. Do not claim real
  website scanning, commercial production readiness or permanent free hosting.

Free Render services can take about a minute to wake after idle time;
the demo may temporarily fail and need a retry. Neon has usage limits and
can pause compute when idle. Review terms and usage limits for all services.
This implementation limits ordinary demo usage but is not comprehensive
DoS protection. Production operation would require distributed abuse controls,
monitoring, separately scheduled cleanup, dependency remediation, and a
professional security review.

Official references:
- https://render.com/docs/deploy-fastapi
- https://render.com/docs/free
- https://neon.com/docs/introduction/plans
- https://vercel.com/docs/frameworks/full-stack/nextjs
