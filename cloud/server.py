"""Authenticated, synthetic-only reviewer app over the unmodified NOVARITHM backend."""

from base64 import b64encode
from collections import deque
from hmac import compare_digest
from http.cookies import CookieError, SimpleCookie
from http.server import HTTPServer
from io import BytesIO
import json
import mimetypes
import os
from pathlib import Path
from secrets import token_hex
from tempfile import TemporaryDirectory
from time import monotonic
from urllib.parse import urlsplit

from novarithm.copilot.market import retrieve
from novarithm.web.__main__ import Workspace, handler_for
from novarithm.web.demo import demo_data
from novarithm.web.journal import Journal

SESSION_SECONDS = 3600
MAX_SESSIONS = 96
MAX_POSTS_PER_MINUTE = 90
MAX_JOURNAL_EVENTS = 512


def market_retriever():
    cache = {}

    def fetch(category):
        if category != "Shoes":
            return {"error": "Live research in this synthetic demonstration is limited to footwear CPI."}
        now = monotonic()
        cached = cache.get(category)
        if cached and now < cached[0]:
            return cached[1]
        record = retrieve(category)
        cache[category] = (now + (60 if record.get("error") else 900), record)
        return record

    return fetch


def reviewer_handler(workspace, dist, origin, username, password):
    url = urlsplit(origin)
    secure = url.scheme == "https"
    loopback = url.hostname == "127.0.0.1" and url.scheme == "http"
    if not (secure or loopback) or not url.hostname or url.username or url.password or url.path or url.query or url.fragment:
        raise ValueError("Set NOVARITHM_PUBLIC_ORIGIN to the exact HTTPS origin or a local loopback origin.")
    if not username or ":" in username or len(password) < 16:
        raise ValueError("Set a reviewer username and a random password of at least 16 characters.")

    credential = b"Basic " + b64encode(f"{username}:{password}".encode())
    owners = {}
    requests = deque()
    base_handler = handler_for(workspace, origin)
    paths = {"/api/session", "/api/turn", "/api/copilot/query"}

    class ReviewerHandler(base_handler):
        timeout = 10
        browser_id = None
        issue_cookie = False
        challenge_auth = False

        def log_message(self, *_args):
            # Requests may contain private reviewer queries. Keep them out of platform logs.
            pass

        def end_headers(self):
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Robots-Tag", "noindex, nofollow")
            if self.challenge_auth:
                self.send_header("WWW-Authenticate", 'Basic realm="NOVARITHM reviewer", charset="UTF-8"')
            if self.issue_cookie:
                cookie = f"novarithm_browser={self.browser_id}; Path=/; HttpOnly; SameSite=Strict"
                self.send_header("Set-Cookie", cookie + ("; Secure" if secure else ""))
            super().end_headers()

        def local_host(self):
            return self.headers.get("Host") == url.netloc

        def authorize(self):
            if not self.local_host():
                self.respond(403, {"error": "Unexpected host."})
                return False
            if not compare_digest(self.headers.get("Authorization", "").encode(), credential):
                self.challenge_auth = True
                self.respond(401, {"error": "Reviewer credentials required."})
                return False
            return True

        def do_GET(self):
            path = urlsplit(self.path).path
            if path == "/healthz":
                self.respond(200, {"status": "ok"})
                return
            if not self.authorize():
                return
            if path == "/api/products":
                super().do_GET()
                return
            file = (dist / ("index.html" if path == "/" else path.removeprefix("/"))).resolve()
            media = mimetypes.guess_type(file)[0]
            if file.is_relative_to(dist) and file.is_file() and media in {
                "text/html", "text/css", "text/javascript", "application/javascript",
                "image/svg+xml", "image/png", "image/x-icon",
            }:
                self.respond(200, file.read_bytes(), media)
            else:
                self.respond(404, {"error": "Unknown resource."})

        def do_OPTIONS(self):
            self.respond(403, {"error": "Use the same-origin application."})

        def do_POST(self):
            if not self.authorize():
                return
            if self.headers.get("Origin") != origin:
                self.respond(403, {"error": "Use the same-origin application."})
                return
            if self.path not in paths:
                self.respond(404, {"error": "Unknown resource."})
                return
            if self.headers.get("Transfer-Encoding") or len(self.headers.get_all("Content-Length", [])) != 1:
                self.respond(400, {"error": "A bounded JSON request body is required."})
                return
            try:
                length = int(self.headers["Content-Length"])
            except ValueError:
                length = 0
            if not 0 < length <= 8192 or self.headers.get_content_type() != "application/json":
                self.respond(400, {"error": "Send a JSON request of at most 8 KiB."})
                return

            now = monotonic()
            while requests and requests[0] <= now - 60:
                requests.popleft()
            if len(requests) >= MAX_POSTS_PER_MINUTE or len(workspace.journal.events) >= MAX_JOURNAL_EVENTS - 1:
                self.respond(429, {"error": "The rehearsal request limit has been reached."})
                return
            requests.append(now)
            for token, (_, expires) in list(owners.items()):
                if expires <= now:
                    owners.pop(token)
                    workspace.sessions.pop(token, None)

            raw = self.rfile.read(length)
            try:
                payload = json.loads(raw)
                cookie = SimpleCookie(self.headers.get("Cookie", ""))
            except (ValueError, CookieError):
                self.respond(400, {"error": "Invalid JSON or browser cookie."})
                return
            if not isinstance(payload, dict) or not all(value is None or isinstance(value, str) for value in payload.values()):
                self.respond(400, {"error": "Expected a flat JSON object."})
                return
            browser = cookie.get("novarithm_browser")
            self.browser_id = browser.value if browser else None
            if self.path == "/api/session":
                if len(owners) >= MAX_SESSIONS:
                    self.respond(429, {"error": "The rehearsal session limit has been reached."})
                    return
                if not self.browser_id or not any(owner == self.browser_id for owner, _ in owners.values()):
                    self.browser_id = token_hex(24)
                    self.issue_cookie = True
                token = workspace.open_session()
                owners[token] = (self.browser_id, now + SESSION_SECONDS)
                self.respond(200, {"session": token})
            elif self.path == "/api/turn":
                owner = owners.get(payload.get("session"))
                if not owner or owner[0] != self.browser_id:
                    self.respond(403, {"error": "Session is unavailable in this browser. Reload to begin a new session."})
                    return
                self.rfile = BytesIO(raw)
                super().do_POST()
            else:
                self.rfile = BytesIO(raw)
                super().do_POST()

    return ReviewerHandler


def main():
    port = int(os.environ.get("PORT", "10000"))
    origin = os.environ["NOVARITHM_PUBLIC_ORIGIN"]
    bind = "127.0.0.1" if urlsplit(origin).scheme == "http" else "0.0.0.0"
    dist = Path(os.environ.get("NOVARITHM_DIST", "dist")).resolve()
    if not (dist / "index.html").is_file():
        raise ValueError("Build the frontend before starting the reviewer server.")
    catalog, predictions = demo_data()
    with TemporaryDirectory(prefix="novarithm-rehearsal-") as temporary:
        workspace = Workspace(catalog, predictions, Journal(Path(temporary) / "events.jsonl", "rehearsal"),
                              market_retriever(), synthetic=True)
        handler = reviewer_handler(workspace, dist, origin, os.environ["NOVARITHM_REVIEWER_USER"],
                                   os.environ["NOVARITHM_REVIEWER_PASSWORD"])
        with HTTPServer((bind, port), handler) as server:
            print(f"NOVARITHM synthetic reviewer server listening on port {port}", flush=True)
            server.serve_forever()


if __name__ == "__main__":
    main()
