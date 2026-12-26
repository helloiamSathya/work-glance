"""Shows the popup's content on a phone: a page this PC serves to its own network.

Off until the person turns it on. The address holds a random key, and without it
the PC answers nothing. phone.json keeps the switch and the key between runs.
"""
import base64
import hmac
import json
import logging
import os
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from socketserver import TCPServer

from reader import by_project, counts, note, span

HOST, PORT = "", 47321
GONE = b"This link does not work any more. On your PC, open Work Glance, choose Connect phone and scan the new code."
DETAILS = ("waiting_for", "task", "steps", "now", "jobs")


def new_key():
    return base64.urlsafe_b64encode(os.urandom(16)).rstrip(b"=").decode()


def address():
    """This PC's address on its network, or None. Nothing is sent to find it."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("192.0.2.1", 80))
            return s.getsockname()[0]
        except OSError:
            return None


def view(snap, now):
    """What the phone is sent: what the popup shows, and nothing else."""
    def session(s):
        shown = {"title": s["title"], "folder": s["folder"], "state": s["state"], "note": note(s, now)}
        return shown if s["state"] == "finished" else shown | {k: s[k] for k in DETAILS}

    waiting, running, idle = counts(snap["sessions"])
    usage = snap["usage"]
    return {
        "waiting": waiting, "running": running, "idle": idle,
        "projects": [{"name": name, "sessions": [session(s) for s in group]} for name, group in by_project(snap["sessions"])],
        "usage": usage and {"five_hour": usage["five_hour"], "weekly": usage["weekly"], "read": span(now - usage["at"])},
    }


class Server(ThreadingHTTPServer):
    allow_reuse_address = False  # on Windows, reuse would let another program share the port

    def server_bind(self):
        TCPServer.server_bind(self)  # HTTPServer would also look up this PC's name, which can take seconds

    def handle_error(self, request, client_address):
        logging.debug("a phone hung up", exc_info=True)


class Phone:
    def __init__(self, folder):
        self.folder = folder
        self.file = os.path.join(folder, "phone.json")
        self.snap = None  # the newest reading, set by whoever reads
        self.seen = 0.0  # when a phone last asked for it
        self.server = None
        self.problem = ""
        try:
            with open(self.file, encoding="utf-8") as f:
                saved = json.load(f)
            self.key, on = str(saved["key"]), saved["on"]
        except (OSError, ValueError, KeyError, TypeError):
            self.key, on = new_key(), False
        if on:
            self.start()

    @property
    def on(self):
        return self.server is not None

    def link(self):
        at = address()
        return f"http://{at}:{PORT}/{self.key}/" if at else None

    def save(self):
        with open(self.file, "w", encoding="utf-8") as f:
            json.dump({"on": self.on, "key": self.key}, f)

    def start(self):
        self.problem = ""
        try:
            self.server = Server((HOST, PORT), self.handler())
        except OSError:
            logging.exception("the phone page could not start")
            self.problem = f"Another program is using port {PORT}. Close it, then try again."
            return
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def turn_on(self):
        if not self.on:
            self.start()
            self.save()

    def turn_off(self):
        if self.on:
            self.server.shutdown()
            self.server.server_close()
            self.server = None
            self.seen = 0.0
            self.save()

    def renew(self):
        """A new key: every phone that had the old one is out."""
        self.key, self.seen = new_key(), 0.0
        self.save()

    def answer(self, path):
        """(status, type, body) for a path."""
        _, key, name = (path.split("?")[0].split("/", 2) + ["", ""])[:3]
        if not hmac.compare_digest(key.encode(), self.key.encode()):
            return 404, "text/plain", GONE
        if name == "state":
            self.seen, snap = time.time(), self.snap
            if not snap:
                return 503, "text/plain", b"Reading"
            return 200, "application/json", json.dumps(view(snap, self.seen)).encode()
        if name in ("", "icon.png"):
            file, kind = (("phone.html", "text/html; charset=utf-8"), (os.path.join("icons", "phone.png"), "image/png"))[name != ""]
            with open(os.path.join(self.folder, file), "rb") as f:
                return 200, kind, f.read()
        return 404, "text/plain", b"Not found"

    def handler(phone):
        class Handler(BaseHTTPRequestHandler):
            timeout = 10
            server_version, sys_version = "WorkGlance", ""

            def do_GET(self):
                status, kind, body = phone.answer(self.path)
                self.send_response(status)
                for name, value in (
                    ("Content-Type", kind), ("Content-Length", str(len(body))), ("Cache-Control", "no-store"),
                    ("X-Content-Type-Options", "nosniff"), ("Referrer-Policy", "no-referrer"), ("X-Frame-Options", "DENY"),
                    ("Content-Security-Policy", "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
                                                "img-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'none'"),
                ):
                    self.send_header(name, value)
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *_):
                pass  # the windowed Python has no place to print to

        return Handler
