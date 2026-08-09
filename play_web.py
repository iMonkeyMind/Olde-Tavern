#!/usr/bin/env python3
"""Entry point — Charming Tavern in the browser: AOL-style chatroom with a
live 2D overhead plan of the tavern (world-state projection, read-only).

Usage:  python3 play_web.py [--seed N] [--port N] [--ambient N]

Residual Honesty
  * Pure Stage-1 freezes absolute. The kernel is never rewritten by GM,
    Orchestrator, verbalizer, or UI.
  * Player is pure external Authority input. Stage-4 expression never
    produces intentions or mutates state.
  * Discrete outcome events only. Same seed -> identical streams.
"""
from __future__ import annotations

import argparse
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


def main() -> int:
    ap = argparse.ArgumentParser(description="Charming Tavern (web)")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--stage4", choices=["templates", "grok"],
                    default="templates",
                    help="speech surface: deterministic templates or "
                         "Grok API (XAI_API_KEY; realizer fallback)")
    ap.add_argument("--port", type=int, default=8642)
    ap.add_argument("--ambient", type=int, default=2)
    args = ap.parse_args()
    from presentation.ui_web.server import serve
    return serve(seed=args.seed, port=args.port,
                 ambient_per_turn=args.ambient, stage4=args.stage4)


if __name__ == "__main__":
    raise SystemExit(main())
