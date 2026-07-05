# CampusOS — Frontend

Production frontend for CampusOS, built against an existing FastAPI backend.
This milestone covers **authentication** and the **dashboard shell** only —
AI chat and document upload are intentionally out of scope and will be built
in a later milestone.

## Stack

- React 19 + TypeScript + Vite
- Tailwind CSS + shadcn/ui (Radix primitives, CVA)
- TanStack Query for server state
- React Router 7 for routing
- Axios for HTTP, with JWT access/refresh handling
- React Hook Form + Zod for forms and validation
- Sonner for toast notifications

## Getting started

```bash
npm install
cp .env.example .env   # set VITE_API_BASE_URL to your FastAPI backend
npm run dev
```

The app runs at `http://localhost:5173` by default and expects the backend
described below to be reachable at `VITE_API_BASE_URL`.

## Expected backend contract

The frontend is built against these endpoints. Adjust `src/api/*.ts` if your
backend's paths or payload shapes differ.

| Method | Path                     | Purpose                                   |
| ------ | ------------------------ | ------------------------------------------ |
| POST   | `/auth/login`             | `{ email, password }` → tokens + user      |
| POST   | `/auth/register`          | `{ full_name, email, password }` → tokens + user |
| POST   | `/auth/refresh`           | `{ refresh_token }` → new token pair       |
| GET    | `/auth/me`                 | Returns the current authenticated user     |
| POST   | `/auth/logout`            | Invalidates the current session (best-effort) |
| GET    | `/dashboard/overview`     | Returns stats, recent activity, upcoming events |

Auth responses:

```jsonc
{
  "access_token": "…",
  "refresh_token": "…",
  "token_type": "bearer",
  "user": {
    "id": "…",
    "email": "…",
    "full_name": "…",
    "role": "student | faculty | admin",
    "avatar_url": null,
    "department": null,
    "created_at": "2026-01-01T00:00:00Z"
  }
}
```

Validation errors are expected in FastAPI's default 422 shape
(`{ "detail": [{ "loc": [...], "msg": "..." }] }`) and are automatically
mapped onto the relevant form fields.

## Architecture

```
src/
  api/         Thin axios wrappers per resource (auth, dashboard)
  components/
    ui/        shadcn/ui primitives (Button, Input, Card, Dialog, ...)
    auth/      Login/Register forms + shared auth page layout
    layout/    Sidebar, Topbar, DashboardLayout, mobile nav
    dashboard/ Stat cards, activity feed, upcoming events
    common/    ErrorBoundary, ProtectedRoute, ThemeToggle, loaders
  context/     AuthContext, ThemeContext (React context, no external store)
  hooks/       useAuth, useTheme, useDashboardOverview, useMediaQuery
  lib/         axios client, TanStack Query client, utils, constants
  pages/       Route-level components
  routes/      React Router configuration
  schemas/     Zod schemas shared by forms
  types/       Shared TypeScript types matching the API contract
```

### Authentication

- Access + refresh tokens are stored in `localStorage` under namespaced keys.
- `src/lib/axios.ts` attaches the access token to every request, and on a
  `401` transparently refreshes the token once, queueing any other requests
  that fail concurrently so they don't each trigger their own refresh.
- If a refresh fails, the session is cleared and the user is notified via a
  toast, then redirected to `/login` by `ProtectedRoute`.

### Routing

- `/login`, `/register` are public-only (redirect to `/dashboard` if already
  signed in).
- `/dashboard` is protected and wrapped in `DashboardLayout` (sidebar + topbar).
- Unknown routes render a 404 page.

### Error handling & loading states

- A top-level `ErrorBoundary` guards the whole app; a page-scoped one wraps
  routed content so one broken screen doesn't take down the shell.
- Every data-fetching view has a matching skeleton (see
  `components/dashboard/*Skeleton`) and an explicit error state with retry.
- Mutation errors surface as toasts by default via the shared Query client
  config, unless a component maps them onto form fields instead.

### Dark mode

Theme is controlled by `ThemeContext`, persisted to `localStorage`, and
applied by toggling a `.dark` class on `<html>`. An inline script in
`index.html` sets the class before React hydrates to avoid a flash of the
wrong theme.
