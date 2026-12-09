# S34 sec 1 (claude-main): M1-M3 = copies of the built v28M0 case with only vb / aL reset (patch_loadlv2.py --reset), sharing
# M0's cold stage A (v28M0a.snp + run.log). Run from the repository root (queue job RM).
set -e
R=/c/PSCAD_work/claude-main
for spec in "1 0.7 1" "2 0.7 0" "3 0.5 0" "0 0.5 2"; do
  set -- $spec; k=$1; vb=$2; al=$3
  if [ "$k" != 0 ]; then rm -rf $R/v28M$k; cp -r $R/v28M0 $R/v28M$k; fi
  python iberia_eq/pscad/patch_loadlv2.py --pscx "C:/PSCAD_work/claude-main/v28M$k/v2.pscx" --vb $vb --al $al --reset
  if [ "$k" != 0 ]; then rm -rf $R/v2_runs/v28M${k}a; mkdir -p $R/v2_runs/v28M${k}a
    cp $R/v2_runs/v28M0a/v28M0a.snp $R/v2_runs/v28M${k}a/v28M${k}a.snp; cp $R/v2_runs/v28M0a/run.log $R/v2_runs/v28M${k}a/run.log
    cp iberia_eq/pscad/build_v28M0.log iberia_eq/pscad/build_v28M$k.log 2>/dev/null || true; fi
done
ls $R/v2_runs | grep v28M
