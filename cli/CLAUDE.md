# cli/CLAUDE.md — iYash CLI conventions

> Loads when working under `cli/`. Project-wide rules are in the root `CLAUDE.md`.

## 🔧 CLI CONVENTIONS

- Use `click` for CLI framework, `rich` for pretty output (tables, progress bars, panels)
- Use `httpx` for HTTP requests (async support, modern API)
- Store config at `~/.iyash/config.json` — server URL + tokens
- Auto-refresh expired tokens silently before any API call
- Exit codes: 0 = success, 1 = user error, 2 = server error, 3 = auth error
- All destructive operations require `--yes` flag or interactive confirmation
