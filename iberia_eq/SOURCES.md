# Iberian equivalent — data dossier with sources

Every number used to design the reduced Iberian equivalent is recorded here, with where it came from. Add to this
file before using a value in the model.

**Source codes**
- **[FR]**: ENTSO-E Expert Panel, *Final Report on the Grid Incident in Spain and Portugal on 28 April 2025*.
  Local copy: `Resources/Final Report on the Grid Incident in Spain and Portugal on 28 April 2025.pdf`. Text dump:
  `notes/Final_Report_on_the_Grid_Incident_in_Spain_and_Portugal_on_2.txt`.
  Page numbers are the report's printed page numbers, which equal PDF page numbers.
  This is the trusted source.
- **[FR-dig]**: curves digitised from [FR] figures in Stage 0 (`stage0/digitise_targets.py`), stored in
  `data/targets_fig*.csv`.
- **[MODEL]**: our own PSCAD results (RUNLOG section given). Used only as design evidence, never as data about Spain.
- **[EXT-n]**: external public sources (listed in §9). **None used yet.**

Confidence tags: **exact** (printed number), **read** (read off a figure; uncertainty stated), **inferred** (our
interpretation; reason stated).

---

## 1. Regional balance at 12:32 — three areas (Fig 2-41, [FR] p.61; same data as Fig 1-4, p.11)

Image: `figs/report_p061_fig2-40_2-41_regions.png`. All values are **exact** (printed in the figure).

| | North / North-West | South-West | East |
|---|---|---|---|
| Combined cycle P/Pmax [MW] | 340 / 1,100 | 320 / 760 | 330 / 820 |
| Coal P/Pmax | 230 / 350 | — | — |
| Nuclear P/Pmax | — | 660 / 1,000 | 2,740 / 3,030 |
| Hydro P/Pmax | 290 / 1,100 | (in "thermal RES + hydro") | (in "thermal RES + hydro") |
| Pump storage P/Pmax | **−860** / 910 (pumping; label corrected 2026-12-27: 7,030 − 860 = 6,170) | — | **−1,180** / 1,290 (pumping) |
| Solar PV | 2,420 | **12,860** | 1,260 |
| Wind | 710 | 2,810 | 110 |
| Solar thermal | — | 1,420 | 70 |
| Cogeneration | 400 | 280 | 520 |
| Thermal RES + (small) hydro | 2,640 | 370 | 480 |
| **Total production** | **6,170** | **18,720** | **4,330** |
| **Demand** | **9,030** | **8,260** | **7,950** |

**External flows (arrows):**
- North → Portugal 200 MW; North → France 310 MW.
- South-West → Portugal 1,850 MW; South-West → Morocco 570 MW.
- East → France 1,050 MW.

**Check (inferred):**
- Production 29,220 − demand 25,240 = 3,980 MW.
- Exports 200 + 310 + 1,850 + 570 + 1,050 = 3,980 MW. Consistent.
- France total = 1,360 MW, Portugal 2,050 MW, Morocco 570 MW.

**Map lines (Fig 2-41):** the three areas meet at a point in the centre (Madrid region). Text (p.61) says the
south-west "is pushing active power in the direction of the centre-north and east".
- RES are "mainly located in the southwest".
- Nuclear is "in the east and southwest".
- CCGT is "spread across the three regions".

Inter-area transfers are not printed in the figure. They follow from the balance:
- the South-West exports about 10.46 GW minus 2.42 GW abroad, so about 8.0 GW goes internally;
- the North imports about 3.37 GW;
- the East imports about 4.67 GW.

**Status: inferred**, from the balance only.

## 2. Short-circuit power, 11:53 (Table 4-26, [FR] p.313) — **exact**

| Substation | 400 kV [MVA] | 220 kV [MVA] |
|---|---|---|
| SS Reyes (Madrid) | 10,555.3 | 9,657.4 |
| Eliana (Valencia) | 11,167.3 | 8,001.9 |
| Hernani (Basque, France tie) | 10,158.4 | 6,372.2 |
| Vic (Catalonia) | 8,830.1 | 4,963.6 |
| Rubí (Barcelona) | 11,104.3 | 10,107.1 |
| Mesón V. (Galicia) | 9,664.5 | 7,330.5 |
| Guillena (Seville) | 12,271.2 | — |
| Bienvenida (Badajoz) | 8,385.7 | — |

Percentiles against 2024 are in the same table (e.g. Vic 0.1 %, Bienvenida 13.4 %).
The pilot-node time evolution is in Figs 2-90/2-91 (p.~95) and Figs 4-119/4-120 (p.314).

**Design use:**
- target three-phase fault level at the corresponding equivalent buses;
- check ΔV ≈ ΔQ / S_sc (validated in [MODEL] RUNLOG S27 §21: 127 Mvar / 8,386 MVA ≈ +0.015 pu vs report +0.012).

## 3. Shunt reactors and status at 12:32 (Table 2-7 p.86 Spain; Table 2-8 p.87 Portugal) — **exact**

**Spain (RE), 400 kV unless noted, Mvar, C = connected, D = disconnected:**

| Region | Reactors |
|---|---|
| SOUTH | Almaraz 150 D; Arañuelo 150 D; Bienvenida 150 D; Brovales 150 D; Cabra 150 D; D.Rodrigo 150 D; E.Almaraz 220 kV 100 D; Guadame 220 kV 100 **C**; Guadame 150 **C**; Guillena 150 D; JM Oriol 220 kV 100 D; JM Oriol 150 D; Palos 220 kV 100 D; Valdecaballeros 150 D (×2) |
| CENTRE | Anchuelo 150 D; Moraleja 220 kV 100 **C** + 100 D; Moraleja 150 D; Morata 150 **C**; SS Reyes 150 D; Villaviciosa 220 kV 100 D; Villaviciosa 150 D |
| EAST | Belinchón 150 D; Eliana 220 kV 100 **C**; Litoral 150 D; Minglanilla 150 **C**; Olmedilla 150 D; Pinilla 150 D; Requena 150 D; Rocamora 150 D |
| NORTH | Aragón 150 D; Escatrón 220 kV 100 **C**; La Serna 150 **C**; Magallón 150 D (×2); Peñaflor 150 **C**; Rueda 150 D; Vitoria 150 **C** |
| NORTH-EAST | Begues 150 D; Juià 220 kV capacitor 150 D; Maials 150 **C**; Rubí 150 **C**; Sentmenat 150 **C** |

Sum connected (inferred, by adding):
- SOUTH 250 Mvar (Guadame only);
- CENTRE 250;
- EAST 250;
- NORTH 550;
- NORTH-EAST 450.

**Almost all southern reactors were out of service.**

**Portugal (REN):**
- Armamar 400 kV 150 D; Castelo Branco 220 kV 70 D; Fanhões 400 kV 150 D; Feira 150 D; Pedralva 150 D; Paraimo 150 D;
  Palmela 150 D; Portimão 150 D.
- Rio Maior 400 kV 150 **C**; Tábua 220 kV 70 **C**; Tavira 150 kV 75 **C**.

**Fig 4-2 / 4-3 ([FR] p.216, `figs/report_p216_fig4-2_4-3_reactive_assets.png`) — exact.** Status of reactive power
assets in "South Spain" (Mvar absorbed / remaining):

| | 12:32:00 | 12:33:00 |
|---|---|---|
| PO 7.4 generators | 74 / 146 | 185 / 332 |
| RES, fixed PF | 2,297 / 1,107 | 2,315 / 1,002 |
| Shunt reactors (connected / not connected) | 1,300 / 2,700 | 1,300 / 2,700 |

- RES reference = 20 % of the instantaneous P of > 5 MW RES, so that P = 3,404 / 0.2 = **17,020 MW**.
  **Realised Q/P = 2,297 / 17,020 = 0.135** [inf, arithmetic]. This replaces the ib6 `Kpf` 0.175 in pp_v2
  (RUNLOG S27 §35).
- "South Spain" = Table 2-7 regions SOUTH + CENTRE + EAST [inf]:
  - their installed reactors add up to 4,250 ≈ 4,000;
  - the model's RES in the matching zones is 16,807 ≈ 17,020 MW.
- **Table 2-7 lists only the "main" reactors.** Its connected S + C + E units sum to 750 Mvar, against 1,300 here.
  The missing 550 Mvar is placed at WAN 400 + SE 150 [inf].

Related: open lines for voltage control (Table 2-12, p.~102; Fig 2-2 p.32, `figs/report_p032_fig2-2_open_lines.png`).
Voltage-control actions: Table 2-2 (RE) and Table 2-3 (REN, p.~35). **Not yet extracted.**

## 4. Trips and their voltages (Table 3-3, [FR] p.144–145) — **exact**

Substations are anonymised by province ("TS1-Badajoz" etc.).

| Event | Time (CEST) | Substation | kV | Tech | MW | V at trip [kV] | Alignment |
|---|---|---|---|---|---|---|---|
| 3 | 12:32:57.220 | TS1-Granada | 400 | PV, wind, thermo-solar | 355 | 417.9 | Diverges |
| 4a | 12:33:16.443 | TS1-Badajoz | 400 | PV, thermo-solar | 582 | 432.6–437.3 | Diverges |
| 4b | 12:33:16.820 | TS2-Badajoz | 400 | PV | 145 | 438.7 | Diverges |
| 5a1 | 12:33:17.368 | TS1-Segovia | 400 | wind | 22.87 | 436.5 | Aligns |
| 5b1 | 12:33:17.520 | TS1-Badajoz | 400 | PV | 118 | 443 | Possibly |
| 5b2 | 12:33:17.547 | TS1-Huelva | 220 | wind, PV | 33.73 | NA | Unknown |
| 5a2 | 12:33:17.780 | TS1-Sevilla | 400 | PV | 550 | 437.7 | Diverges |
| 5a3 | 12:33:17.940 | TS1-Segovia | 400 | wind | 94 | 443.4 | Aligns |
| 5b3 | 12:33:17.975 | TS1-Cáceres | 220 | PV | 37.5 | 250.4 | Diverges |
| 5b4 | 12:33:18.020 | TS3-Badajoz | 220 | PV | 71.9 | NA | Unknown |
| 6a1 | 12:33:18.102 | TS2-Sevilla | 220 | PV | 3 | 246.5 | Diverges |
| 6a2 | 12:33:18.220 | TS3-Badajoz | 220 | PV | 20 | NA | Unknown |
| 6a3 | 12:33:18.360 | TS3-Badajoz | 400 | PV | 16 | 447.7 | Aligns |
| 6a4 | 12:33:18.410 | TS2-Cáceres | 400 | PV | 41 | 444.3 | Diverges |
| 6a5 | 12:33:18.540 | TS1-Murcia | 400 | PV | 63 | NA | No requirement |
| 6a6 | 12:33:18.630 | TS1-Cádiz | 220 | PV | 25.7 | 247.5 | Diverges |
| 6a7 | 12:33:18.680 | TS1-Cádiz | 220 | PV | 127.5 | 248.2 | Diverges |
| 6a8 | 12:33:18.846 | TS1-Málaga | 400 | PV | 154 | 448.6 | Possibly |
| 6b | 12:33:18.951 | TS1-Cuenca | 400 | PV | 530 | 448.6 | Possibly |

The full event list including DSO-level and lumped losses is Table 3-1 (p.~120) and Table 3-4 (DSO units before
12:33:23). The cumulative-loss curve is Fig 3-7a [FR-dig] `data/targets_fig3-7a.csv`.

## 5. Voltages before and during the event — **exact** unless tagged

**[FR] p.122 (`figs/report_p122_event_sequence.png`):**
- Granada 400/220 kV transformer trip: 220 kV side 242.9 kV phase B (setting 110 % Un = 242 kV, t = 0 s); 400 kV side
  417.9 kV; SCADA 12:32:56: 233.4 kV (1.061 pu) on the 220 kV side.
- Badajoz TS1 SCADA 12:33:10: 434.0 kV (evacuation bay), 430.5 / 429.9 kV (busbars 1/2).
- Cáceres TS3 PMU 12:33:16.420: 431.72 kV positive sequence (phases 428.1 / 436.8 / 430.2 kV).

**[FR] p.123:**
- 12:32:58: positive-sequence voltages over 1.05 pu.
- 12:33:17: maximum 442.5 kV (1.106 pu).
- 12:33:18: 451.4 kV (1.128 pu), "higher values in the southern part of Spain" (Fig 3-2 heatmaps).

**Fig 3-7a [FR-dig]:** 400 kV maximum 421.8 → 427.8 kV between events 3 and 4a (no trips); 432.7 / 435.6 / 441.6 kV
at 76.9 / 77.6 / 78.4 s.

**[FR] p.11, p.~62–63:** before 12:30, voltages during the oscillation "barely exceed 410 kV", lower threshold
375 kV.

**Fig 2-4 ([FR] p.37) SCADA busbar voltages at 12:32:00 — read**, ±2 kV. The embedded image is 1,371 × 520 px, so
some labels are illegible and are left out.
- SOUTH: Almaraz 406; Bienvenida 412; Brovales 413; Balboa 412; S.Serván 410; Carmonita 411; Arcos Frt. 413;
  Pinar Rey 414; Cabra 418; Guadame 417; Cártama 415; Tajo Enc. 414; Jordana 416; Manzanares 416; Rodaandal 416;
  Brazatort 412; Valdecaballeros 406; Caparacena (Granada) 409; Tabernas 404.
- CENTRE: Morata 404; SS Reyes 404; Galapagar 408; Mudarra 405.
- NORTH: Grijota 404.
- EAST: Litoral 406.
- NORTH-EAST: Vic 395.

**Pattern (inferred from the reading):** the south (Andalusia / Extremadura) sits at 410–418 kV, the centre and north
at 404–408 kV, and the north-east lower (Vic 395 kV).

## 6. Network topology (Fig 2-4, [FR] p.37; Fig 2-3 at 12:00, p.36)

Images:
- `figs/report_p037_fig2-4_topology.png`;
- zooms `..._west_zoom.png` (Portugal, Galicia, Castilla y León, Extremadura, Andalusia, Madrid) and
  `..._east_zoom.png` (Basque Country, Aragón, Catalonia, Valencia, Murcia, eastern Andalusia).

It is a SCADA schematic, not geographic: the layout is roughly geographic, but distances are not to scale. It shows:
- 400 kV substations by name;
- line connections and double circuits;
- line flows in MW;
- the Portuguese network (grey area, left);
- the France ties at the top: Argia–Hernani / Arkale (west), Pragnères–Biescas (centre), Baixas–Vic and Baixas–S.Llogaia
  HVDC (east);
- the Morocco tie at the bottom: Tarifa → BEHA / MLL.

**Use:** corridor structure (which regions connect to which, how many circuits), and line flows at 12:32 to check the
equivalent's load flow. **Status: to be transcribed** into a corridor list (§8). Lengths are not in [FR] (§9).

## 7. Mechanisms and timing relevant to the design — **exact** quotes and paraphrases

- **[FR] p.11, p.61:** generation in the south-west "very high relative to consumption"; "high electricity transit
  flows from the southwest of Spain to the surrounding areas"; maximum angle spread in the south-west (Fig 2-40
  heatmap, 12:00).
- **[FR] p.122, events 1–2 (12:32:00–12:32:57):** net load increase of ≈ 317 MW on the distribution grids (event 1);
  ≈ 208 MW change or disconnection of wind/solar > 1 MW, in northern (2a) and southern (2b) Spain.
  **Candidate driver of the slow +6 kV drift** between events 3 and 4a (to be examined: [MODEL] RUNLOG S27 §21 shows
  that the Granada trip alone does not produce it).
- **[FR] p.~78–80 (Figs 1-11, 2-84…2-86):** reactive power of conventional units > 100 MW against their reference,
  per area (north/north-west, centre/south-west, east/north-east). **To extract**, for the unit Q targets.
- **[FR] p.~96–97:** "Thermal 4–Centre/South-West" CCGT scheduled for voltage control in western Andalusia was
  unavailable from 19:52 on 27 April.
- Oscillations: 0.63 Hz local mode (12:03–12:08) and 0.2 Hz East–Centre–West inter-area mode (12:19–12:22) (p.11).
- Frequency, tie flow and Carmona voltage curves: Figs 3-5, 4-89, 4-90, 4-91 [FR-dig] `data/targets_*.csv`.

## 8. Corridors between zones — from OSM line geometry ([EXT-1]); cross-check against Fig 2-4 pending

Built by `build_corridors.py` → **`corridors.csv`** (every inter-zone line: substations, route km, circuits, OSM line
names) and **`zone_km.csv`** (circuit-km inside each zone, plus half of each tie, which sets line charging).
Zones and substation positions: `substations.csv` (`build_substations.py`, [EXT-2]).

Summary (route km = length along the OSM geometry; circuits from the OSM `circuits` tag, else cables/3, else 1):

| Corridor | Lines | Circuits | Main paths (route km × circuits) |
|---|---|---|---|
| CAC–MAD | 3 | 6 | Almaraz–Villaviciosa 168×2; Almaraz–Morata 217×2; Arañuelo–Morata 193×2 |
| BAD–CAC | 2 | 3 | S.Serván–Almaraz 143×2; Bienvenida–Almaraz 181×1 |
| BAD–WAN | 2 | 3 | Brovales–Guillena 119×2; Bienvenida–Guillena 77×1 |
| SCE–WAN | 2 | 4 | Arcos–La Roda de Andalucía 143×2; Guillena–Valdecaballeros 207×2 |
| CAC–SCE | 2 | 3 | Arañuelo–Valdecaballeros 101×2; Almaraz–Guadalquivir Medio 249×1 |
| GRA–SCE | 1 | 1 | Tajo de la Encantada–Cabra 67 |
| GRA–WAN | 1 | 2 | Tajo de la Encantada–Jordana 80×2 |
| GRA–SE | 1 | 1 | Huéneja–Tabernas 59 |
| CYL–MAD | 4 | 4 | Segovia–Galapagar 60 and three of 200+ km |
| MAD–VAL | 3 | 4 | Trillo–Villanueva de los Escuderos 84×2; Morata–Olmedilla 149; Minglanilla–Belinchón 146 |
| SE–VAL | 3 | 4 | Olmedilla–(Romica area) 75×2; Rocamora–Beneixama 67; Ayora–Campanario 34 |
| ARA–MAD | 2 | 3 | Magallón–Trillo 207×2; Almazán–Fuendetodos 137 |
| ARA–CAT | 2 | 3 | Aragón–(Mequinenza/Ascó area) 73×2; Rubí–… 131 |
| ARA–N | 2 | 3 | …–Muruarte 60×2; Santa Engracia–La Serna 58 |
| ARA–VAL | 1 | 1 | …–Morella 77 |
| CYL–NW | 3 | 5 | Velilla–La Robla 127×2; Tordesillas–… 147×2; La Mudarra–Montearenas 169 |
| CYL–N | 3 | 3 | 61–206 km |
| N–NW | 4 | 4 | 50–231 km |
| CAC–CYL | 1 | 1 | Almaraz–Hinojosa 178 |
| **Portugal ties** | | | Cartelle–Lindoso 47×2 (NW); Aldeadávila–Lagoaça 5 (CYL); Cedillo–Falagueira 25 (CAC); Brovales–Alqueva 81 (BAD); Puebla de Guzmán–Tavira 58 (WAN); Fontefría–Ponte de Lima 90 (NW) |
| **France ties** | | | Hernani/Itxaso–Argia (N; 2×2 km to the border + 34 km); Vic–Baixas 92 (CAT) |

Circuit-km per zone (incl. half of ties):
- Spain: ARA 1,398; BAD 672; CAC 1,319; CAT 1,396; CYL 1,738; GRA 623; MAD 1,947; N 1,311; NW 2,690; SCE 1,536;
  SE 1,023; VAL 1,117; WAN 1,607.
- **Spain total ≈ 18,400** circuit-km; PT 3,198.

**Known gaps and limits (must be handled before use):**
- 89 line chains end at an unmapped junction (OSM gaps). Some corridors are therefore under-counted.
  Fig 2-4 shows e.g. more Madrid–Castilla links and the Granada–Litoral chain.
- **Morocco ties missing:** the submarine cables end outside OSM's Iberian substations. Fig 2-4 shows Puerto de la
  Cruz → BEHA/MLL with 471 and 277 MW.
- **Not in this list:** the HVDC Baixas–Santa Llogaia (DC, not 400 kV AC) and Biescas–Pragnères (220 kV).
- Missing `circuits` tags default to 1, so double-circuit lines may be under-counted.
- Substations without a name show as "…" or "?".
- The Spain total should be checked against Red Eléctrica's published 400 kV circuit length (to be looked up and
  cited before calibration).

**Next (done in §8b):** cross-check every corridor against Fig 2-4 (`figs/report_p037_*`: connections and 12:32 flows) and correct
the circuit counts. Then compute the initial R/X/B per corridor from per-km parameters ([EXT-3]).

### 8b. Cross-check of §8 against Fig 2-4 ([FR] p.37) — read 2026-11-23

Read from the native embedded image (1,371 × 520 px, extracted with PyMuPDF and zoomed ×3; tiles in the session
scratchpad, reproducible from the PDF).
- Flows are MW at 12:32 as printed next to each line end.
- The arrow direction is not always unambiguous at this resolution, so **direction is tagged "?" where unsure**.
- Circuit counts are the number of parallel red lines between the two boxes.

| Corridor / tie | Fig 2-4 reading | OSM (§8) | Verdict |
|---|---|---|---|
| Almaraz → Morata | 2 circuits, 513 / 513 MW towards Madrid | 2 × 217 km | **agrees** |
| Almaraz (J.M. Oriol side) → Villaviciosa | 2 circuits, 716 / 699 MW towards Madrid | 2 × 168 km | **agrees** |
| Arañuelo / Valdecaballeros → Morata | 2 circuits, 393 / 393 MW towards Madrid | Arañuelo–Morata 2 × 193 km | **agrees** |
| → Sum CAC/SCE → Madrid | ≈ 3,230 MW over 6 circuits | — | read |
| Bienvenida / S.Serván / Carmonita → Almaraz | 880, 967, 230 MW (towards Almaraz) | S.Serván–Almaraz 2 × 143; Bienvenida–Almaraz 181 | agrees on the paths; **OSM may miss the Carmonita–J.M. Oriol link** |
| Bienvenida – Guillena | vertical line, 49 / 500 MW labels nearby, direction ? | 77 km × 1 | agrees on the path |
| Caparacena → Huéneja → Tabernas → Litoral | 300 → 428 → 791 → 917 MW eastwards | Huéneja–Tabernas 59 km only | **OSM chain incomplete** (Caparacena–Huéneja, Tabernas–Litoral are within zones or in gaps) |
| Tajo Enc. – Jordana / Cártama – Cabra | 93, 80, 29 MW | Tajo–Jordana 2 × 80; Tajo–Cabra 67 | agrees on the paths |
| Cartelle → Lindoso (PT) | 2 circuits, 102 / 101 MW towards Portugal | 2 × 47 km | **agrees** |
| Aldeadávila → Lagoaça (PT) | 1 circuit, 652 / 653 MW towards Portugal (+ 220 kV Saucelle/Pocinho 70, 23, 23) | 1 × 5 km | **agrees** |
| Cedillo → Falagueira (PT) | 1,124 / 1,130 MW towards Portugal | 1 × 25 km | **agrees** |
| P.Guzmán → Tavira (PT) | 772 / 780 MW towards Portugal | 58 km (labelled Puebla de Guzmán–Tavira) | **agrees** |
| Brovales – Alqueva (PT) | link visible, flow label unclear (≈ 131?) | 81 km | path agrees, flow unread |
| Hernani → Argia (FR) | 664 / 668 MW, direction ? | Hernani/Itxaso–Argia 2 + 1 | path agrees |
| Arkale (220 kV) → Argia | 19 MW | not in 400 kV list | — |
| Biescas → Pragnères (220 kV) | 0 MW | not in 400 kV list | — |
| Vic → Baixas (FR) + S.Llogaia HVDC | 506 / 506 at Baixas; S.Llogaia 500 / 500 | Vic–Baixas 92 km; HVDC excluded | path agrees |
| Puerto de la Cruz → Morocco (BEHA, MLL) | cables drawn, flows near Tarifa 471 / 277 MW | **missing in OSM** | add from Fig 2-4 |

**Conflict to resolve:** the Fig 2-4 tie readings do not add up to Fig 2-41's net exports at 12:32.
- Portugal: ≈ 2,900 MW read vs 2,050.
- France: ≈ 690 + 1,000 + 500 MW read vs 1,360.

Likely causes:
- arrows read in the wrong direction on some lines;
- both line-end values counted where they are one line;
- Fig 2-4's own time stamp vs the figure.

**Fig 2-41's net values are used as the targets.** The Fig 2-4 values serve only as the split between parallel
paths. To be re-checked against Fig 2-55 (Spain–France exchange, p.~64) and Fig 5-46 (Spain–Portugal, p.~334).

## 9. External sources (only where [FR] has no data)

- **[EXT-1]** OpenStreetMap contributors, 400 kV power lines and cables, Overpass API query
  `way["power"~"^(line|cable)$"]["voltage"~"400000"]`, bbox 35.9,-9.6,43.9,3.4, `out tags geom`.
  Fetched 2026-11-23 20:05 CET from https://overpass-api.de (OSM base timestamp in the file).
  Raw file: `ext/osm_lines_400kV.json` (3,159 ways). Licence ODbL (© OpenStreetMap contributors).
- **[EXT-2]** OpenStreetMap contributors, substations, fetched 2026-11-23 19:59–20:03 CET:
  - `ext/osm_substations_400kV.json`: power=substation, voltage~400000, ES and PT areas;
  - `ext/osm_substations_ree.json`: operator~"Red El", ES;
  - Nominatim place search for towns (San Sebastián de los Reyes, Cofrentes, Ascó, Escatrón, Vitoria-Gasteiz):
    `ext/osm_nominatim_places.jsonl`.

  Each row of `substations.csv` names its OSM element id or Nominatim query.
  **Guadame → "Subestación de Guadalquivir Medio" (OSM way/145461765) is an inference:** SCADA code GUADAME =
  GUADAlquivir MEdio. Its position fits the Fig 2-4 links.
- **[EXT-3]** standard 400 kV overhead-line parameters per km: to be chosen and cited (initial estimate only; final
  impedances calibrated to §2).
- **[EXT-4]** Red Eléctrica published 400 kV network length (for the check above): to be looked up.

## 10. Tool note — does PSCAD 5.1 (Educational) have a load flow? (checked 2026-11-23)

**No standalone load-flow solver was found.** Evidence:
1. **The PSCAD 5.1 help** (`C:\PSCAD_work\help\x`, decompiled `ol-help.chm`; 24 pages mention "load flow") treats
   load flow only as an *external* input. Synchronous machines and sources start from terminal V, P, Q "which might
   correspond to the values obtained from a load flow program" (Synchronous Machine › Start-up and Initialization;
   3-phase source › "At the Terminal").
2. **The line-constants program's "LOAD FLOW RXB DATA"** is R/X/B output formatted for a load-flow program, not a
   solver.
3. **The `Bus` component** (`mhi.pscad` 3.1.3, `component.py`) stores Name, BaseKV, VM, VA and type
   (0 Auto, 1 Load, 2 Generator, 3 Swing). These hold load-flow data, e.g. a case imported from PSS/E through
   Manitoba's E-TRAN, which is not installed here. Nothing in PSCAD solves for them.
4. **`emtdc/*/inc/pflow.h`** only contains `USE PF_DISPLAY`, a display module. No load-flow executable or library
   is in `C:\Program Files (x86)\PSCAD\5.1.0\Utilities` or `bin`.

**Consequences for the design:**
- **Decision (user, 2026-11-23): pandapower is the main and only load-flow tool** for the equivalent.
  `stage12/qdesign.py` (own solver) is retired for this work.
- An independent cross-check can come from either of two sources:
  - **pandapower 3.5.6** (installed 2026-11-23 with the user's approval; checked on its IEEE-39 case: converged,
    V 0.982–1.064 pu);
  - PSCAD itself: a short EMT run with the machines held as ideal sources at the load-flow V and angle. That reaches
    steady state in under a second of simulated time, a few minutes of wall time.

## 11. Sources added 2026-11-24 (Draft 2 of the v2 list)

**[FR] items newly used:**
- **Fig 4-84 ([FR] p.292, `figs/report_p292_fig4-84_tso_dso.png`), read 2026-11-25 (RUNLOG S29 §4):**
  - **Sign:** negative means the DSO injects into the TSO grid.
  - **Scope:** the 400 kV TSO–DSO interface only, 12:00–12:33.
  - P: 7.8–9.0 GW, rising with voltage.
  - Q: −1.8 Gvar at 395 kV → −1.0 Gvar at 418 kV; ≈ −1.3 Gvar at 412 kV [read ±0.1 Gvar].
- **Table 2-12 ([FR] p.114–115):** 400 kV lines still open at 12:32 are Pierola–Sentmenat 2, Cofrentes–La Muela 1,
  Fuendetodos–Mezquita and Mezquita–Morella 1. Lengths in pp_v2 are [inf] (straight distance × 1.15).
- **Table 3-1** (p.117–~120): full event sequence, parsed into **`table3-1_events.csv`** (173 rows: event, country,
  time, description, MW).
  - Checks: Spanish pump trips 13a + 13b + 14 + 10 + 15 + 17 + 23 = 2,756 MW = Table 3-9; Portuguese pump trips =
    2,098 MW = Table 3-15.
  - Parser slip: 7b is −124 MW (the footnote marker "21" was read as the value).
- **Table 3-9** (p.199) and **Table 3-15** (p.203): pump steps. **Table 3-4** (p.173): Portuguese DSO generation
  tripped on frequency.
- **Fig 3-1** (p.121): event locations and cluster areas.
- **Table 2-4** (p.51): KE Spain 97,590 MW·s (H 2.17–2.67 s), Portugal 21,884 MW·s (2.45–2.95 s), Iberia
  119,474 MW·s. **p.50:** KE = Σ H·S over rotating generators, including solar thermal and synchronous renewables;
  loads add to H.
  **Model use (owner decision 2026-11-26, RUNLOG S30 §11):** pump-storage units in pumping mode count in KE. The
  v2 sum is 118.0 GWs (−1.2 %). **Open:** Morocco H 4.0 s on 5,556 MVA has no source yet.
- **Figs 2-17 / 2-19** (p.44–45): Spanish and Portuguese generation mix at 12:30 [read].
  **Fig 2-16:** Portuguese load ≈ 5.6 GW. **Figs 2-21 / 2-22** (p.46–47): border flows at 12:32 [read].
- **Table 4-23 / load models #1–#2** (p.292–293): exponential-load coefficients. **§4.3.4 / Fig 1-13:** rooftop-PV
  overvoltage trips correlated with TSO–DSO flow changes.

**External:**
- **[EXT-5]** Consejo de Seguridad Nuclear (CSN), report on the April 2025 blackout (public use), April 2026:
  https://www.csn.es/documents/d/portal-csn/2026-04-22-blackout-report-public-use-april-2025
  - Local copy `ext/csn/CSN_blackout_report_2026-04.pdf`, text `.txt` (19 pages).
  - **Confirmed, p.6 table:**

    | Unit | Status | Output [MWe] |
    |---|---|---|
    | Almaraz I | cold shutdown | — |
    | Almaraz II | 70 % | 680 |
    | Ascó I | 70 % | 719 |
    | Ascó II | 100 % | 1,034 |
    | Cofrentes | cold stop | — |
    | Trillo | refuelling | — |
    | Vandellós II | 100 % | 1,089 |

  - Sum **3,522 MWe**; the search summary's "3,387" was wrong.
  - The four in-service units tripped automatically on the frequency drop (p.6–7).
  - [FR] gives P = 3,400 MW (Fig 2-41) / 3,390 MW (trips): **[FR] values are used for P**, CSN for which units ran.
- **[EXT-6]** Red Eléctrica regional press notes, installed capacity by region (2024 data):
  - Extremadura: https://www.ree.es/sites/default/files/07_SALA_PRENSA/Documentos/2024/NP_Extremadura_EN.pdf
    (PV 7,868 MW end 2024).
  - Andalucía: https://ree.es/sites/default/files/07_SALA_PRENSA/Documentos/2024/NP_Andalucia_EN.pdf
    (20,840 MW installed, all technologies).
  - Values from the search summary; **to confirm from the PDFs**. Other regions: same series.
  - The REData API (apidatos.ree.es, regional endpoints) returned 500/502 errors on 2026-11-24.
- **[EXT-7]** Morocco system size (news sources, approximate):
  - installed ≈ 12.0 GW at end 2024, of which ≈ 5.4 GW renewable:
    https://www.moroccoworldnews.com/2026/01/273871/wind-power-emerges-as-key-driver-of-moroccos-energy-transition/
  - record peak ≈ 8.4 GW: https://en.le360.ma/economy/heatwave-fuels-record-electricity-demand-in-morocco_DOQ4COMJPVEHXNGOIQ5Z7YXJAU/ and
    https://northafricapost.com/99212-morocco-sets-new-record-for-electricity-consumption.html

  **[FR] facts that calibrate the Morocco equivalent instead:**
  - an inter-area **Morocco–Iberia mode ≈ 0.5 Hz** ([FR] §4 modal analysis, p.~240, text line ~17030);
  - the ties were tripped by an **under-frequency protection on the Moroccan side** (16a at 12:33:20.229 with
    direct transfer trip, 16b at 20.473; [FR] p.180–181), so the trip is emergent;
  - the ES–MA flow is correlated with southern voltage (p.~305, Analysis 1);
  - reactive flows: Fig 2-94 (p.100).
- **[EXT-8]** Red Eléctrica REData API, April 2025 monthly, by autonomous community (peninsular), fetched 2026-11-24:
  - generation by technology (`generacion/estructura-generacion`) and demand (`demanda/evolucion`);
  - daily resolution returned HTTP 500, so monthly is used as the regional-share proxy;
  - raw files: `ext/ree/ree_generation_by_ccaa.json`, `ext/ree/ree_demand_by_ccaa.json`; table:
    **`regional_april2025_MWh.csv`**;
  - totals April 2025: demand 17,627 GWh, PV 3,995, wind 4,254, solar thermal 311, nuclear 2,952;
  - PV shares: Andalucía 24.7 %, Extremadura 23.3 %, Castilla-La Mancha 23.2 %, Aragón 9.2 %,
    Castilla y León 9.1 %, Murcia 5.8 %;
  - demand shares: Cataluña 18.6 %, Andalucía 16.0 %, Madrid 11.6 %, C. Valenciana 11.1 %.
- **[EXT-3]** 400 kV line per-km starting values: pandapower 3.5.6 standard types "490-AL1/64-ST1A 380.0"
  (r 0.059, x 0.253 Ω/km, c 11.0 nF/km) and "679-AL1/86-ST1A 380.0" (r 0.042, x 0.250, c 14.6).
  - **x and c only** (r is taken as 0.03 Ω/km per circuit [inf], a bundled-conductor value; r barely affects voltage).
  - Final impedances are calibrated to Table 4-26.

## 12. Supplementary sources added 2026-11-25 (committee report + two WISO 2025 papers)

[FR] stays the authority. Items below are used only where [FR] has no value, or as a cross-check. Each is tagged
**new** (not found in [FR]), **adds** (adds detail to an [FR] item) or **agrees** (repeats [FR]; listed only as a check).

**Source codes**
- **[CA]**: Comité de Análisis 28-A (MITECO), *Informe no confidencial*, approved 16 June 2025. Spanish, 182 pages,
  many names redacted. Local: `Resources/Informe-no-confidencial-Comite-de-analisis-28A.pdf`; text
  `notes/Informe-no-confidencial-Comite-de-analisis-28A.txt`. Page numbers = printed page numbers.
- **[NX]**: D. Ortiz, E. Arrechea (Nordex), "Iberian Peninsula blackout: analysis and performance of Nordex wind
  power plants", WISO 2025, doi:10.1049/icp.2025.4529. Text `notes/Iberian_Peninsula_blackout_analysis_and_performance_of_Norde.txt`.
- **[CVH]**: L. Cai, T. Veith, Y. Hou, "Analysis of the power system oscillations before the blackout in Spain and
  Portugal on April 28, 2025", WISO 2025, doi:10.1049/icp.2025.4524. Prony analysis of Gridradar data. Text
  `notes/Analysis_of_the_power_system_oscillations_before_the_blackou.txt`.
- `Resources/Spain Portogal 28-April Blackout.pdf` (Aug 2025): image-only slides, not one of the new files, not read.

### 12.1 The 12:32:00–12:32:57 minute — **new**, design-relevant
- [CA] p.87–88: export through the interconnections fell by **1,030 MW in 57 s** (France). The operator splits it:
  - **≈ 480 MW: reduction of observable renewable generation**, partly secondary-regulation set-points down, partly
    isolated trips. The 208 MW of trips listed in [FR] p.122 (events 2a/2b) are inside this figure.
  - Synchronous generation: almost unchanged.
  - **≈ 550 MW (rest): rise in observed demand**, compatible with loss of unobservable distributed generation
    ([FR]'s 317 MW, event 1) plus the voltage dependence of load.
- [CA] p.88: the **Portugal schedule change** agreed at 12:20 (2,545.2 → 2,000 MW) started regulating at 12:27. The
  adjustment window is ±5 min, and the schedule change can cause transient imbalances. [FR] Fig 2-22 shows ES→PT
  falling from ≈ 2,800 (12:29) to ≈ 2,100 MW (12:32) **(agrees)**.
- [CA] p.39: ramp examples Olmedilla 413 → 428 kV, Arroyo de San Serván 411 → 424 kV in 57 s. p.89, Gráfico 39:
  south–centre angle difference shrinks in the same minute (less south→north flow).
- [CA] p.88 (operator's view): distribution OLTCs set for the earlier low voltages may lag, giving overvoltage on
  distribution secondaries while transmission is still within limits.
- [CA] p.104: France export ≈ 1,500 MW at 12:32:00 (AC ≈ 500 + HVDC 1,000), ≈ 450 MW just before event 3 (Granada),
  ≈ 0 after it. So **[FR] Fig 2-22's ≈ 1,175 MW is a point inside a 1,000 MW ramp**, and the "ES→FR at 12:32" target
  depends on the instant chosen.

### 12.1b Pre-event minute drivers used from S31 sec 33 (2026-11-30, agent: claude-main) — **exact (FR), used**
- [FR] p.13: "From 12:32:00 to 12:32:48, concurrent with the voltage rise ..., the active power output of large Renewable
  Energy Sources (RES) generators (higher than 5 MW) in Spain decreased by **approximately 500 MW**. The RES power plants
  maintained a fixed power factor". Separately: "Between 12:32:00 and 12:32:57, **208 MW** of identified distributed wind
  and solar generating units ... fast downwards change of operating point" (events 2a/2b, [FR] p.122).
- [FR] p.14, Fig 1-8: "**317 MW net load increase assumed at 12:32:00**".
- Used in the replay drivers (`iberia_eq/pscad/patch_drivers.py`, `iberia_eq/rms/rms_replay.py --ramp 500 --ramp-end 48
  --dg 317`):
  - RES ramp 500 MW pro rata over 12:32:00–12:32:48;
  - events 2a/2b steps unchanged (208 MW);
  - a 317 MW step at 12:32:00, as a pro-rata RES reduction (lost embedded generation, a "net load" increase) [inf: form].
- **Split differs from [CA]** (§12.1: about 480 MW renewables including the 208 MW, about 550 MW demand rise including the
  317 MW and the voltage dependence of load). Totals agree: [FR] 500 + 208 + 317 = 1,025 MW, [CA] 1,030 MW.
  [FR] is the reference (AGENTS.md §1).
- Replaces the earlier 270 MW over 57 s ([CA] p.88 less 2a/2b, §12.1) in the v6 cascade cases.

### 12.1c Events 1 / 2a / 2b: forced part and the LV-PV share (S31 sec 84, 2026-12-02, agent: claude-main) — **exact (FR), used**
- [FR] p.122: 12:32:00–12:32:57 net load increase ≈ 317 MW in the distribution grids (event 1) and ≈ 208 MW wind/solar
  > 1 MW, fast change of operating point or disconnection "due to unknown reasons" (events 2a/2b); data quality "does not
  allow for a precise determination"; Table 3-1 ≈ 525 MW for 12:32:00–12:32:57.
- [FR] p.289 (Fig 4-80): disconnected LV-connected PV rose by ≈ 77 MW (≈ 231 − 154) over 12:32:00–12:32:57: "partially"
  explains event 1; p.293: the share "is not possible to precisely determine".
- Used: the forced ramp (`--dg`, PSCAD DGR) carries 525 − 77 = **448 MW** [inf: split]; the rooftop-PV band (voltage
  dependent, build_v2 / rms_replay) carries the LV-PV part, band chosen so the PV tripped by r 57 ≈ 70–77 MW
  (twin `--pv-dv 9 21`: 69 MW at r 57). Runs: `--dg 456` (= 525 − 69). Before sec 84 the forced 525 MW and the band
  (+7..+19 kV, 220 MW by r 57) were both active: ≈ 745 MW in the minute, 220 MW above [FR].

### 12.1d France-Spain separation by the DRS loss-of-synchronism relays (S31 sec 85, 2026-12-02, agent: claude-main) — **exact (FR), used**
- [FR] p.128: loss of synchronism → DRS on the France–Spain border → AC separation at 12:33:21.5; p.129: Iberia lost
  synchronism with CE at about 12:33:19.62.
- [FR] sec 3.2.2.4 p.182–183: Baixas (RTE) – Vic (RE) opened at 12:33:21.407 at Baixas by the loss-of-synchronism
  protection, the Vic end 35 ms later; "set for two beats (swing)". Operating principle: voltage peaks measured; ≥ 10
  consecutive decreasing peaks followed by 4 increasing = one beat if the minimum is below a voltage threshold; after the
  configured beats, trip after a delay that starts when the oscillation's average RMS voltage is exceeded.
- [FR] p.185 / p.187: on Argia–Arkale and Argia–Hernani the RTE DRS did not trip because of the voltage fall; the lines
  opened from the Spanish side.
- Used: `iberia_eq/pscad/patch_drs.py` (two beats; beat = |angle MAD − CEW| > 170° [inf: the voltage minimum at the
  electrical centre is at 180°], return < 90° [inf], final delay 0.05 s [inf]).

### 12.2 Trip mechanism at the collector substations — **adds**
- [CA] p.90–93, Granada (event 3): instantaneous overvoltage protection on the 220 kV side of the 400/220 kV
  autotransformer of the common evacuation infrastructure (ICE). Setting 70 V × 2,000 × √3 = 242.5 kV (110 %).
  Phase readings 70.14 V (242.97 kV), then the other phases 55 ms later at 70.53 V (244.32 kV).
  - REE's 400 kV side: 418 kV before, 423.9 kV after. 242.5 kV at the nominal ratio would mean 440 kV.
  - The committee reads this as **a transformer tap set for lower voltages** (or an "early" trip). Inside the ICE,
    no 30/220 kV reading exceeded 1.08 pu.
- [CA] p.115–116: general point. Transmission voltages inside limits can be overvoltages behind ICE or DSO
  transformers whose taps were not adjusted fast enough. The **rate** of voltage rise matters, not only its value.
  The operating procedures have no rate-of-change limit.
- **Design consequence [inf]:** using the 400 kV-side "V at trip" from Table 3-3 as each plant's effective threshold
  (V2 list §3A) is physically justified: it lumps the frozen collector tap and the relay setting together.
- [CA] p.94–95, Badajoz (events 4a/4b): SCADA 430–435 kV before 12:33:15; 443 kV at the second trip. One plant's
  report says it tripped on **> 435 kV for > 1.5 s, exceeding 440 kV before the trip** (Orden TED/749/2020
  withstand curve, [CA] Gráfico 40). → a timed stage (≈ 435 kV, ≈ 1.5 s) plus an instantaneous stage (≈ 440 kV) is a
  supported relay structure.
- [CA] p.96, Sevilla (event 5a2): 437.91 kV before the trip **(agrees** with Table 3-3, 437.7 kV).
- [CA] p.48, p.52: 132/220 kV plant relays at **+14 % / +15 %** (12:33:19.131). A 400 kV line overvoltage trip set at
  **1.2 Un = 480 kV** operated at 485 kV (12:33:23.076). **new**

### 12.3 Voltage control at 12:30 — **adds**
- [CA] p.21: 10 thermal units scheduled for dynamic voltage control (3 nuclear, 7 CCGT). By zone: centre 1, south-west 2,
  south-east 1, north-west 1, north 1, east 2, Levante north 1, Levante south 1. One south-west CCGT failed at 19:47 on
  27 April **(agrees** with [FR] p.~96).
- [CA] p.38–39, p.110: at 12:30, **11 thermal units** with set-point voltage control were online: 4 nuclear, 1 coal,
  6 CCGT, plus hydro. That was the lowest count in 2025; 12 units on 13 days, more on all others. In the south-west only
  a nuclear unit and one CCGT at technical minimum were online.
- [CA] p.111–112: the operator reports **insufficient Q absorption by almost all synchronous units** at some time
  that morning. Above 410–420 kV several units absorbed less than expected, some **generated** Q. **One southern unit's
  Q showed no relation to voltage** (flat). On 22 April, one plant absorbed more than 3× its 12:32 maximum, so the
  capability existed. No numbers are given.
- [CA] p.112: RES and cogeneration must hold PF between 0.98 capacitive and 0.98 inductive (RD 413/2014, hourly).
  Of the 850 largest plants, ≈ 22 % were outside it, mostly at low output (median 11 % of capacity), which the
  committee puts down to evacuation-network capacitance. 20 of 141 transmission-connected consumers and 9.4–21.4 % of
  283 TSO–DSO points were non-compliant.
- [NX] p.4–5: two Nordex wind farms (30 kV and 132 kV PCC) held a **0.98 inductive** PF set-point (Q/P = −0.203) from
  11:00 to 12:33:20. PCC voltage never exceeded **1.07 pu**. No Nordex turbine tripped on overvoltage; they stopped
  after the collapse, mainly on underfrequency. Active power stayed flat through the frequency fall.
  → our ib6 `Kpf` −0.175 lies inside the RD 413/2014 band. It matches an aggregate a little below the nominal 0.98
  (part non-compliance, part capacitive evacuation).
- [CA] p.37 reactor switching, 12:26–12:28: Vitoria 400 REA2, Peñaflor 400 REA1, Guadame 220 REA3, Guadame 400 REA2,
  Morata 400 REA4 connected **(agrees** with Table 2-7's C status). Disconnected after the oscillations:
  Villaviciosa 400 REA1, Guadame 220 REA3, Rueda 400 REA2, Aragón 400 REA1 (12:04–05); Cabra 400, Peñaflor 400,
  Palos 220, Morata 400 (12:17–12:24).
- [CA] p.30, p.33, p.35: lines closed to add damping: Pinar–Tajo, Arcos–Cabra, Pierola–Vandellós (11:08–11:20).
  Five more at 12:07–12:08 and two at 12:21/12:25, names redacted: 10 circuits in total.
- [CA] p.64–65: REE–DSO agreement ranges: normal 380–420 kV, coordination 420–435 kV, exceptional > 435 kV.

### 12.4 System state at 12:30 — **adds / agrees**
- [CA] p.38: demand 25,184 MW, **pumping 2,978 MW**; mix 82 % renewable, 10 % nuclear (4 reactors, 2 at full load:
  agrees with [EXT-5]), 3 % gas (6 plants), 1 % coal, 4 % cogeneration and waste.
- [NX] p.1–2 (from REE real-time data): Spanish generation 32,185 MW; demand 25,184 + pumping 3,030 MW; exports PT 2,652,
  FR 868, MA 782, Andorra 9, **Balearic link 102 MW** (time not stated).
- [CVH] p.4 (REE data, 12:25): FR 778, PT 2,818, MA 745, Andorra 8 MW.
- [CA] p.56: the Balearic HVDC (Morvedre, ≈ VAL bus) carried 96.5 MW and blocked at 12:33:23.520. **new**, small. It is
  not in our demand split; a 100 MW load at VAL would cover it if Fig 2-41's East demand excludes it [inf].
- [CA] p.107: inertia **2.3 s**, excluding interconnections **(agrees** with [FR] Table 2-4, 2.17–2.67 s). RoCoF stayed
  below 1 Hz/s until at least 12:33:19. Tertiary reserve: > 7,000 MW up, > 5,000 MW down.

### 12.5 Interconnection dynamics in the collapse — **new** validation targets (replay gate)
- [CA] p.54, p.105, France:
  - 12:33:19.620: maximum import, net **3,807 MW** (AC **4,609**, HVDC returning **802** to France). Loss of
    synchronism starts here.
  - 20.260: zero crossing.
  - 20.520: maximum export **5,587 MW**.
  - 21.407: Vic–Baixas opened by out-of-step protection after the second slip.
  - 21.535: Hernani–Argia opened (48.458 Hz); AC separation complete.
  - 23.960: HVDC blocked on Santa Llogaia voltage collapse.
  - HVDC in Pmode 1 at 1,000 MW (**2 × 500**) since 12:11. The committee estimates up to 3,000 MW more import if it had
    been in Pmode 3, but judges the outcome unchanged.
- [FR] p.132–133: the import peak marks the 90° stability angle at the border; the export maximum comes at 270°.
  During the loss of synchronism Iberia exported 5,440 MW. So the AC tie's peak transfer under event conditions was
  ≈ 4.6 GW (import) to ≈ 5.6 GW (export).
- [FR] p.182–183: DRS out-of-step relays (Baixas / Vic) trip after **two beats** (swings). A beat = ≥ 10 falling then
  4 rising voltage peaks with the minimum below a set threshold.
- [FR] p.268–271, Tables 4-12…4-15 (small-signal study of the incident's operating point, case A₀): the inter-area
  mode is **0.20 Hz with a damping ratio of 0.28 %**. Doubling the Spanish inertia gives 1.21 % at 0.18 Hz; tripling
  it gives about 3 %. Taking all CCGT PSSs out of service lowers the damping by 1.12 points. Validation target for the
  v2 swing mode (S30 §27: the v2 settle swing is ≈ 0.43 Hz with ≈ 2 % damping, against France as an infinite bus).
- **v2 France source impedance 20 Ω ∠85° (build_v2.py) has no source [inf].** It sets the CE strength seen from Iberia.
  S30 §27 (`iberia_eq/tie_pmax.py`): static limits 3,448 MW export / 4,652 MW import at 20 Ω. Earlier replay
  `rp_cascade` slip peaks −3,968 / +4,393 MW. To be calibrated against the 4,609 / 5,587 MW above.
- [CA] p.55–56, Morocco: 20.229 Beni Harchane end opens (probably the Moroccan underfrequency relay, as on
  24 July 2021); 20.473 Mellousa 2 opens at **49.314 Hz with Morocco supplying 314 MW to Iberia** (the flow had
  reversed from ≈ 750 MW export).
- [CA] p.57, p.49–51, defence plan:
  - pump shedding: 49.50 Hz crossed at 20.180; 588 MW at the 49.30 Hz step (20.500); **2,037 MW** shed by 20.800 after
    two steps;
  - demand steps crossed: 49.0 Hz at 20.600, 48.8 at 20.760, 48.6 at 21.000, 48.4 at 21.380, 48.2 at 21.820,
    48.0 at 22.040;
  - **1,402.5 MW** of transmission-connected demand shed by the third step.

### 12.6 Oscillations — **adds** (optional small-signal check, not part of the event replay)
- [CVH] p.3: local mode ≈ **0.67 Hz**, marginal damping at Málaga, **negative at Porto**; eigenvectors show Málaga
  against Porto. Inter-area ≈ 0.2 Hz (12:16–12:22) with poor damping.
- [CA] p.75–76: 0.6 Hz mode largest in the south-west: Arroyo de San Serván 32.7 kV, Almaraz 31.2 kV p-p, Carmona.
  Tavel (FR) roughly in antiphase with Carmona. One operator says Porto oscillates more and earlier than Málaga.
- [CA] p.76–80: one Badajoz PV plant oscillated in P and Q (≈ 70 % p-p of its output) from 12:03, and again before
  12:19. A similar 0.8 Hz event occurred in March 2024. Possible forced-oscillation source; unresolved.
- [CA] p.84–86: after each oscillation, embedded inverters dropped out and reconnected after **3–5 min**
  (Majadahonda 220/132 kV load bumps 12:07–12:15 and 12:25–12:29). At 11:00 there was a ≈ 1,200 MW "anomalous"
  demand rise. → supports **latching** the rooftop-PV trip in an 80 s replay (no reconnection).

## 13. Defence plans and event cascade, transcribed for the v2 replay (2026-11-26, agent: claude-main) — **exact**

Source: [FR] §3.3, text `notes/Final_Report_…_on_2.txt` lines 13520–14390 (pages 197–204). Event times:
`iberia_eq/table3-1_events.csv` (Table 3-1).

**Spain, pumps (Table 3-9, p.199):** 49.5 Hz → **2,168 MW** (pumps 1–24; 3 "no information"); 49.3 Hz → **588 MW**
(pumps 25–30; pump 28 failed). Total 2,756 of 3,031 MW connected (§3.3.4, p.203).

**Spain, LFDD (Table 3-8 plan, Table 3-10 actual, p.197/200):**

| step | Hz | plan % of load | actual MW | actual % |
|---|---|---|---|---|
| 1 | 49.0 | 6 | 1,176 | 4.0 |
| 2 | 48.8 | 9 | 1,669 | 5.6 |
| 3 | 48.6 | 8 | 1,575 | 5.3 |
| 4 | 48.4 | 8 | 1,524 | 5.1 |
| 5 | 48.2 | 7 | 1,294 | 4.4 |
| 6 | 48.0 | 7 | 1,267 | 4.3 |
| total | | 45 | 8,505 | 28.7 |

The total includes 1,402.5 MW of transmission-connected industry ([CA] p.57 / [FR] §3.3.5). Actual is below plan
because sections with embedded generation are shed net.

**Portugal (Tables 3-11 to 3-13, p.201–202):** consumption 5,865 MW at 12:33:00.
- Pumps: 49.8 → 381, 49.7 → 450, 49.6 → 438, 49.5 → 470, 49.4 → 0, 49.3 → 359 MW (total 2,098). **These are exactly the
  P0 of the v2 PumpUnits M3–M7** (one PumpUnit per step).
- Electro-intensive industry: 49.2 Hz → 218 MW.
- LFDD (preliminary): 49.0 → 315, 48.8 → 293, 48.6 → 315, 48.4 → 323, 48.2 → 282, 48.0 → 427 MW (total 1,955,
  33.3 %; plan 42.9 %).
- DSO generation tripped on frequency before 12:33:23 (**Table 3-4, p.173**), delay ≈ 150 ms with breaker:
  49.5/50.5 Hz → PV 167 + wind 71 + other 337 = **575 MW**; 49.8/50.2 Hz → 2 + 109 + 210 = **321 MW** (896 MW in total; the
  Table 3-1 event 24 estimate is 1,073 MW at 12:33:21.000).
- Portuguese **transmission-connected** generation tripped between 12:33:23 and :37 on **f < 47.5 Hz**
  (p.173, aligned with requirements).

**France (Table 3-14, p.203):** 6 steps 49.0–48.0 Hz, 5/8/8/8/8/8 %, 45 % in total. Loss-of-synchronism relays (DRS) at
the synchronism-zone border isolate the area (§3.2.2.4).

**Cascade timing (Table 3-1):**
- Nuclear: 41a 22.702 (1,045 MW), 41c 23.515 (653 MW), 46 23.590 (1,692 MW).
- Ties: Morocco 16a 20.229, 16b 20.473; France 31a Vic–Baixas 21.407, 31b Arkale 21.437 and Hernani 21.535;
  HVDC block 51 23.960.
- The first LFDD step (event 18, "IP" 49.0 Hz, −448.8 MW) is at 20.574.
- Generation losses 3–8b and 12a/b, 19, 21, 32 are per-plant rows, mostly PV, with times and MW.

## 14. Report-internal discrepancies, acknowledged (2026-11-30, agent: claude-main; RUNLOG S31 §52)

The digitised curves (`data/targets_*.csv`, re-sampled at 0.02–0.1 s in S31 §52) match the printed figures
(pages re-rendered and compared). Where a figure and the report's own text disagree, both are kept: the figure as
the digitised line, the text value as an anchor point (`stage0/check_digitised.py`, `iberia_eq/pscad/report_overlay.py`).
Neither is corrected towards the other.

| Quantity | Figure (digitised) | Text / table | Difference | Treatment |
|---|---|---|---|---|
| 400 kV system maximum, 12:33:17 | Fig 3-7a/b: 432.6 kV | [FR] p.123: 442.5 kV | −9.9 kV | both drawn |
| 400 kV system maximum, 12:33:18 | Fig 3-7a/b: 440.4–441.4 kV | [FR] p.123: 451.4 kV | −10 to −11 kV | both drawn |
| 400 kV maximum, 12:33:16.680 | Fig 3-7a/b: 430.8–431.9 kV | [FR] p.126: "exceeded 440 kV"; p.~125 Cáceres TS3 PMU 440.0 kV | −8 to −9 kV | both drawn |
| 400 kV maximum before 12:33:16 | Fig 3-7a: 421.8 → 427.8 kV | [FR] p.126: below 435 kV | consistent | — |
| Spain–France net exchange, import peak | Fig 4-91 measured: −3,776 MW at 12:33:19.55 (legend swapped, see below) | [CA] p.105: −3,807 MW net at 19.620 (AC 4,609 − HVDC 802) | +31 MW | consistent |
| Spain–France exchange, export peak | Fig 4-91 measured: 5,643 MW at 20.52 (legend swapped, see below) | [CA] p.105: 5,587 MW at 20.520 | +56 MW | consistent |
| Frequency 48.6 / 48.4 Hz crossing | Figs 1-10 / 4-89: 80.87 / 81.63–81.66 s | [FR] p.200 LFDD steps: 81.00 / 81.38 s | −0.13 / +0.25 s | both drawn (step times are relay activations) |
| Carmona 400 kV at the same instant | Fig 3-5 vs Fig 1-10 | — | 4–5 kV (stage 0 §3) | both drawn |

**Correction 2026-12-27: the legend of Fig 4-91 (p.300) swaps "Simulation" and "PMUs".** Figs 4-93, 4-95, 4-97, 4-114 and 4-116 name the same two curves the
other way round, and [CA] p.105 gives the measured peaks (−3,807 and 5,587 MW), which are those of the curve called "Simulation". The columns of
`data/targets_fig4-91.csv` are exchanged accordingly. Figs 4-89 (frequency) and 4-90 (voltage) are named correctly.

Possible reasons (not stated by the report): Fig 3-7 may use a subset of buses or a slower sampling than the PMU
values quoted in the text. For gates, the text values are used where they exist ([FR] is the reference; the figures are
supporting).

## 15. Values used by twin design v7 / v7e (2026-11-30, agent: claude-main; RUNLOG S31 §57–58)

- **Load Q exponent 6.0** on the Iberian loads: [FR] Table 4-23 / 4-25 (p.292–293), industrial class β = 6.0; the
  1/3 mix gives 4.1. [fit] within the report's range (best of the S31 §56 grid; South-Spain unit absorption closer to
  [FR] Fig 4-2).
- **Late Table 3-1 generation losses, Spain** ([FR] Table 3-1 p.120–123): 12a 12:33:20.020 PV 313, .040 PV+thermo-solar
  50.3, .100 wind 48.9, .100 CCGT 165; 12b .175 PV 75.8, .200 PV 305, .235 PV 139.5, .300 PV+TS 35, .420 PV 131,
  .476 PV 212.4; 19 .650 PV 167.7; 21 .740 PV 89, 21.080 PV 170.67, 21.254 PV 129; 32 21.440 PV 26, 21.503 PV 140
  (sum 2,197.27 MW, the CCGT included). Placed pro rata on the six southern zone aggregates [inf: locations not
  given].
- **Tie stability limit:** [FR] p.132–133: the AC import peak (4,609 MW at 12:33:19.620) marks the 90° stability
  angle. The twin's static import limit at X_IW 14 Ω is about 4.9 GW (S31 §40); a weaker tie (15 / 16 Ω, study) moves
  the 90° point earlier but lowers the import peak (4,513 / 4,385 MW). Kept at 14 Ω.
- **Relay measuring points** [inf]: Segovia (5a1) measured at MAD (the 400 kV Segovia substation lies on the
  Segovia–Galapagar corridor, 60 km from the MAD hub, §8); Cuenca (6b, Olmedilla) at SCE (inland, between the VAL coast
  and the centre); Cádiz (6a7, 220 kV reading 248.2 kV) offset 26.6 kV at 400 kV instead of 37.3 kV: the 220 kV level
  rose more than 400 kV in the minute (Portugal +5.5 % vs +3 %, [FR] p.137); a ratio 1.4 is used (between 1 and
  Portugal's 1.83) [fit].

## 16. Load behaviour, event tally and Segovia refit (2026-12-09, agent: claude-mac; RUNLOG S33 §30-35)

- **Load voltage dependency** ([FR] §4.3.3.3, p.291-295) — **exact**: exponential model P = P0 (V/V0)^alpha,
  Q = Q0 (V/V0)^beta; Table 4-23 typical exponents (residential summer 1.2 / 2.9, winter 1.5 / 3.2; commercial summer
  0.99 / 3.5, winter 1.3 / 3.1; industrial 0.18 / 6.0); load model #2 = 1/3 residential, commercial, industrial (summer)
  -> alpha 0.79, beta 4.13 (the model's 0.8 / 4.1 at the time; **correction 2026-12-23, S36 sec 10: the current builds use P ~ V^0.8 and Q ~ V^6.0** (Main.f: R scaled by VF^1.2, L by VF^-4; SOURCES sec 15, beta 6.0 [fit])). Fitted by the report on DSO / REE measurements 09:00-12:33
  (Zaragoza, Barcelona, Sevilla, Madrid; Fig 4-85 to 4-88), i.e. slow changes near 1 pu.
- **Fig 3-7 definition** ([FR] p.129, footnote 27) — **exact**: "Net load increase and accumulated generation loss is based
  on the events reported in Table 3-1"; event 1 (317 MW) shown as one step at 12:32:00. Checked by tally (`fig37_tally.py`,
  rows from Table 3-1 p.~115-123 in `iberia_eq/pscad/logs_s33/fr_table3-1_rows.txt`): generation rows + event 1 reproduce
  the digitised curve; pump rows are not counted.
- **Pump disconnection** ([FR] Table 3-9 Spain, Table 3-11 Portugal) — used as already in build_v2 (49.5 / 49.3 Hz Spain;
  49.8-49.3 Hz Portugal, one unit per step).
- **[EXT-9]** WECC Load Modeling Task Force, *WECC Composite Load Model (CMLD) Specification* (final),
  https://www.wecc.org/sites/default/files/documents/meeting/2024/WECC%20Comp%20Load%20Model%20Specification_final.pdf ,
  fetched 2026-12-09 (text extracted with PDFKit). Used for **structure only**: substation transformer + feeder; motors
  A (constant-torque compressors, cannot restart soon after stalling), B (can restart), C, single-phase motor D (run /
  stall states via Vstall / Tstall, restart of a fraction Frst above Vrst for Trst; stalled P, Q ~ V^2), power-electronic
  load with Vd1 (starts to drop) / Vd2 (all dropped) / frcel (fraction that recovers, latched on the minimum voltage
  Vmin), static ZIP remainder; under-voltage relays Vtr1 / Ttr1, contactor Vc1off / Vc2off. **No default values taken**
  (not in the extracted text): cite them before use.
- **[EXT-10]** EPRI, *Technical reference on the composite load model* (3002019209),
  https://restservice.epri.com/publicdownload/000000003002019209/0/Product — listed by search, not read.
- **[EXT-11]** NERC Load Modeling Task Force, *Technical Reference Document: Dynamic Load Modeling* (Dec 2016),
  https://nerc.com/comm/PC/LoadModelingTaskForceDL/Dynamic%20Load%20Modeling%20Tech%20Ref%202016-11-14%20-%20FINAL.PDF —
  link returned HTTP 404 on 2026-12-09; not read.
- **[EXT-12]** Power-electronic load response to voltage dips, measurements at 0.5 pu (TU Dortmund),
  https://ar5iv.arxiv.org/html/2207.03965 — search summary only: many PE loads disconnect at low voltage. Not read in full.
- **[EXT-13]** Evidence-graded review of data-centre load models, https://arxiv.org/pdf/2611.27169 — search summary only:
  IT-equipment drop-out thresholds ~0.5-0.7 pu depending on sag duration. Not read in full.
- **[EXT-14]** PES GM 2026 paper PESGM2026-000684, https://index.mirasmart.com/PESGM2026/PDFfiles/PESGM2026-000684.pdf —
  search summary only: shallow-sag band 0.5-0.8 pu with consumption ~ proportional to V; below 0.5 pu UPS or trip.
- Used in the model (patch_loadlv.py, RUNLOG S33 §33): the low-voltage segment values vb 0.5 / 0.7, aL 0 / 1 / 2 and the
  0.3 pu constant-impedance floor are **[inf] test values** bracketing the behaviours above, not fitted or cited values.
- **Segovia (R5) refit** [fit, MODEL]: Vt1 1.0531 pu, Tt1 0.111 s, chosen on the v26c4c record so the trip stays at
  r 77.902 (offline; PSCAD c4 77.904) with no trip before r 76 (pre-76 peak 1.0496) and the threshold crossing where the
  filtered voltage rises fastest (52 mpu/s). The report gives the trip time (Table 3-3 5a1 12:33:17.94, [FR] p.144), not the
  setting.

## 17. Continental-Europe equivalent, calibrated (2026-12-09, agent: claude-main; RUNLOG S34 sec 5-6)

| Value | Used | Source | Status |
|---|---|---|---|
| CE frequency response to the Iberian import | target: Bassecourt (CH) f_CE, -59 mHz by r 80.0 for +3.3 GW | [FR] p.16 Fig 1-10 (Bassecourt), Fig 4-91 (exchange, PMU) | measured, digitised |
| CE inertia CEW / CEE | H 4 / 30 s on 50 GVA (KE 200 / 1,500 GWs) | fitted to the row above (fullnet_swing, RMS 3.3 mHz); was H 5.84 / 4.2 (twin fit to the mode only, S31 sec 10) | [fit] |
| CEW-CEE reactance X_EW | 15 ohm (was 65) | fitted together with the inertia so that the twin's Iberia-CE mode stays at 0.200 Hz | [fit] |
| Inter-area mode with Iberia | ~0.2 Hz (12:19-12:22) | [FR] p.11; sec 12.6 | measured (report text) |
| CE primary response (FCR) | 15 GW/Hz total = 3,000 MW at 200 mHz, shared by KE (Kgov 1.76 / 13.24 pu on 50 GVA), Tgov 8 s, GovLim 6 % | Regulation (EU) 2017/1485 (SO GL) Annex V, CE: reference incident 3,000 MW, full FCR at +-200 mHz, full activation <= 30 s | standard value; Tgov [inf] |
| ENTSO-E CE dynamic model v2 | not used (full TYNDP-2027 network, PowerFactory / PSS/E, NDA) | ENTSO-E public report 4 June 2024 (notes/ENTSOE_CE_Dynamic_Model_v2_user_manual.txt): E-C-W 0.28 Hz, W Europe-Turkey 0.1 Hz, N-S 0.37 Hz modes | reference |
**Correction 2026-12-27 (audit): builds since chain v49 use L_CEW 34.9 ohm, v71 and later trials 24 ohm, not 16 ohm (RUNLOG sec 26 / 47).**
Kept: X_IW 16 ohm, the pre-event tie flow P_t 795 MW / Q_t 320 Mvar (v6j_x16). File: iberia_eq/rms/v6j_x16ce_params.json.

### 17.1 CE slow stiffness, refitted (2026-12-14, agent: claude-main; RUNLOG S34c sec 50-51)

| Quantity | Value | Basis | Code |
|---|---|---|---|
| CE pre-event frequency target | ~50.00 Hz before 12:32:00, 49.98 Hz by 12:32:55 | [FR] sec 3.1.2.1.2 (p.~128, Fig 3-8) | [FR] |
| CE-East governor | Kgov 60 pu on 50 GVA (static ~62 GW/Hz with CE-West 1.76), Tgov 8 s, GovLim 0.06 | fitted on the PSCAD pre-event record v35cesxb1 with a reduced swing model (ce_slow_fit.py) to the target above; 38.24 / 30 s (S34 sec 32) left 49.930 Hz at r 54 | [fit] |
| Checks | slip window unchanged (f_CE at r 80.0 49.869 vs 49.878); inter-area mode 0.200 Hz, zeta 5.4 % | fullnet_swing (fns_s34g_cegov.txt); twin_ce_check --gov | [fit] |

Design file: iberia_eq/rms/v6j_x16cef_params.json.

### 17.2 Granada TS1 node (2026-12-14, agent: claude-main / subagent; RUNLOG S34c sec 59)

| Quantity | Value | Basis | Code |
|---|---|---|---|
| TS1-Granada substation | Huéneja 400 kV | Fig 2-4 ([FR] p.37, east zoom): Huéneja one generation infeed 363 MW vs Table 3-3 event 3 355 MW; PV / wind / thermo-solar mix (Marquesado plants) | [inf] |
| Huéneja voltage 12:32:00 | ~403 kV (blurred label) | Fig 2-4 | [read] |
| Granada plant at trip | 355 MW, -165 Mvar | [CA] p.42 | [CA] |
| Chain Archidona - Caparacena - Huéneja - Tabernas - Litoral | flows 300 / 428 / 791 / 917 MW; 409 / 403 / 404 / 406 kV | Fig 2-4 | [read] |
| Physical lines | Caparacena-Huéneja 72.8 km (18.4 ohm, 40 Mvar), Huéneja-Tabernas 58.8 km (14.9 ohm, 33 Mvar) | lines_full_v2.csv, 0.253 ohm/km, 11 nF/km | [EXT-3] |
| Reduced node GRA-TS | X GRA-GRA-TS 29.1 ohm, GRA-TS-SE 39.1 ohm (replaces GRA-SE 54.2), R 0.119 X | reduce_fullnet.py --open --split-sub "neja:GRA-TS" (PTDF fit rms 0.025) | [fit] |
| PSCAD node (patch_grats.py, S34c sec 87) | L19 GRA-SE -> GRA-GRA_TS 29.1 ohm, C 0.801 uF (72.85 km x 11 nF/km, 40 Mvar); new L19T GRA_TS-SE 39.1 ohm, C 0.647 uF kept (33 Mvar); CSH_GRA C -0.801 uF (area charging unchanged); R1_Granada on GRA_TS | rows above; pp_v2 GRATS | [fit] / [EXT-3] |
| Granada relay rise on GRA_TS | dv 13.9 kV over the stage-A GRA_TS voltage (t 6-12 s), Trel 0.15 s, Tt1 0.02 s; predicted trip r 57.10 (report r 57.22, [FR] Table 3-3 event 3), ~2.2 s per kV | granada_dv_fit.py on the v37 chain records (open-loop T-node); on c4t's records the same fit gives 14.85 kV | [fit] |

## 18. Catalan load placement: share of Lleida + Tarragona (2026-12-10, agent: claude-main; RUNLOG S34b sec 38)
- **Value: 23.8 %** of Catalan final electricity consumption in 2024 is in the provinces of Lleida + Tarragona (the CAT-S side:
  Ascó, Vandellòs, Tarragona / Lleida area). 2023: 23.9 %; 2019: 22.5 %.
- **GWh 2024:** Barcelona 25,252.7; Girona 4,231.3; Lleida 2,216.2; Tarragona 6,996.0; total 38,696.2.
  - Tarragona industry 4,047 GWh, 58 % of the province; that is why its share is above its population share.
- **Source:** Generalitat de Catalunya / ICAEN, open dataset "Consum d'energia elèctrica per municipis i sectors de Catalunya"
  (analisi.transparenciacatalunya.cat, id 8idm-becu). Municipal kWh summed by province and year, verified by query on 2026-12-10:
  `resource/8idm-becu.json?$select=any,provincia,sum(consum_kwh)&$group=any,provincia`.
- **Caveat:** metered final consumption. Network losses and customers connected directly to the transmission grid are not in it
  (total below REE's Catalan busbar demand). Used as the distribution of load across the grid connection points.
- **Use:** model key catls / patch_catload.py --f. The 0.25 used since S34 sec 10 ([inf]) is within 1.2 points of the sourced 0.238.
  Keep 0.25 in running chains; use 0.24 in new builds.

## 19. Over-frequency trip of DSO-connected generation (2026-12-16, agent: claude-main / subagent; RUNLOG S34c sec 101)
- **[FR] Table 3-4, p.173** (§3.2.1.4, Portugal): DSO-grid generation that disconnected before 12:33:23, by frequency setting:
  49.5 & 50.5 Hz: PV 167 + wind 71 + other 337 MW; 49.8 & 50.2 Hz: 2 + 109 + 210 MW; time delay **≈ 150 ms (with CB)**.
  The text below the table: connection-point protection is set to F ≤ 47.5 Hz / F ≥ 51.5 Hz, but some plants' internal relays
  are at 49 / 51 Hz "or other more restrictive values".
- **Use:** build_rt.py `--emb-of HZ[:T]` (patch_embof.py): turbine trip of the embedded synchronous units E1-E3 (P0 1520, 760,
  1035, 621, 414, 535; make_stagec 'emb') when the rotor speed exceeds HZ for T s (definite time). Candidate values 50.2 or
  50.5 Hz, T 0.15 s, from this table. Applying the Portuguese DSO settings to the Spanish embedded units (and to "other" =
  non-PV / non-wind DSO generation, which E1-E3 stand for) is [inf]; the 51.5 Hz connection-point setting is the upper
  bound to test as well.

### 20. Santa Llogaia 400 kV and the HVDC power, 12:32:00-12:33:25 ([FR] Fig 3-14, p.136) — added S34c sec 107 (claude-main)
- Digitised by iberia_eq/rms/digitise_fig3_14.py -> data/targets_fig3-14.csv (r = s after 12:32:00; the voltage is clipped below
  ~345 kV, NaN there).
- Santa Llogaia (Catalan HVDC / border node; model bus CAT):
  - 405.8 kV at r 5; 410.4 at r 75-77.5 (text p.136: 410 kV at 12:33:00);
  - 404.8 at r 78.5, 398.7 at r 79.0, 385.8 at r 79.5, below 345 around r 80.0, 361.7 at r 80.5, 356.3 at r 81.0;
  - 444 kV spike at r 81.5.
  - Text p.136: "voltage collapse in Santa Llogaia" before the AC ties tripped (12:33:21).
- HVDC P ~1,000 MW, falling to ~800 MW at r 79.5-80 [read].

- **HVDC Santa Llogaia - Baixas reactive capability and control ([FR] §2.7.1, p.102; Fig 2-96 / 2-97), read 2026-12-18 (RUNLOG S34 sec 158):**
  - each link up to +400 Mvar (generating) / -600 Mvar (absorbing) per terminal; both links together +800 / **-1,200 Mvar per terminal**;
  - capability reduced by the active power transmitted (P has priority; guaranteed operation area Fig 2-96);
  - Q setpoint from a V setpoint on both sides; Spanish side: Vsetpoint entered manually by the control room (Fig 2-97 SCADA, not digitised).
  - Model use: twin key hvqa (absorption limit, Mvar) with a 5 % droop band above hvqv (set-point, default 405 kV [inf]); the droop band is [inf].

- **Capacitor banks with overvoltage protection (RUNLOG S34 sec 171; patch_captrip.py), read 2026-12-18:**
  - [FR] §3.2.2.8, p.190: in Portugal "overvoltage protection applied to shunt capacitors" is enabled (transmission level).
  - ABB, Distribution Automation Handbook §8.10 "Protection of Capacitor Banks": definite- or inverse-time three-phase
    overvoltage protection measuring the bus voltage is typically used.
    https://library.e.abb.com/public/d2a9946312025777c125795f00431d40/DAHandbook_Section_08p10_Protection_of_Capacitor_Banks_757290_ENa.pdf
  - NEMA US G 112-2021, capacitor bank purchasing guidance: banks are commonly set to trip when the overvoltage on the
    remaining units exceeds ~110 %.
    https://www.nema.org/docs/default-source/nema-documents-libraries/nema-us-g-112-2021-capacitor-bank-purchasing-specifications-guidance.pdf
  - e-distribución SRZ001 (HV/MV substations, 2019): substation banks ~10 % of the transformer rating; 2-6 Mvar at 10-15 kV,
    up to 28.8 Mvar at 66 kV.
    https://www.edistribucion.com/content/dam/edistribucion/conexion-a-la-red/normativa/SRZ001_Subestaciones%20AT-MT_v1%20Junio%202019_1.pdf
  - IEC 60871-1:2014 clause 19.1 (long-duration overvoltage withstand) not read; inverse-time settings may be slower
    (minutes at 1.10-1.15 Un) than the model's definite-time trip.
  - Model use [inf]: share of the fitted DSO capacitance Qdso that trips (CT_SH, up to 1.0), threshold CT_V 1.13 pu on the
    zone's filtered 400 kV voltage, delay CT_T 0.2 s; Spanish and Portuguese buses with capacitive Qdso (12 of 14). No
    national installed-bank total was found; whether the banks were connected at 12:33 (midday, high voltage) is unknown.

## 20. Transformer-core saturation on the 400 kV side (2026-12-19, agent: claude-main; RUNLOG S34 sec 194)

- **Installed transmission transformers, Spain** — 94,981 MVA (2023 system data), 97,216 MVA (2024): Redeia, *Informe de
  Sostenibilidad 2024*, https://www.redeia.com/sites/default/files/publication/2025/04/downloadable/Redeia_Informe_de_Sostenibilidad_2024.pdf ;
  99,071 MVA end of 2025: REE, https://www.ree.es/sites/default/files/2026-03/1103_NP_ISE_2025.pdf . Read as web-search extracts, not in
  the PDFs. National totals (islands included). Used: **95 GVA**.
- **Installed transmission transformers, Portugal** — 40,849 MVA (2025) / 40,729 MVA (comparison column, taken as 2024): REN,
  *Qualidade do Servico RNT 2025*, https://www.ren.pt/media/5nvpnsvp/qualidade-do-servico-rnt-2025.pdf (search extract). Used: **40.7 GVA**.
- **Rated primary voltage 400 kV** — REE 600 MVA autotransformers are 400/220/24 kV: BOE-B-2016-58077 (Escatron), BOE-B-2023-5863
  (Moraleja) (search extracts). Used: 400 kV.
- **Knee and air-core reactance** — PSCAD 5.1 master library (master.pslx, three-phase transformer, "Basic hysteresis" branch) defaults:
  Vknee 1.17 pu, air-core reactance 0.2 pu on the transformer rating (**exact**, read in the file). Cross-checks: KTH thesis
  diva2:1106261 (rated 1.7-1.75 T, saturation ~2.03 T: 1.16-1.19 pu; sec 186); ABB REG650 manual (saturation typically 1.9 T, continuous
  operation up to 110 %; search extract); a PSCAD transformer guide (knee 1.15-1.25 pu, air-core ~ 2 x leakage; unclear authority).
- **Saturation acts in load rejection on EHV systems**: Sybille et al., IEEE Trans. PAS-104(3), 1985 (abstract only).
- **Report context**: [FR] p.357: V/Hz protection set at 1.1 pu tripped a hydro unit during restoration (UEL active, voltage rose).
- **[inf]**: spread over the buses pro rata to load P; generator step-up and distribution transformers are not added (their effect is
  partly inside the load Q exponent 6); all transformers energised.

## 21. Published overvoltage relay settings of the tripped plants (2026-12-19, agent: claude-main; RUNLOG S34 sec 202)

[FR] §3.2.1.3, p.150-172 (read in the text extract). Dropout: "for the function to reset once it has picked up, the measured voltage should fall below 0.95 x
pickup threshold", 5 % "common in many devices" (p.157) -> hysteresis **0.05**.

| Event | Plant (model) | Published setting | Delay | Voltage at trip | Status |
|---|---|---|---|---|---|
| 4b, 16.820 | TS2 Badajoz 145 MW (R3) | 435.6 kV (1.089 pu); 2nd 455.4 | 1.5 s; 0.2 s | 439.4 kV; pickup seen at 433.9 | [FR] |
| 5a2, 17.780 | TS1 Sevilla 550 MW (R6) | 436.6 kV (1.09 pu) | 1.0 s | 437.7 / 435.8 kV | [FR] |
| 5a3, 17.940 | TS1 Segovia 94 MW (R5) | 1.1 pu, 132 kV side | 0.5 s | 443.4 kV | [FR] |
| 6a4, 18.410 | TS2 Caceres 41 MW (R8) | 440 kV; 2nd 460 | 1.5 s; 0.6 s | 443.7 kV | [FR] |
| 6a8, 18.846 | TS1 Malaga 154 MW (R10) | 439.56 kV (1.0989 pu) | 1.0 s | 448.6 kV | [FR] |
| 6b, 18.951 | TS1 Cuenca 530 MW (R11) | 1.11 pu; 1.088 pu / 60 min | 1.2 s | 446.6 kV | [FR] |
| 4a, 5b1, 6a3, 6a6/6a7 | Badajoz TS1 (R2, R4), TS3 (R7), Cadiz (R9) | not delivered to the panel | - | 5b1 443, Cadiz 248.2 (220 kV) | model values [fit] |

Model use: Sevilla, Caceres, Malaga as published. Segovia and Cuenca: published delay, threshold shifted by the local offset of the reduced network (the plant
sits on the CYL / VAL hub): -21 and -7.5 kV [fit]. Measuring lag 0.04 s [inf].
**Update 2026-12-23 (claude-main, RUNLOG S36 sec 10): the best-run build v67Y6k3e does NOT use the published values for three plants.**
It uses re-timed settings (S35 approach B, relay_refit_one, fitted to the report trip times): Badajoz 4b Vt1 1.0948 / Tt1 0.2 s
(published 1.089 / 1.5 s), Malaga 1.0916 / 0.95 s (published 1.0989 / 1.0 s), Segovia 1.0366 / 1.42 s (published delay 0.5 s).
Offline on the best path (`relay_fit_delay.py ... EVAL=`), the published settings trip 4b at r 78.0 (report 76.82), Malaga at
r 79.06 (78.846) and Segovia at r 77.02 (77.94). The re-timed values are [fit]. They compensate model voltage-path errors near
these plants.

## 22. Morocco tie: reactive flow and trip sequence (2026-12-20, RUNLOG S34 sec 222)
- [FR] Fig 2-94 (p.100), Spain to Morocco, labels at 12:30: Puerto de la Cruz - Tarifa 1 -249 Mvar, Tarifa 2 -115 Mvar (Spain receives ~364 Mvar).
- [FR] p.180-181: 16a Beni Harchane opens 12:33:20.229 (underfrequency), Spanish end 161 ms later by transfer trip; 16b Melloussa 12:33:20.473, Spanish end 91 ms later. No loss of synchronism with Morocco.
- Strait cable charging 230 nF/km x 30 km x 2 = 13.8 uF is [inf] (pp_v2.py), not from the report.

## 23. Static overvoltage margin, Rouco, Lobato and Echavarren (2026-12-23, agent: claude-main; RUNLOG S36 sec 6)

- Source: L. Rouco, E. Lobato, F. Echavarren, summary report IIT-25-412I, Oct 2025, http://hdl.handle.net/11531/118352, sec 6
  (pp. 23-29). Commissioned by Endesa and Iberdrola. Supplementary to [FR] (AGENTS.md sec 1). Used for **validation only**.
- PSS/E load flow at 12:30. All RES in Andalusia and Extremadura reduced uniformly at constant power factor. No relays.
- MW of generation lost until 1.2 pu: Carmona 400 kV 1268; all 400 kV nodes 1213-1625; 220 kV nodes 1019-1286 (p. 27).
  The slope steepens after about 1000 MW (p. 25). With RES in voltage control the voltage hardly changes.
- Not given: the slack or the pick-up of the lost MW, and the machine reactive limits.
- Model use: `iberia_eq/rouco_margin.py`. The absorption limits Qmin = -0.3 / -0.5 Sn are [inf] typical synchronous-machine capability.
  No unit capability data are public ([FR] p. 211-212: the panel got data for two southern plants only, no numbers).

## 24. Grid-forming requirements used for the P11 plant (2026-12-25, agent: claude-paper; mitigation/gfm/GFM_DESIGN.md)
- ENTSO-E, *Grid forming capability of power park modules*, final, 3 Oct 2025 (TG_GFC_Version_2.pdf, public). Pp. 20-21, Tables 2-3: effective impedance at
  most 0.27 pu (low-voltage), 0.35 pu (medium-voltage), 0.45 pu (high-voltage unit terminals), 0.50 pu (plant, high and extra-high voltage). Pp. 23-24: 90 % of the
  current change within 10 ms (positive-sequence reactive current 30 ms), phase jump at least 50 % of the expected active current within 10 ms, settling 60 ms,
  damping at least 5 %; no active power above the operating point required without storage. Pp. 30-31: total current scaled in proportion, no active or reactive
  priority, up to 40 ms of clipping. Non-binding guidance.
- NERC, *Grid Forming Functional Specifications for BPS-Connected Battery Energy Storage Systems*, Sept 2023, pp. 4-8: loss of the last synchronous machine as
  the test of grid forming.

## 25. Voltage control settings in the grid codes (2026-12-27, agent: claude-paper; for a grid-code version of P1)
- [FR] p. 97 (Portugal, plants above 100 MW in the south): REN computes the reference with a 2 % slope and no deadband; maximum reactive power is due once the voltage is
  2 % away from the set-point. This defines the slope on the maximum reactive power. [FR] gives no slope or response time for Spanish RES.
- The values below are from the regulations, not from [FR]. [FR] p. 456 recommends voltage control mode "in line with" the RfG and gives no settings; p. 208: the Spanish RES plants ran at fixed power factor.
- **RfG**, Commission Regulation (EU) 2016/631, Art. 21(3)(d), voltage control mode: set-point 0.95-1.05 pu in steps of at most 0.01 pu; slope 2-7 % in steps
  of at most 0.5 %; deadband 0 to +-5 %; 90 % of the reactive change within t1 = 1-5 s, settled within t2 = 5-60 s (tolerance 5 % of maximum reactive power).
  Read in the UK-retained version, https://www.legislation.gov.uk/eur/2016/631/article/21; EUR-Lex gave no text. Check the EU text before citing.
- **Spanish default**, Orden TED/749/2020 (BOE-A-2020-8965), Annex I sec. 2.3.3 (PDF p. 23), types B, C and D unless the operator says otherwise: slope 2 %, no
  deadband (insensitivity up to +-0.2 % of nominal voltage accepted), t1 = 1 s, t2 = 5 s. Read in the official PDF. In force on 28 April 2025.
  Later changes (checked 2026-12-27): Orden TED/1315/2022 (BOE-A-2022-23752, final disposition 3) corrects errors, and Orden TED/82/2026 (BOE-A-2026-3213, in force
  12 May 2026) changes Annex I sec. 3.1.1-3.1.3 and 3.3.1 (voltage dips and recovery after faults). Neither changes sec. 2.3.2 or 2.3.3, so the values here are current.
- **Reactive range**, same order, Annex I sec. 2.3.2.1, Figs 10 and 11 (BOE pp. 62427-62428, PDF pp. 22-23), type D, and types B/C from 15 MW: +-0.30 Q/Pmax at the
  connection point, for P from 0.2 Pmax to Pmax. Fig 10: full absorption at 1.05 pu, and up to 1.0875 pu (300-400 kV) with up to 1 min response. Outside 0.95-1.05 pu,
  active power has priority over reactive power.
  Cite Orden TED/749/2020 as the source (owner, 2026-12-27): the 2026 order only amends other sections and contains none of the numbers (its text has no slope, t1 or Q/Pmax).
- **P.O. 7.4, version of 30 June 2026** (CNMC, BOE-A-2026-15127, 10 July 2026; read in the official PDF). Not in force on 28 April 2025.
  - Sec. 6.2.1 and 10.3, annex 2 (BOE pp. 96668-96669, 96686), voltage set-point mode: Q = (dU - dB)/Ubase * K * Qmax with K = 30, deadband dB = 0 kV, Qmax = 30 % Pmax.
    K = 30 is a slope of 1/30 = 3.3 %. The formula is the one used to check compliance.
  - Response to a change of the measured voltage: as the rule that applies to each plant (for plants under TED/749/2020: 1 s and 5 s); where no rule applies, 90 % within
    20 s and settled within 1 min; overshoot below 120 %. Response to a new set-point: 2 min and 5 min (changes below 50 Mvar).
  - Sec. 6.1.1: renewable plants stay by default in power factor control; a fixed voltage or reactive set-point is an option from 1 MW, and can be required of plants under
    TED/749/2020. Real-time set-points from 5 MW, on request (sec. 6.2).
- **Model.** First P1 runs: Kqv = 2.67 pu current per pu voltage, matched to the measured slope of the grid-forming plant, not a grid code value. With full reactive
  power = 0.30 pu of Sbase (order: 0.30 Pmax; using Sbase in MVA for Pmax in MW is [inf]; 0.27 pu if Pmax = 0.9 Sbase) this is a slope of 0.30/2.67 = 11 %; the only delays are the 8 ms voltage filter and the current loop. A 2 % slope is Kqv = 15 and a 5 %
  slope Kqv = 6 on the same base; 90 % in 1 s with a first-order lag is a time constant of 0.43 s.
  P.O. 7.4 for plants without a rule of their own: K = 30 is Kqv = 0.30 x 30 = 9, and 90 % in 20 s is a time constant of 8.7 s.

## 28. Synchronous condensers after the event: sizes and status (2026-12-27, agent: claude-paper; sites and zones are in sec. 27a on the executor's branch)
- MITECO, *Actuaciones especificas para aumentar la resiliencia de la red electrica*, V1 (second modification of the grid plan 2021-2026, July 2025): eight condensers on the
  mainland, 250 Mvar and 6 s each: Cabra, Brovales, Litoral, Rocamora, Belinchon, Almaraz, Grado, Beariz. Same number and size as the variant of [FR] p. 310.
- Construction permits read in the official PDFs: Cabra (resolution of 2 Sept 2026, BOE-A-2026-19315) and Brovales (23 Sept 2026, BOE-A-2026-21857), each 250 MVA and 6 s. Cabra: the
  operating permit is due within 24 months of notification. Belinchon: 250 MVA, 6 s, permits of 1 June 2026, 12 months (press, eldigitaldecuenca.com, 26 Nov 2026).
- No source found shows any of the eight in operation by 27 Dec 2026. Permits of the other five not read.
- MITECO, third modification of the grid plan (press document, 2026; BOE-A-2026-16735): four e-STATCOMs of 150 Mvar each (Carmona, Mudarra, Manzanares,
  Valdecaballeros; 600 Mvar in total), 8 magnetically controlled reactors (MCSR) of 250 Mvar each (2,000 Mvar), 20 new reactors and 4 renewed ones (100-150 Mvar).
- Morocco tie, opening in two steps ([FR] p.180-181, sec 3.2.2.2-3.2.2.3): Beni Harchane end 12:33:20.229, Spanish end 161 ms later; Melloussa end 12:33:20.473, Spanish end 91 ms later; both by Moroccan under-frequency protection.
  Frequency 49.314 Hz at the second opening ([CA] p.56). Thresholds 49.5 / 49.35 Hz with 50 ms used in `swing_free.py` are [inf] from these times.
- Reactive flow Spain to Morocco at Puerto de la Cruz, 12:30: -249 and -115 Mvar, i.e. 364 Mvar into Spain, cable charging included ([FR] Fig 2-94, p.100, read from the labels).

## 29. Net load increase and voltages in the slip (2026-12-27, agent: claude-paper)
- **Rooftop PV below 1 MW:** [FR] Fig 4-80 (p. 289), digitised from the PDF vectors: estimated disconnected LV generation 231 MW at 12:33:00 and about 515 MW at 12:33:12 (end of the curve). The base is 3,340 MW, 69 % of all PV below 1 MW (p. 288), so the
  report calls it a possible underestimate. In the last 10 s window 4.3 % of the inverters tripped. The curve stops before the cascade.
- [FR] p. 133: by 12:33:20.56 at least 5,750 MW of generation lost in Spain; the real imbalance may be greater, and disconnected rooftop PV is named as a possible part. The 1,600-2,200 MW over r 77.5-79 used offline is [inf], fitted to the import.
- **Voltages at the first slip** ([FR] Figs 3-4, 3-6, 3-14, 3-18; pp. 125, 128, 136, 139; read from the plots): most inland Spanish 400 kV buses 415-450 kV; only the north-east below 400; Baixas and Saucats below 350 kV.
- **Load P exponent 1.2:** residential summer load, [FR] Table 4-23 (p. 292), P 1.2 / Q 2.9. PSCAD now has 0.8 (model #2). The offline runs change P only.

## 30. Reactance per km of Spanish 400 kV lines (2026-12-28, agent: claude-paper)
| Quantity | Value | Source |
|---|---|---|
| Positive-sequence impedance of a 400 kV double-circuit line, twin (duplex) Cardinal, per circuit, transposed | Z1 = 0.0346 + j0.3208 ohm/km | Student design project, Escuela Técnica Superior de Ingeniería, Universidad de Sevilla, project 4273, Vol. 11, Appendix 10 "Línea doble de 400 kV", p. 2 (https://biblus.us.es/bibing/proyectos/use/abreproy/4273/fichero/Vol11%252Fd_Ap02_2.pdf). A worked calculation, not a Red Eléctrica figure |
| Bundle of a new Red Eléctrica 400 kV substation, overhead conductors | duplex aluminium-steel (Lapwing) | Red Eléctrica, "Nueva subestación Els Aubals 400 kV", October 2025, pp. 16-17, 52 (busbar conductors; no line constants in the document) |
| Physical lower limit of X at C = 11 nF/km (wave speed at most c) | 0.318 ohm/km | X >= w / (c^2 C) |
**Consequence:** the built value (0.253 ohm/km with 11 nF/km, [EXT-3]) gives a wave speed of 336,000 km/s and is not possible for an overhead line. Factor used from v94: 1.26 (0.319 ohm/km), C unchanged.

## 31. Morocco link just before it opened (2026-12-28, agent claude-paper, RUNLOG S36 sec 81)
- [FR] Fig 3-51 (p. 180), Beni Harchane bay at Puerto de la Cruz, read from the plot: current about 300 A peak at r 79.9, falling to about 230 A at r 80.2 (some 160-210 A rms); voltage about 360 kV peak phase to earth; after the Moroccan end opened at r 80.229 about 650 A peak (cable charging) until the Spanish end opened 161 ms later.
- [FR] p. 181: Melloussa circuit opened at r 80.473 ([CA] p. 55-56: 49.314 Hz, Morocco supplying 314 MW).

## 32. Morocco: swing mode and inertia (2026-12-29, agent claude-paper, RUNLOG sec 152)
- [FR] text at Fig 4-30: inter-area mode around 0.2 Hz (East-Centre-West) and another around 0.5 Hz between Morocco and the Iberian Peninsula.
- Moroccan unit H 4.0 s on 5,556 MVA (22 GWs): [fit], no source.
- Morocco, Algeria and Tunisia synchronous with Continental Europe through the Gibraltar AC link: https://EN.wikipedia.com/wiki/Synchronous_grid_of_Continental_Europe (secondary, search summary only). A FES publication, https://collections.fes.de/publikationen/download/pdf/460480, describes a Maghreb zone linked through Morocco-Spain (search summary only). Link state on 28 April 2025 not found: any inertia above 22 GWs is [inf].

## 33. PV below 1 MW: size and overvoltage trip settings (2026-12-30, agent: claude-paper, RUNLOG sec 178)
- [FR] sec 4.3.3.2.1 (pp. 281-282): installed PV below 1 MW in Spain about 6,478 MW, of which about 4,860 MW on low voltage; output on 28 April from 10:00 about 4,447 MW (69 %), low-voltage part 3,340 MW.
- [FR] p. 281: standard overvoltage trips of these inverters: U> 253 V after 1.5 s; U>> 264 V after 0.2 s; reconnection after about 240 s.
- [FR] sec 3 (text at Fig 3-11): by 12:33:20.560 at least 5,750 MW of generation lost in Spain; exact times of most losses could not be determined, and rooftop PV may have tripped as well.
