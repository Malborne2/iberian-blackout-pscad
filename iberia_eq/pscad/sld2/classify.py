"""Function of every control block of the v2 Main page -> (module, section, row) for the readable case (claude-sld, S36).
The rules use the block's output signal name (the case's naming scheme, RUNLOG S27-S35); a block without a rule stops gen.py."""
import re
ZONES = {   # module -> (title, buses in reading order)
    "ZONE_NORTHWEST": ("Zone north-west: NW, N, CYL", ["NW", "N", "CYL", "PS_CYL"]),
    "ZONE_NORTHEAST": ("Zone north-east: CAT, CAT-S, ARA", ["CAT", "CAT_S", "ARA", "PS_ARA"]),
    "ZONE_CENTRE": ("Zone centre: MAD, CAC, VAL", ["MAD", "CAC", "VAL"]),
    "ZONE_SOUTH": ("Zone south: BAD, SCE, SE, GRA, WAN, CAR", ["BAD", "BAD_TS", "SCE", "SE", "GRA", "WAN", "WAN_TS", "CAR"]),
    "ZONE_PORTUGAL": ("Zone Portugal: PT-N, PT-S", ["PT_N", "PS_PT", "PT_S"]),
}
SYSTEM = {
    "SCENARIO": "Event scenario: clock, constants and test ramps, RES drivers (ramps, driver shape, group factors, plant references), Table 3-1 unnamed losses, PT DG loss",
    "DEFENCE_PLAN": "Defence plans: LFDD under-frequency load shedding (Spain SES, Portugal SPT, country factors M_), pump shedding (BRKM)",
    "FRANCE_TIE": "France tie: HVDC load and block, AC tie breaker BRKFR, out-of-step relay (AMC / OOS), two-beat separation (DRS)",
    "MOROCCO_TIE": "Morocco tie: under-frequency tie relay BRKMA, Moroccan load voltage dependence",
    "RECORDERS": "Recorded channels (names unchanged: legacy_out strips the RECORDERS(0): prefix)",
}
MODULES = ["SCENARIO", "DEFENCE_PLAN", "ZONE_NORTHWEST", "ZONE_NORTHEAST", "ZONE_CENTRE", "ZONE_SOUTH", "ZONE_PORTUGAL", "FRANCE_TIE", "MOROCCO_TIE", "RECORDERS"]
TITLE = dict(SYSTEM, **{k: v[0] for k, v in ZONES.items()})
BUSES = sorted({b for v in ZONES.values() for b in v[1]} | {"MA", "MA_B"}, key=len, reverse=True)
def bus_of(name):
    """bus of a per-bus signal: VF_PT_N, RLoad_CATm, LLoad_CATs (= CAT_S), PVa_ARA, DSQx_ARA ..."""
    m = re.match(r"[A-Za-z]+_(.*)$", name)
    if not m: return None
    s = m.group(1)
    if s == "CATs": return "CAT_S"
    for b in BUSES:
        if s == b or (s[:-1] == b and s[-1] in "gm"): return b
    return None
LOADROW = ("VF_", "XRLoad_", "XLLoad_", "RLoad_", "LLoad_")
def classify(outs, defn):
    """-> (module, section, row title) for a control block with these output names"""
    if defn == "master:pgb": return "RECORDERS", "Recorders", "pgb"
    if not outs: raise SystemExit(f"control block {defn} without output and rule")
    o = outs[0]
    if o.startswith(("RHVDC_", "XRHVDC_")): return "FRANCE_TIE", "HVDC link to France (load equivalent)", "HVDC voltage dependence"
    if o.startswith("BRKMA"): return "MOROCCO_TIE", "Morocco tie relay (under-frequency, Table 3-2)", "BRKMA"
    b = bus_of(o)
    if b and o.startswith(LOADROW + ("DSQ", "DSK_", "DSL_", "PV", "MZ_")):
        if b in ("MA", "MA_B"): return "MOROCCO_TIE", "Moroccan load voltage dependence", "load"
        mod = next(k for k, v in ZONES.items() if b in v[1])
        row = ("load voltage dependence" if o.startswith(LOADROW) else "DSO shedding" if o.startswith(("DSQ", "DSK_", "DSL_"))
               else "rooftop PV band")
        return mod, b, row
    fams = [("SCENARIO", "Clock, constants, test ramps, enables", r"^(TT|TR|FRC|ZERO|ONE_|UFEN|FTEST|VTEST|PVEN|PVNOT|PLD0)$"),
            ("SCENARIO", "RES drivers: ramp RRAMP, DG ramp DGR, driver shape DSG / DSA", r"^(RRAMP|RRAMPT|DGR\d*|DSG\d+|DSA\d+)$"),
            ("SCENARIO", "RES group factors RF_ (N, S, O groups)", r"^RF_"),
            ("SCENARIO", "RES plant references PRk (ramp PRku, then PRk)", r"^PR\d+u?$"),
            ("SCENARIO", "Old driver steps EN / ES (parked at t 1000)", r"^(EN|ES)\d+$"),
            ("SCENARIO", "Table 3-1 unnamed generation losses: timers UN, weights UNw, sums UNs", r"^UN[ws]?\d+$"),
            ("SCENARIO", "Portugal DG loss step PTDG", r"^PTDG"),
            ("DEFENCE_PLAN", "LFDD Spain: stages SESj (shed when f is below the threshold for T)", r"^SES\d"),
            ("DEFENCE_PLAN", "LFDD Portugal: stages SPTj", r"^SPT\d"),
            ("DEFENCE_PLAN", "Load factors per country M_ES / M_PT / M_MA", r"^M_"),
            ("DEFENCE_PLAN", "Pump shedding BRKMk (pumped storage, under-frequency)", r"^BRKM\d"),
            ("FRANCE_TIE", "HVDC block HVB and HVDC multiplier MHV", r"^(HVB|MHV)"),
            ("FRANCE_TIE", "AC tie breaker BRKFR: out-of-step relay AMC / OOS, two-beat separation DRS", r"^(AMC|OOS|BRKFR|DR|DS\d)")]
    for mod, sec, rx in fams:
        if re.match(rx, o): return mod, sec, sec
    raise SystemExit(f"no module rule for block {defn} -> {outs}")
