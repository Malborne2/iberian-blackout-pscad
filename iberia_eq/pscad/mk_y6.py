"""Stage C spec Y6 (paper 2026-12-30): Y5 with the Moroccan H back at 4 s (no T5 snapshot) and L_CEW 22 ohm (line-patched v97kgb, checked). Values [fit]."""
K = dict(x.split("=", 1) for x in next(l for l in open("stagec_night_fill.txt", encoding="utf-8") if l.split("|")[0].strip() == "v97kgY5").split("|", 1)[1].split())
assert K["uset"].count(";Sbase=5556:H=8.0") == 1 and "xl" not in K and "--mw=4000," in K["pat"] and K["caseallow"] == r"^master:(gain|compare|const|x_power_y)\s"
K["uset"] = K["uset"].replace(";Sbase=5556:H=8.0", "")
K.update(snp="C:/PSCAD_work/claude-main/snpin/p28/v97kgb_path22.snp", rep="C:/PSCAD_work/claude-main/v97kgb_path22.report.json", screen="line-22ohm-Y6",
         xl="L_CEW:0.9166666667", caseallow=r"^master:(gain|compare|const|x_power_y|pi_section)\s")
open("stagec_night_y6.txt", "w", encoding="utf-8", newline="\n").write("v97kgY6 | " + " ".join(f"{a}={b}" for a, b in K.items()) + "\n")
