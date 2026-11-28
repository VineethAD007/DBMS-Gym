# Gym Management System

A step-by-step academic project for a gym management web application.

## Technology

- Frontend: HTML, CSS, and JavaScript
- Backend: Python and Flask
- Database: PostgreSQL
- Database client: DBeaver Community Edition

The frontend and backend are kept in separate folders. The Flask API starter
and PostgreSQL connection utility are in `backend/`; the normalized relational
schema and demonstration SQL are in `database/`.

## Prerequisites

- Python 3.10 or later
- PostgreSQL
- DBeaver Community Edition (optional, for viewing and managing PostgreSQL)

## Setup

Run these commands from the `gym-management-system` project folder in
PowerShell:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item backend\.env.example backend\.env
```

If PowerShell prevents environment activation, either allow scripts for the
current terminal with `Set-ExecutionPolicy -Scope Process -ExecutionPolicy
RemoteSigned` or call `.venv\Scripts\python.exe` directly instead of activating
the environment.

## PostgreSQL setup

1. Download and install PostgreSQL for Windows from
   [postgresql.org/download/windows](https://www.postgresql.org/download/windows/).
   During installation, set and remember a password for the PostgreSQL
   `postgres` user. This is the PostgreSQL server password, not a value to put
   in source code.
2. Ensure the PostgreSQL service is running. The default local connection
   settings are host `localhost` and port `5432`.
3. Create a database named `gym_management`. You can create it from DBeaver
   after connecting, or with `createdb -U postgres gym_management` in a
   PostgreSQL command prompt.
4. Edit `backend\.env` and set `PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER`, and
   `PGPASSWORD` to match your local PostgreSQL installation. The `.env` file
   is ignored by Git and must not be committed.

## Create and populate the database

Run the scripts in order against the `gym_management` database:

1. In DBeaver, connect to `gym_management`, right-click the connection, and
   choose **SQL Editor → Open SQL Console**.
2. Open `database/schema.sql` in the SQL editor and execute it as a script. It
   creates the tables, constraints, and indexes. Run it once in an empty
   database.
3. Open and execute `database/seed.sql` to add the demonstration records. The
   seed is intended for a fresh database and should be run once.
4. Optionally execute `database/documentation.sql` to add descriptions visible
   in PostgreSQL metadata, then refresh the database navigator.
5. Open `database/queries.sql` and run individual statements to demonstrate
   member, membership, payment, attendance, and workout reports.

The seed intentionally does not create an admin login. Generate a one-way
password hash in the Python application before inserting an admin; never store
a plain-text password in SQL or source control. The schema and relationship
notes are also documented in `database/documentation.sql`.

## Connect with DBeaver Community Edition

1. Install and open DBeaver Community Edition from
   [dbeaver.io/download](https://dbeaver.io/download/).
2. Select **Database → New Database Connection**, choose **PostgreSQL**, and
   select **Next**.
3. Enter host `localhost`, port `5432`, database `gym_management`, and the
   PostgreSQL username and password configured above.
4. If prompted, allow DBeaver to download the PostgreSQL driver.
5. Select **Test Connection**, then **Finish**. The database will appear in
   DBeaver's Database Navigator. After running `database/schema.sql`, refresh
   the connection to see the tables.

## Run and test the Flask API

Start the development server from the project folder:

```powershell
python -m flask --app backend.app:create_app run --debug
```

Open `http://127.0.0.1:5000/api/health`. A successful response is:

```json
{"service": "gym-management-api", "status": "ok"}
```

Run the starter tests with:

```powershell
python -m pytest
```

## API routing

The Flask application exposes these database-backed route groups:

- `GET /api/members`, `GET /api/members/<member_id>`
- `GET /api/trainers`, `GET /api/trainers/<trainer_id>`
- `GET /api/memberships`, `GET /api/memberships/plans`,
  `GET /api/memberships/<membership_id>`, and
  `POST /api/memberships`
- `GET /api/payments` and `POST /api/payments`
- `GET /api/attendance`, `POST /api/attendance`, and
  `PATCH /api/attendance/<attendance_id>/check-out`
- `GET /api/workouts`, `GET /api/workouts/<workout_id>`,
  `POST /api/workouts`, and
  `POST /api/workouts/<workout_id>/exercises`
- `POST /api/auth/login`, `POST /api/auth/logout`, and
  `GET /api/auth/me`

Set `FLASK_SECRET_KEY` in `backend/.env` to a long random value before using
login sessions. No admin credentials are seeded. Create an admin from the
application or insert an account whose `password_hash` is generated with
Werkzeug's `generate_password_hash`; never insert a plain-text password.

## Create the first administrator

Run this command from the project root:

```powershell
.\backend\.venv\Scripts\python.exe -m backend.create_admin
```

Enter an admin username and email, then enter and confirm the password
securely. The password is not printed or passed on the command line. The
script validates the inputs, hashes the password with Werkzeug, and inserts
the account. It stops without inserting anything if that username or email
already exists.

After creating the account, open `http://127.0.0.1:5000` and log in with
either the username or email and the password you entered.

## Provision existing member or coach login credentials

Use this for existing rows in `members` or `trainers`; it does not create
new gym records:

```powershell
.\backend\.venv\Scripts\python.exe -m backend.provision_account --role member --identifier member@example.com
.\backend\.venv\Scripts\python.exe -m backend.provision_account --role coach --identifier coach@example.com
.\backend\.venv\Scripts\python.exe -m backend.provision_account --role admin --identifier admin_username
```

The command securely prompts for and confirms a password. A member account
uses the member email or member ID, a coach account uses the trainer email,
and an admin account uses its username or email.

## Recreate demo accounts from GitHub

The repository includes [backend/create_demo_accounts.py](backend/create_demo_accounts.py),
which creates or updates the names `coach1` through `coach3`, `member1`
through `member5`, and `admin1`. It also assigns members 1–4 to coaches 1–3.
Member5 remains unassigned.

Passwords are supplied only when running the script; they are never
hardcoded or committed. Set the environment variables for the exact credentials
you want to use, then run:

```powershell
$env:DEMO_ADMIN_PASSWORD = "<choose-admin1-password>"
$env:DEMO_COACH1_PASSWORD = "<choose-coach1-password>"
$env:DEMO_COACH2_PASSWORD = "<choose-coach2-password>"
$env:DEMO_COACH3_PASSWORD = "<choose-coach3-password>"
$env:DEMO_MEMBER1_PASSWORD = "<choose-member1-password>"
$env:DEMO_MEMBER2_PASSWORD = "<choose-member2-password>"
$env:DEMO_MEMBER3_PASSWORD = "<choose-member3-password>"
$env:DEMO_MEMBER4_PASSWORD = "<choose-member4-password>"
$env:DEMO_MEMBER5_PASSWORD = "<choose-member5-password>"

.\backend\.venv\Scripts\python.exe -m backend.create_demo_accounts
```

## Render deployment and database migration

The repository includes `Procfile` and `render.yaml` for Gunicorn deployment.
Set these environment variables in Render:

- `FLASK_SECRET_KEY`: a long random secret
- `SESSION_COOKIE_SECURE=true`
- `DATABASE_URL`: the PostgreSQL external or internal connection URL, or set
  the existing `PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER`, and `PGPASSWORD`
  variables

After deploying a new version, run the additive SQL migrations once in the
Render PostgreSQL database using DBeaver or the PostgreSQL SQL console:

1. `database/migrations/001_multi_role_auth.sql`
2. `database/migrations/002_workout_progress.sql`

The migrations use `IF NOT EXISTS` and additive `ALTER TABLE` operations.
They do not recreate or delete existing tables or data.

## Test Python-to-PostgreSQL connectivity

With PostgreSQL running, the `gym_management` database created, and
`backend\.env` configured, run this from the project folder:

```powershell
python -c "from backend.database import get_db_connection; conn = get_db_connection(); print('PostgreSQL connection successful:', conn.execute('SELECT 1').fetchone()[0]); conn.close()"
```

This opens a real PostgreSQL connection using the environment variables and
executes `SELECT 1`. It does not create or modify any tables. Connection errors
are reported by psycopg with details useful for troubleshooting.

## Project layout

```text
gym-management-system/
├── .vscode/                 # VS Code Flask launch configuration
├── backend/
│   ├── routes/              # API route modules
│   ├── utils/               # Shared backend utilities
│   ├── app.py               # Flask application factory
│   ├── config.py            # Flask and environment configuration
│   ├── database.py          # PostgreSQL connection helper
│   └── requirements.txt
├── database/                # Schema, demo data, queries, and documentation
├── frontend/                # Static HTML, CSS, and JavaScript
└── tests/                   # Starter backend tests
```
