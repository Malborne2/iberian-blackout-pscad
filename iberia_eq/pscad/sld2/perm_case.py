r"""Control test for build-order sensitivity: copy a case and move every component of one definition type (default master:gain)
to the end of Main's component list. Electrically and logically identical (verify.py passes); only the order PSCAD writes the
Fortran in changes.  usage: python perm_case.py <in .pscx> <out .pscx> [defn]"""
import re, sys
a, b = sys.argv[1:3]; dn = sys.argv[3] if len(sys.argv) > 3 else "master:gain"
T = open(a, encoding="utf-8").read(); m = re.search(r'<Definition [^>]*name="Main".*?</Definition>', T, re.S); M = m.group(0)
pat = re.compile(r'<User [^>]*defn="%s"[^>]*?(?:/>|>.*?</User>)' % re.escape(dn), re.S)
mv = pat.findall(M); M2 = pat.sub("", M); i = M2.rindex("</schematic>"); M2 = M2[:i] + "".join(mv) + M2[i:]
open(b, "w", encoding="utf-8").write(T[:m.start()] + M2 + T[m.end():]); print("moved", len(mv), dn)
