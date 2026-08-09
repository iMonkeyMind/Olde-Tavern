# Presentation / Liveliness Layer (build docx §4, §10)

The fourth layer: what makes the stack a playable game. It owns the chat
log, the read/print loop, and nothing else. Every effect flows through a
locked surface of the three layers below it.

| Module | Role |
|--------|------|
| `free_text_mapper.py` | free text -> existing GM intentions and/or a valid Coordinate Packet (locked Router gate stays the sole judge). Invents no pure operators; unknowns fall to polite social color. |
| `ambient.py` | seeded discrete ticks: NPC speech/moves (GM-legal intentions), mild pure packets among NPCs, Authority-sub-vocabulary pure ticks. Same seed -> same room. |
| `verbalizer.py` | Stage-4 deterministic templates: discrete events / pure signatures -> 1–4 sentences of room prose. Never returns an intention; never mutates state. |
| `session.py` | bounded chat log + player sink + wiring. Owns no pure or GM state. |
| `ui_cli.py` | minimal interactive CLI loop. |

## Residual Honesty

- Pure Stage-1 freezes absolute. The kernel is never rewritten by GM,
  Orchestrator, verbalizer, or UI.
- Player is pure external Authority input. Stage-4 expression never
  produces intentions or mutates state.
- Discrete outcome events only. Same seed -> identical streams.
