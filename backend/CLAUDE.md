# backend/CLAUDE.md — iYash backend conventions

> Loads when working under `backend/`. Project-wide rules are in the root `CLAUDE.md`.

## 🔒 Layering

### Layered Architecture — STRICT

```
Route Handler (thin) → Service Layer (logic) → Model/DB (data)
```

**Route handlers ONLY:**
- Parse and validate request (Pydantic does this)
- Call the appropriate service function
- Return the response

**Service layer ONLY:**
- Contains ALL business logic
- Performs database queries via SQLAlchemy
- Raises `HTTPException` for error cases
- Is independently testable

### Error Handling Pattern

Always return consistent error JSON:

```python
{
    "detail": "Human-readable message",
    "code": "MACHINE_READABLE_CODE"  # e.g., "APP_NOT_FOUND", "INVALID_FILE_TYPE"
}
```

### File Upload Rules

1. **Validate MIME type AND extension** — never trust just the extension
2. **Generate unique filenames** — `{uuid}_{original_name}` to prevent collisions
3. **Compute SHA-256 hash** after saving, store in database
4. **Organize by type**: `uploads/icons/`, `uploads/screenshots/`, `uploads/releases/`, `uploads/avatars/`
5. **Size limits and allow-lists** live in `app/services/file_service.py` (`MAX_BYTES`, `ALLOWED_EXTENSIONS`, `ALLOWED_MIME`).
   - Gotcha: extensions are matched via lowercased `os.path.splitext`, so a `.tar.gz` upload's extension is `.gz` (the allow-list stores `.gz`/`.tgz`) and `.AppImage` becomes `.appimage`. Release MIME is permissive (`octet-stream` accepted); image kinds enforce MIME strictly.

### Database Migration Workflow

```bash
# After changing any model:
cd backend
alembic revision --autogenerate -m "describe what changed"
alembic upgrade head

# NEVER edit migration files after they've been applied
# NEVER delete migration files
# If you mess up, create a new migration to fix it
```
