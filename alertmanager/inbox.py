"""Local Alertmanager webhook. Keep the latest 100 events in memory."""
import json
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Lock

events = deque(maxlen=100)
lock = Lock()


class Inbox(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path not in ("/", "/health"):
            return self.send_error(404)
        with lock:
            payload = list(events) if self.path == "/" else {"ok": True}
        body = json.dumps(payload, indent=2).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path != "/alerts":
            return self.send_error(404)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 1048576:
                return self.send_error(413)
            payload = json.loads(self.rfile.read(size))
            if payload["status"] not in ("firing", "resolved") or not isinstance(payload["alerts"], list):
                raise ValueError()
        except (KeyError, ValueError, TypeError):
            return self.send_error(400)
        with lock:
            events.appendleft(payload)
        self.send_response(200)
        self.end_headers()


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8081), Inbox).serve_forever()
