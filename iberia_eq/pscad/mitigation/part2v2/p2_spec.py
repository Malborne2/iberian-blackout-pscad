r"""Part II, second campaign (paper PART2_PLAN_V2.md, 2026-12-30): one stage C spec line from the base's emergent stage C spec, without the renewables
ramp and without timed losses, Kiq of G1-G7 frozen from r 76. The base is one parameter.
usage: python mitigation/part2v2/p2_spec.py <base v102ge2|v105ge|...> <base stage C spec line file> <name> [key=value ...]"""
import os, re, sys
H = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(H))
FIXED = dict(unlate="0@80", hvb="99999", ptdg="99999", kiq="660,1045,1692,570,290,320,330:0")
def build(base, srcfile, name, extra):
    line = next(l for l in open(srcfile, encoding="utf-8") if "|" in l and not l.startswith("#"))
    K = dict(x.split("=", 1) for x in line.split("|", 1)[1].split()); K.pop("unskip", None)
    # ramp 0 MW: patch_netload stays, it also holds the Morocco trip setting (--ma=49.5) of the best run
    K["pat"] = ";".join(re.sub(r"--mw=\d+", "--mw=0", p) for p in K["pat"].split(";") if not p.startswith("patch_unscale.py"))
    K["trip"] = ";".join(t.split("@")[0] + "@99999" for t in K["trip"].split(";")); K.update(FIXED); K.update(extra)
    out = os.path.join(H, f"stagec_{name}.txt")
    open(out, "w", encoding="utf-8", newline="\n").write(name + " | " + " ".join(f"{a}={b}" for a, b in K.items()) + "\n"); return out
if __name__ == "__main__":
    base, src, name = sys.argv[1:4]; print(build(base, src, name, dict(x.split("=", 1) for x in sys.argv[4:])))
