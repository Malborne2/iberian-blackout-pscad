r"""Structure audit of the RMS twin against a PSCAD case (S31 sec 19): the block settings the twin hard-codes.

usage: python iberia_eq\rms\audit_twin.py C:\PSCAD_work\<case>       (exit 1 on any mismatch)
       from case_v2 import load_case -> C["audit"] (list of findings), C["nq1"] (one q-axis damper winding)

Why: S31 sec 18-19. Every PSCAD sync_machine was built with Nqaxw = 1 (ONE q-axis damper winding: Xq' and Tq0' unused,
5th-order machine) while the twin modelled 6th order (Xq' 0.228, Tq0' 0.85). The twin then over-stated the damping of
the 1 Hz nuclear mode (15 % against PSCAD's growth at sigma +0.9/s) and the v5 design, stable in the twin, lost
synchronism in PSCAD. Whole-system checks with constant-current RES (rd_v4b) had hidden it.
Rule: a twin result counts for PSCAD only if this audit passes for the case (V5_DYNAMICS_DESIGN.md, twin validity).

Checked (definition blocks of SyncUnit and PumpUnit):
  sync_machine: Nqaxw (1 -> the twin runs 5th order, C["nq1"]; 2 -> 6th order), MSat (saturation, twin: none),
                Ra, Tdo_, Tdo__, Tqo__, AGFC, Cnfg (generator data format)
  excac_2016_2: TYPE (AC1C), TR, TB_1/TC_1, TE, KE, KC, KD, SE1/VE1, SE2/VE2, VAMX_1/VAMN_1, EFMX_1/EFMN_1
"""
import sys
import xml.etree.ElementTree as ET

G = 18
MACH = dict(Ra="0.002", Tdo_="4.3", Tdo__="0.032", Tqo__="0.05", AGFC="1.0")
MACH_DEF = dict(MSat="0", Cnfg="0")                     # absent = library default (both 0)
EXC = dict(TYPE="1", TR="0.0", TE="0.80", KE="1.00", KC="0.20", KD="0.38", SE1="0.10", VE1="4.18",
           SE2="0.03", VE2="3.14", VAMX_1="14.5", VAMN_1="-14.5", EFMX_1="6.03", EFMN_1="-5.43")


def _eq(a, b):
    try: return abs(float(a) - float(b)) < 1e-9
    except (TypeError, ValueError): return a == b


def audit(pscx):
    """-> (findings, nq1). findings: list of strings (empty = pass); nq1: True if the machines have one q damper."""
    r = ET.parse(pscx).getroot(); out, nq = [], set()
    for d in r.find("definitions"):
        if d.get("name") not in ("SyncUnit", "PumpUnit"): continue
        for u in d.find("schematic").findall("User"):
            p = {q.get("name"): q.get("value") for q in u.iter("param")}; dn = u.get("defn")
            if dn == "master:sync_machine":
                nq.add(p.get("Nqaxw", "1"))
                for k, v in MACH.items():
                    if not _eq(p.get(k), v): out.append(f"{d.get('name')} sync_machine {k} = {p.get(k)} (twin {v})")
                for k, v in MACH_DEF.items():
                    if p.get(k, v) != v: out.append(f"{d.get('name')} sync_machine {k} = {p.get(k)} (twin {v})")
            elif dn == "master:excac_2016_2":
                for k, pub in (("TB_1", "ExTB"), ("TC_1", "ExTC")):                 # literal 0 or published (publish_tgr.py, sec 29)
                    if p.get(k) not in (pub,) and not _eq(p.get(k), "0.0"): out.append(f"{d.get('name')} excac {k} = {p.get(k)} (twin 0 or {pub})")
                for k, v in EXC.items():
                    if not _eq(p.get(k), v): out.append(f"{d.get('name')} excac {k} = {p.get(k)} (twin {v})")
    if len(nq) > 1: out.append(f"SyncUnit / PumpUnit differ in Nqaxw {sorted(nq)}: the twin has one setting for all machines")
    return out, nq == {"1"}


if __name__ == "__main__":
    import os
    f, nq1 = audit(os.path.join(sys.argv[1], "v2.pscx"))
    print(f"{sys.argv[1]}: machines {'5th order (Nqaxw 1, one q damper)' if nq1 else '6th order (Nqaxw 2)'}; "
          + ("audit PASS" if not f else f"audit FAIL, {len(f)} finding(s):"))
    for x in f: print("  " + x)
    sys.exit(1 if f else 0)
