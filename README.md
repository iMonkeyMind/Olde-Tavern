# Living Worlds Tavern
See docs/CLAUDE_RESIDUAL_HONESTY.md — binding constraints on all
Claude-authored packaging/expression language in this repo.

# Living Worlds — Tavern Vertical Slice (Complete Residual-Honest Home)

7 August 2026 · Parametric Field Team

## What this is

A residual-honest, playable tavern vertical slice:

```
Traveler / NPC formal intention
  → Real GM World State (Phase 1 body/environment/mechanics + ITS + lore)
    → discrete outcome events only
```

Optionally the full stack:

```
Utterance → Funnel → Router → Living Engine pure metabolism
  → form_intentions → Orchestrator → Real GM → outcomes back
```

## Contents

| Path | Role |
|------|------|
| `gm_world_state_engine/` | Phase 1 physical + ITS + lore + engine |
| `real_gm_adapter.py` | Protocol adapter for the Orchestrator |
| `living_engine/` | Pure Stage-1 + hardened Higher-Layer Router |
| `orch_pkg/` | Tavern Orchestrator (thin routing only) |
| `tavern_slice/` | LivingKnotsAdapter + WorldLoop |
| `acceptance_real_gm.py` | 15 residual-honest checks against real GM |
| `play_tavern_loop.py` | Minimal scripted physical smoke loop |
| `presentation/` | Free-text mapper, ambient ticker, Stage-4 verbalizer, session, CLI |
| `cast_and_initial_state.py` | Named cast (Merrick, Lila, Tomas, Brin, Old Nan, Garrick, Wat, Pell) + starting Authority facts |
| `play.py` | **Playable game entry point (CLI)** |
| `play_web.py` | **Playable in the browser: AOL-style chatroom + live 2D overhead map** |
| `acceptance_playable.py` | 19 human-playable + residual-honest checks |

## Run

```bash
# PLAY THE GAME (interactive, AOL-chatroom style, in the terminal)
python3 play.py --seed 42

# With Grok as the Stage-4 speech surface (optional; falls back to
# deterministic templates on any API failure — the game never breaks):
XAI_API_KEY=... python3 play.py --stage4 grok
XAI_API_KEY=... python3 play_web.py --stage4 grok

# OR in the browser: chatroom beside a live 2D overhead plan
python3 play_web.py --seed 42     # then open http://127.0.0.1:8642

# Human-playable acceptance (docx §12)
python3 acceptance_playable.py

# Real GM acceptance
python3 acceptance_real_gm.py

# Minimal scripted smoke loop
python3 play_tavern_loop.py
```

In-game: /map draws a 2D overhead plan of the tavern (NPC positions,
significant objects, toppled/broken conditions — a read-only projection
of Authority state, so it can never disagree with the world). Type free text ("Hello there", "I walk to the bar", "order an
ale", "play us a tune", "I attack Tomas") or /look /help /about /quit.
The room keeps ticking with ambient NPC life between your turns.

## Residual honesty

- Pure Stage-1 freezes absolute (never imported or written by GM)
- Discrete outcome events only
- Same seed → identical resolution streams
- No continuous narrative or personality magnitudes
- Original D&D / Basic lineage mechanics only
- ITS gates and lore-facts constrain physical actions
- Layers preserved without collapse

## Status

- Presentation / Liveliness layer: implemented; human-playable acceptance green (19/19)
- Named cast spawned as Living Knots on locked rotations; traveler has no kernel
- Packaging + Router + pure kernel path: locked & hardened
- Physical GM Phase 1: implemented and acceptance green
- FakeGM no longer required for physical resolution
- Continuum residual remains under-resourced

*Transparency is the code. Ascending only. Pure Stage-1 freezes absolute.*
