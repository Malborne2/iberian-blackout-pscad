#!/usr/bin/env bash
# paper 2026-12-28 (sec 70): once v95kg is built and its solver runs, repeat the gate on that case, then queue v93sp
cd /c/PSCAD_work/claude-main/w36/iberia_eq/pscad; export PSCAD_WORK=C:/PSCAD_work/claude-main
until grep -q simulated /c/PSCAD_work/claude-main/v2_runs/v95kgm/run.log 2>/dev/null; do
  grep -qE " (end|skip) +(K95|G95) .*(exit [1-9]|dependency)" /c/PSCAD_work/claude-main/repo/iberia_eq/pscad/jobs_s36v95.log && { echo "v93 K95 / G95 failed: v93sp not queued"; exit 1; }; sleep 120; done
python -c "
import snap_gate
p='C:/PSCAD_work/claude-paper/snap/v80kb1_to_v93.snp'
snap_gate.patched(p.replace('.snp','.report.json'), p, 'C:/PSCAD_work/claude-main/v95kg')" || exit 1
python queue_check.py --add queue_jobs_s36sp.txt --name jobs_s36sp && sleep 300 && grep -E "SP93" /c/PSCAD_work/claude-main/repo/iberia_eq/pscad/jobs_s36sp.log; grep -E "snap_gate|RUN FAILED|SCREENING|simulated" /c/PSCAD_work/claude-main/v2_runs/v93spb/run.log | tail -4
