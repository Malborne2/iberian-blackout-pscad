# S33 step 3 (claude-mac): offline closed-loop aggregates T1-T7 on a v26 stage-C record. usage: bash aggv26.sh v26g0600
B=$1; cd /c/PSCAD_work/claude-mac/repo/iberia_eq/pscad
export PSCAD_RUNS=C:/PSCAD_work/claude-main/v2_runs PSCAD_WORK=C:/PSCAD_work/claude-main PYTHONIOENCODING=utf-8
D=../../../pc_copies/offagg26; mkdir -p $D; W="C:\\PSCAD_work\\claude-main\\$B"
python offline_car.py ${B}c --work "$W" --from 78.0 --to 84.0 --jobs 1 --k 0.9913 --only b0 --vars "" --dump $D --out $D/oc_${B}_base.txt > /dev/null 2>&1
export RELAY_BASE=$D/${B}c_b0.npz AGG_PRE=C:/PSCAD_work/claude-main/repo/iberia_eq/pscad/build_v25r.log
S=""; V=""; n=0
for a in "35.00:34.68:0.7" "34.00:33.68:0.7" "33.00:32.68:0.7" "32.00:31.68:0.7" "30.00:29.68:0.7" "36.00:35.68:0.5" "36.00:35.68:0.7"; do
  n=$((n+1)); IFS=: read d2 d3 t3 <<< "$a"; S="$S;agg1=200:0.2000:2.947 agg2=$d2:0.5500:1.9 agg3=$d3:$t3"; V="$V;k$n=aggcl=1,as=$n"; done
export AGG_SPECS="${S#;}"
python offline_car.py ${B}c --work "$W" --from 78.0 --to 84.0 --jobs 8 --k 0.9913 --only k1,k2,k3,k4,k5,k6,k7 --vars "${V#;}" --dump $D --out $D/oc_${B}_T.txt > /dev/null 2>&1
python border_slip.py $D ${B}c b0 k7 k1 k2 k3 k4 k5 k6 | tee $D/bs_${B}.txt
grep -h "aggregates model" $D/${B}c_k*.log | cut -c1-300
