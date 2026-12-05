# RosterFlow

RosterFlow is an employee scheduling and roster management app. The frontend
uses React, TypeScript, and Vite; the backend uses Django and Django REST
Framework; PostgreSQL is provided by Supabase.

## What it does

- Manage companies, clients, employees, pods, and operating rules.
- Track employee availability and view employee, client, and company rosters.
- Generate monthly roster drafts and review staffing conflicts.
- Sign in with Django session authentication and role-based permissions.

Scheduling behavior and known gaps are documented in [Rules.md](Rules.md).

## Requirements

- Python 3.12 or newer
- [uv](https://docs.astral.sh/uv/)
- Node.js 22.12 or newer and npm
- A PostgreSQL database; this project is configured for Supabase

## Configure the database

Copy `.env.example` to `.env`, then set your Django secret and Supabase
connection details. The `.env` file is ignored by Git.

Use the Supabase **session pooler** connection URI on port `5432` for
`DATABASE_SESSION_POOLER`. The app uses `DB_NAME` to select its database; this
project's existing deployment uses `django_app`.

```dotenv
DJANGO_SECRET_KEY=generate-a-long-random-secret
DJANGO_DEBUG=true
DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost
DATABASE_SESSION_POOLER=postgresql://postgres.<project-ref>:<password>@aws-1-<region>.pooler.supabase.com:5432/postgres
DB_NAME=django_app
DB_SSLMODE=require
```

If you use a new Supabase project, make sure the `django_app` database exists.
The `create_db` management command can create it when the connected database
user has permission.

## Run locally

Install the Python dependencies, apply migrations, and optionally load demo
data. The demo command creates 30 employees, 2 clients, 1 pod, operating rules,
and manager and employee login accounts. Set the passwords yourself:

```bash
uv sync
uv run python manage.py create_db
uv run python manage.py migrate
uv run python manage.py seed_demo --manager-password "<manager-password>" --agent-password "<agent-password>"
```

Start Django in one terminal:

```bash
uv run python manage.py runserver 127.0.0.1:8000
```

Start the React development server in another terminal:

```bash
cd frontend
npm ci
npm run dev
```

Open <http://127.0.0.1:5173>. Vite proxies `/api` requests to Django so the
frontend and API can use the same session and CSRF flow during development.

Demo login emails:

| Role | Email | Password |
|---|---|---|
| Manager | `ananya.sharma@demo.test` | The value passed to `--manager-password` |
| Employee / agent | `aarav.verma@demo.test` | The value passed to `--agent-password` |

The passwords are not stored in the seed file. The login uses Django accounts,
not Supabase Auth.

## Tests and checks

From the project root:

```bash
uv run python manage.py check
uv run python manage.py test
```

For frontend tests and a production build:

```bash
cd frontend
npm test
npm run build
```

## Deploy to Render

The root [render.yaml](render.yaml) defines a Docker-based Render Blueprint.
Push the repository to GitHub, create a Blueprint in Render, and provide
`DATABASE_SESSION_POOLER` when prompted. Use the Supabase session pooler URI
for the existing project. The Blueprint selects `DB_NAME=django_app` and
Render generates `DJANGO_SECRET_KEY`.

The Docker image builds the frontend, collects Django static files, applies
pending migrations on startup, and serves the React app and API from one
origin. For a custom domain, set `DJANGO_ALLOWED_HOSTS` and
`CSRF_TRUSTED_ORIGINS` in Render. The free web service plan may spin down when
idle.

## Main routes

The frontend uses hash-based routes:

- Employee: `#/employee/dashboard`, `#/employee/profile`,
  `#/employee/availability`, `#/employee/roster`, `#/employee/conflicts`
- Client: `#/client/dashboard`, `#/client/details`, `#/client/processes`,
  `#/client/holidays`, `#/client/roster`, `#/client/conflicts`
- Company: `#/company/dashboard`, `#/company/employees`, `#/company/clients`,
  `#/company/pods`, `#/company/rules`, `#/company/rosters`,
  `#/company/rosters/generate`, `#/company/conflicts`
- Roster detail: `#/company/rosters/<id>`

The Django API is mounted at `/api/`. It includes authentication, employee
and availability management, client and process management, pods, operating
rules, rosters, dashboards, and conflict reporting. API authentication uses
Django sessions and CSRF protection.

## Database tables

RosterFlow's app tables use the `rosterflow_` prefix, for example
`rosterflow_employee`, `rosterflow_client`, and `rosterflow_roster`. Django's
built-in authentication and session tables keep their standard names.
