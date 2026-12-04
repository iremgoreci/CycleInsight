# CycleInsight

CycleInsight is a menstrual cycle tracking and analysis application. Users record their cycles, daily wellbeing check-ins and symptoms in a Flutter mobile app; a FastAPI backend stores the data in PostgreSQL and turns it into cycle statistics, phase-based summaries, predictions and plain-language insights.

The project is under active development. It is a working MVP, not a released product (see [Roadmap](#roadmap)).

## Table of Contents

1. [Project Overview](#project-overview)
2. [My Contribution](#my-contribution)
3. [Features](#features)
4. [Tech Stack](#tech-stack)
5. [Architecture](#architecture)
6. [Project Structure](#project-structure)
7. [Getting Started](#getting-started)
8. [Database Migrations](#database-migrations)
9. [Running Tests](#running-tests)
10. [Security and Privacy](#security-and-privacy)
11. [Roadmap](#roadmap)

## Project Overview

Most cycle trackers store dates. CycleInsight also analyses what the user records:

- **Cycles**: start and end dates of each period.
- **Daily check-ins**: bleeding, mood, pain, sleep quality and stress on fixed scales, plus an optional note.
- **Symptoms**: selected from a predefined list and linked to a daily check-in.

From this data the backend calculates cycle length statistics, regularity, trends, the current cycle day and phase, the next expected period, an estimated ovulation window, symptom patterns by phase and correlations between wellbeing measures. All results come from a single authenticated endpoint, `GET /analysis`.

The analysis is rule-based and statistical. It does not use machine learning, and it does not provide medical diagnoses; the app states this to the user.

The user interface is in Turkish. The localization setup is ready for more languages.

## My Contribution

My main responsibility in CycleInsight is the **backend**. The Git history shows the work in this order:

- **Data model and PostgreSQL**: designed the relational schema (`users`, `cycles`, `daily_logs`, `symptom_types`, `daily_log_symptoms`) and implemented it with SQLAlchemy 2.0 models. Data integrity is enforced in the database with foreign keys, `ON DELETE CASCADE`, UNIQUE constraints (one check-in per user per day, no duplicate symptom links) and CHECK constraints.
- **REST API with FastAPI**: built the endpoints for registration, users, cycles, daily check-ins, symptom types and symptom links, with a CRUD layer and Pydantic schemas for request validation (date order, value ranges, note length) and response models.
- **Authentication and authorization**: implemented bcrypt password hashing, JWT access tokens with the OAuth2 password flow, the `get_current_user` dependency, and per-user ownership checks on every query, so users can only reach their own records.
- **Frontend–backend integration**: connected the Flutter app to the FastAPI backend, covering the API contract, the authentication flow and the data exchanged between the app and the API.
- **Analysis layer**: wrote the `app/analysis` package as pure Python functions: data preparation, cycle statistics, age-based regularity, trend regression, bleeding and wellbeing metrics, phase assignment, symptom-by-phase analysis, predictions with a confidence score, Spearman correlations and rule-based insight generation. I also hardened it against edge cases such as empty or insufficient data and non-finite statistical results.
- **Testing**: wrote the pytest suite in `backend/tests` for the analysis modules and their edge cases.
- **Database migrations**: introduced Alembic. A baseline revision reproduces the existing hand-written schema exactly, and an idempotent seed revision adds the default symptom types. I verified both on a separate test database (fresh install, re-runs, downgrade/upgrade, schema diff, `alembic check`) before moving the existing database to Alembic without data loss (`stamp` + `upgrade`). AI tools (Claude) assisted with this work, as recorded in the commit's `Co-Authored-By` trailer. I remained responsible for the implementation and its verification: I approved each step, reviewed the changes and confirmed the test results before the existing database was migrated.

The Flutter frontend is part of the project, but frontend development is not my primary responsibility.

## Features

### Accounts and authentication
- Registration with first name, last name, email, password and date of birth
- Login with JWT bearer tokens (OAuth2 password flow)
- Passwords hashed with bcrypt
- `GET /me`, `PUT /me` and `DELETE /me` for the current user
- Every query is scoped to the authenticated user; one user cannot read or modify another user's data

### Tracking
- Create, list, update and delete cycles (`end_date` may be left open for the current period)
- Create, list, update and delete daily check-ins, at most one per user per day
- Link symptoms from a predefined list to a check-in; duplicate links are rejected by the database
- Validation of dates and value ranges in the API (Pydantic) and in the database (CHECK and UNIQUE constraints)

### Analysis (`GET /analysis`)

All results are computed on request from the user's stored records (`app/analysis/`). Metrics that need more data than is available are returned as `null`.

- **Cycle statistics**: cycle lengths are the day differences between consecutive cycle start dates. From them the backend reports the mean, median, sample standard deviation (two or more lengths), range, and absolute differences between consecutive cycles.
- **Regularity**: compares the range of cycle lengths with age-specific limits based on FIGO guidance (at most 9 days for ages 18–25 and 42–45, at most 7 days for ages 26–41). The result is `regular` or `irregular`; it is `not_assessed` for other ages and `insufficient_data` with fewer than two cycle lengths.
- **Cycle length trend**: linear regression (`scipy.stats.linregress`) of cycle length against cycle number, reporting slope, R² and p-value. It needs at least three cycle lengths.
- **Predictions**
  - Estimated cycle length: the rounded median of past cycle lengths.
  - Next period: the latest start date plus the estimated cycle length.
  - Ovulation: assumes a fixed 14-day luteal phase, so the ovulation day is the estimated cycle length minus 14. The estimated ovulation date and a window of ±3 cycle days around it are derived from that.
- **Prediction confidence**: a heuristic score, not a statistical probability. It adds a data-quantity part (0.1 for one or two cycle lengths, 0.3 for three to five, 0.5 for six or more) and a consistency part based on the range of cycle lengths (0.5 for at most 3 days, 0.3 for at most 7 days, 0.1 otherwise; 0 with a single length). Tiers: `high` at 0.8 or more, `medium` at 0.5 or more, otherwise `low`.
- **Current phase**: the current cycle day is counted from the latest cycle start (day 1 = start date). The phase is:
  - `menstrual` up to the latest recorded period length (only when that cycle has an end date)
  - `follicular` before the estimated ovulation day
  - `ovulatory` on the estimated ovulation day
  - `luteal` after it
- **Phase-based analysis**: each check-in and symptom is assigned to a phase with the same rules, using the cycle it falls in, the estimated ovulation day and the latest recorded period length. Check-ins dated before the first recorded cycle are skipped. The backend then reports per-phase averages of mood, pain, sleep and stress, and a per-symptom phase distribution.
- **Bleeding**: across all check-ins, the number of days with bleeding above 0, the average, median and peak of those levels, and an intensity score (their sum).
- **Wellbeing**: for mood, pain, sleep quality and stress: average, median, minimum, maximum and a linear trend (slope, R², p-value) over check-ins in date order (at least three check-ins).
- **Symptoms**: for each logged symptom: the dates, count, occurrence rate (count divided by the number of check-ins), distribution across phases and the most common phase.
- **Correlations**: Spearman rank correlation (`scipy.stats.spearmanr`) with p-value for sleep quality vs. mood and stress vs. pain, using values from the same check-in (at least three check-ins).
- **Insights**: short messages, each with a type and a `low` or `medium` priority, generated by fixed rules:
  - cycle regularity
  - a cycle length or wellbeing trend with R² ≥ 0.5 and p ≤ 0.05
  - the estimated cycle length with its confidence tier
  - an average or peak bleeding level of 4 or more
  - symptoms recorded at least twice, with their most common phase
  - correlations with |ρ| ≥ 0.5 and p ≤ 0.05

### Mobile app (Flutter)
- **Today**: cycle dial with the current day and phase, upcoming dates and today's check-in
- **Journal**: check-in history, plus forms to add or edit a check-in with symptoms
- **Insights**: analysis report with a cycle length chart and the generated insights
- **Cycle history**: add, edit and delete periods
- **Learn**: an overview of the four cycle phases, with a page for each
- Login, registration and an account sheet with sign-out
- The session is restored on startup; an expired token returns the user to the login screen
- Turkish localization, including localized dates, numbers and error messages

## Tech Stack

| Layer | Technologies |
|---|---|
| Backend | Python 3.11, FastAPI, Uvicorn, Pydantic v2 |
| Database | PostgreSQL 17, SQLAlchemy 2.0 (ORM), psycopg 3, Alembic |
| Auth | PyJWT (HS256), bcrypt, python-dotenv |
| Analysis | Python `statistics`, SciPy (`linregress`, `spearmanr`), NumPy |
| Mobile | Flutter (Dart SDK ^3.12), Riverpod, go_router, Dio, flutter_secure_storage, intl / gen-l10n |
| Testing | pytest, flutter_test |

Exact backend versions are pinned in [`backend/requirements.txt`](backend/requirements.txt); Flutter dependencies are in [`frontend/pubspec.yaml`](frontend/pubspec.yaml).

## Architecture

```text
┌──────────────────────────┐   HTTP + JSON    ┌─────────────────────────────┐        ┌──────────────┐
│ Flutter app              │  Bearer JWT      │ FastAPI backend             │  SQL   │ PostgreSQL   │
│  screens → state         │ ───────────────► │  api/routes → crud → models │ ─────► │ (Alembic-    │
│  (Riverpod) → services   │ ◄─────────────── │  analysis/ (pure Python)    │ ◄───── │  managed)    │
│  → ApiClient (Dio)       │                  │  core/ (JWT, auth deps)     │        │              │
└──────────────────────────┘                  └─────────────────────────────┘        └──────────────┘
```

**Backend layers**
- `api/routes/`: HTTP endpoints. Authentication is enforced with the `get_current_user` dependency.
- `crud/`: database access. Every query filters by the current user's ID.
- `models/`: SQLAlchemy models, kept identical to the migrated schema (verified with `alembic check`).
- `schemas/`: Pydantic request and response models.
- `analysis/`: pure functions with no database access. `analysis_service.analyze_user_data()` combines them into the `/analysis` response, and `insight_generation.py` turns the results into messages.

**Frontend layers**
- `data/`: the API client (adds the bearer token and handles 401 responses), services for each resource, and JSON models.
- `state/`: Riverpod providers for auth, cycles, check-ins, symptoms and analysis.
- `screens/` and `widgets/`: the UI. The router redirects based on the authentication state.
- `l10n/`: ARB-based localization. `app_tr.arb` is the template.

### API endpoints

| Method | Path | Auth | Description |
|---|---|---|---|
| POST | `/users` | – | Register |
| POST | `/login` | – | Get an access token (form fields `username` = email, `password`) |
| GET / PUT / DELETE | `/me` | ✔ | Current user |
| GET / POST | `/cycles` | ✔ | List / create cycles |
| GET / PUT / DELETE | `/cycles/{cycle_id}` | ✔ | Single cycle |
| GET / POST | `/daily_logs` | ✔ | List / create daily check-ins |
| GET / PUT / DELETE | `/daily_logs/{daily_log_id}` | ✔ | Single check-in |
| GET / POST | `/daily_log_symptoms` | ✔ | List / create symptom links |
| GET / DELETE | `/daily_log_symptoms/{daily_log_symptom_id}` | ✔ | Single symptom link |
| GET | `/symptom_types`, `/symptom_types/{symptom_type_id}` | – | Predefined symptom list |
| GET | `/analysis` | ✔ | Full analysis for the current user |

Interactive API documentation is available at `http://127.0.0.1:8000/docs` while the backend is running.

## Project Structure

```text
CycleInsight/
├── backend/
│   ├── alembic.ini                 # Alembic config (no credentials)
│   ├── migrations/
│   │   ├── env.py                  # reads DATABASE_URL via app.db.database
│   │   └── versions/
│   │       ├── 0001_baseline.py            # full schema
│   │       └── 0002_seed_symptom_types.py  # default symptom list
│   ├── app/
│   │   ├── main.py                 # FastAPI app and router registration
│   │   ├── api/routes/             # auth, user, cycle, daily_log, daily_log_symptom, symptom_type, analysis
│   │   ├── analysis/               # cycle, bleeding, wellbeing, symptom, phase, prediction,
│   │   │                           # correlation, data_preparation, insight_generation, analysis_service
│   │   ├── core/                   # security.py (bcrypt, JWT), dependencies.py (current user)
│   │   ├── crud/                   # database operations per resource
│   │   ├── db/                     # engine, session, Base
│   │   ├── models/                 # SQLAlchemy models
│   │   └── schemas/                # Pydantic schemas
│   ├── scripts/
│   │   └── seed_test_data.py       # optional synthetic QA data for a test user
│   ├── tests/                      # pytest suite for the analysis layer
│   └── requirements.txt
│
└── frontend/
    ├── lib/
    │   ├── main.dart, app.dart
    │   ├── core/                   # api_config, router, theme, errors, formatters
    │   ├── data/                   # api client, token storage, models, services
    │   ├── state/                  # Riverpod providers
    │   ├── screens/                # home, daily_logs, analysis, cycles, learn, auth, shell, splash
    │   ├── widgets/                # cycle dial, charts, shared UI components
    │   └── l10n/                   # app_tr.arb and generated localizations
    ├── test/                       # widget, localization and live API tests, fixtures
    ├── l10n.yaml
    └── pubspec.yaml
```

## Getting Started

The commands below are for **Windows PowerShell**. Run backend commands from the `backend` folder and Flutter commands from the `frontend` folder.

### Prerequisites

- Python 3.11
- PostgreSQL 17 (`psql` is installed under `C:\Program Files\PostgreSQL\17\bin`)
- Flutter SDK with Dart 3.12 or later (`flutter doctor` should pass)
- Android Studio with an Android emulator, or an Android device with USB debugging enabled
- Git

### Backend setup

```powershell
git clone https://github.com/iremgoreci/CycleInsight.git
cd CycleInsight\backend

python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

If PowerShell blocks `Activate.ps1`, allow local scripts for the current user once:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

### Environment variables

The backend reads its configuration from `backend/.env`. This file is listed in `.gitignore` and must never be committed. Create it with these two keys:

```dotenv
DATABASE_URL=postgresql+psycopg://<db_user>:<db_password>@localhost:5432/cycleinsight_db
SECRET_KEY=<long-random-string>
```

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | SQLAlchemy connection URL. The `postgresql+psycopg` driver is required (psycopg 3). |
| `SECRET_KEY` | Key used to sign JWT access tokens. The app does not start without it. |

To generate a secret key:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

A `DATABASE_URL` set in the environment takes precedence over `.env`. This lets you point the backend or Alembic at another database (for example a test database) for one session:

```powershell
$env:DATABASE_URL = "postgresql+psycopg://<db_user>:<db_password>@localhost:5432/cycleinsight_test"
```

### PostgreSQL setup

Create an empty UTF-8 database. Replace `postgres` with your PostgreSQL user if it is different.

```powershell
& "C:\Program Files\PostgreSQL\17\bin\psql.exe" -U postgres -c "CREATE DATABASE cycleinsight_db ENCODING 'UTF8' TEMPLATE template0;"
```

Then create the schema and the default symptom list:

```powershell
alembic upgrade head
```

See [Database Migrations](#database-migrations) if you already have a CycleInsight database.

### Backend startup

```powershell
python -m uvicorn app.main:app --reload
```

- API: `http://127.0.0.1:8000`
- Swagger UI: `http://127.0.0.1:8000/docs`

To make the API reachable from a physical phone on the same Wi-Fi network, bind to all interfaces and allow inbound TCP port 8000 in Windows Defender Firewall:

```powershell
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### Flutter setup and startup

```powershell
cd ..\frontend
flutter pub get
flutter devices
```

The API address is set in `lib/core/constants/api_config.dart`:

| Target | Default API URL | What to do |
|---|---|---|
| Android emulator | `http://10.0.2.2:8000` (the host machine) | Nothing: `flutter run` |
| Physical Android device | – | Pass your PC's LAN IP (find it with `ipconfig`) |
| Other platforms | `http://127.0.0.1:8000` | Nothing: `flutter run` |

```powershell
# Android emulator
flutter run

# Physical device
flutter run --dart-define=API_BASE_URL=http://192.168.1.50:8000
```

> The backend does not configure CORS, so running the Flutter **web** build against the API is not supported yet. The app is developed for Android; the other platform folders contain the standard Flutter scaffolding.

## Database Migrations

The schema is managed with Alembic. Run all commands from `backend/` with the virtual environment active. `migrations/env.py` reads `DATABASE_URL` the same way the API does and prints the name of the target database on every run.

| Revision | Content |
|---|---|
| `0001_baseline` | All five tables (`users`, `cycles`, `daily_logs`, `symptom_types`, `daily_log_symptoms`) with BIGINT keys, named constraints, `ON DELETE CASCADE` foreign keys, CHECK constraints and `CURRENT_TIMESTAMP` defaults |
| `0002_seed_symptom_types` | Inserts the eight default symptom types. Names that already exist are skipped, so it is safe to run again. |

### New (empty) database

```powershell
alembic upgrade head
```

This creates every table from `0001_baseline`, then inserts the symptom types from `0002_seed_symptom_types`.

### Existing database created before Alembic

Databases created before Alembic was added already contain the tables but have no `alembic_version` table. **Do not run `upgrade` first.** `0001_baseline` would try to create tables that already exist and stop with an error. Instead:

```powershell
# 1. Back up first
& "C:\Program Files\PostgreSQL\17\bin\pg_dump.exe" -U <db_user> -Fc -d cycleinsight_db -f C:\backups\cycleinsight_db.dump

# 2. Record that the baseline schema is already in place (creates only alembic_version; no table is changed)
alembic stamp 0001_baseline

# 3. Apply the remaining revisions (existing symptom types are skipped)
alembic upgrade head
```

**Difference between the two cases:** `upgrade head` on an empty database runs the DDL that builds the schema. `stamp 0001_baseline` runs no DDL. It only records that the existing schema already matches the baseline, so Alembic applies the revisions after it.

### Useful commands

```powershell
alembic current      # revision of the connected database
alembic history      # list of revisions
alembic check        # fails if the models and the database schema differ
```

### Safety notes

- Downgrading past `0001_baseline` is disabled on purpose, because it would drop all tables and user data. Restore from a `pg_dump` backup instead.
- The downgrade of `0002_seed_symptom_types` deletes nothing. Removing a symptom type would also remove users' logged symptoms through `ON DELETE CASCADE`.
- Keep backups outside the repository. They contain personal health data and password hashes.

## Running Tests

### Backend

The backend suite covers the analysis layer (cycle statistics, predictions, bleeding and symptom analysis, phase preparation and the analysis service). These tests use in-memory objects and need no database.

```powershell
cd backend
.\venv\Scripts\Activate.ps1
python -m pytest tests
```

> Always pass the `tests` folder. `backend/test_create_user.py` is a manual script, not a test. A bare `pytest` run collects it and inserts a user into the configured database.

### Frontend

```powershell
cd frontend
flutter analyze
flutter test
```

`flutter test` runs the widget and localization tests with the JSON fixtures in `test/fixtures/`. They cover screen rendering on several screen sizes, 1.4× text scaling, empty and data-rich states, form flows and sign-out. Two suites are skipped by default:

**Live API smoke test** (`test/live_api_test.dart`): exercises auth, CRUD, symptoms, analysis and user isolation against a running backend. It registers throwaway QA accounts, so point the backend at a **test database** first, not your main database:

```powershell
flutter test test/live_api_test.dart --dart-define=LIVE_API=true --dart-define=API_BASE_URL=http://127.0.0.1:8000
```

**Screenshot rendering** (`test/screenshots_test.dart`): writes PNG screenshots of each screen for design review:

```powershell
flutter test test/screenshots_test.dart --dart-define=SCREENSHOT_DIR=C:\temp\cycleinsight-screens
```

### Synthetic test data (optional)

`backend/scripts/seed_test_data.py` adds clearly marked synthetic data for an existing test user: six completed 28-day cycles, one open current cycle, 60 days of check-ins and matching symptom links. It never creates users and never updates or deletes records. Use it on a development or test database only:

```powershell
cd backend
python scripts\seed_test_data.py
```

## Security and Privacy

CycleInsight processes menstrual and wellbeing data, which is sensitive health information.

**In place**
- Passwords are stored only as bcrypt hashes.
- API access requires a signed JWT (HS256) that expires after 30 minutes.
- Every data query is filtered by the authenticated user's ID. The live API test checks that one user cannot access another user's records.
- Input is validated by Pydantic, and the database enforces CHECK, UNIQUE and foreign-key constraints.
- On the device, the access token is stored with `flutter_secure_storage` (encrypted shared preferences on Android).
- Secrets live in `backend/.env`, which is git-ignored. `alembic.ini` contains no credentials.
- The app shows a notice that its insights are estimates and not a medical diagnosis.
- No analytics or third-party tracking SDKs are included.

**Known limitations (not production-ready yet)**
- There are no refresh tokens. Users must sign in again after 30 minutes.
- No password strength rules are enforced by the API.
- `PUT /me` can change the email or password without asking for the current password.
- There is no rate limiting on login or registration.
- Local development uses plain HTTP. A deployment requires HTTPS.
- Deleting an account exists in the API (`DELETE /me`) but not yet in the app.
- A privacy policy and consent flow (for example for GDPR or KVKK) have not been written yet.

## Roadmap

Planned work. Nothing in this list is implemented yet.

- **Stability and testing**
  - API-level backend tests for auth, CRUD and data isolation
  - Continuous integration
  - End-to-end testing on emulators and physical devices
- **Authentication**: refresh tokens, a password policy, re-authentication for sensitive account changes, rate limiting
- **Data model**: a separate migration to enforce `NOT NULL` on check-in levels and to align the `mood_level` range with the API (1–5)
- **Analysis**
  - Better handling of short or irregular cycles and overdue periods
  - Phase calculation per cycle instead of using the latest period length
- **Machine learning**: exploring learned models for cycle and symptom prediction alongside the current statistical approach
- **App**: profile editing, in-app account deletion, an English localization
- **Release**: HTTPS deployment, app identity and release signing for Android, a privacy policy and consent flow
