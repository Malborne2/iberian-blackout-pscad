"""Mutation test of verify.py (claude-sld, S36): each corruption of a readable case must make verify.py fail.
usage: python mutate_test.py <source v2.pscx> <readable v2.pscx>"""
import sys, re, subprocess, os, tempfile
S, N = sys.argv[1:3]; T = open(N, encoding="utf-8").read(); here = os.path.dirname(os.path.abspath(__file__))
def m1(t):  # rename one datalabel on a module page
    i = t.find('<Definition classid="UserCmpDefn" name="ZONE_SOUTH"'); j = t.find('defn="master:datalabel"', i); k = t.find('name="Name" value="', j) + 19
    return t[:k] + "XX" + t[k:]
def m2(t):  # drop one radio-link receiver, or (port mode) one module-port import inside a module page
    m = [x for x in re.finditer(r'<User classid="UserCmp" name="" defn="master:radiolink"[^>]*>.*?</User>', t, re.S) if 'name="Mode" value="0"' in x.group(0)]
    if not m:
        i = t.find('<Definition classid="UserCmpDefn" name="ZONE_CENTRE"'); m = [re.compile(r'<User [^>]*defn="master:import".*?</User>', re.S).search(t, i)]
    r = m[0]; return t[:r.start()] + t[r.end():]
def m3(t):  # change one parameter of a control block
    i = t.find('<Definition classid="UserCmpDefn" name="DEFENCE_PLAN"'); j = t.find('defn="master:compare"', i); k = t.find('value="', t.find("<param ", j)) + 7
    return t[:k] + "9" + t[k:]
def m4(t):  # move the end of one drop wire on Main off its port by one grid step
    i = t.find('classid="WireOrthogonal"'); j = t.find("</Wire>", i); k = t.rfind('<vertex x="', i, j) + len('<vertex x="')
    v = re.match(r"-?\d+", t[k:]).group(0); return t[:k] + str(int(v) - 18) + t[k + len(v):]
ok = True
for f in (m1, m2, m3, m4):
    p = os.path.join(tempfile.gettempdir(), f"mut_{f.__name__}.pscx"); open(p, "w", encoding="utf-8").write(f(T))
    r = subprocess.run([sys.executable, os.path.join(here, "verify.py"), S, p], capture_output=True, text=True)
    print(f.__name__, "detected" if r.returncode else "NOT DETECTED", [l for l in r.stdout.splitlines() if l.startswith("FAIL")][:1]); ok &= r.returncode != 0
sys.exit(0 if ok else 1)
