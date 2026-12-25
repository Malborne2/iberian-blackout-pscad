r"""Parameter diff of two network cases (P11 prep): every component parameter outside the RES_Plant definition must be equal; RES_Plant instance
differences are listed by parameter name. usage: python iberia_eq/pscad/mitigation/gfm/net_case_diff.py <a.pscx> <b.pscx>   (exit 1 on any non-plant difference)"""
import sys, collections
import xml.etree.ElementTree as ET
def comps(p):
    o = {}
    for d in ET.parse(p).getroot().iter("Definition"):
        if d.get("name") in ("RES_Plant", "RES_GFM", "gfmctl", "sumilim"): continue
        for u in d.iter("User"):
            for x in u.iter("param"): o[(d.get("name"), u.get("id"), u.get("defn"), x.get("name"))] = x.get("value")
    return o
A, B = comps(sys.argv[1]), comps(sys.argv[2]); df = [k for k in set(A) | set(B) if A.get(k) != B.get(k)]
plant = collections.Counter(k[3] for k in df if (k[2] or "").endswith(":RES_Plant")); other = [k for k in df if not (k[2] or "").endswith(":RES_Plant")]
print(f"RES_Plant instance parameters that differ (count of plants): {dict(plant)}")
print(f"other differences: {len(other)}"); [print("  ", k, A.get(k), "->", B.get(k)) for k in other[:20]]
sys.exit(1 if other else 0)
