# Common problems and fixes

| Symptom | Likely Cause | Fix |
|---|---|---|
| CORS errors in browser | Backend CORS not configured for frontend origin | Add `http://localhost:3000` to `allow_origins` in `main.py` |
| 401 on every request | Token expired or not sent | Check axios interceptor attaches `Authorization` header |
| File upload returns 413 | Nginx body size limit | Add `client_max_body_size 500M;` to nginx.conf |
| SQLite "database locked" | Multiple concurrent writes | Use `connect_args={"check_same_thread": False}` and connection pooling |
| Glassmorphism not visible | `backdrop-filter` not supported or no contrast | Ensure background behind glass element is colorful enough for blur to show |
| Dark mode flickers on load | Theme state not initialized from localStorage | Read theme from `localStorage` before React hydrates (script in `index.html`) |
| OAuth redirect fails | Callback URL mismatch | Verify `GOOGLE_REDIRECT_URI` / `GITHUB_REDIRECT_URI` in `.env` matches provider config |
| CLI can't connect | Wrong server URL | Run `iyash config show` and verify `server_url` |
