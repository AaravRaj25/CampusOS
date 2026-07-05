# CampusOS — Backend

AI-powered academic operating system. This is the Day 1 milestone: backend
foundation with authentication.

## Stack

FastAPI · PostgreSQL · SQLAlchemy 2.0 · Alembic · JWT (python-jose) · bcrypt (passlib) · Docker

## Project structure

```
backend/
  app/
    api/v1/          # routes (auth, users) — thin, no business logic
    auth/             # password hashing, JWT, get_current_user dependency
    core/              # settings, logging, exception handlers
    database/          # SQLAlchemy engine/session, get_db dependency
    models/            # ORM models (User)
    schemas/            # Pydantic request/response models
    services/           # business logic (user_service)
    main.py             # app entrypoint
  alembic/               # migrations
  Dockerfile
  requirements.txt
  .env.example
```

## Run it locally with Docker (recommended)

From the repo root:

```bash
cp backend/.env.example backend/.env
# edit backend/.env and set a real SECRET_KEY before doing anything serious

docker compose up --build
```

Then, in a separate terminal, run the migration inside the running container:

```bash
docker compose exec api alembic upgrade head
```

API will be live at `http://localhost:8000`.
Interactive docs: `http://localhost:8000/docs`

## Run it without Docker

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

# point DATABASE_URL in .env at a Postgres instance you have running locally
alembic upgrade head
uvicorn app.main:app --reload
```

## API

| Method | Endpoint                  | Auth required | Description                  |
|--------|----------------------------|----------------|-------------------------------|
| POST   | `/api/v1/auth/signup`      | No             | Create a user, returns JWT    |
| POST   | `/api/v1/auth/login`       | No             | Authenticate, returns JWT     |
| GET    | `/api/v1/users/me`         | Yes (Bearer)   | Returns the current user      |
| GET    | `/health`                  | No             | Health check                  |

### Try it via `/docs`

1. `POST /api/v1/auth/signup` with `{"email": "...", "password": "..."}` → copy the `access_token`.
2. Click **Authorize** (top right), paste the token.
3. Call `GET /api/v1/users/me` → should return your user.

## Design notes

- **UUID primary keys** on `User` rather than auto-increment ints, since
  this id will eventually be referenced by other services (vector DB,
  object storage) outside Postgres.
- **Service layer separation**: routes never touch the DB directly or
  contain business rules — they call into `app/services/`, which keeps
  routes thin and the logic testable in isolation.
- **`get_current_user` dependency** is the single chokepoint for
  authentication — no route decodes a JWT itself.
- **CORS is wide open** (`allow_origins=["*"]`) for local development
  only; this gets locked down to the actual frontend origin before
  deployment (Day 9).

## Next (Day 2)

Next.js frontend: login/signup pages, dashboard shell, wired to this API.
