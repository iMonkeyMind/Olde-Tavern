#!/usr/bin/env python3
"""Adversarial gate suite — residual-honesty hardening v1.1.1.

Proves, against the live gate mirror (verify/le_router_ref.py, which is
1:1 with src/le_packet_gate.erl):

  1. TOTALIZATION — every malformed packet shape yields a clean
     ("reject", Reasons); the gate never raises on packet structure.
  2. BIT-IDENTICAL VALID BEHAVIOR — the locked valid packet still passes,
     is returned unrewritten (identity), and its reject-rule reason list
     for each classic §4.1 violation is unchanged.
  3. FREEZE CHECKS SURVIVE OPTIMIZATION — under `python -O` the kernel's
     locked-Shell-sign guard, the opaque-domain-content guard, the
     Finding-E severity guard, and the residual-#1 domain-keys guard all
     still raise; and both frozen suites still pass 10/10 and 27/27.
  4. FUZZ — deterministic structural mutation storm: every outcome is
     ok/reject, never an exception.

Run:  python3 adversarial_gate_suite.py     (also re-run under -O)
"""
import contextlib, copy, importlib.util, io, os, random, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, fname):
    spec = importlib.util.spec_from_file_location(name,
                                                  os.path.join(HERE, fname))
    mod = importlib.util.module_from_spec(spec)
    with contextlib.redirect_stdout(io.StringIO()):
        try:
            spec.loader.exec_module(mod)
        except SystemExit as e:
            if e.code not in (0, None):
                raise
    return mod


rr = load("rr_gate", "le_router_ref.py")
le = rr.le

results = []


def T(name, cond):
    results.append((name, bool(cond)))


def reject_with(pk, head):
    """validate rejects AND the reason list contains `head` (bare reason
    or first element of a reason tuple). Never raises."""
    verdict, payload = rr.validate(pk)
    if verdict != "reject":
        return False
    return any((r == head) or (isinstance(r, tuple) and r and r[0] == head)
               for r in payload)


def total(pk):
    """validate returns a verdict — any exception is a totalization FAIL."""
    try:
        v = rr.validate(pk)
        return v[0] in ("ok", "reject")
    except Exception:
        return False


def run():
    P = rr.packet

    # ---- 1. totalization over every mandated malformed shape -------------
    T("origin_string_rejects_clean",
      reject_with(dict(P(), origin="we,sf"), "origin_not_a_map"))
    T("origin_none_rejects_clean",
      reject_with(dict(P(), origin=None), "origin_not_a_map"))
    T("origin_list_rejects_clean",
      reject_with(dict(P(), origin=["we", "sf"]), "origin_not_a_map"))
    T("origin_missing_rejects_clean",
      reject_with({k: v for k, v in P().items() if k != "origin"},
                  "origin_perspective_not_locked"))
    T("route_missing_rejects_clean",
      reject_with({k: v for k, v in P().items() if k != "route"},
                  "route_not_in_locked_sixteen"))
    T("route_wrong_type_int_rejects_clean",
      reject_with(dict(P(), route=7), "route_not_in_locked_sixteen"))
    T("route_unhashable_list_rejects_clean",
      reject_with(dict(P(), route=["mobilize"]),
                  "route_not_in_locked_sixteen"))
    T("route_unhashable_dict_rejects_clean",
      reject_with(dict(P(), route={"r": "mobilize"}),
                  "route_not_in_locked_sixteen"))
    T("route_origin_mismatch_still_detected",
      reject_with(dict(P(), route="contemplate"), "route_origin_mismatch"))
    T("polarity_wrong_type_rejects_clean",
      reject_with(dict(P(), polarity=3), "polarity_not_locked"))
    T("active_primitives_not_a_list_rejects_clean",
      reject_with(dict(P(), active_primitives="none"),
                  "active_primitives_missing_or_empty"))
    T("active_primitives_dict_rejects_clean",
      reject_with(dict(P(), active_primitives={"element": "se"}),
                  "active_primitives_missing_or_empty"))
    T("element_not_in_locked_eight_rejects_clean",
      reject_with(dict(P(), active_primitives=[
          {"element": "qq", "evidence": "x"}]), "element_not_locked"))
    T("missing_evidence_span_rejects_clean",
      reject_with(dict(P(), active_primitives=[{"element": "se"}]),
                  "evidence_span_missing"))
    T("unlocked_residual_sign_rejects_clean",
      reject_with(dict(P(), conductivity={"status": "shell_risk",
                                          "residual_signs": ["prettified"]}),
                  "shell_sign_not_locked"))
    T("conductivity_string_rejects_clean",
      reject_with(dict(P(), conductivity="clean"), "conductivity_not_a_map"))
    T("conductivity_none_rejects_clean",
      reject_with(dict(P(), conductivity=None), "conductivity_not_a_map"))
    T("residual_signs_int_rejects_clean",
      reject_with(dict(P(), conductivity={"status": "shell_risk",
                                          "residual_signs": 7}),
                  "residual_signs_not_a_list"))
    T("residual_signs_none_rejects_clean",
      reject_with(dict(P(), conductivity={"status": "shell_risk",
                                          "residual_signs": None}),
                  "residual_signs_not_a_list"))
    T("residual_signs_string_rejects_clean",
      reject_with(dict(P(), conductivity={"status": "shell_risk",
                                          "residual_signs": "forced_placement"}),
                  "residual_signs_not_a_list"))
    T("clean_status_with_signs_still_incoherent",
      reject_with(dict(P(), conductivity={"status": "clean",
                                          "residual_signs":
                                          ["forced_placement"]}),
                  "clean_status_with_residual_signs"))
    T("stray_float_field_rejects_clean",
      reject_with(dict(P(), demandedness=0.7),
                  "continuous_magnitude_as_load_bearing_field"))
    T("float_in_set_no_longer_escapes",
      reject_with(dict(P(), extra={0.7}),
                  "continuous_magnitude_as_load_bearing_field"))
    T("float_as_dict_key_no_longer_escapes",
      reject_with(dict(P(), extra={0.7: "x"}),
                  "continuous_magnitude_as_load_bearing_field"))
    T("float_in_frozenset_no_longer_escapes",
      reject_with(dict(P(), extra=frozenset([0.7])),
                  "continuous_magnitude_as_load_bearing_field"))
    T("float_under_surface_key_still_permitted",
      rr.validate(dict(P(), surface={"p": 0.5, "d": 0.2, "kappa": 0.9,
                                     "style_pole": "negativist"}))[0] == "ok")
    T("social_request_flag_int_rejects_clean",
      reject_with(dict(P(), social_request_flag=1),
                  "social_request_flag_not_boolean"))
    T("social_request_flag_string_rejects_clean",
      reject_with(dict(P(), social_request_flag="yes"),
                  "social_request_flag_not_boolean"))
    T("confidence_float_rejects_clean",
      reject_with(dict(P(), confidence=0.93), "confidence_not_discrete"))
    T("confidence_unknown_atom_rejects_clean",
      reject_with(dict(P(), confidence="certain"),
                  "confidence_not_discrete"))
    T("packet_not_a_map_rejects_clean",
      all(total(x) and rr.validate(x) == ("reject", ["packet_not_a_map"])
          for x in (None, 7, "packet", ["packet"], (1, 2))))
    deep = []
    for _ in range(200000):
        deep = [deep]
    T("pathological_nesting_no_recursion_error", total(dict(P(), extra=deep)))

    # ---- 2. valid behavior bit-identical --------------------------------
    p = P()
    snapshot = copy.deepcopy(p)
    verdict, out = rr.validate(p)
    T("valid_packet_still_passes", verdict == "ok")
    T("gate_returns_identity_never_rewrites", out is p and p == snapshot)
    classic = [
        (dict(P(), route="invented_route"), "route_not_in_locked_sixteen"),
        (dict(P(), polarity="sideways"), "polarity_not_locked"),
        (dict(P(), origin={"perspective": "x", "club": "sf"}),
         "origin_perspective_not_locked"),
    ]
    T("classic_reject_reasons_unchanged",
      all(reject_with(pk, h) for pk, h in classic))

    # ---- 3. freeze checks survive optimization --------------------------
    def raises_freeze(fn):
        try:
            fn()
            return False
        except AssertionError:      # FreezeViolation subclasses it
            return True
    T("mark_shell_unlocked_sign_raises",
      raises_freeze(lambda: le.apply_event(("mark_shell", "prettified"),
                                           le.new("ile"))))
    T("set_domain_content_non_map_raises",
      raises_freeze(lambda: le.apply_event(("set_domain_content", "x"),
                                           le.new("ile"))))
    T("failure_to_shell_bad_severity_raises",
      raises_freeze(lambda: le.failure_to_shell("catastrophic",
                                                "forced_placement")))
    T("freeze_violation_is_explicit_raise_not_assert",
      issubclass(le.FreezeViolation, AssertionError))
    if sys.flags.optimize == 0:
        env = dict(os.environ)
        probes = []
        for target in ("living_engine_ref.py", "le_router_ref.py"):
            r = subprocess.run([sys.executable, "-O",
                                os.path.join(HERE, target)],
                               capture_output=True, cwd=HERE, env=env)
            probes.append((target, r.returncode == 0))
        r = subprocess.run([sys.executable, "-O", __file__],
                           capture_output=True, cwd=HERE, env=env)
        probes.append(("adversarial_gate_suite(-O)", r.returncode == 0))
        for name, ok in probes:
            T(f"under_-O_{name}_passes", ok)

    # ---- 4. deterministic fuzz storm ------------------------------------
    rnd = random.Random(20260807)
    junk = [None, True, False, 0, 7, -1, 0.7, "x", "", b"bytes",
            [], [0.7], {}, {"k": 0.7}, {0.7: "k"}, {0.7}, (0.7,),
            ["se"], {"element": "se"}, float("nan"), float("inf")]
    keys = list(P().keys()) + ["extra", "surface"]
    fuzz_ok = True
    for _ in range(4000):
        pk = P()
        for _ in range(rnd.randint(1, 4)):
            k = rnd.choice(keys)
            if rnd.random() < 0.2 and k in pk:
                del pk[k]
            else:
                pk[k] = copy.deepcopy(rnd.choice(junk))
        fuzz_ok &= total(pk)
    T("fuzz_4000_mutations_total_no_exception", fuzz_ok)

    width = max(len(n) for n, _ in results)
    mode = "-O optimized" if sys.flags.optimize else "normal"
    print(f"Adversarial gate suite ({mode})")
    print("=" * (width + 6))
    for n, c in results:
        print(("PASS  " if c else "FAIL  ") + n.ljust(width))
    print("=" * (width + 6))
    passed = sum(c for _, c in results)
    print(f"{passed}/{len(results)} passed")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(run())
