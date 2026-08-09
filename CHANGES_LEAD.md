# Change list — lead handoff (v0.12 -> v1.0.0)
Standing order honored: nothing patched that should have been generated;
where a patch was found doing a generator's job, the patch was deleted
and the generator built. Pure Stage-1: zero bytes changed (verified).

## Generated (new)
1. presentation/conator.py — THE REVERSE FUNNEL, the funnel's exact
   mirror. Input: the Living Engine's NATIVE intention stream
   (form_intentions: {agent, intend: <one of the 16 locked route verbs>,
   polarity, in_reply_to, expression}). Output: formal GM intentions.
   It translates locked route semantics (mobilize=force, commune=be-with,
   organize=order-the-world, embody=inhabit-comfort, contemplate=
   stillness, ...) and binds arguments from Authority-public facts only.
   Like the funnel it may under-claim, never over-claim.
2. campaign_chaos.py — THE AGENT OF CHAOS: 50+ click pure-disruption
   campaign (violence, theft, vandalism, provocation, amends) under the
   full intersubjective/interobjective auditor.

## Rewired (patch deleted, generator connected)
3. Ambient liveliness: the seeded npc_speech/gm_intention picks are
   RETIRED. Ambient ticks now drain the native stream through the
   conator — NPCs act because their metabolism formed a route-verb
   intention, not because a dice table chose a mood. Each reply drains
   once per packet hash. Emergent result: Te-route knots now tidy the
   room (an NPC righted the toppled stool unprompted).
4. Threat formation (threat_adapter): form_threat_intentions no longer
   forms anything — it drains the same native stream through the same
   conator, with the kernel's landing access (base/creative/vulnerable/
   activating/...) gating force and the GM 2d6 band gating intensity.
   The only remaining office-driven behavior is the room authority's
   institutional acts (the ITS is an institution, not a psyche).

## Fixed (real bugs the chaos campaign exposed)
5. engine.py: the two alert registers (ITS alert band, env.alert_level)
   could desync — demand_order calmed the ITS but left env.alert_level
   raised forever, silently suppressing ambience and blocking amends in
   every session that saw a landed blow. demand_order now clears both;
   decay_alert re-syncs a stale env register.
6. acceptance_playable persistence checks rewritten event-stream-based:
   a world where an NPC sets the stool upright is MORE alive, not less
   remembered; the old checks assumed a dead room.
7. campaign planners route honestly through the zone graph (hearth ->
   common room -> bar); no teleporting, no auto-pathing added.

## Verification
All 15 suites green; three 50+ click campaigns (cooperation x2, chaos)
coherent with zero O/S violations; same-seed determinism throughout;
living_engine/ byte-identical to the originally shipped kernel.

# v1.1.0 — enrichment to completion

8. presentation/free_text_mapper.read_speech: ONE reader for all mouths.
   NPC spoken lines re-enter the SAME funnel as the traveler's words and
   land (locked gate judging) on whoever stands in the speaker's
   earshot; hearers remember the words and reply when their own native
   intentions drain — the room now converses with ITSELF, turn-taking,
   each packet drained once. The reader reads words, not punctuation:
   quote glyphs and stock openers are stripped so chained speech never
   snowballs quotes; too little residue metabolizes as nothing.
9. engine.py: "recover" intent — death's-door ruling. An incapacitated
   body may attempt a CON roll-under to come round at 1 hp, WOUNDED;
   the dead stay dead. session: a downed traveler is told plainly and
   can only try to come round (or /quit); on recovery they act again.
10. acceptance_playable.py -> 43 checks (self-conversation provenance,
    no quote snowball, death's-door recovery, recovered traveler acts).

Verified: all 16 suites/campaigns green; pure Stage-1 byte-identical.
11. campaign_runner S1 corpus extended: quotes must trace to words
    actually spoken in the room by ANYONE audible (the room converses
    with itself now); a quote from nowhere still fails. All three
    campaigns re-verified coherent under the stricter-but-truer rule.
12. Auditor S1 corpus now drawn from the orchestrator's reconstructible
    routing log (every speak_allowed event, audible or murmured): knots
    may quote anything actually said within their own earshot, including
    words the traveler never heard transcribed. A quote from nowhere
    still fails. All three campaigns green under the corrected rule.

13. THE CHANNEL RULE (final addition): *between asterisks* is ACTION;
    bare text is SPEECH. Emotes run the total physical pipeline (the
    unmatched still adjudicated as tasks; the action channel never
    merely speaks); bare text never triggers physics — saying "I punch
    Merrick" is a thing said, not done. Words outside the asterisks are
    spoken first (mixed lines: speech + act). Meta commands work in
    either channel; spoken requests (amends, tune) remain speech. HELP,
    web placeholder, and the entire verification fleet migrated to the
    convention. Instructions doc §7 placeholder superseded (see below).

# v1.3.0 — Party/companionship (Grok review-packet response)

14. Review fixes A-E + I, all residual-honest:
    A. FOLLOW as Authority fact: body.following; GM "follow"/"unfollow"
       intents; movement cohesion (a leader's move carries same-zone
       followers, emitted as moved+with); betrayal severs (a landed blow
       clears the attacker's followers, reason=violence) in both melee
       and thrown paths. world_view people[] carry "following".
       Acceptance-verified: request -> reaction roll -> request packet
       through the LOCKED gate -> the target's OWN formed follow
       intention (friendly bands accept; uncertain accepts only on a
       valued landing; hostile declines in the target's own words).
       Falling in closes the gap via one honest move through the normal
       gates. Dismissal ("stay here") releases.
    B. Directed social *emotes* (beckon/invite/offer/ask + named NPC)
       -> the same request path; undirected social attempts adjudicate
       as CHA, not DEX.
    C. Tune requires a perform verb and yields to companion language.
    D. Spoken commerce transacts: "a round / ales for my friends" at the
       bar = speak + up to three takes + packet to Merrick.
    E. verbalize_task_attempt strips leading "I" (no more "You I offer").
    I. Stage-4 defaults: XAI_MODEL=grok-4-1-fast-non-reasoning, 15s
       timeout (per field report; env-overridable as before).
    F/G noted as by-design; H confirmed launcher-side (shipped server.py
    does not reset on GET /).
    acceptance_party.py: 12 checks GREEN.

# v1.4.0 — The Gygax layer (lead: proactive 1e-completeness audit)

15. Audited against the earliest tables: every verb a 1974-77 player
    reaches for without thinking, now discrete Authority fact:
    - GIVE (the oldest table verb): hand/pass/toss item to a co-located
      agent; transfer conserved; fuzzy item resolution (ring->lost_ring).
    - EXAMINE (perception, allowed bare or emoted): discrete facts —
      condition, holder, zone — for objects and people in sight.
    - SEARCH + HIDDEN ITEMS: searching matters because something can be
      found. env.hidden seeds lost_ring (hearth) and torn_note (booth);
      WIS check reveals into plain sight; conserved, takeable, givable.
    - LISTEN (the dungeon verb, allowed bare): WIS check; success
      transcribes the latest real out-of-earshot speech from an adjacent
      zone out of the reconstructible routing log; never invents words.
    - CLOSE_DOOR: symmetric with open; front door and booth curtain.
    - REST: 1 hp by the hearth fire, calm room only, once per 3 turns;
      closes the damage loop above death's door.
    - THE TAB: bar service chalks a stroke (discrete ITS lore fact);
      coin dropped at the bar rings and wipes the slate. Credit-house:
      no refusal, but the ledger remembers.
    - Weapon honesty confirmed pre-existing: you swing what you hold.
    acceptance_gygax.py: 12 checks GREEN. Core battery + campaigns
    re-verified; pure Stage-1 byte-identical.

16. v1.4.1 — Stage-4 envelope hardened after Grok playtest: _clamp now
    strips model-authored speaker prefixes ('Lila: "...') and REJECTS
    any line leaking internal element codes (si/se/ni/ne/ti/te/fi/fe;
    false positives fall back harmlessly to the deterministic realizer).
    Prompt now forbids both explicitly. Playtest chorus (identical lines
    fanned under many speakers) and the redrawn map's non-contractual
    'n' glyph confirmed CLIENT-side (doc rules R1/R5/R3, §6 hidden-item
    reveal test).

17. v1.4.2 — Residual-honesty constraint doc adopted as BINDING
    (docs/CLAUDE_RESIDUAL_HONESTY.md). Language audit of shipped
    higher-layer text: conator no longer says knots "want" (C9/interior);
    threat_adapter reframed "duty over temperament" as office-over-band
    with an explicit C7 note (Standing is institutional projection, not
    capability, and vice versa); Grok Stage-4 prompt now forbids
    asserting NPC inner experience/awareness (voice observable
    comportment + given evidence only). No packet structure, probes,
    routes, gate, or pure Stage-1 touched. Clarified stance of record:
    ambient ticks, Benefit cycles, and native-stream draining are NOT
    claimed as Ritual or Meaning; world_view and all chat prose are
    projections, not Reality; "living/alive" in product copy denotes
    autonomous discrete event generation, nothing more.

19. v1.4.4 — Playtest triage (all four defects OURS, all fixed):
    - Named address: speech naming an NPC now targets THEM explicitly
      ("hello merrick" reaches Merrick, not whoever's elements matched);
      earshot remains the Authority gate.
    - Task flavor is presence-neutral: the verbalizer cannot see the
      room, so no line names a bystander ("Even Tomas's eyebrow" and
      "Lila hides a smile" retired).
    - Native-drain murmurs are zone-aware and varied (three-line pool,
      deterministic pick), ending the monotone repeat.
    - clip_phrase never quotes a bare name / one-word fragment.

20. v1.4.5 — Campaign 4 THE ROAD CREW (chaos -> trust -> party of 3):
    50/50 clicks coherent at seed 42. Full arc verified as discrete
    facts: barred and unbarred; stool+table toppled and set right;
    lost ring searched up and given to Old Nan; Old Nan + Brin + Lila
    all following==traveler, co-located at the hearth with 3 ales laid;
    standing guest, alert 0. One coherence break found and fixed: the
    campaign auditor's conservation multiset now includes env.hidden —
    a search REVEALS an item (hidden -> zone), it never creates one.
    The world was already conserving; the auditor learned to see it.

21. v1.4.6 — Auditor L-series: EVERY emitted line is now audited every
    click (liveness counters prove it: lines emitted == lines audited).
    L1 internal-id leak, L2 element-code leak, L3 unrendered artifacts,
    L4 impossible d20, L5 unbalanced quotes. First catch on install:
    /look leaked raw item ids ("carrying dart_1") — verbalizer now
    prettifies inventory in prose. Road Crew rerun: 50 clicks, 161/161
    lines audited, 0 violations, goal met.

22. v1.4.7 — Campaign 5 THE MERCHANT'S PARDON + P-series provenance.
    Every NPC intention now carries a source tag at its origin
    (native/threat/request/amends). Run at seed 42: 50 clicks, 174/174
    lines audited, 0 violations, goal met (barred->unbarred, tab
    settled 0, 3+ object changes, Wat+Pell+Garrick following at the
    bar, alert 0). Provenance: 35 NPC intentions, 0 untagged —
    28 native-stream (conator), 4 request, 2 threat, 1 amends; verbs
    speak/authority_act/follow/move/interact. Zero identical lines
    across different speakers (chorus structurally absent). Texture
    note (not a violation): one refusal line repeated 8x during the
    amends retry loop — deterministic pools are small; polish headroom.

23. v1.4.8 — Grok-API readiness completed: threat warn/peace and
    request-decline speech now route through the Stage-4 backend like
    every other voice (register hints threat_warn/threat_peace carried
    to Grok; RealizerBackend routes registers to realize_threat, which
    remains the fallback). ONE backend, ONE clamp, ONE fallback for all
    NPC speech. Seam suite 15 checks incl. full fight+recruit session
    under a Grok-like backend.

24. v1.4.9 — Seam stress (FlakyGrok chaos monkey: valid/violating/
    prefixed/leaking/raising/silent outputs over 300 clicks) found and
    fixed the last escape route: exceptions outside _call's network
    try/except could crash a session. speak_reply/speak_ambient now
    catch EVERYTHING at the outermost layer -> realizer fallback.
    Full 20-item battery green; five campaigns; kernel byte-identical.

25. v1.4.10 — Live-Grok playtest triage. OURS: (a) the parrot loop —
    NPC speech re-entering the funnel became recent_evidence, and the
    Grok prompt said "echo or transform"; an obedient model echoed,
    knots parroted each other. Prompt now DEMANDS transformation (max
    3 quoted words) and a similarity guard (_too_similar: >=70% token
    overlap or a 5-word verbatim run) rejects parroting -> realizer
    fallback. Our seam is now INCAPABLE of near-verbatim echo; any
    exact duplicate in the field is client-side by elimination.
    (b) kick/boot/knee/elbow/bite/slam/shove directed at a person are
    now attacks, never celebrated acrobatics; objects still topple.

26. v1.5.0 — QA problem-log triage (PROBLEM_LOG_Fable_Handoff). Fixed:
    S0 SOFT-STANDING: barred may enter the COMMON ROOM only (amends
    reachable; bar/booth/hearth stay closed) — softlock eliminated.
    S0 SOFT-FOLLOW: dismiss-all without naming ("stay here", "stop
    following", "go your own way") releases every follower.
    S1 FUNNEL-FALSE at the root: generic task success prose is now
    consequence-free ("the dice smile on the attempt") — an unmapped
    attempt can never again narrate a world change it didn't make.
    S1 ECON-DRINK: consume intent (drink/quaff/sip/swig/gulp) removes
    the ale into a conserved consumed ledger (auditor counts it).
    S1 ECON-TAB: pay/settle/wipe-the-slate maps to the coin drop that
    settles; giving coin to STAFF also settles; contrition outranks
    commerce (apologies are never hijacked into payment).
    S1 MOVE-SYN: leave/exit/enter/step-inside/walk-to-door/street map
    to honest moves. OBJ: "set the stool upright" word orders map to
    right; mend/repair/fix is an honest refusal (beyond mending here).
    LOOT: take resolves fuzzy ids ("the ring" -> lost_ring).
    COMBAT-HELP: assist intent — helping the downed up triggers their
    recovery check on the spot. NOISE-STUCK: noise cools with alert.
    steal/filch/swipe alias to take. Regression: 5 suites + 3 campaigns
    green; kernel byte-identical. Deferred (logged): named-zone remote
    search honesty, map door-state ASCII, exterior @ marker.

27. v1.5.1 — RETENTION REGISTERS (the crowning jewel, adapter-tier).
    Working register: per-NPC bounded FIFO (cap 4, TTL 30 turns) of
    heard evidence. Long-term register: per-NPC bounded store (cap 12,
    lowest-salience eviction) whose CONSOLIDATION GATE is the locked
    kernel's own landing judgment — commit iff the packet landed on a
    valued function at bandwidth >= 2, OR recurred, OR co-occurred with
    arousal (alert>0 / threat turn, salience-5 flashbulb). Same words
    retained differently by different TIMs, for free. Retrieval:
    deterministic token-overlap (>=2 substantive tokens) surfaces the
    strongest gist as reply evidence — an NPC can quote what you said
    long ago, S1-honest (gists ARE the spoken corpus). Wired at inject,
    request, npc-heard, and threat sites. Named retention registers,
    not Memory, per constraint doc C25/C26 — the bridge is the user's
    to grant. Kernel untouched. acceptance_retention.py: 9 checks.

28. v1.5.2 — FINAL. 1000-click unique-input marathon (432 never-seen
    inputs, waits between): 0 violations, 1976/1976 lines audited, 189
    NPC lines during pure idle (the room runs without input; web server
    ticks ambient per poll), 59 long-term retention entries formed.
    Auditor S4 refined: deixis/vocative require co-presence; speaking
    ABOUT an absent person is coherent. Full stress battery green.

29. v1.5.3 — TRUST-AS-CONSENT (typologically weighted, per user grant).
    Rejoin requests now read trust-as-record: an unamended offense plus
    the target's OWN violence flashbulb demotes the reaction band —
    TWO steps if the violence landed on a VALUED function of their
    locked stack, ONE if not (the kernel's landing judgment, stored in
    the flashbulb at commit time, decides severity per type). Amends
    clears the offense ledger and lifts the gate: forgiven but
    remembered (the flashbulb persists). Every demotion is a traceable
    derivation (grudge_shift). Betrayal marathon rerun: severs 17->12,
    rejoins 57->40, bars 2->1. retention suite 13 checks GREEN.

30. v1.5.4 — Flashbulb landings corrected to each stimulated psyche's
    OWN kernel judgment (victims included), written from the stimulus
    snapshot for ALL stimulated agents, not only intention-formers.
    A mis-anchored first attempt wrote violence flashbulbs into the
    REQUEST path (invitations registering as violence) — caught by the
    marathon's absurd numbers, reverted, re-landed correctly. Grudge
    gate now demotes 2 steps where violence landed VALUED on the
    victim's stack, 1 where not: typological consistency closed.

31. v1.5.5 — CLOSED: victim flashbulbs verified carrying their OWN
    kernel landing (probe: struck Brin holds val:False, rec x3).
    Marathon val=None was EVICTION (sal-5 trauma losing to sal-6
    chatter). Flashbulb salience raised to 7: violence outranks small
    talk in the long-term register. Full regression green.

32. v1.5.6 — Live-playtest triage (template mode): short hails ("hello
    merrick", a bare name) now form a minimal fe/commune packet to the
    named or greeted target — a hail is a hail, never dead air. Echo
    hygiene: clip_phrase strips quote glyphs, meta-openers ("As to",
    "Mark me", "There it is"...), and greeting+vocative heads — no more
    nested quotes-of-quotes or NPCs reciting their own names.
