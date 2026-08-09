#!/usr/bin/env python3
"""Entry point — start a Charming Tavern session (build docx §10).

Usage:  python3 play.py [--seed N] [--ambient N]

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
    ap = argparse.ArgumentParser(description="Play the Charming Tavern")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--stage4", choices=["templates", "grok"],
                    default="templates",
                    help="speech surface: deterministic templates or "
                         "Grok API (XAI_API_KEY; realizer fallback)")
    ap.add_argument("--ambient", type=int, default=2,
                    help="ambient ticks per traveler turn")
    args = ap.parse_args()

    from presentation.ui_cli import run_cli
    return run_cli(seed=args.seed, ambient_per_turn=args.ambient,
                   stage4=args.stage4)


if __name__ == "__main__":
    raise SystemExit(main())
