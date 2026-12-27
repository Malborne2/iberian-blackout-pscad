"""Independent audit: every component parameter of a built case, straight from the .pscx (no use of the build scripts).
usage: python iberia_eq/audit/extract_params.py <case folder> [--defn SyncUnit,RES_Plant] [--out file.csv]
Without --defn: component counts per definition. With --defn: one block per definition, constant parameters first, then those that vary."""
import argparse, collections, csv, xml.etree.ElementTree as ET
ap = argparse.ArgumentParser(); ap.add_argument("case"); ap.add_argument("--defn"); ap.add_argument("--parent", default="Main"); ap.add_argument("--out"); a = ap.parse_args()
r = ET.parse(a.case + "/v2.pscx").getroot()
def insts(par):
    for d in r.iter("Definition"):
        if d.get("name") == par and d.find("schematic") is not None:
            for u in d.find("schematic").iter("User"):
                yield u, {p.get("name"): (p.get("value") or "").strip() for p in u.iter("param")}
if not a.defn:
    for d in r.iter("Definition"):
        s = d.find("schematic")
        if s is None: continue
        c = collections.Counter(u.get("defn") for u in s.iter("User")); dis = [(u.get("defn"), u.get("id")) for u in s.iter("User") if u.get("disable") == "true"]
        print(f"== {d.get('name')}: {sum(c.values())} components, disabled {dis}"); print("  ", ", ".join(f"{k.split(':')[-1]} {n}" for k, n in c.most_common()))
else:
    rows = []
    for D in a.defn.split(","):
        L = [(u, p) for u, p in insts(a.parent) if u.get("defn", "").split(":")[-1] == D]
        if not L: print(f"== {D}: none"); continue
        keys = list(dict.fromkeys(k for _, p in L for k in p)); con = {k: L[0][1].get(k) for k in keys if len({p.get(k) for _, p in L}) == 1}; var = [k for k in keys if k not in con]
        print(f"== {D}: {len(L)} instances"); print("  same in all:", "; ".join(f"{k}={v}" for k, v in con.items())); print("  " + "|".join(["id", "off"] + var))
        for u, p in L:
            print("  " + "|".join([u.get("id")[-5:], "X" if u.get("disable") == "true" else ""] + [str(p.get(k)) for k in var])); rows.append({"defn": D, "id": u.get("id"), **p})
    if a.out:
        with open(a.out, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, list(dict.fromkeys(k for x in rows for k in x))); w.writeheader(); w.writerows(rows)
