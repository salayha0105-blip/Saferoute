"""
Our hand-traced pilot map (used ONLY by tools/build_road_shapes.py).

We first drew the 31 junctions and 43 street segments by hand on
pilot-map-segments.png. These are their pixel positions on that picture.
build_road_shapes.py snaps them onto the real OpenStreetMap streets and
saves data/road_shapes.json, which is what the app actually uses.
"""

# ---------------------------------------------------------------------------
# Junctions (nodes): name -> (pixel x, pixel y) on our map
# ---------------------------------------------------------------------------
JUNCTIONS = {
    "Main Blvd / North curve": (55, 640),
    "Main Blvd / L8": (48, 1035),
    "Hafeez Centre": (45, 1180),
    "Main Blvd / L9": (45, 1280),
    "Main Blvd / Noor Jahan": (40, 1640),
    "Sir Syed / North curve": (215, 600),
    "Sir Syed / first side road": (212, 790),
    "Sir Syed / L8": (208, 1035),
    "Sir Syed / Hafeez road": (210, 1180),
    "Sir Syed / L9": (207, 1290),
    "Sir Syed south end": (205, 1420),
    "Crumble (MM Alam)": (420, 560),
    "Junaid Jamshed (MM Alam)": (500, 680),
    "MM Alam middle": (600, 860),
    "Tehzeeb Bakers (MM Alam)": (690, 1110),
    "MM Alam / Tariq Road": (740, 1340),
    "MM Alam roundabout": (810, 1580),
    "Tipu Road north": (760, 560),
    "Tipu Road middle": (860, 800),
    "Tipu Road south": (900, 1030),
    "Dopatta Gali top": (345, 880),
    "Dopatta Gali / L11": (330, 1080),
    "Dopatta Gali / Hafeez road": (325, 1180),
    "Dopatta Gali / L10": (330, 1270),
    "Parking loop": (335, 1420),
    "Hafeez road bend": (520, 1170),
    "Lane junction (L10/L12)": (545, 1290),
    "Tariq Road bend": (545, 1415),
    "Noor Jahan first junction": (205, 1640),
    "Dopatta Gali / Noor Jahan": (460, 1640),
    "Noor Jahan / L14": (590, 1640),
}

# ---------------------------------------------------------------------------
# Street segments (edges): (segment_id, from junction, to junction, bend points)
# A segment that passes through a junction is split into two edges with the
# same segment_id (e.g. MB1), so both halves share one risk value.
# ---------------------------------------------------------------------------
SEGMENTS = [
    ("MB1", "Main Blvd / North curve", "Main Blvd / L8", []),
    ("MB1", "Main Blvd / L8", "Hafeez Centre", []),
    ("MB2", "Hafeez Centre", "Main Blvd / L9", []),
    ("MB2", "Main Blvd / L9", "Main Blvd / Noor Jahan", []),
    ("SS1", "Sir Syed / North curve", "Sir Syed / first side road", []),
    ("SS2", "Sir Syed / first side road", "Sir Syed / L8", []),
    ("SS2", "Sir Syed / L8", "Sir Syed / Hafeez road", []),
    ("SS3", "Sir Syed / Hafeez road", "Sir Syed / L9", []),
    ("SS3", "Sir Syed / L9", "Sir Syed south end", []),
    ("CR1", "Main Blvd / North curve", "Sir Syed / North curve", []),
    ("CR2", "Sir Syed / North curve", "Crumble (MM Alam)", [(320, 580)]),
    ("CR3", "Junaid Jamshed (MM Alam)", "Tipu Road north", [(630, 630)]),
    ("MM1", "Crumble (MM Alam)", "Junaid Jamshed (MM Alam)", []),
    ("MM2", "Junaid Jamshed (MM Alam)", "MM Alam middle", []),
    ("MM2", "MM Alam middle", "Tehzeeb Bakers (MM Alam)", []),
    ("MM3", "Tehzeeb Bakers (MM Alam)", "MM Alam / Tariq Road", []),
    ("MM4", "MM Alam / Tariq Road", "MM Alam roundabout", []),
    ("TP1", "Tipu Road north", "Tipu Road middle", []),
    ("TP2", "Tipu Road middle", "Tipu Road south", []),
    ("HT1", "Hafeez Centre", "Sir Syed / Hafeez road", []),
    ("HT2", "Sir Syed / Hafeez road", "Dopatta Gali / Hafeez road", []),
    ("HT3", "Dopatta Gali / Hafeez road", "Hafeez road bend", []),
    ("HT4", "Hafeez road bend", "Tehzeeb Bakers (MM Alam)", []),
    ("HT5", "Tehzeeb Bakers (MM Alam)", "Tipu Road south", [(800, 1060)]),
    ("DG1", "Dopatta Gali top", "Dopatta Gali / L11", []),
    ("DG2", "Dopatta Gali / L11", "Dopatta Gali / Hafeez road", []),
    ("DG3", "Dopatta Gali / Hafeez road", "Dopatta Gali / L10", []),
    ("DG3", "Dopatta Gali / L10", "Parking loop", []),
    ("DG4", "Parking loop", "Dopatta Gali / Noor Jahan", [(440, 1470)]),
    ("TQ1", "Parking loop", "Tariq Road bend", [(440, 1440)]),
    ("TQ2", "Tariq Road bend", "MM Alam / Tariq Road", []),
    ("NJ1", "Main Blvd / Noor Jahan", "Noor Jahan first junction", []),
    ("NJ2", "Noor Jahan first junction", "Dopatta Gali / Noor Jahan", []),
    ("NJ3", "Dopatta Gali / Noor Jahan", "Noor Jahan / L14", []),
    ("NJ3", "Noor Jahan / L14", "MM Alam roundabout", []),
    # residential lanes (approximate shapes)
    ("L1", "Sir Syed / first side road", "Dopatta Gali top", [(300, 790)]),
    ("L2", "Dopatta Gali top", "MM Alam middle", [(490, 830)]),
    ("L3", "Sir Syed / North curve", "Junaid Jamshed (MM Alam)", [(300, 665), (420, 700)]),
    ("L4", "Dopatta Gali top", "Junaid Jamshed (MM Alam)", [(425, 758)]),
    ("L5", "Junaid Jamshed (MM Alam)", "Tipu Road middle", [(670, 760)]),
    ("L6", "MM Alam middle", "Tipu Road middle", [(758, 840)]),
    ("L7", "MM Alam middle", "Tipu Road south", [(735, 980)]),
    ("L8", "Main Blvd / L8", "Sir Syed / L8", []),
    ("L9", "Main Blvd / L9", "Sir Syed / L9", []),
    ("L10", "Dopatta Gali / L10", "Lane junction (L10/L12)", [(380, 1270)]),
    ("L11", "Dopatta Gali / L11", "Tehzeeb Bakers (MM Alam)", [(400, 1087), (520, 1090)]),
    ("L12", "Lane junction (L10/L12)", "Tariq Road bend", []),
    ("L13", "Sir Syed south end", "Parking loop", [(330, 1437)]),
    ("L14", "Tariq Road bend", "Noor Jahan / L14", [(585, 1552)]),
    ("L15", "Tipu Road south", "MM Alam roundabout", [(900, 1200), (860, 1430)]),
]
