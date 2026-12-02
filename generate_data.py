import json
import math

import numpy as np
import pandas as pd

SEED = 42
rng = np.random.default_rng(SEED)

NIGHTS = 10
WEEKEND_NIGHTS = {5, 6, 9}
SLOTS = ["6pm", "9pm", "11pm"]
RATERS = 5
RATER_NOISE = 0.6

AUDIT_SHEET = "audit-sheet.csv"
OUTPUT_FILE = "safe_route_synthetic.csv"


ROAD_CODE_TO_TYPE = {
    "MB": "main_road",
    "TP": "main_road",
    "MM": "commercial",
    "DG": "commercial",
    "HT": "commercial",
    "SS": "secondary",
    "NJ": "secondary",
    "TQ": "secondary",
    "CR": "secondary",
}

def get_street_type(segment_id):
    if segment_id.startswith("L"):
        return "lane"
    code = segment_id[:2]
    return ROAD_CODE_TO_TYPE[code]


YES_CHANCE = {
    "footpath_yn":         (0.90, 0.80,      0.60,      0.20),
    "safe_city_camera_yn": (0.90, 0.70,      0.40,      0.10),
    "police_yn":           (0.40, 0.20,      0.10,      0.02),
    "guards_yn":           (0.50, 0.80,      0.40,      0.50),
    "dead_frontage_yn":    (0.10, 0.05,      0.30,      0.50),
    "isolated_spot_yn":    (0.05, 0.05,      0.20,      0.40),
    "ride_stand_yn":       (0.60, 0.50,      0.20,      0.05),
}
TYPE_ORDER = ["main_road", "commercial", "secondary", "lane"]

CCTV_RANGE = {
    "main_road": (2, 6),
    "commercial": (4, 10),
    "secondary": (1, 4),
    "lane": (0, 3),
}

def make_fixed_features(street_type):
    column = TYPE_ORDER.index(street_type)
    features = {}
    for name, chances in YES_CHANCE.items():
        chance = chances[column]
        features[name] = int(rng.random() < chance)
    low, high = CCTV_RANGE[street_type]
    features["private_cctv_count"] = int(rng.integers(low, high + 1))
    return features


AVG_LIGHTING = {"main_road": 2.0, "commercial": 2.0, "secondary": 1.5, "lane": 1.0}

AVG_SHOPS_OPEN = {
    "main_road":     (8,    6,    3),
    "commercial":    (15,   14,   8),
    "secondary":     (4,    2,    1),
    "lane":          (0.5,  0.2,  0.05),
}

def make_changing_features(street_type, slot, is_weekend):
    s = SLOTS.index(slot)

    boost = 1.2 if (is_weekend and street_type == "commercial") else 1.0

    lighting = AVG_LIGHTING[street_type] + rng.normal(0, 0.4)
    lighting = int(np.clip(round(lighting), 0, 2))

    shops = rng.poisson(AVG_SHOPS_OPEN[street_type][s] * boost)

    return {
        "lighting_0to2": lighting,
        "shops_open": int(shops),
    }


def hidden_safety_score(row):
    s = 1.2
    s += 0.5 * row["lighting_0to2"]
    s += 0.08 * min(row["shops_open"], 10)
    s += 0.3 * row["safe_city_camera_yn"]
    s += 0.05 * min(row["private_cctv_count"], 6)
    s += 0.4 * row["police_yn"] + 0.2 * row["guards_yn"]
    s += 0.2 * row["footpath_yn"] + 0.15 * row["ride_stand_yn"]
    s += 0.3 * row["main_road_yn"] - 0.3 * row["gali_yn"]
    s += 0.3 * (1 - min(row["dist_police_m"] / 1500, 1))
    s += 0.2 * (1 - min(row["dist_hospital_m"] / 1500, 1))
    s -= 0.5 * row["dead_frontage_yn"]
    s -= 0.6 * row["isolated_spot_yn"]
    if row["slot"] == "11pm":
        s -= 0.3
    return float(np.clip(s, 1, 5))


def simulate_ratings(score):
    ratings = score + rng.normal(0, RATER_NOISE, size=RATERS)
    ratings = np.clip(np.round(ratings), 1, 5)
    return ratings.astype(int)


def rating_to_label(mean_rating):
    if mean_rating < 2.5:
        return "less safe"
    elif mean_rating <= 3.5:
        return "moderate"
    else:
        return "safer"


def distances_to_help():
    with open("data/road_shapes.json") as f:
        shapes = json.load(f)["segments"]
    with open("data/osm/pois.json") as f:
        pois = json.load(f)

    def metres(a, b):
        return math.hypot((a[0] - b[0]) * 111_000, (a[1] - b[1]) * 94_650)

    out = {}
    for seg in shapes:
        mid = seg["shape"][len(seg["shape"]) // 2]
        for kind in ("police", "hospital"):
            d = min(metres(mid, (p["lat"], p["lon"])) for p in pois if p["kind"] == kind)
            key = (seg["segment_id"], kind)
            out[key] = min(out.get(key, d), d)
    return out


def main():
    segments = pd.read_csv(AUDIT_SHEET)[["segment_id", "street", "stretch"]]
    help_dist = distances_to_help()

    rows = []
    for _, seg in segments.iterrows():
        street_type = get_street_type(seg["segment_id"])
        fixed = make_fixed_features(street_type)

        for night in range(1, NIGHTS + 1):
            is_weekend = night in WEEKEND_NIGHTS
            for slot in SLOTS:
                row = {
                    "segment_id": seg["segment_id"],
                    "street": seg["street"],
                    "street_type": street_type,
                    "night": night,
                    "weekend_yn": int(is_weekend),
                    "slot": slot,
                }
                row.update(fixed)
                row["main_road_yn"] = int(street_type in ("main_road", "commercial"))
                row["gali_yn"] = int(street_type == "lane")
                row["dist_police_m"] = round(help_dist[(seg["segment_id"], "police")])
                row["dist_hospital_m"] = round(help_dist[(seg["segment_id"], "hospital")])
                row.update(make_changing_features(street_type, slot, is_weekend))

                score = hidden_safety_score(row)
                ratings = simulate_ratings(score)
                for i, r in enumerate(ratings, start=1):
                    row[f"rating_{i}"] = int(r)
                row["mean_rating"] = round(float(ratings.mean()), 2)
                row["label"] = rating_to_label(row["mean_rating"])
                row["hidden_score"] = round(score, 2)
                row["data_source"] = "synthetic"
                rows.append(row)

    data = pd.DataFrame(rows)
    data.to_csv(OUTPUT_FILE, index=False)

    print(f"Saved {len(data)} rows to {OUTPUT_FILE}\n")
    print("Label balance (aim: no class below ~20%):")
    print(data["label"].value_counts(normalize=True).round(2), "\n")
    print("Average rating by street type and slot (lanes at 11pm should be lowest):")
    print(data.pivot_table(index="street_type", columns="slot",
                           values="mean_rating", aggfunc="mean").round(2))


if __name__ == "__main__":
    main()
