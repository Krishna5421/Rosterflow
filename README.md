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

## Scheduling design questions

### 1. How are database relationships and data modelled?

Each `Company` owns its employees, clients, pods, operating rules, and monthly
rosters. A `Client` belongs to one company and stores its processes, public
holidays, and staffing requirements as JSON. An `Employee` belongs to one
company, can belong to a pod, and can have a current client and process.
`EmployeeHistory` and `ClientHistory` record changes over time. Foreign keys,
unique constraints, and indexes enforce company-scoped relationships and
lookups. Roster assignments are stored as JSON keyed by employee ID and day;
they are not separate assignment rows. The app's database tables use the
`rosterflow_` prefix.

### 2. How does roster generation work?

The generator considers dates in order, then clients and processes in input
order. It selects employees from the same company who match the process and
pass availability, employment-status, operating-calendar, weekly-off, and
consecutive-day checks. Required staffing uses the highest of the process
minimum, operating-rule minimum, and one employee. Candidates are ranked by
their current workload, weekend and holiday workload, assignment continuity,
consecutive-day run, and employee code for deterministic tie-breaking. A final
validation pass checks the result, and any unfilled staffing is returned as a
conflict instead of being hidden. The scheduler is a deterministic greedy
allocator, not a global optimization solver.

### 3. How do single-brand and multiple-brand companies work?

There is no separate `Brand` model: represent each brand as a `Client`. A
company with one brand creates one client; a company serving multiple brands
creates one client per brand, each with its own processes, holidays, and
staffing requirements. Employees are company-scoped and can be considered for
different clients when their current process allows it. The generator assigns
an employee to at most one client/process per day and favors continuity with
their current client and process.

### 4. How is employee unavailability handled?

Employees with `on_leave`, `resigned`, or `terminated` status are excluded;
`active` and `probation` employees are schedulable. The generator also checks
weekly off, shift availability, same-day assignments, and the operating rule's
maximum consecutive working days. **Current limitation:** there is no leave
model or leave-management API. The pure scheduling function accepts optional
date-specific `unavailability` input, but the normal database fetcher does not
provide it yet. Weekly off is currently treated as mandatory unavailable time
by the implementation, even though `Rules.md` currently labels it a
preference.

### 5. How are scheduling conflicts handled?

The generator returns structured conflicts when staffing cannot be filled or
the schedule input is inconsistent. A conflict includes its type, severity,
date, required and allocated counts, affected employees, and a suggested
action. Responses include client-safe descriptions and recipient metadata so
company and client views can show appropriate details. Managers can review
conflicts and update their status; a conflict does not silently reduce the
configured staffing requirement.

### 6. What is automated, and what stays under human control?

Managers trigger roster generation and receive a preview with assignments,
validation results, and conflicts. They can save a draft and adjust individual
employee/day assignments. Generation does not automatically publish a roster;
managers remain responsible for reviewing and approving the schedule.

### 7. How does the project scale?

The data model scopes operational records to a company, with indexes on common
company, status, and relationship lookups. The scheduling algorithm is pure
Python and processes dates, clients, processes, and employees in a predictable
sequence. This is suitable for the current application scale, but performance
has not been benchmarked for large workforces or many concurrent generation
requests. Larger deployments should measure query and scheduler costs, then
consider background jobs, caching, and an optimization solver if needed.

### 8. What could be improved next?

- Add leave requests and date-specific employee unavailability to the data
  model and scheduling API.
- Add an explicit skills or process-qualification model instead of relying on
  an employee's current process.
- Store contractual monthly hour limits and employee shift preferences.
- Make workload and weekend fairness weights configurable, and evaluate a
  constraint solver for larger scheduling problems.
- Add schedule notifications, richer approval history, and performance tests
  for larger companies.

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
