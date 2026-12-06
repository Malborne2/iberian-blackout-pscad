r"""Map the named RES plants (Sbase key) to their PSCAD instance index RES_Plant(k) from runs where they tripped (S31 sec 69).
usage: python iberia_eq\pscad\map_res_instances.py rp6n rp6o rp6p rp6q    -> res_instance_map.json
An instance matches a plant in a run when its TRIP channel equals T_<plant>; the map keeps the instance that matches in
every run where that plant tripped (ties in one run, e.g. two plants tripping in the same step, are resolved by the others).
Valid for cases built by the same chain (make_replay from v6j12; patch_v8 / split / oos / qhold add no RES instances)."""
import json, os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from legacy_out import load
NAMES = {"R1_Granada": "394.44", "R2_Badajoz4a": "646.67", "R3_Badajoz4b": "161.11", "R4_Badajoz5b1": "131.11", "R7_BadajozTS3": "120.00", "R6_Sevilla": "611.11",
         "R9_Cadiz": "170.00", "R8_Caceres": "87.22", "R5_Segovia": "130.00", "R10_Malaga": "171.11", "R11_Cuenca": "588.89"}
cand = {sb: None for sb in NAMES.values()}
for tag in sys.argv[1:]:
    t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), tag), "v2"); inst = [k.split(":")[0] for k in c if k.endswith(":TRIP")]
    for nm, sb in NAMES.items():
        if f"T_{nm}" not in c or not (c[f"T_{nm}"] > 0.5).any(): continue
        m = {i for i in inst if np.max(np.abs(c[i + ":TRIP"] - c[f"T_{nm}"])) < 1e-6}
        cand[sb] = m if cand[sb] is None else cand[sb] & m
out = {sb: sorted(v)[0] for sb, v in cand.items() if v and len(v) == 1}
print({sb: sorted(v) if v else v for sb, v in cand.items()})
if len(out) != len(NAMES) or len(set(out.values())) != len(out): raise SystemExit("ambiguous map")
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "res_instance_map.json"), "w"), indent=1); print(out)
