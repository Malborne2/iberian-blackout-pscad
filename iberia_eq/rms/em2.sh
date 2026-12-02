#!/bin/sh
# S31 sec 78: real-time twin, forced events emergent, zone aggregates as a threshold distribution.
# usage: [GRA=13.8] sh em2.sh <tag> <dV lo> <dV hi> <n> <share total> <timed share> "<extra>"
#   each zone aggregate: n sub-stages (delay TMAX at dV lo falling to 0.1 s at dV hi: inverse-time withstand curve,
#   Orden TED/749/2020, [CA] Grafico 40; TMAX default 0.1 = all instantaneous) with dV spread evenly over lo..hi, share total/n each
#   (many plants behind collector transformers with different taps / settings; [CA] p.115-116, sec 12.2) plus a timed stage
#   +22.5 kV for 1.5 s ([CA] p.94-95) with <timed share>. Shares and the dV range [fit]. Other settings as em.sh.
Z=A1_WAN,A2_BAD,A3_CAC,A4_SCE,A5_GRA,A6_CYL,A7_VAL,A7b_SE_R12,A8_PTS,A9_ARA
ABS="--rly-abs R2_Badajoz4a=434.9 R3_Badajoz4b=438.6 R4_Badajoz5b1=442.9 R7_BadajozTS3=447.6 R6_Sevilla=436.5 R9_Cadiz=438.9 R8_Caceres=443.4 R5_Segovia=423.3 R10_Malaga=445.1 R11_Cuenca=441.3 --rly-bus R5_Segovia=CYL R11_Cuenca=VAL"
G=""; [ -n "$GRA" ] && G="--rly-dv R1_Granada=$GRA R9_Cadiz=26.6"
S=$(python -c "n=$4; T0=${TMAX:-0.1}; print(' '.join(f'$Z:{$2+($3-$2)*k/max(1,n-1):.2f}:{$5/n:.4f}:{T0-(T0-0.1)*k/max(1,n-1):.3f}' for k in range(n)))")
X="$ABS --unnamed-scale 0 --agg $Z:22.5:$6:1.5 $S --nuc-uf ${NUC:-47.5:0.2} --hvdc-uv ${HV:-CAT:200:0.1} $G $7"
[ -n "$GRA" ] && export NF3=1
sh rt2.sh $1 ${G1:-0.0032} ${G6:-0.0216} ${KQ2:-0.00216} ${KRT:-333} "$X"
