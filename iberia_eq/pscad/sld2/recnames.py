"""Unit channel renaming shared by rec_compare / slow_state: SyncUnit(k):X -> SyncUnit<rating..#n>:X, so records of
different builds compare (numeric CALL arguments in Main.f paired with the v2.map instance order)."""
import os, sys
import re, collections
def ident(work):
    bf = os.path.join(work, "v2.gf81_x86"); mp = open(os.path.join(bf, "v2.map"), encoding="latin-1").read()
    src = re.sub(r"&\s*\n\s*&", "", open(os.path.join(bf, "Main.f"), encoding="latin-1").read()); ren = {}
    for T in ("SyncUnit", "PumpUnit", "RES_Plant"):
        order = []
        for x in re.findall(rf'Path="Main\(0\)\\({T}\(\d+\))', mp):
            if x not in order: order.append(x)
        calls = [tuple(v.strip() for v in a.split(",") if re.fullmatch(r"[-+]?[\d.]+(E[-+]?\d+)?", v.strip()))[:60] for a in re.findall(rf"CALL {T}Dyn\((.*?)\)\s*\n", src, flags=re.S)]
        if len(order) != len(calls): sys.exit(f"{work}: {T} {len(order)} instances in the map, {len(calls)} calls")
        seen = collections.Counter()                         # rating, voltages, H / P0 ... (first 6 numbers; stage values come later)
        for o, c in zip(order, calls):
            k = "/".join(c[:6]); seen[k] += 1; ren[o] = f"{T}<{k}#{seen[k]}>"
    return ren
def renamed(c, work):
    if not work: return c
    R = ident(work); out = {}
    for k, v in c.items():
        h = k.split(":")[0]; out[(R[h] + k[len(h):]) if h in R else k] = v
    return out
