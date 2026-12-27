# iYash — Build Order & Per-Phase Verification

> Moved out of the root `CLAUDE.md` on 2026-12-08. Phases 1–3 are complete (see git tags and `docs/superpowers/`).

---

## 🚀 BUILD ORDER — FOLLOW THIS SEQUENCE

Building out of order causes dependency hell. Follow this exactly:

### Phase 1: Backend Foundation
1. `config.py` — all settings from `.env`
2. `database.py` — engine, session, Base
3. `models/` — all 7 models
4. Alembic init + initial migration
5. `schemas/` — all Pydantic DTOs
6. `api/deps.py` — dependency injection functions
7. `utils/security.py` — JWT + password hashing

### Phase 2: Backend Auth
8. `services/auth_service.py`
9. `api/routes/auth.py` — register, login, refresh, logout, me
10. `utils/oauth.py` + OAuth routes
11. `middleware/rate_limiter.py`
12. Test auth flow manually with httpie or curl

### Phase 3: Backend Core
13. `services/app_service.py` + `services/file_service.py`
14. `api/routes/apps.py` — public endpoints (list, detail, search, categories)
15. `api/routes/admin.py` — CRUD + file uploads
16. `api/routes/versions.py` — version management
17. `api/routes/screenshots.py` — screenshot management
18. `api/routes/reviews.py` — user reviews
19. `api/routes/downloads.py` — download + logging
20. `services/stats_service.py` + stats routes
21. QR code generation endpoint
22. `seed.py` — populate with sample data

### Phase 4: Frontend Foundation
23. Vite + React + Tailwind setup
24. `tailwind.config.js` with brand colors
25. `index.css` — CSS variables, glassmorphism utilities, animations
26. All `ui/` components (Button, Input, Modal, Skeleton, Badge, Toast, SearchBar, etc.)
27. `ThemeContext` + dark mode toggle
28. `api/client.js` with interceptors
29. `AuthContext` + auth hooks

### Phase 5: Frontend Pages
30. `Layout.jsx` + `Navbar.jsx` + `Footer.jsx` + `MobileNav.jsx`
31. `Login.jsx` + `Register.jsx` + `LoginForm.jsx` + `RegisterForm.jsx`
32. `Home.jsx` — hero banner, what's new, categories, top rated
33. `Browse.jsx` — grid, filters, search, sort, infinite scroll
34. `AppDetail.jsx` — screenshots, versions, reviews, install tabs, QR modal
35. `Profile.jsx`

### Phase 6: Admin Frontend
36. `admin/Dashboard.jsx` — stats cards
37. `admin/ManageApps.jsx` — app list with actions
38. `admin/CreateApp.jsx` + `AppUploadForm.jsx`
39. `admin/EditApp.jsx` + version/screenshot/instruction management
40. `admin/Analytics.jsx`

### Phase 7: CLI
41. CLI project setup (setup.py, pyproject.toml)
42. Config management
43. Auth commands
44. App commands
45. Publish/version commands

### Phase 8: DevOps
46. Backend Dockerfile (multi-stage)
47. Frontend Dockerfile (multi-stage, nginx)
48. `docker-compose.yml`
49. `nginx.conf`
50. `Makefile`
51. `.env.example`

### Phase 9: Polish
52. README.md
53. Test all flows end-to-end
54. Fix responsive issues
55. Verify dark mode on all pages
56. Check all loading/error/empty states

---

## 🧪 SELF-VERIFICATION CHECKLIST

After completing each phase, verify before moving on:

### After Phase 2 (Auth):
```bash
# These should all work:
curl -X POST localhost:8000/api/auth/register -H "Content-Type: application/json" -d '{"username":"test","email":"test@test.com","password":"test1234"}'
curl -X POST localhost:8000/api/auth/login -H "Content-Type: application/json" -d '{"email":"test@test.com","password":"test1234"}'
# Should return access_token + refresh_token
```

### After Phase 3 (Core API):
```bash
# Seed the database
python seed.py
# Verify apps list
curl localhost:8000/api/apps
# Verify search
curl "localhost:8000/api/apps/search?q=calculator"
# Verify detail
curl localhost:8000/api/apps/sample-app-slug
```

### After Phase 5 (Frontend):
- [ ] Home page loads with hero, categories, what's new
- [ ] Can register and login
- [ ] Can browse and search apps
- [ ] App detail page shows all tabs (description, install, versions, reviews)
- [ ] Dark mode toggle works on every page
- [ ] Mobile layout doesn't break

### After Phase 6 (Admin):
- [ ] Admin dashboard shows stats
- [ ] Can create a new app with icon upload
- [ ] Can upload a version with file
- [ ] Can upload and reorder screenshots
- [ ] Can set install instructions per platform
- [ ] Can toggle featured and published status

### After Phase 8 (Docker):
- [ ] `docker compose up` starts everything
- [ ] `localhost` shows the store
- [ ] `localhost/api/docs` shows Swagger
- [ ] File uploads persist across container restarts
