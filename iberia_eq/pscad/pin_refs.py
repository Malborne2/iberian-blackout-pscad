r"""Stage-A frozen references: extract them from a build + its stage-A snapshot (RUNLOG claude-sld sec 8/9).

The model freezes values out of the chaotic stage-A start (the switching converters turn round-off into a different
trajectory in every rebuild), so a rebuild of the best run freezes different values and loses its Granada trip:
  Main      PVr_<zone>  pilot references, integrators tracking VF_<zone> until PVNOT drops at t = 12 s
  SyncUnit  PMH (P sample-hold at L2N, t 5 s), VH / QH (sample-holds at L2Q, t 11.5 s), RT_7 (VREFO hold at ExInit)
  PumpUnit  PMH, RT_7
usage: python pin_refs.py extract <build folder with v2.gf81_x86> <stage-A .snp> [--out pins.json] [--run <name>]
Units are named by their canvas sequence number on Main (the '! <z>:[SyncUnit]' comment before each CALL), which is
also their z / sequence in the source .pscx.
usage: python pin_refs.py apply <zcase folder> <pins.json> <in .pscx> <out .pscx> --mode pin|free
  zcase = a build of the same source saved with its sequence numbers (Main.f comments + z in its .pscx): maps the held
  variables to component ids. Units: each sample-and-hold input gets  gain(PinG) -> sum <- <X>0 (import of the parameter)  (new definition
  parameters PinG, PMH0, VH0, QH0, VR0 per instance; free: PinG 1, X0 0 = the old behaviour, pin: PinG 0, X0 = value).
  Main: the PVr integrators start at the pinned value (Yo) and PVNOT is 0 from t 0 (pin), or keep their source values (free).
  Every stage case of a chain must get the same apply (the unit storage layout changes, snapshots must load)."""
import argparse, json, os, re, sys
HELD = {"Main": ["PVr_ARA", "PVr_BAD", "PVr_CAC", "PVr_CAT", "PVr_CYL", "PVr_GRA", "PVr_MAD", "PVr_N", "PVr_NW",
                 "PVr_SCE", "PVr_SE", "PVr_VAL", "PVr_WAN"],
        "SyncUnit": ["PMH", "VH", "QH", "RT_7"], "PumpUnit": ["PMH", "RT_7"]}

def stof_map(f):
    s = open(f, encoding="latin-1").read()
    m = {k: int(v) for k, v in re.findall(r"^\s+(\w+)\s*=\s*STOF\(ISTOF \+ (\d+)\)", s, flags=re.M)}
    n = int(re.search(r"NSTOF\s*=\s*NSTOF \+ (\d+)", s).group(1))
    return m, n

def calls(bf):
    """(module, z) of every module call in Main's Dyn, in call order."""
    s = open(os.path.join(bf, "Main.f"), encoding="latin-1").read()
    s = s[s.index("SUBROUTINE MainDyn"):]; s = s[:s.index("END SUBROUTINE") if "END SUBROUTINE" in s else len(s)]
    return [(c, int(z)) for z, _, c in re.findall(r"^! (\d+):\[(\w+)\][^\n]*\n(?:![^\n]*\n|\s*\n)*\s+CALL (\w+)Dyn\(", s, flags=re.M)]

def snap_stof(snp):
    L = open(snp, encoding="latin-1").read().splitlines()
    i = next(k for k, l in enumerate(L) if l.strip().startswith("!STOF:")); n = int(L[i].split()[-1]); v = []
    for l in L[i + 1:]:
        if len(v) >= n: break
        v += [float(x) for x in l.split()]
    return [None] + v[:n]                                    # 1-based like Fortran

def extract(work, snp):
    bf = os.path.join(work, "v2.gf81_x86"); S = snap_stof(snp)
    sizes, maps = {}, {}
    for mod in ("Main", "SyncUnit", "PumpUnit", "RES_Plant"):
        p = os.path.join(bf, mod + ".f")
        if os.path.exists(p): maps[mod], sizes[mod] = stof_map(p)
    out = {"Main": {k: S[maps["Main"][k]] for k in HELD["Main"]}, "units": []}
    base = sizes["Main"]
    for mod, z in calls(bf):
        if mod in HELD:
            out["units"].append({"type": mod, "z": z, **{k: S[base + maps[mod][k]] for k in HELD[mod]},
                                 "TMECH": S[base + maps[mod]["TMECH"]], "VREFO": S[base + maps[mod]["VREFO"]]})
        base += sizes.get(mod, 0)
    out["stof_used"] = base; out["stof_snap"] = len(S) - 1
    return out


# ------------------------------------------------------------------------------------------------- apply (case editing)
UNITHOLD = {"SyncUnit": {"PMH": "PMH0", "VH": "VH0", "QH": "QH0", "RT_7": "VR0"}, "PumpUnit": {"PMH": "PMH0", "RT_7": "VR0"}}
NEWPAR = [("PinG", "Stage-A references: 1 = settle freely (sample the signal), 0 = pinned (sample X0)", "1.0"),
          ("PMH0", "Pinned P hold (PMH), pu", "0.0"), ("VH0", "Pinned V hold (VH), pu", "0.0"),
          ("QH0", "Pinned Q hold (QH), pu", "0.0"), ("VR0", "Pinned VREFO hold (RT_7), pu", "0.0")]

def zmap(zcase):
    """held variable -> component id, from a z-saved build of the source"""
    bf = os.path.join(zcase, "v2.gf81_x86"); T = open(os.path.join(zcase, "v2.pscx"), encoding="utf-8").read()
    def cid(z, page):
        a = T.index(f'name="{page}"', T.index("<Definition")) if page != "Main" else 0
        sub = T[a:] if page == "Main" else T[a:T.index("</Definition>", a)]
        r = [m for m in re.findall(r'<User [^>]*>', sub) if f' z="{z}"' in m]
        if page == "Main": r = [m for m in r if True]
        return [re.search(r' id="(\d+)"', m).group(1) for m in r]
    ids = {}
    f = open(os.path.join(bf, "Main.f"), encoding="latin-1").read()
    for z, v in re.findall(r"^! (\d+):\[integral\][^\n]*\n(?:[^\n]*\n){0,7}?\s+(PVr_\w+) = EMTDC_XINT", f, flags=re.M): ids[v] = z
    ids["PVNOT"] = re.search(r"^! (\d+):\[compare\][^\n]*\n(?:[^\n]*\n){0,4}?\s+PVNOT = ", f, flags=re.M).group(1)
    main = {}
    for v, z in ids.items():
        c = [m for m in re.findall(r'<User [^>]*>', T) if f' z="{z}"' in m and ('master:integral' in m or 'master:compare' in m)]
        c = [m for m in c if ("integral" in m) == (v != "PVNOT")]
        if len(c) != 1: sys.exit(f"zmap: {v} z {z}: {len(c)} candidates")
        main[v] = re.search(r' id="(\d+)"', c[0]).group(1)
    holds = {}
    for D, hv in UNITHOLD.items():
        uf = open(os.path.join(bf, D + ".f"), encoding="latin-1").read()
        a = T.index(f'name="{D}"'); sub = T[a:T.index("</Definition>", a)]
        for z, v in re.findall(r"^! (\d+):\[sandhdefn\][^\n]*\n(?:[^\n]*\n){0,3}?\s+CALL SANDH2\([^,]+,[^,]+,\s*1,\s*(\w+)\)", uf, flags=re.M):
            c = [m for m in re.findall(r'<User [^>]*defn="master:sandhdefn"[^>]*>', sub) if f' z="{z}"' in m]
            if len(c) != 1: sys.exit(f"zmap: {D} {v} z {z}: {len(c)} candidates")
            holds[(D, v)] = re.search(r' id="(\d+)"', c[0]).group(1)
    units = {}                                            # z of the unit instance on Main -> id
    for m in re.findall(r'<User [^>]*defn="(?:\w+:)?(?:SyncUnit|PumpUnit)"[^>]*>', T):
        units[int(re.search(r' z="(-?\d+)"', m).group(1))] = re.search(r' id="(\d+)"', m).group(1)
    return main, holds, units

def apply(zcase, pins, src, dst, mode):
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "sld2")); import pscx as X, random
    P = json.load(open(pins)); main, holds, units = zmap(zcase)
    if sorted(u["z"] for u in P["units"]) != sorted(units): sys.exit("apply: unit sequence numbers of the zcase and the pins differ")
    C = X.Case(src); T = C.T; ids = set(re.findall(r' id="(\d+)"', T)); rnd = random.Random(7)
    def nid():
        while True:
            i = str(rnd.randint(100000000, 2147000000))
            if i not in ids: ids.add(i); return i
    def setp(raw, k, v): return re.sub(rf'<param name="{k}" value="[^"]*" />', f'<param name="{k}" value="{v}" />', raw, count=1)
    def rep_user(T, uid, fn):
        m = re.search(rf'<User [^>]*id="{uid}"[^>]*>.*?</User>', T, re.S)
        if not m: sys.exit(f"apply: component {uid} not in {src}")
        return T[:m.start()] + fn(m.group(0)) + T[m.end():]
    # Main: PVr integrators and PVNOT
    if mode == "pin":
        for v, uid in main.items():
            T = rep_user(T, uid, (lambda r: setp(r, "OL", "0.0")) if v == "PVNOT" else (lambda r, v=v: setp(r, "Yo", repr(P["Main"][v]))))
    # unit definitions: parameters + insert gain/sum/const before every sample-and-hold
    for D, hv in UNITHOLD.items():
        a, b = C.defn_span(D) if T is C.T else re.search(rf'<Definition [^>]*name="{D}"[^>]*>.*?</Definition>', T, re.S).span()
        d = T[a:b]
        par = "".join(f'<parameter desc="{ds}" name="{n}" group="" unit="" min="-1e+308" max="+1e+308" content_type="Constant" '
                      f'type="Real" helpmode="Append" intent="Input" dim="1" animate="false"><value>{dv}</value><cond /><help /><vis /></parameter>\n'
                      for n, ds, dv in NEWPAR if n == "PinG" or n in hv.values())
        k = d.index("</category>") if "</category>" in d else d.index("</form>")
        d = d[:k] + par + d[k:]
        tmp = X.Case.__new__(X.Case); tmp.T = d; tmp.M = C.M; tmp._pc = {}; tmp.path = src
        us, ws = tmp.items(D); U = {u["id"]: u for u in us}
        uf, pl, tc = X.connect(tmp, us, ws)
        name_at = {}
        for u in us:
            if u["defn"] == "master:datalabel": name_at[uf.f((u["x"], u["y"]))] = u["P"]["Name"]
        for w in ws:
            if w["name"]: name_at.setdefault(uf.f(w["v"][0]), w["name"])
        dl_raw = next(u["raw"] for u in us if u["defn"] == "master:datalabel")
        g_raw = next(u["raw"] for u in us if u["defn"] == "master:gain"); s_raw = next(u["raw"] for u in us if u["defn"] == "master:sumjct")
        c_raw = next(u["raw"] for u in us if u["defn"] == "master:const")
        def place(raw, x, y, **pp):
            r = re.sub(r' id="\d+"', f' id="{nid()}"', raw, count=1); r = re.sub(r' x="-?\d+"', f' x="{x}"', r, count=1)
            r = re.sub(r' y="-?\d+"', f' y="{y}"', r, count=1); r = re.sub(r' orient="\d+"', ' orient="0"', r, count=1)
            r = re.sub(r' z="-?\d+"', ' z="-1"', r, count=1)
            for k2, v2 in pp.items(): r = setp(r, k2, v2)
            return r
        def wire(p, q):
            return (f'<Wire classid="WireOrthogonal" id="{nid()}" name="" x="{p[0]}" y="{p[1]}" w="{abs(q[0]-p[0])+10}" h="{abs(q[1]-p[1])+10}" '
                    f'orient="0" link="-1" disable="false"><vertex x="0" y="0" /><vertex x="{q[0]-p[0]}" y="{q[1]-p[1]}" /></Wire>')
        X0 = (max(max(u["x"] for u in us), max(max(p[0] for p in w["v"]) for w in ws)) // 18 + 30) * 18
        Y0 = (min(u["y"] for u in us) // 18) * 18 + 108; add = []; moved = {}
        for k, (v, pn) in enumerate(hv.items()):
            uid = holds[(D, v)]; u = U[uid]; pts = {n: (x, y) for x, y, n, md in X.uports(tmp, u)}
            nm = {}
            for port in ("xsampl", "nhold1", "yhold"):
                r = uf.f(pts[port]); nm[port] = name_at.get(r)
                if nm[port] is None:                                       # unnamed net: name it at the old port
                    nm[port] = f"PIN_{v}_{port}"; add.append(place(dl_raw, *pts[port], Name=nm[port]))
            Y = Y0 + 252 * k; Xh = X0 + 324                                 # new spot of the hold
            moved[uid] = (Xh, Y)
            add += [place(dl_raw, Xh, Y + 36, Name=nm["nhold1"]), place(dl_raw, Xh + 36, Y, Name=nm["yhold"]),
                    place(s_raw, Xh - 108, Y, A="0", B="1", C="0", D="1", E="0", F="0", G="0", DPath="1"),
                    wire((Xh - 72, Y), (Xh - 36, Y)),
                    place(g_raw, Xh - 216, Y, G="PinG", DPath="1"), wire((Xh - 180, Y), (Xh - 144, Y)),
                    place(dl_raw, Xh - 252, Y, Name=nm["xsampl"]),
                    place(dl_raw, Xh - 108, Y - 36, Name=pn)]                 # the parameter's import signal
        for uid, (x, y) in moved.items():
            m = re.search(rf'<User [^>]*id="{uid}"[^>]*>', d); h = m.group(0)
            h2 = re.sub(r' x="-?\d+"', f' x="{x}"', h, count=1); h2 = re.sub(r' y="-?\d+"', f' y="{y}"', h2, count=1)
            h2 = re.sub(r' orient="\d+"', ' orient="0"', h2, count=1); d = d.replace(h, h2, 1)
        i_raw = next(u["raw"] for u in us if u["defn"] == "master:import")       # a module parameter reaches the canvas via an import
        pnames = ["PinG"] + list(hv.values())                                   # of its name (as add_pss.py)
        add += [place(i_raw, X0 + 720, Y0 + 72 * k, Name=n) for k, n in enumerate(pnames)]
        j = d.rfind("</schematic>"); d = d[:j] + "\n".join(add) + "\n" + d[j:]
        # check: every old port keeps its net mates; each hold input now reads the sum fed by gain(<input net>)
        tmp2 = X.Case.__new__(X.Case); tmp2.T = d; tmp2.M = C.M; tmp2._pc = {}; tmp2.path = src
        us2, ws2 = tmp2.items(D); uf2, pl2, _ = X.connect(tmp2, us2, ws2)
        old = {(i, n): uf.f(p) for i, n, md, p in pl}; new = {(i, n): uf2.f(p) for i, n, md, p in pl2}
        grp_o, grp_n = {}, {}
        for key, r in old.items(): grp_o.setdefault(r, set()).add(key)
        for key, r in new.items(): grp_n.setdefault(r, set()).add(key)
        hin = {(holds[(D, v)], "xsampl") for v in hv}
        for key in old:
            if U[key[0]]["defn"] in ("master:datalabel",): continue
            a_ = {q for q in grp_o[old[key]] if q not in hin and U[q[0]]["defn"] != "master:datalabel"}
            b_ = {q for q in grp_n[new[key]] if q in old and q not in hin and U[q[0]]["defn"] != "master:datalabel"}
            if key not in hin and a_ != b_: sys.exit(f"apply {D}: net of {key} changed: {sorted(a_ ^ b_)[:6]}")
        for v in hv:
            mates = grp_n[new[(holds[(D, v)], "xsampl")]]
            if len(mates) != 2 or not any(q not in old for q in mates): sys.exit(f"apply {D}: hold {v} input not on the new sum: {mates}")
        print(f"  {D}: {len(hv)} holds rewired (gain PinG, const {', '.join(hv.values())}), nets of all other ports unchanged")
        T = T[:a] + d + T[b:]
    # unit instances on Main: per-instance values
    byz = {u["z"]: u for u in P["units"]}
    for z, uid in units.items():
        u = byz[z]; hv = UNITHOLD[u["type"]]
        vals = {"PinG": "0.0" if mode == "pin" else "1.0", **{pn: (repr(u[v]) if mode == "pin" else "0.0") for v, pn in hv.items()}}
        def addp(r, vals=vals):
            ins = "".join(f'<param name="{k}" value="{v}" />\n' for k, v in vals.items() if f'name="{k}"' not in r)
            for k, v in vals.items():
                if f'<param name="{k}"' in r: r = setp(r, k, v)
            return r.replace("</paramlist>", ins + "</paramlist>", 1)
        T = rep_user(T, uid, addp)
    open(dst, "w", encoding="utf-8").write(T)
    print(f"apply {mode}: {src} -> {dst}: Main {'PVr Yo pinned, PVNOT 0' if mode == 'pin' else 'unchanged'}, {len(units)} unit instances set")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "apply":
        ap = argparse.ArgumentParser(); ap.add_argument("cmd"); ap.add_argument("zcase"); ap.add_argument("pins"); ap.add_argument("src"); ap.add_argument("dst")
        ap.add_argument("--mode", choices=["pin", "free"], required=True); A = ap.parse_args(); apply(A.zcase, A.pins, A.src, A.dst, A.mode); sys.exit()
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["extract"]); ap.add_argument("work"); ap.add_argument("snp")
    ap.add_argument("--out"); ap.add_argument("--run", default="")
    A = ap.parse_args(); r = extract(A.work, A.snp); r["source_run"] = A.run; r["build"] = A.work; r["snapshot"] = A.snp
    print(f"STOF: {r['stof_used']} allocated by the calls, {r['stof_snap']} in the snapshot"
          + ("" if r["stof_used"] == r["stof_snap"] else "  <-- MISMATCH, layout not understood"))
    for k, v in r["Main"].items(): print(f"  {k:8} {v:.12g}")
    for u in r["units"]: print(f"  {u['type']:8} z {u['z']:5} " + " ".join(f"{k} {u[k]:.9g}" for k in HELD[u['type']] + ["TMECH"]))
    if A.out: json.dump(r, open(A.out, "w"), indent=1); print("wrote", A.out)
