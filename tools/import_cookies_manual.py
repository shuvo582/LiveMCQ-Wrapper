#!/usr/bin/env python3
"""Import a LiveMCQ session copied from Chrome, without touching the password.

Run this in your terminal. It asks for the request `Cookie:` header copied
from Chrome DevTools, keeps it hidden, and writes the LiveMCQ cookies into
the wrapper's cookie store. Values are never printed or saved to disk.

How to get the header in Chrome:
  1. Open https://app.livemcq.com/app and sign in.
  2. F12 -> Network -> reload the page.
  3. Click the main request (app.livemcq.com).
  4. Headers -> Request Headers -> copy the whole value of `cookie:`.
"""

import getpass
import os
import shutil
import sqlite3
import subprocess
import sys
import time

EXPIRY_DAYS = 180

# name -> (host, secure, http_only, same_site)
KNOWN = {
    "sessionid": (".livemcq.com", True, True, 0),
    "csrftoken": (".livemcq.com", True, False, 0),
    "vm_jwt_srv": ("app.livemcq.com", True, True, 1),
    "lmcq_renewed": ("app.livemcq.com", True, True, 1),
    "livemcq_device_id": ("app.livemcq.com", False, False, 1),
}
ESSENTIAL = ("sessionid", "vm_jwt_srv")


def user_data_dir():
    base = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    return os.path.join(base, "livemcq-lite")


def wrapper_running():
    try:
        out = subprocess.run(
            ["pgrep", "-f", r"livemcq\.py"], capture_output=True, text=True
        )
        return out.returncode == 0
    except FileNotFoundError:
        return False


def parse_header(raw):
    text = raw.strip()
    if not text:
        return {}
    if text.lower().startswith("cookie:"):
        text = text.split(":", 1)[1]
    values = {}
    for part in text.split(";"):
        part = part.strip()
        if not part or "=" not in part:
            continue
        name, value = part.split("=", 1)
        values.setdefault(name.strip(), value.strip())
    return values


def main():
    if wrapper_running():
        sys.exit("livemcq.py is running; close it before importing")

    print("Chrome: F12 -> Network -> reload -> app.livemcq.com request")
    print("        Headers -> Request Headers -> copy the `cookie:` value")
    raw = getpass.getpass("Paste Cookie header (hidden, empty aborts): ")
    cookies = parse_header(raw)

    picked = {name: cookies[name] for name in KNOWN if name in cookies}
    missing = [name for name in KNOWN if name not in picked]
    if not any(name in picked for name in ESSENTIAL):
        sys.exit("Cookie header is missing sessionid/vm_jwt_srv; copy it again")
    if missing:
        print("Not found (skipped): %s" % ", ".join(missing))

    db = os.path.join(user_data_dir(), "cookies.sqlite")
    if not os.path.exists(db):
        sys.exit("wrapper cookie store not found: %s" % db)

    backup = "%s.bak-%s" % (db, time.strftime("%Y%m%d%H%M%S"))
    shutil.copy2(db, backup)
    os.chmod(backup, 0o600)

    expiry = int(time.time()) + EXPIRY_DAYS * 86400
    conn = sqlite3.connect(db)
    try:
        with conn:
            conn.execute(
                "DELETE FROM moz_cookies "
                "WHERE host = 'livemcq.com' OR host LIKE '%.livemcq.com'"
            )
            for name, value in picked.items():
                host, secure, http_only, same_site = KNOWN[name]
                conn.execute(
                    "INSERT INTO moz_cookies "
                    "(name, value, host, path, expiry, lastAccessed,"
                    " isSecure, isHttpOnly, sameSite) "
                    "VALUES (?, ?, ?, '/', ?, NULL, ?, ?, ?)",
                    (
                        name,
                        value,
                        host,
                        expiry,
                        int(secure),
                        int(http_only),
                        same_site,
                    ),
                )
    finally:
        conn.close()

    print("Imported %d cookie(s) into %s" % (len(picked), db))
    print("Backup: %s" % backup)
    for name in picked:
        print("  %s %s" % (KNOWN[name][0], name))


if __name__ == "__main__":
    main()
