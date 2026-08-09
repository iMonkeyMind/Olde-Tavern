"""Overhead tavern map — presentation layer (read-only).

Builds a discrete world view from Authority-PUBLIC facts only (zones,
bodies, objects, object conditions) and renders it as a 2D architectural
overhead plan. Never mutates GM or pure state; the view is a projection,
so the map can never disagree with the world.

Layout (fixed architecture of the Charming Tavern):

        HEARTH   |        BAR
      -----arch--+---hatch--------
                                  | PRIVATE
           COMMON ROOM    curtain |  BOOTH
      ---------door---------------+--------
                STREET
"""

from __future__ import annotations

from typing import Dict, List

from cast_and_initial_state import CAST, DISPLAY, TRAVELER

NPC_GLYPH = {"merrick": "M", "lila": "L", "tomas": "T", "brin": "B",
             "old_nan": "N", "garrick": "G", "wat": "W", "pell": "P",
             TRAVELER: "@"}

OBJ_GLYPH = [("stool", "s"), ("chair", "c"), ("table", "t"), ("bench", "n"),
             ("keg", "k"), ("barrel", "k"), ("mug", "m"), ("ale", "m"),
             ("bottle", "b"), ("dart", "d"), ("coin", "$"), ("key", "K"),
             ("spare_key", "K"), ("hearth_fire", "~"), ("tray", "y"),
             ("fiddle", "f"), ("shawl", "w"), ("ledger", "l")]

COND_MARK = {"toppled": "/", "broken": "x"}


def obj_glyph(obj: str) -> str:
    for prefix, g in OBJ_GLYPH:
        if str(obj).startswith(prefix):
            return g
    return "?"


def world_view(gm) -> Dict:
    """Discrete projection of Authority-public state for any map renderer."""
    conditions = gm.engine.public_object_states()
    view = {
        "zones": {z: {"people": [], "objects": []}
                  for z in gm.env.zones},
        "doors": {d.door_id: {"between": list(d.between), "open": d.open,
                              "locked": d.locked}
                  for d in gm.env.doors.values()},
        "noise": gm.env.noise,
        "alert": gm.env.alert_level,
    }
    for aid, body in sorted(gm.engine.bodies.items()):
        view["zones"].setdefault(body.zone, {"people": [], "objects": []})
        view["zones"][body.zone]["people"].append({
            "id": aid, "name": DISPLAY.get(aid, aid),
            "glyph": NPC_GLYPH.get(aid, aid[:1].upper()),
            "condition": body.condition.value,
            "traveler": aid == TRAVELER,
            "following": body.following,
        })
    for zone, items in gm.env.objects.items():
        view["zones"].setdefault(zone, {"people": [], "objects": []})
        for obj in sorted(items):
            view["zones"][zone]["objects"].append({
                "id": obj, "glyph": obj_glyph(obj),
                "condition": conditions.get(obj, "intact"),
            })
    return view


# ------------------------------------------------------------ ASCII plan --

W = 54


def _tokens_people(zone: Dict) -> str:
    toks = []
    for p in zone["people"]:
        g = p["glyph"]
        if p["condition"] in ("incapacitated", "dead"):
            g = g.lower() if g != "@" else "@!"
        toks.append(g)
    return " ".join(toks)


def _tokens_objects(zone: Dict) -> str:
    toks = []
    for o in zone["objects"]:
        toks.append(o["glyph"] + COND_MARK.get(o["condition"], ""))
    return " ".join(toks)


def _box_write(grid: List[List[str]], r: int, c: int, text: str,
               maxw: int) -> None:
    for i, ch in enumerate(text[:maxw]):
        grid[r][c + i] = ch


def render_ascii(view: Dict) -> List[str]:
    """Fixed 54-wide architectural plan; content projected per zone."""
    H = 15
    g = [[" "] * W for _ in range(H)]

    def hline(r, c0, c1):
        for c in range(c0, c1 + 1):
            g[r][c] = "-"

    def vline(c, r0, r1):
        for r in range(r0, r1 + 1):
            g[r][c] = "|"

    # outer shell
    hline(0, 0, W - 1)
    hline(11, 0, W - 1)
    vline(0, 0, 11)
    vline(W - 1, 0, 11)
    for r, c in ((0, 0), (0, W - 1), (11, 0), (11, W - 1)):
        g[r][c] = "+"
    # hearth | bar partition and their floor wall
    vline(18, 0, 4)
    hline(4, 0, W - 1)
    g[4][0] = "+"
    g[4][W - 1] = "+"
    g[0][18] = "+"
    g[4][18] = "+"
    # private booth (right side of common room)
    vline(38, 4, 8)
    hline(8, 38, W - 1)
    g[4][38] = "+"
    g[8][38] = "+"
    g[8][W - 1] = "+"
    # door gaps (open passages shown as gaps, labeled)
    _box_write(g, 4, 6, " arch ", 6)        # hearth_arch
    _box_write(g, 4, 24, " hatch ", 7)      # bar_hatch
    d = view["doors"]
    curtain = " = " if d.get("booth_curtain", {}).get("open", True) else "|X|"
    _box_write(g, 6, 37, curtain, 3)        # booth_curtain gap in wall
    front = " door " if d.get("front_door", {}).get("open", True) else " DOOR LOCKED "
    _box_write(g, 11, 20, front, len(front))

    # labels
    _box_write(g, 1, 2, "HEARTH", 16)
    _box_write(g, 1, 20, "BAR", 18)
    _box_write(g, 5, 2, "COMMON ROOM", 20)
    _box_write(g, 5, 40, "BOOTH", 13)
    _box_write(g, 12, 2, "STREET", 10)

    # zone content: (people_row, objects_row, col, width)
    slots = {
        "hearth": (2, 3, 2, 15),
        "bar": (2, 3, 20, 32),
        "common_room": (7, 9, 2, 35),
        "private_booth": (6, 7, 40, 12),
        "door_exterior": (13, 13, 2, 50),
    }
    for zone, (pr, orow, c, w) in slots.items():
        z = view["zones"].get(zone, {"people": [], "objects": []})
        _box_write(g, pr, c, _tokens_people(z), w)
        obj = _tokens_objects(z)
        if zone == "door_exterior":
            people = _tokens_people(z)
            _box_write(g, 13, 2, (people + "  " + obj).strip(), 50)
        else:
            _box_write(g, orow, c, obj, w)

    lines = ["".join(row).rstrip() for row in g]
    legend = ("@ you   " + "  ".join(
        f"{NPC_GLYPH[a]} {DISPLAY[a][:1].upper() + DISPLAY[a][1:]}" for a in sorted(CAST)))
    lines.append(legend)
    lines.append("objects: s stool  c chair  t table  k keg  m mug/ale  "
                 "b bottle  d dart  $ coin  ~ fire   / toppled  x broken")
    return lines
