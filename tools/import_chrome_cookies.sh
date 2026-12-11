#!/usr/bin/env bash
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
port="${CDP_PORT:-9222}"
profile="${CHROME_PROFILE:-Profile 2}"
chrome="${CHROME:-google-chrome}"
user_data="${CHROME_USER_DATA:-$HOME/.config/google-chrome}"
python="${PYTHON:-/usr/bin/python3}"

if pgrep -f 'livemcq\.py' >/dev/null 2>&1; then
    echo "livemcq.py is running; close it first" >&2
    exit 1
fi
if pgrep -f 'remote-debugging-port=' >/dev/null 2>&1; then
    echo "another debug Chrome is already running" >&2
    exit 1
fi
for name in chrome google-chrome chromium chromium-browser; do
    if pgrep -x "$name" >/dev/null 2>&1; then
        echo "Chrome is running ($name); close it first" >&2
        exit 1
    fi
done

tmp="$(mktemp -d)"
profile_src="$user_data/$profile"
profile_copy="$tmp/profile"
mkdir -p "$profile_copy/$profile"
cp -a "$user_data/Local State" "$profile_copy/Local State" 2>/dev/null || true
for f in Cookies Cookies-journal Cookies-wal Cookies-shm Preferences "Secure Preferences"; do
    if [ -e "$profile_src/$f" ]; then
        cp -a "$profile_src/$f" "$profile_copy/$profile/$f"
    fi
done
if [ -d "$profile_src/Network" ]; then
    cp -a "$profile_src/Network" "$profile_copy/$profile/Network"
fi
chrome_pid=""
cleanup() {
    if [ -n "$chrome_pid" ]; then
        kill -- "-$chrome_pid" 2>/dev/null || kill "$chrome_pid" 2>/dev/null || true
        for _ in 1 2 3 4 5 6 7 8 9 10; do
            kill -0 "$chrome_pid" 2>/dev/null || break
            sleep 0.3
        done
        kill -9 -- "-$chrome_pid" 2>/dev/null || kill -9 "$chrome_pid" 2>/dev/null || true
        wait "$chrome_pid" 2>/dev/null || true
    fi
    rm -rf "$tmp"
}
trap cleanup EXIT

setsid "$chrome" \
    --headless=new \
    --remote-debugging-port="$port" \
    --remote-allow-origins='*' \
    --user-data-dir="$profile_copy" \
    --profile-directory="$profile" \
    --no-first-run \
    --no-default-browser-check \
    about:blank >"$tmp/chrome.log" 2>&1 &
chrome_pid=$!

"$python" "$here/import_chrome_cookies.py" "$port" || {
    echo "--- chrome log ---" >&2
    tail -30 "$tmp/chrome.log" >&2 || true
    exit 1
}
