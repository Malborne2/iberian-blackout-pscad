#!/bin/sh
# S31 sec 78: real-time twin with the forced events made emergent. usage: sh em.sh <tag> <s1> <s2> <s3> "<extra>"
#   s1 / s2 / s3 = shares of every zone aggregate tripped by the stages +22.5 kV for 1.5 s ([CA] p.94-95: > 435 kV for 1.5 s),
#   +D2 kV instantaneous (default 27.5, [CA]: > 440 kV) and +44 kV instantaneous ([CA] p.48, p.52: 132/220 kV plants at +14 %, ~456 kV);
#   thresholds relative to each zone's own pre-event voltage (as the named relays); shares [fit].
#   Table 3-1 unnamed losses off (--unnamed-scale 0); nuclear on under-frequency (CSN [EXT-5]; NUC, default 47.5 Hz 0.2 s [inf]);
#   HVDC block on under-voltage at CAT ([CA] p.105, Santa Llogaia collapse; HV, default 0.5 pu 0.1 s [inf]).
#   Named relays: 6-12 s window thresholds of the v11a cold stage (sec 77, PSCAD v12). Granada by its relay with GRA=<dV> (else forced).
Z=A1_WAN,A2_BAD,A3_CAC,A4_SCE,A5_GRA,A6_CYL,A7_VAL,A7b_SE_R12,A8_PTS,A9_ARA
ABS="--rly-abs R2_Badajoz4a=434.9 R3_Badajoz4b=438.6 R4_Badajoz5b1=442.9 R7_BadajozTS3=447.6 R6_Sevilla=436.5 R9_Cadiz=438.9 R8_Caceres=443.4 R5_Segovia=423.3 R10_Malaga=445.1 R11_Cuenca=441.3 --rly-bus R5_Segovia=CYL R11_Cuenca=VAL"
G=""; [ -n "$GRA" ] && G="--rly-dv R1_Granada=$GRA R9_Cadiz=26.6"
X="$ABS --unnamed-scale 0 --agg $Z:22.5:$2:1.5 $Z:${D2:-27.5}:$3:0.1 $Z:44:$4:0.1 --nuc-uf ${NUC:-47.5:0.2} --hvdc-uv ${HV:-CAT:200:0.1} $G $5"
[ -n "$GRA" ] && export NF3=1
sh rt2.sh $1 0.0032 0.0216 0.00216 333 "$X"
