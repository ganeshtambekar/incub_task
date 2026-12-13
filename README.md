# Boxoffice – Event Ticket Booking System

A full-stack ticket booking app built for the Incubyte **TDD Kata: Event Ticket Booking System**.
Users register, browse and search upcoming events, book a chosen number of tickets and cancel
before the event starts. Admins manage events and seats.

| Layer | Stack |
|-------|-------|
| API | Python 3.12, **FastAPI**, SQLAlchemy 2, Pydantic v2, JWT (PyJWT), bcrypt |
| Database | **SQLite file** locally, **PostgreSQL** in production (`DATABASE_URL`) – never in-memory |
| Frontend | React 18 (Vite), Tailwind CSS 3, React Router, HTML5/CSS3 |
| Tests | pytest + pytest-cov (backend), Vitest + Testing Library (frontend) |
| CI/CD | GitHub Actions, Dockerfile, Vercel full-stack config |

---

## Repository layout

```
.
├── backend/
│   ├── app/
│   │   ├── main.py            # app factory, error handlers, CORS
│   │   ├── config.py          # env-based settings
│   │   ├── database.py        # engine / session / Base
│   │   ├── db_types.py        # UTCDateTime + exact-cents Money column types
│   │   ├── models.py          # User, Event, Booking
│   │   ├── security.py        # bcrypt + JWT helpers
│   │   ├── dependencies.py    # auth guards (current user, admin) + service providers
│   │   ├── exceptions.py      # domain errors -> HTTP status in one place
│   │   ├── schemas/           # request/response models (validation lives here)
│   │   ├── services/          # business rules (AuthService, EventService, BookingService)
│   │   ├── routers/           # thin HTTP layer
│   │   └── seed.py            # admin + demo events
│   └── tests/                 # 147 tests, written before the code (see git log)
├── frontend/src/
│   ├── api.js                 # fetch wrapper (token, errors)
│   ├── context/               # Auth + Toast providers
│   ├── lib/                   # pure helpers: sold-out/started rules, prices, dates
│   ├── components/            # TicketCard, BookModal, Modal, filters, admin dialogs
│   └── pages/                 # Login, Register, Events, MyBookings, Admin
├── .github/workflows/ci.yml   # tests + coverage gate + build
├── vercel.json                # Vercel Services config (frontend + backend)
├── docs/                      # raw test reports
└── prompts/                   # AI chat history (see "My AI Usage")
```

### Design notes (SOLID)

* **Single responsibility** – routers only translate HTTP; services hold the rules; schemas validate; models persist.
* **Dependency inversion** – services receive their `Session` (and a `clock`) via constructor injection, wired by FastAPI dependencies, so tests swap the DB without patching.
* **Open/closed** – new failure modes are new `AppError` subclasses; one handler maps them all to JSON.
* **No overselling** – booking reserves seats with a single conditional `UPDATE … WHERE seats_available >= n`; cancellation first *claims* the booking (`WHERE status='confirmed'`), so double clicks / concurrent requests cannot create or return seats twice. A dedicated test simulates a stale read.
* **Exact money** – prices are `Decimal` in Python and integer cents in the DB; a booking's `total_price` is frozen at booking time.
* **Time** – all datetimes are stored and returned as UTC; the UI renders local time.

---

## Running locally

### 1. Backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
python -m app.seed                                       # creates the admin + 9 demo events
uvicorn app.main:app --reload                            # http://127.0.0.1:8000  (docs: /docs)
```

Seeded admin (override with `ADMIN_EMAIL` / `ADMIN_PASSWORD`): `admin@example.com` / `Admin@12345`.
Admins cannot be created through the public API (registration always yields a regular user),
so the seed command is the supported way to bootstrap one. See `backend/.env.example` for all settings.

### 2. Frontend

```bash
cd frontend
npm install
npm run dev                                              # http://localhost:5173 (proxies /api to :8000)
```

### 3. Tests

```bash
cd backend  && pytest --cov=app --cov-report=term-missing
cd frontend && npm test
```

---

## API summary

All routes except register/login/health need `Authorization: Bearer <token>`.

| Method & path | Who | Notes |
|---|---|---|
| `POST /api/auth/register` | public | always creates a regular user; `409` on duplicate email |
| `POST /api/auth/login` | public | returns `{access_token, token_type, user}` |
| `GET /api/auth/me` | user | current user |
| `POST /api/events` | admin | `409` on duplicate event code (case-insensitive) |
| `GET /api/events` | user | upcoming events, soonest first |
| `GET /api/events/search` | user | `q, name, venue, category, date_from, date_to, min_price, max_price, include_past` |
| `PUT /api/events/:id` | admin | partial update; seats are changed only via booking / add-seats |
| `DELETE /api/events/:id` | admin | also removes the event's bookings |
| `POST /api/events/:id/add-seats` | admin | `{ "seats": 50 }` |
| `POST /api/events/:id/book` | user | `{ "tickets": 2 }` – whole number ≥ 1 and ≤ seats available; not for started events |
| `GET /api/bookings/me` | user | own bookings (incl. cancelled), newest first |
| `POST /api/bookings/:id/cancel` | owner | only before the event starts; once only; tickets return to the event |

Errors always look like `{"detail": "<clear message>"}` – `422` malformed input, `400` business-rule
violation (sold out, too many tickets, started event, already cancelled), `401/403/404/409` as expected.

---

## CI/CD and deployment

* **CI** (`.github/workflows/ci.yml`): backend tests with a 90 % coverage gate (JUnit + coverage XML uploaded as artifacts), frontend tests + production build, backend Docker image build.
* **Full-stack on Vercel + PostgreSQL (no card required)** – create a free Postgres database on [Neon](https://neon.tech) or [Supabase](https://supabase.com) (or Vercel Marketplace Postgres), import this repo at root using **Services** (`vercel.json` pairs `frontend/` and `backend/` into a single project), and set `DATABASE_URL`, `SECRET_KEY`, `SEED_ON_START=true`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`.
* Live URL: _add here after deploying_

---

## Test report

Raw output: [`docs/test-report-backend.txt`](docs/test-report-backend.txt) · [`docs/test-report-frontend.txt`](docs/test-report-frontend.txt)

| Suite | Result | Coverage |
|---|---|---|
| Backend (pytest) | **147 passed** | **99 %** statements (`app/`) |
| Frontend (Vitest) | **33 passed** | business logic and booking/guard components covered |

Backend tests by area: security (10), auth (21), event CRUD (34), search (19), add-seats (13), booking (19), my bookings & cancel (13), errors (5), seed (4), internals (7), config (2).

### TDD history

`git log --oneline` shows the red → green → refactor rhythm: every feature starts with a `test(...)` commit
that fails (e.g. import error / assertion), followed by the `feat(...)`/`fix(...)` commit that makes it pass,
plus `refactor(...)` commits (e.g. extracting the unique-code check). The overselling fix is a good example:
a failing race-condition test was committed first, then the atomic reservation.

---

## Screenshots

_Add screenshots to `screenshots/` and reference them here_ (login, events dashboard, book dialog,
my bookings, admin console, mobile view). Seed the DB, run both servers and capture each page.

---

## My AI Usage

**Tools:** Claude (Anthropic) for initial scaffolding and Antigravity (Gemini) for local setup, Vercel multi-service deployment, and production hardening.

**How I used it:**
* Gave Claude the assessment brief and asked it to build the project from scratch with FastAPI.
* Claude proposed the architecture (routers → services → models), wrote the tests first and the implementation afterwards, ran the test suite in a sandbox, and drafted the React UI, Tailwind design system (ticket-stub cards), Dockerfile, GitHub Actions workflow and initial README.
* A flaw in one of Claude's own tests (a race-condition test that passed for the wrong reason because SQLAlchemy's weak identity map dropped the stale object) was caught by running the test against the naive code before fixing it.
* Used Antigravity to run and verify the project locally, configure single-project Vercel Services deployment (`vercel.json`) with PostgreSQL, and implement production hardening (connection pool sizing, bounded pagination, JWT revocation/logout-all, and DB-backed IP/user rate limiting).

**Reflection:** _Replace this paragraph with your own honest reflection – what you reviewed and changed
yourself, what AI did well (boilerplate, test scaffolding, edge-case brainstorming), where you had to
correct it, and what you learned. Be ready to discuss it in the interview._

The full, unedited chat export is in [`prompts/`](prompts/) (including [`antigravity-session.jsonl`](prompts/antigravity-session.jsonl) and [`antigravity-session.md`](prompts/antigravity-session.md)).
