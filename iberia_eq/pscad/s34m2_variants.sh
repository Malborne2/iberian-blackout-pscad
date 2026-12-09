# S34 sec 1 (claude-main): M4 / M5 = vb 0.85 constant current / constant power, copies of the built v28M0 case (as s34m_variants.sh).
set -e
R=/c/PSCAD_work/claude-main
for spec in "4 0.85 1" "5 0.85 0"; do
  set -- $spec; k=$1; vb=$2; al=$3
  rm -rf $R/v28M$k; cp -r $R/v28M0 $R/v28M$k
  python iberia_eq/pscad/patch_loadlv2.py --pscx "C:/PSCAD_work/claude-main/v28M$k/v2.pscx" --vb $vb --al $al --reset
  rm -rf $R/v2_runs/v28M${k}a; mkdir -p $R/v2_runs/v28M${k}a
  cp $R/v2_runs/v28M0a/v28M0a.snp $R/v2_runs/v28M${k}a/v28M${k}a.snp; cp $R/v2_runs/v28M0a/run.log $R/v2_runs/v28M${k}a/run.log
  cp iberia_eq/pscad/build_v28M0.log iberia_eq/pscad/build_v28M$k.log 2>/dev/null || true
done
