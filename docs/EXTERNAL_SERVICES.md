# External Services & Credentials Checklist

> **Purpose:** Single source of truth for every third-party account, API key, and redirect URL Yash needs to register manually before the relevant feature works in production. The codebase ships with **placeholders** so the app boots and tests pass without any of these set up; each placeholder is commented in code with the variable name and a pointer back to this file.

> **Convention:** Empty/placeholder env vars cause the dependent feature to return a graceful `503 SERVICE_UNAVAILABLE` (e.g. `OAUTH_NOT_CONFIGURED`) rather than crashing the server.

---

## ✅ Status legend

- ⬜ Not yet set up
- 🟧 Set up in dev only
- ✅ Set up in dev **and** production

---

## 1. Google OAuth 2.0 — ⬜

**Used for:** "Sign in with Google" button on `/login` and `/register`.

**Where it's referenced:**
- [`backend/app/config.py`](../backend/app/config.py) — `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REDIRECT_URI`
- [`backend/app/utils/oauth.py`](../backend/app/utils/oauth.py) — `build_google_authorize_url()`, `exchange_google_code()`
- [`backend/app/api/routes/auth.py`](../backend/app/api/routes/auth.py) — `/api/auth/google/login`, `/api/auth/google/callback`

**Steps:**

1. Go to <https://console.cloud.google.com/apis/credentials>.
2. Create (or pick) a project — name it `iYash` (or whatever the deployed app is called).
3. Click **Create Credentials → OAuth client ID**.
4. Application type: **Web application**.
5. Name: `iYash Web`.
6. **Authorized JavaScript origins:**
   - Dev: `http://localhost`
   - Prod: `https://<your-domain>`
7. **Authorized redirect URIs:**
   - Dev: `http://localhost/api/auth/google/callback`
   - Prod: `https://<your-domain>/api/auth/google/callback`
8. Click **Create**. Copy the issued **Client ID** and **Client Secret**.
9. Paste into `backend/.env`:

   ```env
   GOOGLE_CLIENT_ID=<client id from step 8>
   GOOGLE_CLIENT_SECRET=<client secret from step 8>
   GOOGLE_REDIRECT_URI=http://localhost/api/auth/google/callback   # match step 7 dev URL
   ```

10. **OAuth consent screen** (left sidebar): set User Type = External, fill in app name, support email, scopes = `openid`, `profile`, `email`. Add yourself as a test user while in "Testing" mode.

**Verify:** `curl -i http://localhost:8000/api/auth/google/login` should return a `302` redirect to `accounts.google.com` instead of `503 OAUTH_NOT_CONFIGURED`.

---

## 2. GitHub OAuth App — ⬜

**Used for:** "Sign in with GitHub" button on `/login` and `/register`.

**Where it's referenced:**
- [`backend/app/config.py`](../backend/app/config.py) — `GITHUB_CLIENT_ID`, `GITHUB_CLIENT_SECRET`, `GITHUB_REDIRECT_URI`
- [`backend/app/utils/oauth.py`](../backend/app/utils/oauth.py) — `build_github_authorize_url()`, `exchange_github_code()`
- [`backend/app/api/routes/auth.py`](../backend/app/api/routes/auth.py) — `/api/auth/github/login`, `/api/auth/github/callback`

**Steps:**

1. Go to <https://github.com/settings/developers> → **OAuth Apps** → **New OAuth App**.
2. **Application name:** `iYash` (or your deployed name).
3. **Homepage URL:**
   - Dev: `http://localhost`
   - Prod: `https://<your-domain>`
4. **Authorization callback URL:**
   - Dev: `http://localhost/api/auth/github/callback`
   - Prod: `https://<your-domain>/api/auth/github/callback`
5. Click **Register application**.
6. On the next page, copy the **Client ID**. Click **Generate a new client secret** and copy that too.
7. Paste into `backend/.env`:

   ```env
   GITHUB_CLIENT_ID=<client id from step 6>
   GITHUB_CLIENT_SECRET=<client secret from step 6>
   GITHUB_REDIRECT_URI=http://localhost/api/auth/github/callback   # match step 4 dev URL
   ```

> **Note:** GitHub OAuth Apps only allow **one** callback URL per app. For dev + prod you typically register two separate OAuth Apps (one per environment) and pick the right credentials per `.env`.

**Verify:** `curl -i http://localhost:8000/api/auth/github/login` should return a `302` redirect to `github.com/login/oauth/authorize` instead of `503 OAUTH_NOT_CONFIGURED`.

---

## 3. Production secret rotation — ⬜

These two env vars **must** be replaced before deploying — the dev defaults in `backend/.env` are well-known placeholder strings and would compromise every issued JWT.

**Where it's referenced:**
- [`backend/app/config.py`](../backend/app/config.py) — `SECRET_KEY`, `JWT_SECRET`
- [`backend/app/utils/security.py`](../backend/app/utils/security.py) — uses `JWT_SECRET` to sign/verify tokens

**Steps:**

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"   # run twice, paste each output
```

Paste into `backend/.env`:

```env
SECRET_KEY=<first generated string>
JWT_SECRET=<second generated string>
```

**Note:** Rotating `JWT_SECRET` invalidates every outstanding access + refresh token; everyone gets logged out. Plan downtime accordingly.

---

## 4. Domain & deploy URLs — ⬜

When promoting from `localhost` to a real domain, update everywhere `http://localhost` appears:

- `backend/.env` — `APP_URL`, `GOOGLE_REDIRECT_URI`, `GITHUB_REDIRECT_URI`, `VITE_API_URL`
- Google Cloud Console — both URI fields under the OAuth client (see §1 step 6 & 7)
- GitHub OAuth App — Homepage + callback URLs (see §2 step 3 & 4)
- nginx config (when reverse proxy is set up in Phase 8) — `server_name`

---

## Future phases — placeholder reservations

Items below are **not used yet** but the slots exist so we don't have to refactor when we get there. Feel free to skip until the relevant phase lands.

| Phase | Service | Purpose | Env vars (planned) |
|---|---|---|---|
| 8 (DevOps) | Domain registrar + DNS | Real hostname for prod | — (DNS only) |
| 8 (DevOps) | TLS cert (Let's Encrypt via certbot) | HTTPS in prod | — (certbot files) |
| 9 (Polish) | Sentry / error monitoring (optional) | Crash + perf tracking | `SENTRY_DSN` |
| Future | Email (SMTP — SendGrid/Mailgun/Resend) | Password reset, notifications | `SMTP_HOST`, `SMTP_USER`, `SMTP_PASS`, `SMTP_FROM` |

---

## Quick checklist when you have time

- [ ] Google Cloud project created
- [ ] Google OAuth client ID + secret pasted into `backend/.env`
- [ ] GitHub OAuth App created
- [ ] GitHub client ID + secret pasted into `backend/.env`
- [ ] `SECRET_KEY` + `JWT_SECRET` rotated to fresh random values
- [ ] All redirect URIs match between provider console and `backend/.env`
- [ ] `curl /api/auth/google/login` returns 302 (not 503)
- [ ] `curl /api/auth/github/login` returns 302 (not 503)
- [ ] Full OAuth round trip tested in a browser (login → consent → land on app authenticated)
