"""Local web server for the AOL-style chatroom + live overhead map.

Stdlib only. UI layer: owns the HTTP loop and NOTHING else. Every effect
flows through TavernSession (which flows through the locked surfaces).
Single-threaded HTTPServer, so session access is naturally serialized.

GET  /        -> index.html
GET  /state   -> {log, view, legend, seed}
POST /say     -> {text} -> session.submit + ambient ticks -> new state
"""

from __future__ import annotations

import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer

from cast_and_initial_state import CAST, DISPLAY
from presentation.session import TavernSession
from presentation.tavern_map import NPC_GLYPH

HERE = os.path.dirname(os.path.abspath(__file__))

LEGEND = ("@ you   " + "  ".join(
    f"{NPC_GLYPH[a]} {DISPLAY[a][:1].upper() + DISPLAY[a][1:]}"
    for a in sorted(CAST))
    + "   |   s stool  c chair  t table  k keg  m mug/ale  b bottle  "
      "d dart  $ coin  K key   / toppled  x broken")


def make_handler(session: TavernSession, ambient_per_turn: int):

    class Handler(BaseHTTPRequestHandler):

        def _json(self, payload, code=200):
            body = json.dumps(payload).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _state(self):
            return {"log": session.transcript(),
                    "view": session.world_view(),
                    "legend": LEGEND,
                    "seed": session.seed}

        def do_GET(self):
            if self.path in ("/", "/index.html"):
                with open(os.path.join(HERE, "index.html"), "rb") as f:
                    body = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if self.path == "/state":
                self._json(self._state())
                return
            self.send_response(404)
            self.end_headers()

        def do_POST(self):
            if self.path != "/say":
                self.send_response(404)
                self.end_headers()
                return
            n = int(self.headers.get("Content-Length", 0) or 0)
            try:
                payload = json.loads(self.rfile.read(n) or b"{}")
                text = str(payload.get("text", ""))[:400]
            except (ValueError, TypeError):
                self._json({"error": "bad request"}, 400)
                return
            session.submit(text)
            if text.strip().lower() not in ("/map", "/help", "/about",
                                            "/look", "map", "help", "about",
                                            "look"):
                session.tick_ambient(ambient_per_turn)
            self._json(self._state())

        def log_message(self, *a):  # keep the terminal quiet
            pass

    return Handler


def serve(seed: int = 42, port: int = 8642, ambient_per_turn: int = 2,
          stage4: str = "templates"):
    session = TavernSession(seed=seed, stage4=stage4)
    session.start()
    host = os.environ.get("HOST", "127.0.0.1")
    httpd = HTTPServer((host, port),
                       make_handler(session, ambient_per_turn))
    print(f"The Charming Tavern is open at http://127.0.0.1:{port}"
          f"  (seed {seed})")
    print("Ctrl-C closes the tavern.")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nLast call. Goodnight.")
    return 0
