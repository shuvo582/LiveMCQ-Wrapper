# LiveMCQ-Wrapper

A lightweight Python GTK/WebKitGTK wrapper around the LiveMCQ web app
(`https://app.livemcq.com/app`), as an alternative to the official Tauri app.

## Requirements
- Python 3 + PyGObject
- WebKitGTK 4.1

Debian/Ubuntu:
```bash
sudo apt install python3-gi gir1.2-webkit2-4.1
```

## Run
```bash
python3 livemcq.py
```

Use the system interpreter (`/usr/bin/python3`) — the project venv
`/home/shuvo/venvs/my_project_env` has `include-system-site-packages = false`
and cannot import `gi`.

## Desktop launcher
```bash
./install.sh
```
Installs `livemcq-native.desktop` (name **LiveMCQ Native**) for this checkout.

## Tests
```bash
python3 -m unittest discover -s tests -v
```

## Import an existing Chrome session (optional)
Sign in at `https://app.livemcq.com/app` in Chrome, then copy the request
`cookie:` header (F12 → Network → reload → main request → Headers) and run:
```bash
/usr/bin/python3 tools/import_cookies_manual.py
```
The header is read hidden, the wrapper's cookie DB is backed up, and only
LiveMCQ cookies are stored. Restart the wrapper afterwards.
`tools/import_chrome_cookies.py` is a best-effort CDP alternative that needs
an accessible Chrome keyring.

## Features
- Phone-number OTP sign-in (Firebase + reCAPTCHA) inside the app.
- Stays signed in across restarts: SQLite cookie store + persistent local
  storage (`sessionid`, `livemcq_session`).
- Google/Facebook/Cloudflare login popups open in-app (child windows).
- External links open in the system browser; `livemcq://` links go to the
  default handler (official app).
- Download handling via a native save dialog (suggested filename, overwrite).
- Shortcuts: `Ctrl+R` reload, `Alt+Left/Right` history, `Ctrl+Q` quit.
- DevTools are opt-in: run with `LIVEMCQ_DEVTOOLS=1` to enable `F12`.
- Single instance: re-launching focuses the existing window.
- Isolated data dir: `~/.local/share/livemcq-lite/` (sign in once).

## Notes
See `NOTES.md` for the installed-app analysis and roadmap.
