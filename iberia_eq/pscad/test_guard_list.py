"""Test of queue_check's what-if list refusal (paper 2027-01-02): a made-up Part II tag must be refused, and every Part II tag of
the jobs in the live queue folder is checked. Queues nothing. usage: python test_guard_list.py (claude-main)"""
import glob, os, sys, tempfile
import queue_check as q
with tempfile.TemporaryDirectory() as d:
    f = os.path.join(d, "made_up.txt"); open(f, "w").write("X | 1 | - | cd /c/x && python iberia_eq/pscad/v112_run.py g p9@42 {cpu}\n")
    r = q.unlisted(f, q.QUEUE); print("made-up tag:", "REFUSED" if r else "NOT REFUSED"); print("  " + "\n  ".join(r)); ok = len(r) == 1
bad, tags = [], set()
for f in glob.glob(os.path.join(q.QUEUE, "*.txt")):
    for ln in open(f, encoding="utf-8").read().split("\n"):
        p = [x.strip() for x in ln.split("|", 3)]
        if len(p) == 4 and not ln.lstrip().startswith("#"): tags |= set(q.guard_tags(p[3]))
    bad += q.unlisted(f, q.QUEUE)
print(f"{len(tags)} Part II tags in the queue folder: {' '.join(sorted(tags))}")
print(f"not listed: {sorted({m.split('tag ')[1].split()[0] for m in bad}) or 'none'}"); sys.exit(0 if ok and not bad else 1)
