#!/usr/bin/env python3
"""A fake OpenAI-compatible AI server for UX council captures.

    python3 fakeai.py <port> <mode>

mode: hang (accepts the request and never answers, for in-progress scenes), or an HTTP status such
as 429 or 500 (answers at once with that error, for error scenes). Point the app's custom or
OpenAI-compatible server setting at http://127.0.0.1:<port>/v1. GET requests (model lists) get a
one-model list so a settings screen shows the server as reachable.
"""
import json
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

port, mode = int(sys.argv[1]), sys.argv[2]
MESSAGES = {
    429: ("Rate limit exceeded: too many requests", "rate_limit"),
    500: ("upstream connect error or disconnect/reset before headers", "server_error"),
    503: ("The model is overloaded. Please try again later.", "overloaded"),
}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"data":[{"id":"fake"}],"models":[]}')

    def do_POST(self):
        self.rfile.read(int(self.headers.get("Content-Length", 0) or 0))
        if mode == "hang":
            time.sleep(3600)
            return
        code = int(mode)
        message, kind = MESSAGES.get(code, ("error", "error"))
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps({"error": {"message": message, "type": kind}}).encode())


ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
