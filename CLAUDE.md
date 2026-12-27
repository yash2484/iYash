# CLAUDE.md — iYash App Store

> Entry point for Claude Code on this project. Area conventions live in nested files that load when you work in that folder:
> `backend/CLAUDE.md`, `frontend/CLAUDE.md` (design system + React conventions), `cli/CLAUDE.md`.
> Remaining build order + per-phase verification: `docs/build-order.md`. Phase specs/plans: `docs/superpowers/`.

---

## 🧠 WHAT THIS PROJECT IS

iYash is a **personal app store** — a full-stack web application where a single admin (Yash) publishes apps he builds (web apps, mobile APKs/PWAs, CLI tools), and his friends can browse, download, review, and rate them.

**It is NOT** a marketplace, not multi-vendor, not a SaaS. It's a polished portfolio-grade project that should feel like a real app store but serves one developer's catalog.

**The name "iYash" is a placeholder.** The real name is stored in the `APP_NAME` environment variable. Never hardcode "iYash" in UI strings — always reference the env var or config.

---

## 👤 WORKING PREFERENCES (Yash) — READ BEFORE STARTING ANY WORK

These are the project owner's standing instructions for how Claude Code should work here. They override default agent behavior.

1. **Brainstorm before implementation, always.** Never jump straight to code. For any new feature/phase, use the brainstorming skill to explore intent, requirements, and design first, then produce a written design spec + task plan under `docs/superpowers/` for review *before* writing implementation code.

2. **Review checkpoints every 5–6 steps.** While executing any phase/plan, stop after every 5–6 steps (or at a natural task/phase boundary, whichever comes first), give a concise summary of what changed and the evidence (test output, etc.), and wait for explicit approval before continuing. Do not run an entire phase unattended.

3. **One feature branch per phase.** Each phase starts on its own branch off `main` (naming: `feat/phaseN-<short-name>`, e.g. `feat/phase3-backend-core`). Phases 1–2 were committed directly to `main` (legacy); from Phase 3 onward use branches and finish via the finishing-a-development-branch flow.

4. **Plan-driven, TDD workflow.** Follow the spec → plan → execute-task-by-task loop. Tests are written before implementation per task. Verify with real command output before claiming anything passes.

5. **Defer cosmetic review nits.** During plan execution, do not loop on cosmetic Important/Minor code-review issues mid-stream — collect them and address in an end-of-phase cleanup pass.

6. **Milestone tags.** On phase completion, tag `phase-N-complete` at the final commit and push it (done for Phase 2).

---

## 📁 WHERE THINGS LIVE — decision framework

| "I need to..." | Go to |
|---|---|
| Add a new API endpoint | `backend/app/api/routes/` — create or edit the relevant resource file |
| Add business logic | `backend/app/services/` — NEVER put logic in route handlers |
| Change the database | `backend/app/models/` → then `alembic revision --autogenerate` |
| Add a new React page | `frontend/src/pages/` → then add route in `App.jsx` |
| Add a reusable component | `frontend/src/components/ui/` for generic, `components/{domain}/` for domain-specific |
| Add an API call from frontend | `frontend/src/api/` — one file per backend resource |
| Change styling/theme | `frontend/tailwind.config.js` for tokens, `frontend/src/index.css` for globals |
| Add a CLI command | `cli/iyash_cli/` — group by resource (auth.py, apps.py, versions.py) |

---

## 📏 QUALITY STANDARDS

### Code I Will Reject

- Route handlers with business logic (use services)
- Components without loading/error/empty states
- Hardcoded colors not from the brand palette
- `any` types or missing JSDoc on component props
- API calls without error handling
- Console.log left in production code
- Commented-out code blocks
- Magic numbers without named constants
- Functions longer than 50 lines (break them up)
- Files longer than 300 lines (split into modules)

### Code I Want to See

- Type hints on every Python function signature
- Docstrings on every service function
- JSDoc on every React component
- Meaningful variable names (not `data`, `temp`, `x`)
- Early returns to avoid deep nesting
- Consistent error messages that help users fix issues
- Loading skeletons that match the content shape
- Smooth 200-300ms transitions on interactive elements

---

## 🔄 KEEP THIS CURRENT

Add a tricky bug and its fix to [`docs/debugging.md`](docs/debugging.md), which lists the known ones (CORS, 413, OAuth redirect, SQLite locks). Record why for an architectural decision. Area notes go in that area's `CLAUDE.md`.

---

## ▶️ RUN AND CHECK

- `make install` once, then `make migrate` and `make seed`. Start `cd backend && uvicorn app.main:app --reload` and `cd frontend && npm run dev`.
- `make test` runs the backend tests.
- Settings are listed in `.env.example` and `backend/.env.example`.

---

## 🔐 SECURITY

- `.env` stays untracked. If a real secret is ever committed, rotate it, then ask before purging history.
- Production sets strong `SECRET_KEY` and `JWT_SECRET` through the environment.
- **Open hardening work, to do next time this project is active:** H1 refresh tokens are accepted as access tokens, H2 the default admin password, H3 no rate limit on `/api/auth/refresh`. [`docs/security-audit-2026-07-12.md`](docs/security-audit-2026-07-12.md) has the exact fixes, and what is already verified and needs no new audit.
