#!/usr/bin/env python3
"""Push a colour set into a running Spotify without restarting it.

Spotify is started with --remote-debugging-port=9222 (spotify-live.sh arranges that, localhost only).
We open the page's DevTools websocket and set the --spice-* custom properties that the spicetify
theme reads, so a theme switch recolours the open window at once. No third-party modules.

usage: spotify-inject.py KEY=HEX ...      (keys as in the spicetify color.ini)
"""
import base64
import json
import os
import socket
import struct
import sys
import urllib.request

PORT = int(os.environ.get("SPOTIFY_DEBUG_PORT", "9222"))


def pages():
    with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json", timeout=1.5) as r:
        return json.load(r)


def ws_call(url, payload):
    host, rest = url[len("ws://"):].split("/", 1)
    h, p = host.split(":")
    s = socket.create_connection((h, int(p)), timeout=3)
    key = base64.b64encode(os.urandom(16)).decode()
    s.sendall((f"GET /{rest} HTTP/1.1\r\nHost: {host}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
               f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
    buf = b""
    while b"\r\n\r\n" not in buf:
        chunk = s.recv(4096)
        if not chunk:
            raise OSError("handshake failed")
        buf += chunk
    if b" 101 " not in buf.split(b"\r\n", 1)[0]:
        raise OSError("websocket refused")
    data = json.dumps(payload).encode()
    mask = os.urandom(4)
    n = len(data)
    head = bytes([0x81]) + (bytes([0x80 | n]) if n < 126 else bytes([0x80 | 126]) + struct.pack(">H", n))
    s.sendall(head + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))
    try:
        s.recv(65536)  # the reply; we do not need it, but wait so the page has run the script
    except OSError:
        pass
    s.close()


def main(args):
    cols = dict(a.split("=", 1) for a in args)
    lines = []
    for k, v in cols.items():
        v = v.lstrip("#")
        rgb = ",".join(str(int(v[i:i + 2], 16)) for i in (0, 2, 4))
        lines.append(f'r.setProperty("--spice-{k}","#{v}");r.setProperty("--spice-rgb-{k}","{rgb}");')
    js = "(()=>{const r=document.documentElement.style;" + "".join(lines) + "return 'ok'})()"
    try:
        targets = [p for p in pages() if p.get("type") == "page" and p.get("webSocketDebuggerUrl")]
    except OSError:
        print("spotify not listening on the debug port (start it from the launcher once)")
        return 1
    done = 0
    for t in targets:
        try:
            ws_call(t["webSocketDebuggerUrl"], {"id": 1, "method": "Runtime.evaluate", "params": {"expression": js}})
            done += 1
        except OSError:
            pass
    print(f"spotify live: updated {done} page(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
