#!/bin/sh
# S34 sec 24 (claude-main): the twin of the PSCAD c4t chain (sec 19-23). usage: sh tw_c4t.sh <tag> "<extra rms_replay args>"
# Named relays emergent with the c4t stage-C values (rvt x 400 kV, rtt, Trel 0.15), Granada forced at r 57.12 (c4t), zone aggregates
# with PSCAD's pre-event values and Trel 0.15, krt 400 ramp 2.34 on G4-G7 from r 76 unless the extra args override (--kiq-rt 1).
cd "$(dirname "$0")/../../rms"
Z=A1_WAN,A2_BAD,A3_CAC,A4_SCE,A5_GRA,A6_CYL,A7_VAL,A7b_SE_R12,A8_PTS,A9_ARA
# c4t stage-C values x 400 kV (PSCAD): R9 441.60 R6 435.32 R10 442.92 R7 454.20 R4 447.16 R3 438.08 R2 435.40 R11 440.76 R8 448.04 R5 421.24.
# Twin values (sec 24, twin_relay_fit.py on tw_full_c4t_forced4: c4t's trip times on the twin's own path), default; RABS env overrides.
ABS="${RABS:---rly-abs R2_Badajoz4a=435.98 R3_Badajoz4b=437.11 R4_Badajoz5b1=447.38 R6_Sevilla=436.84 R5_Segovia=421.80 R7_BadajozTS3=451.96 R8_Caceres=449.26 R9_Cadiz=440.12 R10_Malaga=443.72 R11_Cuenca=443.30} R1_Granada=${GRA_ABS:-999}"
DEL="--rly-tdel R9_Cadiz=0.70 R6_Sevilla=1.10 R10_Malaga=1.10 R7_BadajozTS3=0.30 R4_Badajoz5b1=0.60 R3_Badajoz4b=0.30 R2_Badajoz4a=0.42 R11_Cuenca=1.16 R8_Caceres=0.30 R5_Segovia=0.111"
python rms_replay.py ${CASE:-C:/PSCAD_work/claude-main/v26c4t} --net ../pscad/catsplit_net.p --blog ../pscad/build_v6j12.out --design ${DES:-c4t} --src xd2 --vref lf \
  --tap CAR:WAN:0.3:9.0:0.9:0.343 --split BAD-TS2:BAD:14:R3_Badajoz4b BAD-TS3:BAD:14:R7_BadajozTS3 --t0 12 --tw 1 --tend ${TEND:-96.5} \
  --drv-shape fig3-5:52.5 --ramp 521.9 --dg 456 --e2scale 0 --pv on --pv-dv 9 21 --cascade --report-times --rtimes R1_Granada=${GRA_FORCE:-57.12} --rt-only R1_Granada \
  $ABS $DEL --rly-trel 0.15 --rly-bus R5_Segovia=CYL R11_Cuenca=VAL \
  --agg $Z:200:0.2:2.947 $Z:36.0:0.55:1.9 $Z:35.68:0.25:0.5 --agg-pre-log build_v25r.log --agg-trel 0.15 \
  --kiq-rt 400 --kiq-rt-units G4_N_thermal,G5_N_hydro,G6_SW_CCGT,G7_E_CCGT --kiq-rt-ramp 2.34 \
  --nuc-uf 47.5:0.2:G2=47.884,G1=46.718,G3=46.718 --oos 170 --oos-beats 2 --oos-delay 0.05 $2 \
  --out ../pscad/twin_s34/$1.npz > ../pscad/twin_s34/$1.log 2>&1
grep -E "relay R|aggregate|pump M1|Morocco|out-of-step|collapse" ../pscad/twin_s34/$1.log | sed -E 's/^ +[0-9.]+ s \(r +([0-9.]+) s\): /\1 /' | head -30
