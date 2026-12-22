"""Top-level (Main page) single-line layout of the v2 Iberian equivalent: busbar positions on a geographic grid (readable-SLD
tool, S35 sec 19). Units: PSCAD grid cells (18 px). x east, y south. Each entry: bus -> (x, y, length, zone module)."""
BUS = {   # x, y, busbar length, zone subsystem that hangs on it
    "FR":   (150, 4, 10, "France"),      "N":    (96, 14, 14, "Zone N"),        "NW":   (40, 14, 14, "Zone NW"),
    "CAT":  (150, 22, 12, "Zone CAT"),   "CAT_S": (150, 38, 12, "Zone CAT"),    "ARA":  (124, 30, 12, "Zone ARA"),
    "PS_ARA": (124, 44, 8, "Zone ARA"),  "CYL":  (70, 30, 14, "Zone CYL"),       "PS_CYL": (70, 44, 8, "Zone CYL"),
    "PT_N": (20, 38, 14, "Zone PT-N"),   "PS_PT": (20, 52, 10, "Zone PT-N"),     "MAD":  (96, 48, 14, "Zone MAD"),
    "CAC":  (52, 58, 14, "Zone CAC"),    "VAL":  (130, 60, 14, "Zone VAL"),      "PT_S": (20, 72, 14, "Zone PT-S"),
    "BAD":  (46, 76, 14, "Zone BAD"),    "BAD_TS": (46, 86, 8, "Zone BAD"),      "BAD_TS2": (60, 86, 6, "Zone BAD"),
    "BAD_TS3": (34, 86, 6, "Zone BAD"),  "SCE":  (84, 74, 14, "Zone SCE"),       "SE":   (128, 84, 14, "Zone SE"),
    "WAN":  (56, 98, 14, "Zone WAN"),    "WAN_TS": (42, 108, 8, "Zone WAN"),     "GRA":  (96, 96, 14, "Zone GRA"),
    "GRA_TS": (110, 106, 8, "Zone GRA"), "MA_B": (66, 114, 6, "Morocco tie"),    "MA":   (66, 126, 8, "Morocco"),
    "Morocco_term": (82, 126, 6, "Morocco"),
}
