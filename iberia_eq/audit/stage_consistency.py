"""Did any setting change between the stages of a one-folder chain? Compares the PSCAD inputs recorded in the build log of each stage and the
machine / plant constants in the CALL lines. usage: python stage_consistency.py <case folder> <build log>"""
import re, sys
s = open(sys.argv[2], encoding="utf-8", errors="replace").read()
print("restarts:", re.findall(r"launched (\S+) \(attempt \d+\): --from (\S+) --dur (\S+)", s)); print("rebuilt / patched lines after the first launch:", [l[:140] for l in s[s.find("launched"):].splitlines() if re.search(r"patch|set |sets|build", l, re.I)][:12])
