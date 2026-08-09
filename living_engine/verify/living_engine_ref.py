#!/usr/bin/env python3
"""Reference mirror of the Living Engine (verification only).

The deliverable implementation is the Erlang/OTP source in ../src. This file
mirrors the same frozen rules 1:1 so the residual-honesty acceptance tests can
be executed without an Erlang runtime. Structure mirrors the layer boundary:
everything between PURE-KERNEL markers is the pure Stage-1 kernel and is
executed STANDALONE (living layers stripped) for the isolatability test.
"""
from itertools import product

# ======================= PURE-KERNEL BEGIN =======================
ELEMS = ["ne","ni","se","si","te","ti","fe","fi"]
CLASS = {"ne":"n","ni":"n","se":"s","si":"s","te":"t","ti":"t","fe":"f","fi":"f"}
SIB   = {"ne":"se","se":"ne","ni":"si","si":"ni","te":"fe","fe":"te","ti":"fi","fi":"ti"}
OPP   = {"ne":"ni","ni":"ne","se":"si","si":"se","te":"ti","ti":"te","fe":"fi","fi":"fe"}
def attitude(e): return "extro" if e in ("ne","se","te","fe") else "intro"
def rationality(e): return "irrational" if CLASS[e] in "ns" else "rational"

EGO = {"ile":("ne","ti"),"sei":("si","fe"),"ese":("fe","si"),"lii":("ti","ne"),
       "eie":("fe","ni"),"lsi":("ti","se"),"sle":("se","ti"),"iei":("ni","fe"),
       "see":("se","fi"),"ili":("ni","te"),"lie":("te","ni"),"esi":("fi","se"),
       "lse":("te","si"),"eii":("fi","ne"),"iee":("ne","fi"),"sli":("si","te")}
TIMS = list(EGO)

def stack(t):
    L,C = EGO[t]
    return [L,C,SIB[L],SIB[C],OPP[SIB[L]],OPP[SIB[C]],OPP[L],OPP[C]]
def position_of(t, el): return stack(t).index(el)+1
def dominant_perceiving(t):
    L,C = EGO[t]
    return L if rationality(L)=="irrational" else C
def temperament(t):
    L = EGO[t][0]
    return {"extroirrational":"ep","extrorational":"ej",
            "introirrational":"ip","introrational":"ij"}[attitude(L)+rationality(L)]

# cube_geometry: position-to-access (ABSOLUTE FREEZE, confirmed verbatim)
ACCESS = {1:(4,"conscious",True,"accepting","leading"),
          2:(3,"conscious",True,"producing","creative"),
          3:(2,"conscious",False,"accepting","role"),
          4:(1,"conscious",False,"producing","vulnerable"),
          5:(1,"automatic",True,"accepting","suggestive"),
          6:(2,"automatic",True,"producing","activating"),
          7:(3,"automatic",False,"accepting","ignoring"),
          8:(4,"automatic",False,"producing","demonstrative")}
def dimensionality(pos, altitude):   # residual #2: independent contributions
    return {"model_a":ACCESS[pos][0], "radial":altitude,
            "contributions":"independent"}

# le_shells: the four locked Shell signs (ABSOLUTE FREEZE)
SHELL_SIGNS = ["premature_translation","forced_placement",
               "new_defensive_structure","residual_fragmentation"]

class FreezeViolation(AssertionError):
    """Permanent residual-honesty check failure. Raised explicitly (never
    via the assert statement) so `python -O` cannot strip the guard.
    Subclasses AssertionError so existing handlers keep their meaning."""

# le_cape: Release -> Leadership(St+Tm) -> Reversion -> Re-ownership
PHASES = ["release","leadership_st_tm","reversion","reownership"]
def advance(st):
    st = dict(st)
    if st["cape_phase"]=="reownership":
        if not st["shell_signs"]:
            st["altitude"] += 1          # raise iff zero residual Shells
        st["cape_phase"]="release"
    else:
        st["cape_phase"]=PHASES[PHASES.index(st["cape_phase"])+1]
    return st

# le_state / le_transition (kernel behavior: NO domain-pair/ITR/Benefit calls)
def new(tim, surface=None):
    return {"rotation":tim,"cape_phase":"release","shell_signs":[],
            "altitude":0,"domain_content":{},"surface":surface}
def pure_projection(st):
    return {k:(sorted(v) if k=="shell_signs" else v)
            for k,v in st.items() if k!="surface"}
def apply_event(ev, st):
    st = {**st, "shell_signs":list(st["shell_signs"])}
    if ev=="advance_cape": return advance(st)
    if ev=="noop": return st
    k = ev[0]
    if k=="mark_shell":
        if ev[1] not in SHELL_SIGNS:     # permanent: survives python -O
            raise FreezeViolation("only the four locked Shell signs: %r"%(ev[1],))
        st["shell_signs"]=sorted(set(st["shell_signs"])|{ev[1]}); return st
    if k=="clear_shell":
        st["shell_signs"]=[s for s in st["shell_signs"] if s!=ev[1]]; return st
    if k=="set_domain_content":
        if not isinstance(ev[1], dict):  # opaque discrete content; permanent
            raise FreezeViolation("domain content must be a map: %r"%(ev[1],))
        st["domain_content"]=ev[1]; return st
    if k=="enrich_surface":
        st["surface"]=ev[1]; return st   # never read by pure rules
    raise ValueError(ev)
CAUSE = {"advance_cape":"cape_cycle","mark_shell":"shell_residual",
         "clear_shell":"shell_resolution","set_domain_content":"domain_pair_update",
         "enrich_surface":"surface_only_no_pure_effect","noop":"none"}
def transition(st, intention, ev, seq):
    s1 = apply_event(ev, st)
    key = ev if isinstance(ev,str) else ev[0]
    return s1, {"seq":seq,"intention":intention,"event":ev,
                "before":pure_projection(st),"after":pure_projection(s1),
                "cause":CAUSE[key]}
def replay(st, events):
    for e in events: st = apply_event(e, st)
    return st
# ======================== PURE-KERNEL END ========================

def emit_traces(st):
    t = pure_projection(st)
    t["surface_enrichment"] = ("none" if st["surface"] is None
                               else {"values":st["surface"],"load_bearing":"never"})
    return t

# ---- le_domain_pairs (HIGHER LAYER; residual #1 verbatim) ----
PAIR = {"n":["its","i"],"s":["we","it"],"t":["its","it"],"f":["i","we"]}
DOMAINS = ["its","i","we","it"]
def element_pair(e): return PAIR[CLASS[e]]

# ---- le_itr (higher-order layer) ----
def route(t):
    L,C = EGO[t]
    return {"from":element_pair(L),"to":element_pair(C),
            "rule":"leading_pair_to_creative_pair"}
def ego_transfer(src, rcv):
    L,C = EGO[src]
    return [{"role":"leading_pair","element":L,"domain_pair":element_pair(L),
             "receiver_position":position_of(rcv,L)},
            {"role":"creative_pair","element":C,"domain_pair":element_pair(C),
             "receiver_position":position_of(rcv,C)}]
def tim_from_ego(L,C): return next(t for t in TIMS if EGO[t]==(L,C))
def beneficiary(t):
    L,C = EGO[t]; return tim_from_ego(SIB[OPP[C]], OPP[L])
def supervisee(t):
    L,C = EGO[t]; return tim_from_ego(C, SIB[L])
def ring(t, step):
    r=[t]; n=step(t)
    while n!=t: r.append(n); n=step(n)
    return r

# ---- le_atlas (Layer 2) ----
FACE = {"ne":"openness_unresolved_potential","si":"comfort_embodied_stabilization",
        "se":"force_impact_territorial_claim","ni":"trajectory_anticipation"}
ROMANCE = {"ne":"childlike","si":"caring","se":"aggressor","ni":"victim"}
CYCLE = ["p_leading_extro","j_leading_extro","p_leading_intro","j_leading_intro"]
PRIMARY = {"p_leading_extro":[6,8],"j_leading_extro":[6,8],
           "p_leading_intro":[5,7],"j_leading_intro":[5,7]}
def native_sensation(t):
    L=EGO[t][0]
    return {"irrationalextro":"p_leading_extro","rationalextro":"j_leading_extro",
            "irrationalintro":"p_leading_intro","rationalintro":"j_leading_intro"
            }[rationality(L)+attitude(L)]
def drive_sensation(t, phase):
    return CYCLE[(CYCLE.index(native_sensation(t))+PHASES.index(phase))%4]
def vital_supports(t):
    if attitude(EGO[t][0])=="extro":
        return {"polarity":"extro","supports":[(6,"activating"),(8,"demonstrative")]}
    return {"polarity":"intro","supports":[(5,"suggestive"),(7,"ignoring")]}
def layers(t):
    L,C = EGO[t]; dp = dominant_perceiving(t)
    return {"native_romantic_emergence":{"ego_pair":[L,C],"valued":True,
                                         "field":"generative_attraction"},
            "perceptual_signature":{"element":dp,"face":FACE[dp]},
            "competence_based_execution":{"domain_pair":element_pair(C),
                                          "lawful":True,"direction":"ascending_only"},
            "vital_drive_cycle":vital_supports(t)}
def allowed_channels(t):
    L,C = EGO[t]; st = stack(t)
    return sorted({L,C,*[st[p-1] for p,_ in vital_supports(t)["supports"]]})
def envelope(traces):
    t, ph = traces["rotation"], traces["cape_phase"]
    lay = layers(t); sens = drive_sensation(t, ph)
    return {"tim":t,"cape_phase":ph,"altitude":traces["altitude"],
            "drive_sensation":{"dominant":sens,"primary_supports":PRIMARY[sens]},
            "layers":lay,
            "surface_phenotypes":{"romance_style":ROMANCE[dominant_perceiving(t)],
                                  "temperament":temperament(t),
                                  "of_drive_sensation":sens,"generative":"never"},
            "itr_route":route(t),"domain_content":traces["domain_content"],
            "allowed_channels":allowed_channels(t),
            "shell_constraints":{"residual_signs":traces["shell_signs"],
                                 "rule":"non_conductive_must_remain_visible",
                                 "prettify":"forbidden"}}
def living_view(st): return envelope(emit_traces(st))

# ---- le_surface (Layer 3, Finding E) ----
def surface_valid(m):
    if m is None: return True
    if not isinstance(m, dict): return False
    try:
        return (m["p"]>=0 and m["d"]>=0 and 0<=m["kappa"]<=1
                and m["style_pole"] in ("positivist","negativist"))
    except (KeyError, TypeError):
        return False
def failure_to_shell(severity, sign):
    if severity not in ("soft","hard"):  # permanent: survives python -O
        raise FreezeViolation("severity must be soft|hard: %r"%(severity,))
    return ("mark_shell", sign) if sign in SHELL_SIGNS \
        else ("error", ("not_a_locked_shell_sign", sign))

# ---- le_expression ----
def render(intention, env):
    lay = env["layers"]
    return {"intention":intention,"channels":env["allowed_channels"],
            "register":lay["perceptual_signature"]["face"],
            "romantic_field":lay["native_romantic_emergence"]["ego_pair"],
            "execution_domain":lay["competence_based_execution"]["domain_pair"],
            "vital_polarity":lay["vital_drive_cycle"]["polarity"],
            "drive_sensation":env["drive_sensation"]["dominant"],
            "residual_marks":env["shell_constraints"]["residual_signs"],
            "envelope_tim":env["tim"]}
def validate(out, env):
    checks = {
      "channels_within_envelope":
          set(out.get("channels",[])) <= set(env["allowed_channels"]),
      "residual_shells_visible":
          sorted(out.get("residual_marks",["<missing>"])) ==
          sorted(env["shell_constraints"]["residual_signs"]),
      "execution_domain_lawful":
          out.get("execution_domain") ==
          env["layers"]["competence_based_execution"]["domain_pair"],
      "no_personality_magnitude_identity":
          "personality_magnitudes" not in out and "identity_magnitudes" not in out,
      "envelope_tim_match": out.get("envelope_tim")==env["tim"]}
    bad = [k for k,v in checks.items() if not v]
    return "ok" if not bad else ("violation", bad)

# ---- le_observer ----
def causal_chain(traces):
    return [{"seq":x["seq"],"cause":x["cause"],
             "changed":[k for k in x["after"] if x["before"].get(k)!=x["after"][k]]}
            for x in traces]
def verify_reconstruction(s0, events, final):
    return pure_projection(replay(s0, events)) == pure_projection(final)

# =====================  acceptance tests  =====================
results = []
def T(name, cond): results.append((name, bool(cond)))
SURFACE = {"p":0.62,"d":0.31,"kappa":0.7,"style_pole":"positivist"}

# A. Pure core isolatable: execute ONLY the pure-kernel section (living
# layers stripped) and run kernel behavior end-to-end inside it.
src = open(__file__).read()
pure_src = src.split("PURE-KERNEL BEGIN =")[1].split("# ==")[1]  # marker guard
pure_src = src[src.index("PURE-KERNEL BEGIN"):src.index("PURE-KERNEL END")]
pure_src = "\n".join(pure_src.splitlines()[1:])
ns = {}
try:
    exec(pure_src, ns)
    s0 = ns["new"]("ile")
    fin = ns["replay"](s0, ["advance_cape"]*4 + [("mark_shell","forced_placement")])
    stripped_ok = (fin["altitude"]==1 and fin["shell_signs"]==["forced_placement"]
                   and ns["pure_projection"](fin)["rotation"]=="ile")
except Exception:
    stripped_ok = False
T("A. pure core isolatable (kernel runs with living layers stripped)", stripped_ok)

# B. purity: no continuous magnitudes as identity; Finding E optional only
s, ss = new("ile"), new("ile", SURFACE)
ev = ["advance_cape",("mark_shell","forced_placement"),"advance_cape"]
T("B. pure identity free of magnitudes; Finding E surface-only & validated",
  pure_projection(s)==pure_projection(ss)
  and pure_projection(replay(s,ev))==pure_projection(replay(ss,ev))
  and not any(isinstance(v,float) for v in pure_projection(ss).values())
  and surface_valid(SURFACE) and surface_valid(None)
  and not surface_valid({"p":-1,"d":0,"kappa":0.5,"style_pole":"positivist"})
  and not surface_valid({"p":1,"d":0,"kappa":1.5,"style_pole":"negativist"}))

# C. four locked Shell signs; Soft/Hard failures map only onto them
try:
    apply_event(("mark_shell","made_up"), new("sle")); bad_rejected=False
except AssertionError:
    bad_rejected=True
T("C. Shell marks & failures restricted to the four locked signs",
  bad_rejected
  and failure_to_shell("soft","premature_translation")==("mark_shell","premature_translation")
  and failure_to_shell("hard","prettified")[0]=="error")

# D. reconstructible without Atlas
s0 = new("lii")
ev2 = ["advance_cape","advance_cape",("mark_shell","new_defensive_structure"),
       ("set_domain_content",{"its":"x","i":"y"}),
       "advance_cape","advance_cape",("clear_shell","new_defensive_structure"),
       "advance_cape"]
T("D. pure transitions reconstructible without Atlas",
  verify_reconstruction(s0, ev2, replay(s0, ev2)))

# E. Atlas deterministic; four distinct layers; locked faces; phenotypes
ok = True
for t, ph in product(TIMS, PHASES):
    tr = emit_traces(new(t)); tr["cape_phase"]=ph
    ok &= envelope(tr)==envelope(tr)
    ok &= set(envelope(tr)["layers"])=={"native_romantic_emergence",
        "perceptual_signature","competence_based_execution","vital_drive_cycle"}
faces = {t: layers(t)["perceptual_signature"]["face"] for t in TIMS}
ok &= (faces["ile"]=="openness_unresolved_potential"
       and faces["sei"]=="comfort_embodied_stabilization"
       and faces["esi"]=="force_impact_territorial_claim"
       and faces["ili"]=="trajectory_anticipation")
ph_ile = living_view(new("ile"))["surface_phenotypes"]
ok &= ph_ile["romance_style"]=="childlike" and ph_ile["generative"]=="never"
T("E. Atlas deterministic; layers distinct; locked faces & phenotypes", ok)

# F. expression never leaves the envelope
st = replay(new("eie"), [("mark_shell","premature_translation")])
env = living_view(st); out = render({"say":"hello"}, env)
T("F. expression stays inside Atlas envelope",
  validate(out, env)=="ok" and validate({**out,"channels":["te"]}, env)!="ok")

# G. shell residuals visible, never prettified
st = replay(new("sli"), [("mark_shell","residual_fragmentation")])
env = living_view(st); out = render({}, env)
T("G. residual Shell signs remain visible",
  out["residual_marks"]==["residual_fragmentation"]
  and validate({**out,"residual_marks":[]}, env)!="ok")

# H. CAPE raises only when residual Shells = 0 after a full cycle
cyc = ["advance_cape"]*4
clean  = replay(new("see"), cyc)
marked = replay(new("see"), [("mark_shell","forced_placement")]+cyc)
cleared= replay(marked, [("clear_shell","forced_placement")]+cyc)
T("H. CAPE raising iff zero residual Shell signs after full cycle",
  clean["altitude"]==1 and marked["altitude"]==0 and cleared["altitude"]==1)

# I. dual-regime observation; residual #2 independent contributions
s0 = new("iee")
s1,t1 = transition(s0,{}, "advance_cape",1)
s2,t2 = transition(s1,{}, ("mark_shell","forced_placement"),2)
s3,t3 = transition(s2,{}, ("enrich_surface",SURFACE),3)
ch = causal_chain([t1,t2,t3])
T("I. pure causal chains; residual #2 kept as independent contributions",
  ch[0]["cause"]=="cape_cycle" and ch[0]["changed"]==["cape_phase"]
  and ch[1]["changed"]==["shell_signs"] and ch[2]["changed"]==[]
  and dimensionality(1, s3["altitude"])=={"model_a":4,"radial":0,
                                          "contributions":"independent"})

# J. structure: stacks, ITR ego transfer, four closed Benefit cycles
ok = all(len(set(stack(t)))==8 for t in TIMS)
brings = {tuple(sorted(ring(t, beneficiary))) for t in TIMS}
srings = {tuple(sorted(ring(t, supervisee))) for t in TIMS}
ok &= len(brings)==4 and all(len(r)==4 for r in brings)
ok &= len(srings)==4 and all(len(r)==4 for r in srings)
et = ego_transfer("ile","sei")
ok &= (et[0]["role"]=="leading_pair" and et[0]["receiver_position"]==5
       and et[1]["receiver_position"]==6)
ok &= route("ile")=={"from":["its","i"],"to":["its","it"],
                     "rule":"leading_pair_to_creative_pair"}
T("J. 16 locked stacks; ITR ego transfer; four closed Benefit cycles", ok)

print("Living Engine — residual-honesty acceptance run (v1.1 freezes)")
print("="*62)
for name, passed in results:
    print(("PASS  " if passed else "FAIL  ") + name)
print("="*62)
print("Benefit cycles: " + " | ".join(
    "->".join(r) for r in sorted({tuple(ring(t,beneficiary)) for t in TIMS
                                  if t==min(ring(t,beneficiary))})))
raise SystemExit(0 if all(p for _,p in results) else 1)
