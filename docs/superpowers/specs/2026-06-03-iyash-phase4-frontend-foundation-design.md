# iYash Phase 4 — Frontend Foundation Design Spec

**Date:** 2026-06-03
**Status:** Approved (brainstorming) — pending user spec review, then writing-plans
**Branch:** `feat/phase4-frontend-foundation` (to be created off `main` at execution time)
**Depends on:** Phase 1–3 backend ✅ (catalog/auth/downloads/stats APIs live; `phase-3-complete` tagged on `main`)

---

## 1. Goal

Stand up the React frontend foundation: project scaffold, the CLAUDE.md design system (brand tokens + glassmorphism + micro-interactions), a core set of reusable `ui/` primitives, the Theme and Auth contexts, and the axios API client with token-refresh interceptors. No real pages — this phase delivers the building blocks Phase 5 assembles into pages.

This is **scaffolding + primitives + cross-cutting infrastructure**, verified by a `/components` kitchen-sink route and a light Vitest suite. Build-order items 23–29.

---

## 2. Locked Decisions (from brainstorming)

| # | Decision | Choice | Notes |
|---|---|---|---|
| 1 | Test approach | **Vitest, light** | TDD on utils, api-client/interceptors, and contexts. Primitive components get **no render tests** — verified visually on `/components`. |
| 2 | Language | **JavaScript + JSDoc** | `.jsx` files, JSDoc on every component (matches CLAUDE.md). No TypeScript. |
| 3 | `ui/` set | **Core set** | Button, Input, Card, Modal, Skeleton, Badge, Spinner, Toast (+ToastProvider), EmptyState. SearchBar/Tabs/Dropdown/Avatar deferred to Phase 5. |
| 4 | Verify harness | **`/components` route + minimal router** | Kitchen-sink page renders every primitive in light+dark with a theme toggle. Full Layout/Navbar deferred to Phase 5. |

Decisions already fixed by CLAUDE.md (not re-litigated): Context + hooks for state (no Redux/Zustand); brand color tokens + glassmorphism recipe + micro-interaction timings; axios client with 401→refresh→retry-once→on-fail clear+redirect; functional components only.

---

## 3. Stack & Tooling

- **Vite 5 + React 18**, **TailwindCSS 3** (+ postcss, autoprefixer), **react-router-dom 6**, **axios**.
- **Vitest + jsdom** + `@testing-library/react` + `@testing-library/jest-dom` (used for context/util/client tests; available for components but not required this phase).
- New `frontend/` workspace with its own `package.json`. Node scripts: `dev`, `build`, `preview`, `test`, `test:run`, `lint` (eslint optional, can defer).
- **Dev networking:** Vite dev server on port **5173** (already in backend CORS allow-list). The app always calls **`/api`**; Vite **proxies `/api` → `http://localhost:8000`** so local dev needs no CORS handling. Production serves `VITE_API_URL` (e.g. `http://localhost/api`) via nginx.

---

## 4. Architecture & File Structure

Strict separation by responsibility (CLAUDE.md frontend conventions). Each unit is independently understandable: contexts own global state, the client owns transport, primitives own presentation.

```
frontend/
├── index.html                 # + inline anti-flash theme script (reads localStorage before hydrate)
├── package.json
├── vite.config.js             # React plugin + /api proxy + Vitest config (jsdom, setup file)
├── tailwind.config.js         # darkMode:'class'; extend brand.* + surface.dark + Inter
├── postcss.config.js
├── .env.example               # VITE_API_URL, VITE_APP_NAME
├── src/
│   ├── main.jsx               # mounts <BrowserRouter><App/></>, imports index.css
│   ├── App.jsx                # minimal routes: '/' placeholder, '/components' showcase
│   ├── index.css              # CSS vars, .glass (light+dark), .btn/.card/.page-enter, keyframes
│   ├── api/
│   │   ├── client.js          # axios instance + request/response interceptors
│   │   └── auth.js            # login/register/refresh/logout/me
│   ├── contexts/
│   │   ├── ThemeContext.jsx   # theme state, toggle, localStorage persist; useTheme()
│   │   └── AuthContext.jsx    # user/tokens, login/register/logout, me-on-mount; useAuth()
│   ├── components/ui/         # Button, Input, Card, Modal, Skeleton, Badge, Spinner, Toast(+Provider), EmptyState
│   ├── pages/
│   │   └── ComponentsShowcase.jsx   # kitchen-sink verification page
│   └── utils/
│       ├── tokenStorage.js    # get/set/clear access+refresh tokens (localStorage)
│       ├── validators.js      # email/username/password validators (mirror backend rules)
│       ├── formatters.js      # date/number/filesize formatting
│       └── constants.js       # app name, storage keys, route paths
└── tests/ (or co-located *.test.js) # Vitest: utils, tokenStorage, client interceptors, contexts
```

---

## 5. Component & Module Contracts

### Design-system layer
- **`tailwind.config.js`**: `darkMode:'class'`; `theme.extend.colors.brand = {dark:#5a2b29, accent:#9c5924, secondary:#cb9960, light:#e7d7ad, sage:#b0b397}`, `surface.dark:#1a1210`; `fontFamily.sans = ['Inter', ...]`.
- **`index.css`**: CSS variables for light/dark; `.glass` (exact CLAUDE.md recipe, light + `.dark .glass`); utilities `.btn` (scale on hover/active), `.card` (translateY + shadow on hover), `.page-enter` (fadeIn); `@keyframes fadeIn` + skeleton shimmer.
- **`index.html`**: inline `<script>` that applies `dark` class from `localStorage` (or `prefers-color-scheme`) before React renders, preventing theme flash.

### `ui/` primitives (functional, JSDoc'd props, brand tokens, dark-mode, 200–300ms transitions)
- **Button** — variants `primary|secondary|ghost`, sizes `sm|md|lg`, `loading` (shows Spinner, disables), `disabled`, passes through `onClick`/`type`.
- **Input** — `label`, `error` (shows message + error border), `type`, controlled `value`/`onChange`; accessible label association.
- **Card** — glass surface wrapper; `as`/`className` passthrough; optional hover-lift via `.card`.
- **Modal** — portal to `document.body`, backdrop click + Esc to close, `isOpen`/`onClose`/`title`/children; locks scroll while open.
- **Skeleton** — shape variants (`text|rect|circle`) with shimmer; width/height props.
- **Badge** — variants mapping to brand tokens (`secondary`/`sage`/etc.); small pill.
- **Spinner** — sized SVG/CSS spinner in brand accent.
- **Toast + ToastProvider** — context-based queue; `useToast()` exposes `toast.success/error/info(msg)`; auto-dismiss (~4s) + manual close; stacked, animated.
- **EmptyState** — icon/illustration slot + title + description + optional action button.

### Contexts
- **ThemeContext** (`useTheme`): `{ theme:'light'|'dark', toggleTheme() }`. Initializes from `localStorage` (fallback system), applies/removes `dark` class on `<html>`, persists on change.
- **AuthContext** (`useAuth`): `{ user, isAuthenticated, loading, login(creds), register(data), logout() }`. On mount, if an access token exists, calls `/auth/me` to hydrate `user` (clears tokens on failure). `login`/`register` store tokens via `tokenStorage` and set `user`; `logout` clears tokens + user (best-effort POST `/auth/logout`).

### API client
- **`client.js`**: `axios.create({ baseURL: import.meta.env.VITE_API_URL || '/api' })`. **Request interceptor** attaches `Authorization: Bearer <access>` from `tokenStorage`. **Response interceptor**: on `401` (and not already retried, and a refresh token exists), call refresh, store new tokens, retry the original request once; on refresh failure, clear tokens and redirect to `/login`. Single-flight refresh (queue concurrent 401s onto one refresh promise) to avoid refresh storms.
- **`auth.js`**: `login`, `register`, `refresh`, `logout`, `me` — thin wrappers over `client` matching the Phase 2 backend (`POST /auth/login` returns `{access_token, refresh_token}`; `GET /auth/me`; etc.).

### Routing + harness
- **`main.jsx`**: `<BrowserRouter>` wraps `<ThemeProvider><AuthProvider><App/></AuthProvider></ThemeProvider>`.
- **`App.jsx`**: routes `/` (simple placeholder) and `/components` (showcase). Full route map is Phase 5.
- **`ComponentsShowcase.jsx`**: renders each primitive (all variants/states) plus a theme toggle and a Toast trigger, so the foundation and dark mode are visually verifiable.

---

## 6. Testing Strategy (Vitest, light)

TDD applies to logic units; components are excluded by decision (verified on `/components`).

- **utils**: `validators` (email/username/password rules mirror backend), `formatters` (date/filesize/number), `tokenStorage` (set/get/clear round-trip).
- **api client interceptors** (mock the axios adapter or use a stub server): request attaches token; `401`→refresh→retry succeeds with new token; refresh failure clears tokens + triggers redirect; concurrent 401s share one refresh.
- **ThemeContext**: toggling flips `dark` class and persists to `localStorage`; initial read honors stored value.
- **AuthContext**: `login` stores tokens + sets `user`; `logout` clears; me-on-mount hydrates when a token is present and clears on failure (mock `auth.me`).

`vite.config.js` carries the Vitest block (`environment:'jsdom'`, `setupFiles` for jest-dom). Target: a green `npm run test:run` and a visually-correct `/components` page in both themes.

---

## 7. Out of Scope (Phase 5+, YAGNI)

Real pages (Home/Browse/AppDetail/Profile, admin Dashboard/ManageApps/CreateApp/EditApp/Analytics); Layout/Navbar/Footer/MobileNav; SearchBar/Tabs/Dropdown/Avatar; data-fetching hooks (`useApps`, etc.) and per-resource api modules beyond `auth.js`; infinite scroll; full OAuth redirect/callback wiring; image upload UI; Docker/nginx (Phase 8). Component render tests (deferred by decision).

---

## 8. Sub-Phase / Task-Plan Outline (for writing-plans)

Single plan, executed subagent-driven with checkpoints. Anticipated task groupings:
1. Scaffold Vite+React+Tailwind+Vitest; `vite.config.js` proxy + test config; `.env.example`.
2. Design system: `tailwind.config.js`, `index.css`, anti-flash `index.html`.
3. `utils/` (constants, tokenStorage, validators, formatters) — TDD.
4. `api/client.js` + `api/auth.js` interceptors — TDD (single-flight refresh).
5. ThemeContext (+ useTheme) — TDD.
6. AuthContext (+ useAuth) — TDD.
7. `ui/` core primitives — built, JSDoc'd (no render tests).
8. Routing + `ComponentsShowcase` page; manual light/dark verification.
9. Verification: `npm run test:run` green + showcase renders both themes; finish branch + tag `phase-4-complete`.

---

## 9. Resume Pointer

**We paused here after design approval.** Next steps when resuming:
1. (Optional) Re-read this spec; ask the user for any spec changes (brainstorming "user reviews spec" gate).
2. Invoke **writing-plans** → `docs/superpowers/plans/2026-…-iyash-phase4-frontend-foundation.md`.
3. Get plan approval, create `feat/phase4-frontend-foundation` off `main`, execute subagent-driven, finish + tag `phase-4-complete`.
