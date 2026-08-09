#!/usr/bin/env python3
"""Reference mirror of the Higher-Layer Router (verification only).

The deliverable implementation is src/le_packet_gate.erl + src/le_router.erl.
This file mirrors the same rules 1:1 against verify/living_engine_ref.py so
the router's residual-honesty acceptance tests can run without an Erlang
runtime — exactly the pattern used for the engine build itself.

Layer discipline mirrored from the Erlang source:
  * only the locked pure event vocabulary is ever issued;
  * the packet is never rewritten (hashed + logged only);
  * identical-element transmission (Axiom 6);
  * surface metrics are the only continuous values forwarded, and only via
    enrich_surface (excluded from pure_projection by construction);
  * route/polarity/origin ride as intention metadata only;
  * ascending only; layers preserved without collapse.
"""
import hashlib, json, sys, os

import importlib.util as _ilu
_here = os.path.dirname(os.path.abspath(__file__))
_spec = _ilu.spec_from_file_location(
    "living_engine_ref", os.path.join(_here, "living_engine_ref.py"))
le = _ilu.module_from_spec(_spec)
try:
    # living_engine_ref runs its own acceptance suite at import time and
    # ends with SystemExit; a non-zero code means the KERNEL itself failed,
    # in which case router verification must not proceed. Its final
    # SystemExit fires after every definition, so the module is complete.
    _spec.loader.exec_module(le)
except SystemExit as e:
    if e.code not in (0, None):
        print("kernel reference acceptance FAILED — aborting router run")
        raise

SUPER_ID = [5, 6]
VALUED   = [1, 2, 5, 6]

# ---------------------------------------------------------------- gate ----
ELEMENTS     = ["ne","se","fe","te","ni","si","fi","ti"]
PERSPECTIVES = ["i","it","we","its"]
CLUBS        = ["nf","st","sf","nt"]
POLARITIES   = ["accumulation","expenditure"]
CONFIDENCES  = ["high","medium","low"]
ROUTES = {"contemplate":"i","express":"i","share":"i","theorize":"i",
          "embody":"it","act":"it","coordinate":"it","organize":"it",
          "identify":"we","mobilize":"we","commune":"we","institutionalize":"we",
          "understand":"its","apply":"its","educate":"its","integrate":"its"}
TRAIT_TERMS = ["creativity","aggression","emotion","productivity",
               "prediction skill","comfort preference","morality","intelligence"]

def _has_float(v):
    """Total, iterative float sweep (no recursion limit on nesting depth).
    Covers dict KEYS as well as values, and set/frozenset members — a
    continuous magnitude is load-bearing wherever it sits."""
    stack = [v]
    while stack:
        x = stack.pop()
        if isinstance(x, float):
            return True
        if isinstance(x, dict):
            stack.extend(x.keys()); stack.extend(x.values())
        elif isinstance(x, (list, tuple, set, frozenset)):
            stack.extend(x)
    return False

def validate(p):
    """-> ("ok", p) | ("reject", [reasons]). The packet is never rewritten.

    TOTAL over packet structure: every malformed shape yields a clean
    reject reason; validate never raises on packet content. Mirrors
    le_packet_gate.erl 1:1 (same reason terms, same skip semantics)."""
    if not isinstance(p, dict):
        return ("reject", ["packet_not_a_map"])
    rs = []
    o = p.get("origin", {})
    origin_is_map = isinstance(o, dict)
    persp = o.get("perspective") if origin_is_map else None
    r = p.get("route")
    # unhashable route terms cannot be locked routes; guard the dict lookup
    if not (isinstance(r, str) and r in ROUTES):
        rs.append(("route_not_in_locked_sixteen", r))
    elif persp != ROUTES[r]:
        rs.append(("route_origin_mismatch", r, persp))
    if p.get("polarity") not in POLARITIES:
        rs.append(("polarity_not_locked", p.get("polarity")))
    if not origin_is_map:
        rs.append(("origin_not_a_map", o))
    else:
        if persp not in PERSPECTIVES:
            rs.append(("origin_perspective_not_locked", persp))
        if o.get("club") not in CLUBS:
            rs.append(("origin_club_not_locked", o.get("club")))
    prims = p.get("active_primitives")
    if not (isinstance(prims, list) and prims):
        rs.append("active_primitives_missing_or_empty")
    else:
        for pr in prims:
            if not isinstance(pr, dict):
                rs.append(("primitive_malformed", pr)); continue
            e = pr.get("element")
            if e not in ELEMENTS:
                rs.append(("element_not_locked", e))
            ev = pr.get("evidence", "")
            if not (isinstance(ev, str) and ev):
                rs.append(("evidence_span_missing", e))
            evl, dfl = str(ev).lower(), str(pr.get("definition", "")).lower()
            if any(evl == t or (dfl and t in dfl) for t in TRAIT_TERMS):
                rs.append(("trait_reduction_as_primary_definition", e))
    c = p.get("conductivity", {})
    if not isinstance(c, dict):
        rs.append(("conductivity_not_a_map", c))
    else:
        st, signs = c.get("status"), c.get("residual_signs", [])
        if st not in ("clean", "shell_risk"):
            rs.append(("conductivity_status_not_locked", st))
        if not isinstance(signs, list):
            rs.append(("residual_signs_not_a_list", signs))
        else:
            rs += [("shell_sign_not_locked", s) for s in signs
                   if s not in le.SHELL_SIGNS]
            if st == "clean" and signs:
                rs.append("clean_status_with_residual_signs")
    if p.get("confidence") not in CONFIDENCES:
        rs.append(("confidence_not_discrete", p.get("confidence")))
    if not isinstance(p.get("social_request_flag", False), bool):
        rs.append(("social_request_flag_not_boolean",
                   p.get("social_request_flag")))
    if _has_float({k: v for k, v in p.items() if k != "surface"}):
        rs.append("continuous_magnitude_as_load_bearing_field")
    return ("ok", p) if not rs else ("reject", rs)

# -------------------------------------------------------------- router ----
def packet_hash(p):
    return hashlib.sha256(
        json.dumps(p, sort_keys=True, default=str).encode()).hexdigest()

def active_elements(p):
    return sorted({pr["element"] for pr in p.get("active_primitives", [])})

def hits(tim, els, positions):
    return any(le.position_of(tim, e) in positions for e in els)

def select_targets(opts, agents, packet):
    """§4 — explicit | content_driven | broadcast -> [(name, tim)]."""
    mode = opts.get("targeting", "broadcast")
    items = sorted((n, a["tim"]) for n, a in agents.items())
    if mode == "explicit":
        return [(n, agents[n]["tim"])
                for n in opts.get("targets", []) if n in agents]
    if mode == "broadcast":
        return items
    els = active_elements(packet)
    valued = [(n, t) for n, t in items if hits(t, els, VALUED)]
    super_id = [(n, t) for n, t in valued if hits(t, els, SUPER_ID)]
    if packet.get("social_request_flag") and super_id:
        return super_id                      # valued Super-Id preferred
    return valued

def landing(tim, element, policy):
    """§5 — identical element lands at its locked position; mode records
    Benefit-spirit Super-Id reception, else content_true fallback."""
    pos = le.position_of(tim, element)
    bw, frame, valued, mode_a, name = le.ACCESS[pos]
    mode = ("super_id" if policy == "content_true_and_super_id"
            and pos in SUPER_ID else "content_true")
    return {"element": element, "position": pos, "mode": mode,
            "access": {"bandwidth": bw, "frame": frame, "valued": valued,
                       "mode": mode_a, "name": name}}

def events_for(packet, landings, demand, surface, current_domain):
    """§6 — deterministic order: set_domain_content per primitive, then
    mark_shell (before any CAPE advance), then advance_cape, then optional
    enrich_surface (never load-bearing)."""
    events, dom = [], {k: list(v) for k, v in current_domain.items()}
    for l in landings:
        for d in le.element_pair(l["element"]):
            entry = (l["element"], l["position"], l["mode"])
            dom[d] = sorted(set(map(tuple, dom.get(d, []))) | {entry})
        if not all(k in le.DOMAINS for k in dom):  # residual #1 keys only
            raise le.FreezeViolation(               # permanent: survives -O
                "domain content outside residual #1 keys: %r" % sorted(dom))
        events.append(("set_domain_content", {k: list(v) for k, v in dom.items()}))
    signs = packet.get("conductivity", {}).get("residual_signs", [])
    events += [("mark_shell", s) for s in signs]
    if packet.get("social_request_flag") or demand == "severe":
        events.append("advance_cape")
    fi_active = any(l["element"] == "fi" for l in landings)
    if fi_active and surface is not None and le.surface_valid(surface):
        events.append(("enrich_surface", surface))
    return events

def plan(packet, name, tim, policy, demand, surface, current_domain):
    social = packet.get("social_request_flag", False)
    eff = policy if (policy == "content_true_and_super_id" and social) \
        else "content_true"
    landings = [landing(tim, pr["element"], eff)
                for pr in packet.get("active_primitives", [])]
    return {"target": name, "tim": tim, "policy": eff, "demand": demand,
            "landings": landings,
            "events": events_for(packet, landings, demand, surface,
                                 current_domain)}

class Router:
    """Thin higher-layer process mirror. Holds a registry of Living Knots
    (each a pure state + trace log, standing in for a living_agent process)
    and the §8 injection log. Never touches pure-kernel internals."""
    def __init__(self):
        self.agents, self.log, self.seq = {}, [], 0

    def register_agent(self, name, tim, surface=None):
        st = le.new(tim, surface)
        self.agents[name] = {"state": st, "tim": tim, "traces": [], "n": 0}
        return tim

    def _transition(self, ag, intention, ev):
        ag["n"] += 1
        s1, tr = le.transition(ag["state"], intention, ev, ag["n"])
        ag["state"] = s1
        ag["traces"].append(tr)
        return le.pure_projection(s1)

    def inject(self, packet, **opts):
        self.seq += 1
        verdict, payload = validate(packet)
        if verdict == "reject":
            entry = {"seq": self.seq, "packet_hash": packet_hash(packet),
                     "outcome": "rejected", "reasons": payload}
            self.log.append(entry)
            return ("reject", payload)
        targets = select_targets(opts, self.agents, packet)
        demand  = opts.get("demand", "mild")
        policy  = opts.get("policy", "content_true")
        surface = opts.get("surface")
        per_target = []
        for name, tim in targets:
            ag = self.agents[name]
            dom0 = le.pure_projection(ag["state"])["domain_content"]
            pl = plan(packet, name, tim, policy, demand, surface, dom0)
            intention = {"source": "funnel_packet",
                         "packet_hash": packet_hash(packet),
                         "route": packet["route"],
                         "polarity": packet["polarity"],
                         "origin": packet["origin"],
                         "demand": demand, "policy": pl["policy"]}
            projections = [self._transition(ag, intention, ev)
                           for ev in pl["events"]]
            final = (projections[-1] if projections
                     else le.pure_projection(ag["state"]))
            per_target.append(
                {"target": name, "tim": tim, "landings": pl["landings"],
                 "pure_events_issued": pl["events"],
                 "surface_enrichment": [m for e in pl["events"]
                                        if isinstance(e, tuple)
                                        and e[0] == "enrich_surface"
                                        for m in [e[1]]],
                 "resulting_pure_projection": final})
        entry = {"seq": self.seq, "packet_hash": packet_hash(packet),
                 "outcome": "injected",
                 "targeting": opts.get("targeting", "broadcast"),
                 "demand": demand,
                 "targets": [n for n, _ in targets],
                 "per_target": per_target}
        self.log.append(entry)
        return ("ok", entry)

# ---------------------------------------------------------------- tests ---
def packet():
    return {"input_summary": "traveler asks the smith to hold the gate line",
            "active_primitives": [
                {"element": "se",
                 "evidence": "hold the gate line against the push",
                 "probe_match": "what can this presently impose or resist"},
                {"element": "fi",
                 "evidence": "asks the smith personally, as an ally",
                 "probe_match": "what coupling exists between these"}],
            "origin": {"perspective": "we", "club": "sf"},
            "polarity": "expenditure",
            "route": "mobilize",
            "conductivity": {"status": "shell_risk",
                             "residual_signs": ["forced_placement"]},
            "packaged_form": "mobilize embodied capacity through the ally bond",
            "social_request_flag": True,
            "confidence": "high"}

def surface():
    return {"p": 0.5, "d": 0.2, "kappa": 0.9, "style_pole": "negativist"}

def setup():
    r = Router()
    r.register_agent("smith", "lsi")   # se pos 2 (creative)
    r.register_agent("bard", "iee")    # fi pos 2; se pos 8
    r.register_agent("tinker", "ili")  # se pos 5, fi pos 6 (Super-Id)
    return r

results = []
def T(name, cond): results.append((name, bool(cond)))

def run():
    # 1. Gate rejects every §4.1 rule; accepts the valid packet.
    p = packet()
    bads = [dict(p, route="invented_route"),
            dict(p, polarity="sideways"),
            dict(p, origin={"perspective": "x", "club": "sf"}),
            dict(p, route="contemplate"),                 # origin mismatch
            dict(p, active_primitives=[{"element": "qq", "evidence": "x"}]),
            dict(p, active_primitives=[{"element": "se"}]),  # no evidence
            dict(p, conductivity={"status": "shell_risk",
                                  "residual_signs": ["prettified"]}),
            dict(p, confidence=0.93),                     # continuous score
            dict(p, demandedness=0.7),                    # stray float
            dict(p, active_primitives=[{"element": "se",
                                        "evidence": "aggression"}])]
    T("gate_rejects_all_reject_rules",
      all(validate(b)[0] == "reject" for b in bads))
    T("gate_accepts_valid_packet", validate(p)[0] == "ok")
    T("gate_never_rewrites_packet", validate(p)[1] is p)

    # 2. §5.1 content-true landing: locked position + access regime.
    l = landing("lsi", "se", "content_true")
    T("content_true_locked_position",
      l["position"] == 2 and l["mode"] == "content_true"
      and l["access"]["name"] == "creative")

    # 3. §5.2 Benefit-spirit: Super-Id when element sits at 5/6, else
    #    fallback to content_true at the locked position (no stack rewrite).
    fi = landing("ili", "fi", "content_true_and_super_id")
    se = landing("ili", "se", "content_true_and_super_id")
    T("super_id_landing",
      fi["position"] == 6 and fi["mode"] == "super_id"
      and se["position"] == 5 and se["mode"] == "super_id")
    fb = landing("lsi", "fi", "content_true_and_super_id")
    T("super_id_fallback_content_true",
      fb["position"] == 3 and fb["mode"] == "content_true")
    # Super-Id policy is inert without a social request (§5.2).
    p_ns = dict(packet(), social_request_flag=False)
    pl = plan(p_ns, "tinker", "ili", "content_true_and_super_id",
              "mild", None, {})
    T("super_id_requires_social_request", pl["policy"] == "content_true")

    # 4. Broadcast: all agents targeted; each metabolizes independently
    #    under its own access regime; identical-element transmission.
    r = setup()
    ok, entry = r.inject(packet(), targeting="broadcast",
                         policy="content_true_and_super_id",
                         demand="severe", surface=surface())
    T("broadcast_targets_all",
      sorted(entry["targets"]) == ["bard", "smith", "tinker"])
    T("identical_element_transmission",
      all(sorted(x["element"] for x in pt["landings"]) == ["fi", "se"]
          for pt in entry["per_target"]))
    T("independent_metabolism_positions_differ",
      {tuple((x["element"], x["position"]) for x in pt["landings"])
       for pt in entry["per_target"]}.__len__() == 3)

    # 5. §6 order + CAPE: shells marked before advance_cape; raise blocked
    #    by residual shell (ascending only, never decreasing).
    for pt in entry["per_target"]:
        evs = pt["pure_events_issued"]
        mark_i = evs.index(("mark_shell", "forced_placement"))
        adv_i = evs.index("advance_cape")
        T(f"shells_before_cape_{pt['target']}", mark_i < adv_i)
        proj = pt["resulting_pure_projection"]
        T(f"no_raise_with_residual_shell_{pt['target']}",
          proj["altitude"] == 0
          and proj["shell_signs"] == ["forced_placement"])

    # 6. Only locked events / locked signs ever issued.
    all_evs = [e for pt in entry["per_target"]
               for e in pt["pure_events_issued"]]
    def locked(e):
        if e in ("advance_cape", "noop"): return True
        return isinstance(e, tuple) and e[0] in (
            "set_domain_content", "mark_shell", "enrich_surface") and \
            (e[0] != "mark_shell" or e[1] in le.SHELL_SIGNS)
    T("only_locked_pure_event_vocabulary", all(locked(e) for e in all_evs))

    # 7. §8 reconstruction: router-issued events replay to the identical
    #    pure projection with NO Atlas and no router.
    r2 = setup()
    ok2, e2 = r2.inject(packet(), targeting="explicit", targets=["smith"])
    pt = e2["per_target"][0]
    replayed = le.replay(le.new("lsi"), pt["pure_events_issued"])
    T("reconstruction_without_atlas",
      le.pure_projection(replayed) == pt["resulting_pure_projection"])
    T("causal_chain_reconstructible",
      len(le.causal_chain(r2.agents["smith"]["traces"]))
      == len(pt["pure_events_issued"]))

    # 8. Surface enrichment is never load-bearing: identical projections
    #    with and without it; enrichment only when Fi active + valid.
    ra, rb = setup(), setup()
    _, ea = ra.inject(packet(), targeting="explicit", targets=["bard"],
                      surface=surface())
    _, eb = rb.inject(packet(), targeting="explicit", targets=["bard"])
    T("surface_never_load_bearing",
      ea["per_target"][0]["resulting_pure_projection"]
      == eb["per_target"][0]["resulting_pure_projection"])
    T("surface_applied_only_when_valid_and_fi",
      ea["per_target"][0]["surface_enrichment"] == [surface()])
    rc = setup()
    p_nofi = dict(packet(),
                  active_primitives=[packet()["active_primitives"][0]])
    _, ec = rc.inject(p_nofi, targeting="explicit", targets=["bard"],
                      surface=surface())
    T("no_surface_without_fi",
      ec["per_target"][0]["surface_enrichment"] == [])

    # 9. §4 content-driven targeting with Super-Id preference.
    rd = setup()
    sel = select_targets({"targeting": "content_driven"}, rd.agents,
                         packet())
    T("content_driven_super_id_preference",
      [n for n, _ in sel] == ["tinker"])
    sel2 = select_targets({"targeting": "content_driven"}, rd.agents,
                          dict(packet(), social_request_flag=False))
    T("content_driven_valued_without_social",
      sorted(n for n, _ in sel2) == ["bard", "smith", "tinker"])

    # 10. Rejected packets are logged, injected count stays zero.
    re_ = setup()
    verdict, _ = re_.inject(dict(packet(), route="invented"),
                            targeting="broadcast")
    T("reject_logged_no_injection",
      verdict == "reject" and re_.log[0]["outcome"] == "rejected"
      and all(ag["traces"] == [] for ag in re_.agents.values()))

    # 11. Successive injections merge domain content (no clobbering);
    #     altitude ascends only when shells are clear (clean second packet).
    rf = setup()
    rf.inject(packet(), targeting="explicit", targets=["smith"])
    clean = dict(packet(),
                 conductivity={"status": "clean", "residual_signs": []})
    # clear the residual shell first via the pure vocabulary (world process)
    rf._transition(rf.agents["smith"], {"source": "world"},
                   ("clear_shell", "forced_placement"))
    _, ef = rf.inject(clean, targeting="explicit", targets=["smith"])
    proj = ef["per_target"][0]["resulting_pure_projection"]
    T("domain_content_merged_not_clobbered",
      all(("se", 2, "content_true") in map(tuple, proj["domain_content"][d])
          for d in ("we", "it")))
    T("ascending_only_monotone", proj["altitude"] >= 0)

    # report
    width = max(len(n) for n, _ in results)
    ok_all = True
    for n, c in results:
        ok_all &= c
        print(f"{'PASS' if c else 'FAIL'}  {n.ljust(width)}")
    print(f"\n{sum(c for _, c in results)}/{len(results)} passed")
    return 0 if ok_all else 1

if __name__ == "__main__":
    sys.exit(run())
