#!/bin/bash
# S34 sec 142 (claude-main): generate (no run) + verify one v42-family case: v42 network (ties 1.15 / 0.29, frsplit 4:50 with
# L_CEW = L_CEWB = 4 x 16 = 64 ohm, as the twin's frsplit 4) + exciter ceiling EFMX + Catalan KA + X_EW (L_CEE).
# usage: bash iberia_eq/pscad/gen_v42fam.sh <name> <efmx> <ka> <xew ohm> [--run-a <cpu> | --run-b <cpu>]
#   env (S34 sec 171, optional): EXTRA build options (e.g. "--gradestage --captrip"), DEVX their --deviate names,
#   BEND stage-B end (default 67.05; 13.05 = short B), ALX extra --verify-allow entries.
#   default: --generate-only; with --run-a: the same command runs stage A (verify_case is checked before it again).
set -e
cd /c/PSCAD_work/claude-main/repo
export PSCAD_RUNROOT="C:\PSCAD_work\claude-main" PSCAD_RUNS="C:\PSCAD_work\claude-main\v2_runs" PSCAD_WORK="C:\PSCAD_work\claude-main"
N=$1; EF=$2; KA=$3; XE=$4; S=$(python -c "print(f'{$XE/15:.4f}')")
SRC=C:/PSCAD_work/claude-main/v6j12csk2V${N#v}
[ -d "$SRC" ] || cp -r C:/PSCAD_work/claude-main/v6j12csk2V31 "$SRC"
LX="L11=1.15,L17=0.29"; [ "$XE" != "15" ] && LX="$LX,L_CEE=$S"
MODE="--a-only --generate-only --cpu 8"; [ "$5" = "--run-a" ] && MODE="--a-only --cpu $6"
KIQ=0.00738777,0.025406,0.00617165; G1=0.286; G6=1.659; REF=""
if [ "$5" = "--run-b" ]; then                                    # stage B exactly as B42 (v42), full diff vs v42's stage-B case
  MODE="--a-from $N --b-end ${BEND:-67.05} --cpu $6";   # S34 sec 171: BEND=13.05 for the v38-style short stage B
    # B1 only (r 55): Granada parked, B2 = granada_vt1 + stage_variant
  KIQ=0.00699728,0.0263214,0.00350167; G1=0.4645; G6=1.5483
  AL="L_CEW,L_CEWB,L_FRBA,RES_Plant.Vt1,RES_Plant.Vt2,RES_Plant.Vt3"; [ "$EF" != "6.03" ] && AL="$AL,excac_2016_2.EFMX_1,SyncUnit.KA"; [ "$XE" != "15" ] && AL="$AL,L_CEE"
  [ -n "$ALX" ] && AL="$AL,$ALX"
  REF="--verify-ref C:/PSCAD_work/claude-main/v42/v2.pscx --verify-allow $AL"
fi
python iberia_eq/pscad/build_rt.py --name $N $MODE --src $SRC --k6 --drv-shape --drv-rfull 52.5 --drv-ramp 521.9 \
  --kiq-twin $KIQ --g1-kdrp $G1 --g6-kdrp $G6 --granada-dv 30 --krt 1 --ramp 2.34 --uel=-0.45:2 \
  --agg1 23.68:2.947 --agg2 28.50:0.2213:1.360:53.93:0.6695:0.219 --nuc-uf 1045=47.884,660=46.718,1692=46.718 --dg 456 \
  --pv-dv 9:21 --drs 170:90:0.05:2 --ce-params v6j_x16cef --grats --linex $LX --frsplit 4:50 --efmx $EF --ka-unit 1045,1692:$KA \
  --deviate ce-params,krt,granada-dv,grats${EXTRA:+,${DEVX}} $EXTRA \
  --verify "X.L_CEW=64,X.L_CEWB=64,X.L_CEE=$XE,X.L11=35,X.L17=9.6,EFMX=$EF,KA.1045=$KA,KA.1692=$KA" $REF
