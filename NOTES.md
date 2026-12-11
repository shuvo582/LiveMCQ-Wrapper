# Project Notes & Map (LiveMCQ Lite)
**Status: CLOSED** — feature-complete for the current scope.

## Build / Run Method
- No build step. Run with system Python: `/usr/bin/python3 livemcq.py`
  (or the **LiveMCQ Native** launcher). Project venv lacks `gi`.

## Current Status
- [x] Analyzed installed Tauri app.
- [x] Created `livemcq.py` (GTK/WebKitGTK wrapper).
- [x] Smoke-tested: loads app, redirects to `/login` on fresh data dir.
- [x] Cookie persistence fixed (`set_persistent_storage`); verified across restart.
- [x] Data dir ownership fixed (was root-owned; now `shuvo:shuvo`).
- [x] Root-run guard added; deprecated `get_request()` fixed.
- [x] Desktop entry `livemcq-native.desktop` (name **LiveMCQ Native**).
- [x] Single-instance fixed (`App.window` reuse), proper quit, HTTPS-only
  allow-list, popup allow-list, popup permissions/tracking.
- [x] Download name/overwrite/failure handling, crash-reload cap, DevTools
  now opt-in (`LIVEMCQ_DEVTOOLS=1`), deep links forwarded to default handler.
- [x] Launcher template + `install.sh`; unit tests + GitHub Actions (apt cache,
  `paths-ignore` for docs).
- [x] Committed + pushed to `origin/main` (`ca84b51`); CI green.
- [x] Phone OTP sign-in works in-wrapper (Firebase); session persists across
  restart (`sessionid` to 2036, `csrftoken`, localStorage `livemcq_session`).
- [x] Duplicate `livemcq_device_id` cookie removed (2 -> 1).
- [x] Google OAuth: site-side limitation; phone OTP is the supported path.
- [x] Download/external-link: not required for the current scope (deferred).

## Findings (installed app)
- Tauri 2.11.6 / WRY on WebKitGTK; package `live-mcq`, binary `/usr/bin/app`.
- Loads `https://app.livemcq.com/*`; deep-link `livemcq://`.
- Official data dir `~/.local/share/com.livemcq.livemcq/` uses a **Netscape
  text cookie file** (`cookies`), not WebKit's backend — NOT reusable for login.
  Our wrapper uses its own dir `~/.local/share/livemcq-lite/`.
- Web app: Next.js SPA, `/app` redirects to `/login?next=/app` until signed in;
  theme `#1441CC`; Cloudflare Turnstile + Google/Facebook OAuth.
- Env: GTK 3.24, WebKitGTK 2.52.6 (`WebKit2 4.1`) under `/usr/bin/python3`.
  Project venv lacks `gi` — always run with system Python.

## File Map
- `AGENTS.md` : AI agent rules + environment paths.
- `README.md` : User-facing instructions.
- `livemcq.py` : Main GTK/WebKit wrapper.
- `livemcq_core.py` : GTK-free URL allow-list (imported by wrapper + tests).
- `install.sh` + `livemcq-native.desktop.in` : launcher generator.
- `tools/import_cookies_manual.py` : hidden-prompt Cookie-header import
  (recommended; no values logged).
- `tools/import_chrome_cookies.py/.sh` : best-effort CDP import (needs keyring;
  Chrome forbids debugging on its default data dir).
- `tests/test_livemcq.py` : allow-list unit tests (no GTK).
- `tests/test_wrapper.py` : wrapper import test (skipped unless `RUN_GUI_TESTS=1`).
- `.github/workflows/ci.yml` : tests + Xvfb smoke (cached apt packages).
- `NOTES.md` : This map.

## Key Functions in `livemcq.py`
- `is_allowed(uri)` : HTTPS-only allow-list for livemcq + OAuth/Cloudflare hosts.
- `PopupWindow` : transient window hosting OAuth popup WebView (`ready-to-show`).
- `MainWindow.__init__` : data manager (`DATA_DIR`), **cookie persistent storage**
  (`DATA_DIR/cookies.sqlite`, SQLITE), context, webview, signals.
- `MainWindow._install_shortcuts` : Ctrl+R, Ctrl+Q, F12 (only if
  `LIVEMCQ_DEVTOOLS=1`), Alt+Left/Right.
- `MainWindow._on_create` : `create` signal → tracked PopupWindow (permissions
  wired; destroyed with main window).
- `MainWindow._handle_policy` : in-app nav vs `Gtk.show_uri` for external and
  `livemcq://`; popups are allow-list only.
- `MainWindow._on_permission_request` : allow notification/pointer-lock/clipboard,
  deny media/geolocation.
- `MainWindow._on_crash` / `_reload_webview` : reload after 2 s, max 3 times.
- `MainWindow._on_download_started` / `_on_download_failed` : suggested filename,
  overwrite, error dialog.
- `App.do_activate`, `main()` : **refuse euid 0**, reuse existing window, create
  data dirs, run app.

## Key gotchas (learned)
- WebKitGTK `CookieManager` is **in-memory by default**; login is lost on exit
  unless `set_persistent_storage(path, SQLITE)` is called (done in `__init__`).
- Never run as root: old smoke tests created root-owned `~/.local/share/livemcq-lite`,
  making all WebKit writes fail (`readonly database`) — fixed + guarded.
- Cookie file is `~/.local/share/livemcq-lite/cookies.sqlite` (moz_cookies schema).
- `LIVEMCQ_URL` overrides the start URL (CI uses `about:blank`);
  `LIVEMCQ_DEVTOOLS=1` enables F12.
- Chrome remote debugging on its default profile is refused; a copied profile
  lost cookies because the keyring/key was unavailable. Use the manual
  Cookie-header import instead (documented in README).

## Next Steps (TODO)
1. Manual run: `python3 livemcq.py`, sign in (Google/Facebook + Turnstile),
   verify cookie persistence across restart.
2. Verify download flow + external links open in system browser.
3. Optional: window-size memory, dark-mode matching (out of MVP).
4. Optional: import official app's `sessionid` cookie for one-time reuse.

## Desktop Launcher
- `~/.local/share/applications/livemcq-native.desktop` — name **LiveMCQ Native**.
- Exec: `/usr/bin/python3 /home/shuvo/Opencode/LiveMCQ_Client/livemcq.py`.
- Icon: `/usr/share/icons/hicolor/128x128/apps/app.png`; `StartupWMClass=livemcq`
  (matches real WM_CLASS `livemcq`/`Livemcq.py`).
- Installed/validated/`update-desktop-database` run. No deep-link MimeType
  (avoid stealing `livemcq://` from official app).
- Note: script dir is `/home/shuvo/Opencode/LiveMCQ_Client`; move it → update Exec.
