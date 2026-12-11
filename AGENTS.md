# Rules (LiveMCQ Lite - Python/GTK)

- NEVER run heavy builds or compilations locally. This is a lightweight Python script.
- Read `NOTES.md` first. Don't re-read files it already maps.
- Never read whole directories. Use `rg`/`grep` for symbols, then read only the needed line ranges.
- Minimal, literal edits. No refactors, renames, reformatting, or unrelated files.
- Match existing Python style (PEP 8, standard GTK3/WebKit2 patterns).
- No new dependencies. Keep the RAM footprint as low as possible (Python + WebKitGTK only).
- After each task, update `NOTES.md` (max 100 lines): files touched, key functions with file paths, done, next.
- Reply format: changed files, one line each. No long explanations.

## Environment
- **Python (project venv):** `/home/shuvo/venvs/my_project_env/bin/python` (native venv, not conda; Python 3.12.3, based on `/usr/bin/python3`).
  - Caveat: `include-system-site-packages = false`, so `gi` (GTK) is NOT importable there. Run the wrapper with system `/usr/bin/python3` or recreate the venv with `--system-site-packages`.
- **System Python:** `/usr/bin/python3` (3.12.3). No `python` alias — use `python3`.
- **Official LiveMCQ app:** Tauri app, package `live-mcq`, binary `/usr/bin/app`, desktop entry `/usr/share/applications/LiveMCQ.desktop`.
  - URL: `https://app.livemcq.com/app` (deep-link scheme `livemcq://`).
  - Data dir: `~/.local/share/com.livemcq.livemcq/` (WebKit `localstorage` is
    reusable; the `cookies` file is Netscape text and needs manual import, not
    direct reuse).

## 🎯 ANALYSIS FIRST
- **The official Live MCQ Linux app is already installed on this system.**
- Before writing code, analyze the installed app to understand its structure. Check common install paths (`/opt`, `/usr/share`, `~/.local/share`, `~/.config`) or use `dpkg -L live-mcq` (or similar) to find its assets, config files, and web engine data.
- Use this analysis to inform the WebKitGTK wrapper (e.g., matching user-agents, injecting necessary CSS/JS, or finding API endpoints).
## CI/CD & Caching Rules
- Even though this is a lightweight Python script, if we add testing or packaging via GitHub Actions, you MUST implement caching (e.g., caching `pip` packages or `.cache` directories).
- Never trigger unnecessary CI builds for documentation-only changes (use `paths-ignore` in the workflow).
