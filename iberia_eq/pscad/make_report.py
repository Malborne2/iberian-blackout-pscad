r"""Report file of a patched snapshot for snap_gate.patched() (patch_snapline route).
usage: python make_report.py <patched.snp> <old case> <new case>      writes <patched.snp>.report.json"""
import hashlib, json, sys
snp, old, new = sys.argv[1:4]
json.dump(dict(tool="patch_snapline", sha256=hashlib.sha256(open(snp, "rb").read()).hexdigest(), old_case=old, new_case=new), open(snp + ".report.json", "w"), indent=1); print(open(snp + ".report.json").read())
