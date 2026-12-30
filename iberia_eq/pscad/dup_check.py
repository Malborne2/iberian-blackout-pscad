r"""SHA-256 comparison of the Part II records with their OneDrive copies before the local ones are deleted (RUNLOG sec 211, claude-paper). usage: dup_check.py <v2_runs> <Paper_data/v2_runs> <out list> <part> <parts>"""
import sys, os, glob, hashlib
a, b, out, k, n = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f: [h.update(x) for x in iter(lambda: f.read(1 << 22), b"")]
    return h.hexdigest()
L = sorted(glob.glob(a + "/v68lim*/v2.npz") + glob.glob(a + "/c130*/v2.npz"))[k::n]; ok = bad = 0
with open(f"{out}_{k}.txt", "w") as f:
    for p in L:
        r = os.path.basename(os.path.dirname(p)); q = os.path.join(b, r, "v2.npz"); s = os.path.exists(q) and os.path.getsize(q) == os.path.getsize(p) and sha(p) == sha(q); ok += s; bad += not s; f.write(f"{'same' if s else 'DIFFERENT'} {r}\n")
print("part", k, "same", ok, "different or missing", bad)
