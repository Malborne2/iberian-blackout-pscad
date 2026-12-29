# quiet waiter for the overnight queue: exits on a NEW failure in jobs_s36n*.log (old V3 / V4 lines of jobs_s36n2 excluded) or low disk
Q=/c/PSCAD_work/claude-main/repo/iberia_eq/pscad
snap() { grep -HE " end .*exit [1-9]" $Q/jobs_s36n[1-9].log 2>/dev/null | grep -vE " (C|D)10[1-4][rtuv]? |s36n2\.log:.*(V3|V4|V5) |D1[678] |FG1 |s36n2\.log:19:(1|2)" | sed 's#.*/##' | sort; }
snap > /c/PSCAD_work/claude-main/night_seen.txt
while :; do
  sleep 300
  new=$(snap | comm -13 /c/PSCAD_work/claude-main/night_seen.txt -); [ -n "$new" ] && { echo "$new"; break; }
  [ "$(df -m /c | tail -n 1 | awk '{print $4}')" -lt 20000 ] && { echo "disk below 20 GB"; break; }
done
