#!/usr/bin/env python3
"""Import the user's LiveMCQ session cookies from Chrome into the wrapper.

Reads cookies from a Chrome instance started with a remote debugging port
(raw CDP over WebSocket, Python stdlib only) and writes them into the
WebKitGTK wrapper's SQLite cookie store. Cookie values are kept in memory
and never printed or written to disk.
"""

import base64
import json
import os
import shutil
import socket
import sqlite3
import struct
import sys
import time
import urllib.request
from urllib.parse import urlparse

PORT = 9222
SESSION_FALLBACK = 30 * 24 * 3600


def user_data_dir():
    base = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    return os.path.join(base, "livemcq-lite")


def wrapper_running():
    import subprocess

    try:
        out = subprocess.run(
            ["pgrep", "-f", r"livemcq\.py"], capture_output=True, text=True
        )
        return out.returncode == 0
    except FileNotFoundError:
        return False


def cdp_version(port, deadline):
    url = "http://127.0.0.1:%d/json/version" % port
    last = None
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=1) as resp:
                return json.load(resp)
        except Exception as exc:
            last = exc
            time.sleep(0.5)
    raise RuntimeError("Chrome CDP did not start: %s" % last)


class WebSocket:
    def __init__(self, url):
        parsed = urlparse(url)
        self.sock = socket.create_connection(
            (parsed.hostname, parsed.port or 80), timeout=10
        )
        key = base64.b64encode(os.urandom(16)).decode()
        path = parsed.path + (("?" + parsed.query) if parsed.query else "")
        request = (
            "GET %s HTTP/1.1\r\n"
            "Host: %s:%d\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            "Sec-WebSocket-Key: %s\r\n"
            "Sec-WebSocket-Version: 13\r\n"
            "Origin: http://127.0.0.1:%d\r\n"
            "\r\n" % (path, parsed.hostname, parsed.port or 80, key, PORT)
        )
        self.sock.sendall(request.encode())
        response = b""
        while b"\r\n\r\n" not in response:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise RuntimeError("CDP closed during handshake")
            response += chunk
        head, self.buf = response.split(b"\r\n\r\n", 1)
        if b" 101 " not in head.split(b"\r\n")[0]:
            raise RuntimeError("CDP handshake failed: %r" % head[:120])
        self.next_id = 1

    def _read(self, size):
        while len(self.buf) < size:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise RuntimeError("CDP connection closed")
            self.buf += chunk
        data, self.buf = self.buf[:size], self.buf[size:]
        return data

    def _send(self, message):
        payload = message.encode()
        mask = os.urandom(4)
        header = bytearray([0x81])
        length = len(payload)
        if length < 126:
            header.append(0x80 | length)
        elif length < 65536:
            header.append(0x80 | 126)
            header += struct.pack(">H", length)
        else:
            header.append(0x80 | 127)
            header += struct.pack(">Q", length)
        header += mask
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        self.sock.sendall(bytes(header) + masked)

    def _receive(self):
        first = self._read(2)
        opcode = first[0] & 0x0F
        length = first[1] & 0x7F
        if length == 126:
            length = struct.unpack(">H", self._read(2))[0]
        elif length == 127:
            length = struct.unpack(">Q", self._read(8))[0]
        payload = self._read(length)
        if opcode == 0x9:
            self._send_pong(payload)
            return self._receive()
        return opcode, payload

    def _send_pong(self, payload):
        mask = os.urandom(4)
        header = bytes([0x8A, 0x80 | len(payload)]) + mask
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        self.sock.sendall(header + masked)

    def call(self, method, params=None):
        request_id = self.next_id
        self.next_id += 1
        self._send(
            json.dumps({"id": request_id, "method": method, "params": params or {}})
        )
        while True:
            opcode, payload = self._receive()
            if opcode != 0x1:
                continue
            message = json.loads(payload)
            if message.get("id") == request_id:
                if "error" in message:
                    raise RuntimeError("CDP error: %s" % message["error"])
                return message.get("result", {})

    def close(self):
        try:
            self.sock.close()
        except OSError:
            pass


def chrome_cookies(port):
    version = cdp_version(port, time.time() + 30)
    ws_url = version.get("webSocketDebuggerUrl")
    if not ws_url:
        raise RuntimeError("No webSocketDebuggerUrl in %s" % version)
    ws = WebSocket(ws_url)
    try:
        result = ws.call("Storage.getCookies")
    finally:
        ws.close()
    return result.get("cookies", [])


def same_site(value):
    return {"None": 0, "Lax": 1, "Strict": 2}.get(value, 0)


def import_cookies(cookies):
    db = os.path.join(user_data_dir(), "cookies.sqlite")
    if not os.path.exists(db):
        raise RuntimeError("wrapper cookie store not found: %s" % db)

    now = time.time()
    live = []
    for cookie in cookies:
        domain = cookie.get("domain", "")
        if not (domain == "livemcq.com" or domain.endswith(".livemcq.com")):
            continue
        expires = cookie.get("expires", -1)
        if expires and expires > 0 and expires < now:
            continue
        live.append(cookie)
    if not live:
        raise RuntimeError("no live LiveMCQ cookies found in Chrome")

    backup = "%s.bak-%s" % (db, time.strftime("%Y%m%d%H%M%S"))
    shutil.copy2(db, backup)
    os.chmod(backup, 0o600)

    conn = sqlite3.connect(db)
    try:
        with conn:
            conn.execute(
                "DELETE FROM moz_cookies "
                "WHERE host = 'livemcq.com' OR host LIKE '%.livemcq.com'"
            )
            for cookie in live:
                expires = cookie.get("expires", -1)
                if not expires or expires <= 0:
                    expires = now + SESSION_FALLBACK
                conn.execute(
                    "INSERT INTO moz_cookies "
                    "(name, value, host, path, expiry, lastAccessed,"
                    " isSecure, isHttpOnly, sameSite) "
                    "VALUES (?, ?, ?, ?, ?, NULL, ?, ?, ?)",
                    (
                        cookie.get("name", ""),
                        cookie.get("value", ""),
                        cookie.get("domain", ""),
                        cookie.get("path", "/"),
                        int(expires),
                        int(bool(cookie.get("secure", False))),
                        int(bool(cookie.get("httpOnly", False))),
                        same_site(cookie.get("sameSite")),
                    ),
                )
    finally:
        conn.close()

    print("Imported %d LiveMCQ cookie(s) into %s" % (len(live), db))
    print("Backup: %s" % backup)
    for cookie in live:
        print("  %s %s" % (cookie.get("domain", ""), cookie.get("name", "")))


def main():
    global PORT
    if len(sys.argv) > 1:
        PORT = int(sys.argv[1])
    if wrapper_running():
        sys.exit("livemcq.py is running; close it before importing")
    import_cookies(chrome_cookies(PORT))


if __name__ == "__main__":
    main()
