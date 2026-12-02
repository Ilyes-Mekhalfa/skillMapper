## Frontend

### Prerequisites

- **Node.js LTS** (v22+) — install the version in `frontend/.nvmrc` via [nvm](https://github.com/nvm-sh/nvm) or [nvm-windows](https://github.com/coreybutler/nvm-windows):
  ```
  nvm install 22
  nvm use 22
  ```

### Installation

```bash
cd frontend
npm ci
```

Copy the example env file (defaults work as-is for local dev):

```bash
cp frontend/.env.example frontend/.env
```

### Development

Start the backend first:

```bash
make run
```

Then start the frontend dev server:

```bash
cd frontend
npm run dev
# App available at http://localhost:5173
```

**Make shortcut:**

```bash
make fe-dev
```

#### Dev Proxy & Cookie Mechanics

The frontend calls the API at `/api/v1` (relative). In dev mode, Vite proxies `/api` → `http://localhost:8000`. This means the browser sees everything as same-origin (`localhost:5173`), so the `SameSite=Strict; HttpOnly` refresh cookie set by the backend is sent with every proxied request — no CORS is involved.

If you set `VITE_API_BASE_URL` to an absolute URL (e.g. `http://localhost:8000/api/v1`), add `http://localhost:5173` to the backend's `CORS_ORIGINS` in `backend/.env`.

### Environment Variables

| Variable                    | Default                 | Description                                                                 |
| --------------------------- | ----------------------- | --------------------------------------------------------------------------- |
| `VITE_API_BASE_URL`         | `/api/v1`               | Base URL of the API as seen by the browser. Keep relative in dev.           |
| `VITE_DEV_API_PROXY_TARGET` | `http://localhost:8000` | Where Vite dev proxy forwards `/api`. Dev only, not exposed to the browser. |

> **Security rule:** No secret may ever be placed in a `VITE_*` variable — these are bundled into the JS and readable by anyone.

### Token Storage

Tokens live **in memory only**:

- **Access token**: stored in a module-scoped variable in `src/api/tokenStore.ts`. Lost on page reload → one silent `POST /api/v1/auth/refresh` per page load.
- **Refresh token**: `HttpOnly` cookie managed by the browser. Never readable by JavaScript.

Nothing auth-related is ever written to `localStorage`, `sessionStorage`, `IndexedDB`, the URL, or the console.

### Scripts

| Command                 | Does                                                      |
| ----------------------- | --------------------------------------------------------- |
| `npm run dev`           | Vite dev server on `http://localhost:5173` (fixed port)   |
| `npm run build`         | TypeScript check + Vite production build                  |
| `npm run preview`       | Serve the production build locally                        |
| `npm run typecheck`     | TypeScript type check only (no emit)                      |
| `npm run lint`          | ESLint + JS/JSX file guard                                |
| `npm run format`        | Prettier auto-fix                                         |
| `npm run format:check`  | Prettier check (CI)                                       |
| `npm run test`          | Vitest run (no backend needed)                            |
| `npm run test:coverage` | Vitest with coverage report                               |
| `npm run check`         | Full gate: lint + format:check + typecheck + test + build |

**Make equivalents:**

```bash
make fe-install   # npm ci in frontend/
make fe-dev       # npm run dev in frontend/
make fe-check     # npm run check in frontend/
```

### Running the Full Stack Locally

```bash
# Terminal 1 — backend
make run

# Terminal 2 — frontend
cd frontend
npm run dev
```

Then open `http://localhost:5173`.

**Manual silent-refresh verification:**

1. Log in via Swagger: `http://localhost:8000/docs` → `POST /auth/login`
2. Open `http://localhost:5173` in a new tab (keeping the same browser session)
3. Open DevTools → Network tab
4. You should land on the dashboard placeholder with your name shown
5. Exactly **one** `POST /api/v1/auth/refresh` appears in Network (even under React StrictMode in dev)

### Login Page (Phase 12)

The login page (`/login`) uses `useAuth().login(email, password)` and follows the `/apple-inspired-design` system (tokens in `src/app/theme.ts`).

- **Validation:** Client-side French validation on submit (and on blur/change after first error), mirroring backend limits (`email` max 320, `password` max 1024, never trimmed).
- **Loading & double-submit guard:** Inputs and submit button are disabled while `POST /auth/login` is in flight.
- **Rate-limit countdown (`429`):** Displays a live 1-second countdown computed from a target deadline (`Retry-After` header → `details.retry_after` → 60 s fallback). The submit button stays disabled until the countdown reaches zero.
  - _Manual trigger:_ Submit 6 wrong logins quickly to hit the `login_ip` limit (5/min). Reset in Redis by deleting `skillmapper:rl:login_ip:<ip>` or waiting 60 s.
- **Post-login redirect:** `PublicOnlyRoute` redirects authenticated users to their originally requested internal path (or `/`).

### Results page (Phase 14)

The `/analyses/:id/resultat` page is a protected, lazy-loaded route. It loads the
finished analysis status and result in parallel, displays the summary and category
chart, sorts missing/covered/obsolete skills deterministically, and downloads the
backend-generated PDF through the authenticated API client.

- Chart: `@mui/x-charts` with theme-aware colors and a visible/textual category alternative.
- PDF: report data comes from `GET /analyses/{id}/result`; download comes from
  `GET /analyses/{id}/report` as a blob and never uses a plain tokenless link.
- State: missing, not-ready, failed, network/rate-limit, loading, and download states
  are handled in French.
