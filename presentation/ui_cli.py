"""Minimal interactive AOL-chatroom-style CLI (build docx §10).

Reads free text on stdin, prints Stage-4 room lines, and lets the room
tick with ambient life between and during turns. UI only: owns nothing
but the read/print loop.
"""

from __future__ import annotations

import sys

from presentation.session import TavernSession


def run_cli(seed: int = 42, ambient_per_turn: int = 2,
            stage4: str = "templates") -> int:
    session = TavernSession(seed=seed, stage4=stage4)
    print("=" * 62)
    print(" THE CHARMING TAVERN  ·  a Living Worlds room  ·  seed", seed)
    print("=" * 62)
    for line in session.start():
        print(line)

    while True:
        try:
            text = input("\n> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            for line in session.submit("/quit"):
                print(line)
            return 0

        for line in session.submit(text):
            print(line)
        if text.lower() in ("/quit", "/exit", "quit", "exit"):
            return 0

        # the room keeps living whether or not you spoke
        for line in session.tick_ambient(ambient_per_turn):
            print(line)


if __name__ == "__main__":
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 42
    raise SystemExit(run_cli(seed))
