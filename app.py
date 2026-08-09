#!/usr/bin/env python3
"""Deploy entrypoint — Charming Tavern, host-anywhere edition.

Reads everything from the environment (PaaS-friendly):
  PORT          port to bind (default 8642)
  HOST          bind address (default 0.0.0.0 for hosting)
  SEED          world seed (default 42)
  XAI_API_KEY   if set, Grok voices the room (--stage4 grok);
                if absent, deterministic templates. The key lives ONLY
                server-side; the client never sees it.
  XAI_MODEL     optional (default grok-4-1-fast-non-reasoning)

One process = one tavern = one shared evening: every visitor speaks
through the same traveler. That is the design (a chatroom with a world
behind it), not a limitation to hide.
"""
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

os.environ.setdefault("LIVING_ENGINE_DIR", os.path.join(ROOT, "living_engine"))
os.environ.setdefault("ORCHESTRATOR_DIR", os.path.join(ROOT, "orch_pkg"))

sys.argv = ["app.py",
            "--seed", os.environ.get("SEED", "42"),
            "--port", os.environ.get("PORT", "8642"),
            "--stage4",
            "grok" if os.environ.get("XAI_API_KEY") else "templates"]
from play_web import main
sys.exit(main())
