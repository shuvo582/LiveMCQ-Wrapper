# Rules (LiveMCQ Lite - Python/GTK)

- NEVER run heavy builds or compilations locally. This is a lightweight Python script.
- Read `NOTES.md` first. Don't re-read files it already maps.
- Never read whole directories. Use `rg`/`grep` for symbols, then read only the needed line ranges.
- Minimal, literal edits. No refactors, renames, reformatting, or unrelated files.
- Match existing Python style (PEP 8, standard GTK3/WebKit2 patterns).
- No new dependencies. Keep the RAM footprint as low as possible (Python + WebKitGTK only).
- After each task, update `NOTES.md` (max 100 lines): files touched, key functions with file paths, done, next.
- Reply format: changed files, one line each. No long explanations.

## 🎯 ANALYSIS FIRST
- **The official Live MCQ Linux app is already installed on this system.**
- Before writing code, analyze the installed app to understand its structure. Check common install paths (`/opt`, `/usr/share`, `~/.local/share`, `~/.config`) or use `dpkg -L livemcq` (or similar) to find its assets, config files, and web engine data.
- Use this analysis to inform the WebKitGTK wrapper (e.g., matching user-agents, injecting necessary CSS/JS, or finding API endpoints).
