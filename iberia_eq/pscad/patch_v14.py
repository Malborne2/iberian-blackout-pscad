r"""SyncUnit for twin design k6_g (S31 sec 80): under-excitation limiter, ramped post-76 Q-hold gain, nuclear under-frequency trip.

usage: python iberia_eq\pscad\patch_v14.py --pscx C:\PSCAD_work\<case>\v2.pscx        (project unloaded; skill P12)
Adds 7 module parameters, all off by default, so the case behaves as before until they are set per instance
(set_unit_params.py):
  Krt1 (0)    post-76 gain: Kiq_eff = Kiq * (1 + Krt1 * clip((t - Trt) * IRmp, 0, 1))   (twin --kiq-rt / --kiq-rt-ramp)
  Trt (1e6)   ramp start [s] (88 = r 76);  IRmp (1)  1 / ramp time [1/s]
  Uelq (-9)   UEL: Q floor [pu of Sbase] (CSN [EXT-5]: Almaraz II -500 Mvar = -0.45 pu)
  Kuel (0)    UEL gain: DVR += Kuel * max(Uelq - QOUT, 0)   (twin --uel)
  Wuf (0)     nuclear UF trip: rotor speed below Wuf [rad/s] for Tuf [s] (cumulative) sets the partial trip (Ttrip / Ptrip path)
  Tuf (0.2)   (twin --nuc-uf; CSN: minimum frequency at the reactor-cooling-pump busbars)
Edits inside the SyncUnit definition:
  1 the Q-hold gain (G = Kiq, at (80, 46)) -> G = KIQS (signal);
  2 the DVR sum output label (94, 52) DVR -> DVR0; new sum DVR = DVR0 + UELS;
  3 the time-sig feeding the Ttrip compare (15, 94) removed; label TTRG on the compare input: TTRG = t + 1e6 * UF latch.
"""
import argparse, copy
import xml.etree.ElementTree as ET
G = 18
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True)
ap.add_argument("--pump-uel", default="", help="Uelq:Kuel set on every PumpUnit instance (sec 80; twin --uel acts on the pumps too)"); a = ap.parse_args()
root = ET.parse(a.pscx).getroot(); su = [d for d in root.iter("Definition") if d.get("name") == "SyncUnit"][0]; sch = su.find("schematic")
us = sch.findall("User"); pv = lambda u: {q.get("name"): q for q in u.iter("param")}
xy = lambda u: (int(u.get("x")) // G, int(u.get("y")) // G)
lab = lambda u: pv(u)["Name"].get("value") if "Name" in pv(u) else None
if any(u.get("defn") == "master:datalabel" and lab(u) == "KIQS" for u in us): raise SystemExit("already patched (label KIQS exists)")
at = lambda d, x, y: [u for u in us if u.get("defn") == d and xy(u) == (x, y)]
gq = [u for u in at("master:gain", 80, 46) if pv(u)["G"].get("value") == "Kiq"]; assert len(gq) == 1, "Q-hold gain (80, 46) G Kiq not found"
dv = [u for u in at("master:datalabel", 94, 52) if lab(u) == "DVR"]; assert len(dv) == 1, "DVR label (94, 52) not found"
ts = at("master:time-sig", 15, 94); cp = [u for u in at("master:compare", 19, 94) if pv(u)["X"].get("value") == "Ttrip"]
assert len(ts) == 1 and len(cp) == 1, "Ttrip time-sig (15, 94) / compare (19, 94) not found"
T = lambda d: [u for u in us if u.get("defn") == d][0]
lT, gT, tsT, imT, hlT, cmT = T("master:datalabel"), gq[0], ts[0], T("master:import"), T("master:hardlimit"), cp[0]
intT = [u for u in us if u.get("defn") == "master:integral"][0]
sub = [u for u in us if u.get("defn") == "master:sumjct" and pv(u)["D"].get("value") == "1" and pv(u)["F"].get("value") == "-1"][0]
add = [u for u in us if u.get("defn") == "master:sumjct" and xy(u) == (92, 52)][0]          # DVRI + VSS (D +1, F +1)
nid = [1_402_000_000]
def put(tmpl, x, y, **kv):
    e = copy.deepcopy(tmpl); nid[0] += 1; e.set("id", str(nid[0])); e.set("x", str(x * G)); e.set("y", str(y * G))
    q = pv(e)
    for k, v in kv.items(): q[k].set("value", str(v))
    sch.append(e); return e
L = lambda x, y, n: put(lT, x, y, Name=n)
# 1 ramped gain
x0 = 112
put(tsT, x0, 10); L(x0 + 2, 10, "TSG"); put(imT, x0, 12, Name="Trt"); L(x0 + 2, 12, "TRTP")
put(sub, x0 + 6, 10); L(x0 + 4, 10, "TSG"); L(x0 + 6, 12, "TRTP"); L(x0 + 8, 10, "RT1")
put(gT, x0 + 12, 10, G="IRmp"); L(x0 + 10, 10, "RT1"); L(x0 + 14, 10, "RT2")
put(hlT, x0 + 18, 10, UL="1.0", LL="0.0"); L(x0 + 16, 10, "RT2"); L(x0 + 20, 10, "RT3")
put(gT, x0 + 24, 10, G="Krt1"); L(x0 + 22, 10, "RT3"); L(x0 + 26, 10, "RT4")
kim = [u for u in us if u.get("defn") == "master:import" and lab(u) == "Kiq"]; assert len(kim) == 1, "Kiq import not found"
L(xy(kim[0])[0] + 2, xy(kim[0])[1], "KIQP")                        # the existing Kiq import feeds KIQP
put(gT, x0 + 6, 16, G="RT4"); L(x0 + 4, 16, "KIQP"); L(x0 + 8, 16, "KIQX")
put(add, x0 + 12, 16); L(x0 + 10, 16, "KIQP"); L(x0 + 12, 18, "KIQX"); L(x0 + 14, 16, "KIQS")
pv(gq[0])["G"].set("value", "KIQS")
# 2 UEL
put(imT, x0, 22, Name="Uelq"); L(x0 + 2, 22, "UELQP")
put(sub, x0 + 6, 22); L(x0 + 4, 22, "UELQP"); L(x0 + 6, 24, "QOUT"); L(x0 + 8, 22, "UE1")
put(hlT, x0 + 12, 22, UL="10.0", LL="0.0"); L(x0 + 10, 22, "UE1"); L(x0 + 14, 22, "UE2")
put(gT, x0 + 18, 22, G="Kuel"); L(x0 + 16, 22, "UE2"); L(x0 + 20, 22, "UELS")
pv(dv[0])["Name"].set("value", "DVR0")
put(add, x0 + 6, 28); L(x0 + 4, 28, "DVR0"); L(x0 + 6, 30, "UELS"); L(x0 + 8, 28, "DVR")
# 3 nuclear UF latch -> TTRG
put(cmT, x0 + 6, 36, X="Wuf", OL="1", OH="0"); L(x0 + 4, 36, "Wspd"); L(x0 + 8, 36, "UF1")
ie = put(intT, x0 + 12, 36, T="1.0", Yo="0.0", YHi="1e6", YLo="0.0", Reset="0"); L(x0 + 10, 36, "UF1"); L(x0 + 14, 36, "UF2")
put(cmT, x0 + 18, 36, X="Tuf", OL="0", OH="1"); L(x0 + 16, 36, "UF2"); L(x0 + 20, 36, "UFL")
put(gT, x0 + 24, 36, G="1e6"); L(x0 + 22, 36, "UFL"); L(x0 + 26, 36, "UFX")
put(add, x0 + 6, 42); L(x0 + 4, 42, "TSG"); L(x0 + 6, 44, "UFX"); L(x0 + 8, 42, "TTRG")
put(imT, x0, 46, Name="Wuf"); put(imT, x0, 48, Name="Tuf"); put(imT, x0, 50, Name="Krt1"); put(imT, x0, 52, Name="IRmp"); put(imT, x0, 54, Name="Kuel")
sch.remove(ts[0]); L(17, 94, "TTRG")
# module parameters (form, Configuration category) and instance values
cat = su.find("form").find("category"); tmpl = [p for p in cat.iter("parameter") if p.get("name") == "Ttrip"][0]
NEW = {"Krt1": ("0", "post-76 Q-hold gain: extra multiplier (Kiq x (1 + Krt1 x ramp))", ""), "Trt": ("1e6", "post-76 gain ramp start", "s"),
       "IRmp": ("1.0", "1 / post-76 gain ramp time", "1/s"), "Uelq": ("-9", "UEL Q floor (pu of Sbase)", "pu"), "Kuel": ("0", "UEL gain", ""),
       "Wuf": ("0", "UF trip rotor speed threshold (0 = off)", "rad/s"), "Tuf": ("0.2", "UF trip delay (cumulative)", "s")}
for n, (v, d, u) in NEW.items():
    p = copy.deepcopy(tmpl); p.set("name", n); p.set("desc", d); p.set("unit", u); p.find("value").text = v; cat.append(p)
k = 0
for u in root.iter("User"):
    if (u.get("defn") or "").endswith(":SyncUnit"):
        pl = u.find("paramlist") if u.find("paramlist") is not None else u.find("parameters")
        ex = {q.get("name") for q in u.iter("param")}
        for n, (v, _, _) in NEW.items():
            if n not in ex: ET.SubElement(pl, "param", name=n, value=v)
        k += 1
print(f"SyncUnit: KIQS ramp, UEL (DVR = DVR0 + UELS), nuclear UF latch on the Ttrip path; 7 parameters on {k} instances")
# PumpUnit: UEL into the exciter reference through the PSS output sum (VSS = VSS0 + UELS); parameters Uelq / Kuel
pu = [d for d in root.iter("Definition") if d.get("name") == "PumpUnit"][0]; psch = pu.find("schematic"); pus = psch.findall("User")
vs = [u for u in pus if u.get("defn") == "master:datalabel" and lab(u) == "VSS" and xy(u) == (80, 86)]; assert len(vs) == 1, "PumpUnit VSS (80, 86) not found"
pv(vs[0])["Name"].set("value", "VSS0")
psub = [u for u in pus if u.get("defn") == "master:sumjct" and pv(u)["D"].get("value") == "1" and pv(u)["F"].get("value") == "-1"][0]
padd = [u for u in pus if u.get("defn") == "master:sumjct" and pv(u)["D"].get("value") == "1" and pv(u)["F"].get("value") == "1"][0]
pT = lambda d: [u for u in pus if u.get("defn") == d][0]
def pput(tmpl, x, y, **kv):
    e = copy.deepcopy(tmpl); nid[0] += 1; e.set("id", str(nid[0])); e.set("x", str(x * G)); e.set("y", str(y * G))
    q = pv(e)
    for kk, v in kv.items(): q[kk].set("value", str(v))
    psch.append(e); return e
PL = lambda x, y, n: pput(pT("master:datalabel"), x, y, Name=n)
x1 = 86
pput(pT("master:import"), x1, 70, Name="Uelq"); PL(x1 + 2, 70, "UELQP")
pput(psub, x1 + 6, 70); PL(x1 + 4, 70, "UELQP"); PL(x1 + 6, 72, "QOUT"); PL(x1 + 8, 70, "UE1")
pput(hlT, x1 + 12, 70, UL="10.0", LL="0.0"); PL(x1 + 10, 70, "UE1"); PL(x1 + 14, 70, "UE2")
pput(pT("master:gain"), x1 + 18, 70, G="Kuel"); PL(x1 + 16, 70, "UE2"); PL(x1 + 20, 70, "UELS")
pput(padd, x1 + 6, 78); PL(x1 + 4, 78, "VSS0"); PL(x1 + 6, 80, "UELS"); PL(x1 + 8, 78, "VSS")
pput(pT("master:import"), x1, 82, Name="Kuel")
pcat = pu.find("form").find("category"); ptm = [p_ for p_ in pcat.iter("parameter")][0]
for n, (v, d_) in {"Uelq": ("-9", "UEL Q floor (pu of Sbase)"), "Kuel": ("0", "UEL gain")}.items():
    p_ = copy.deepcopy(ptm); p_.set("name", n); p_.set("desc", d_); p_.set("unit", ""); p_.set("content_type", "Constant"); p_.set("type", "Real")
    p_.set("min", "-1e+308"); p_.set("max", "+1e+308"); p_.find("value").text = v; pcat.append(p_)
kp = 0
uq, ug = (a.pump_uel.split(":") if a.pump_uel else ("-9", "0"))
for u in root.iter("User"):
    if (u.get("defn") or "").endswith(":PumpUnit"):
        pl = u.find("paramlist"); ex = {q.get("name"): q for q in u.iter("param")}
        for n, v in (("Uelq", uq), ("Kuel", ug)):
            if n in ex: ex[n].set("value", v)
            else: ET.SubElement(pl, "param", name=n, value=v)
        kp += 1
print(f"PumpUnit: UEL (VSS = VSS0 + UELS) on {kp} instances, Uelq {uq} Kuel {ug}")
open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print("written", a.pscx)
