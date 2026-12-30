r"""Warning only (paper 2026-12-30, S36 sec 420): a solver (v2.exe under C:\PSCAD_work\claude-main) that used under 50 % of one core over
the last 5 minutes. Stops nothing. Exits with the warning so that the watching session is woken. usage: python slow_watch.py"""
import json, subprocess, time
PS = ("$o=@(Get-CimInstance Win32_Process -Filter \"Name='v2.exe'\" | ?{ $_.ExecutablePath -like 'C:\\PSCAD_work\\claude-main\\*' } | %{ $p=Get-Process -Id $_.ProcessId -EA 0; "
      "if($p){ @{id=$_.ProcessId; path=$_.ExecutablePath; cpu=$p.CPU} } }); ConvertTo-Json -Compress -InputObject $o")
seen = {}
while True:
    now = time.time()
    rows = json.loads(subprocess.run(["powershell", "-NoProfile", "-Command", PS], capture_output=True, text=True).stdout or "[]")
    low = []
    for r in rows:
        h = [x for x in seen.get(r["id"], []) if now - x[0] <= 360] + [(now, r["cpu"] or 0)]; seen[r["id"]] = h
        old = [x for x in h if now - x[0] >= 300]
        if old:
            use = (h[-1][1] - old[-1][1]) / (now - old[-1][0])
            if use < .5: low.append(f"WARNING: solver {r['id']} {r['path'].split(chr(92))[-3]} used {100 * use:.0f} % of a core over the last {(now - old[-1][0]) / 60:.1f} min")
    if low: print("\n".join(low), flush=True); break
    time.sleep(60)
