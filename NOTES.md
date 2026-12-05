# Project Notes & Map (LiveMCQ Lite)

## Current Status
- [x] Official Live MCQ app is installed on the system.
- [ ] Analyze the installed app's directory structure and assets.
- [ ] Update `livemcq.py` based on findings (User-Agent, cookies, local storage).
- [ ] Test Google/Facebook OAuth popups.

## File Map
- `AGENTS.md` : Rules for AI agent (analyze installed app first).
- `README.md` : User-facing instructions.
- `livemcq.py` : The main Python GTK/WebKit wrapper.

## Key Functions in `livemcq.py`
- `LiveMCQApp.__init__` : Sets up the GTK window, SQLite cookies, and loads the URI.

## Next Steps (TODO)
1. Run analysis on the installed app to find its exact URL routing.
2. Implement `create` signal handler for OAuth popups.

