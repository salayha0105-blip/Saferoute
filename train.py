import json
import math
import os
from itertools import combinations

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.model_selection import GroupKFold
from sklearn.naive_bayes import GaussianNB
from sklearn.tree import DecisionTreeClassifier, plot_tree

from ai import DATA, MODES, a_star, attach_risk, build_graph, describe_route, edge_cost, label_all_segments


SEED = 42
rng = np.random.default_rng(SEED)

NIGHTS = 10
WEEKEND_NIGHTS = {5, 6, 9}
SLOTS = ["6pm", "9pm", "11pm"]
RATERS = 5
RATER_NOISE = 0.6

AUDIT_SHEET = os.path.join(DATA, "audit-sheet.csv")
OUTPUT_FILE = os.path.join(DATA, "safe_route_synthetic.csv")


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
    with open(os.path.join(DATA, "road_shapes.json")) as f:
        shapes = json.load(f)["segments"]
    with open(os.path.join(DATA, "pois.json")) as f:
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


def make_data():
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

DATA_FILE = os.path.join(DATA, "safe_route_synthetic.csv")
LABELS = ["less safe", "moderate", "safer"]
SLOT_TO_HOUR = {"6pm": 18, "9pm": 21, "11pm": 23}

FEATURES = [
    "hour", "weekend_yn",
    "footpath_yn", "safe_city_camera_yn", "private_cctv_count",
    "police_yn", "guards_yn", "dead_frontage_yn", "isolated_spot_yn",
    "ride_stand_yn", "lighting_0to2", "shops_open",
    "main_road_yn", "gali_yn", "dist_police_m", "dist_hospital_m",
]


def load_data():
    data = pd.read_csv(DATA_FILE)
    data["hour"] = data["slot"].map(SLOT_TO_HOUR)
    return data


def make_tree(depth):
    return DecisionTreeClassifier(max_depth=depth, min_samples_leaf=10, random_state=SEED)


def rule_based_baseline(row):
    if row["lighting_0to2"] == 0 or (row["isolated_spot_yn"] == 1 and row["shops_open"] == 0):
        return "less safe"
    if row["lighting_0to2"] == 2 and row["shops_open"] >= 3:
        return "safer"
    return "moderate"


def choose_tree_depth(X, y, groups):
    scores = {}
    best_depth, best_f1 = None, -1
    for depth in range(2, 9):
        f1s = []
        for train, test in GroupKFold(n_splits=5).split(X, y, groups):
            tree = make_tree(depth).fit(X.iloc[train], y.iloc[train])
            f1s.append(f1_score(y.iloc[test], tree.predict(X.iloc[test]), average="macro"))
        scores[depth] = round(float(np.mean(f1s)), 3)
        if scores[depth] > best_f1 + 0.005:
            best_depth, best_f1 = depth, scores[depth]
    return best_depth, scores


def cross_validate(X, y, groups, depth):
    predictions = {
        "Rule-based baseline": pd.Series(index=X.index, dtype=object),
        "Decision tree": pd.Series(index=X.index, dtype=object),
        "Naive Bayes": pd.Series(index=X.index, dtype=object),
    }
    for train, test in GroupKFold(n_splits=5).split(X, y, groups):
        X_train, y_train, X_test = X.iloc[train], y.iloc[train], X.iloc[test]
        predictions["Decision tree"].iloc[test] = make_tree(depth).fit(X_train, y_train).predict(X_test)
        predictions["Naive Bayes"].iloc[test] = GaussianNB().fit(X_train, y_train).predict(X_test)
        predictions["Rule-based baseline"].iloc[test] = X_test.apply(rule_based_baseline, axis=1)
    return predictions


def score(y, pred):
    cm = confusion_matrix(y, pred, labels=LABELS)
    return {
        "accuracy": round(accuracy_score(y, pred), 3),
        "macro_f1": round(f1_score(y, pred, average="macro"), 3),
        "less_safe_recall": round(float(cm[0, 0] / cm[0].sum()), 3),
        "less_safe_called_safer": int(cm[0, 2]),
    }


def save_confusion_matrices(y, predictions):
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.5))
    for ax, (name, pred) in zip(axes, predictions.items()):
        cm = confusion_matrix(y, pred, labels=LABELS)
        ax.imshow(cm, cmap="Blues")
        ax.set_xticks(range(3), LABELS)
        ax.set_yticks(range(3), LABELS)
        ax.set_xlabel("predicted")
        ax.set_ylabel("true")
        ax.set_title(name)
        for i in range(3):
            for j in range(3):
                ax.text(j, i, cm[i, j], ha="center", va="center",
                        color="white" if cm[i, j] > cm.max() / 2 else "black")
    plt.tight_layout()
    plt.savefig("results/confusion_matrices.png", dpi=130)
    plt.close()


def save_tree_pictures(tree):
    plt.figure(figsize=(22, 10))
    plot_tree(tree, feature_names=FEATURES, class_names=list(tree.classes_),
              filled=True, rounded=True, fontsize=8, max_depth=3)
    plt.title("Decision tree (top 3 levels shown)")
    plt.savefig("results/decision_tree.png", dpi=110, bbox_inches="tight")
    plt.close()

    importance = pd.Series(tree.feature_importances_, index=FEATURES).sort_values()
    importance.plot.barh(figsize=(7, 5), color="#4a7bd0")
    plt.title("Decision tree feature importance")
    plt.tight_layout()
    plt.savefig("results/feature_importance.png", dpi=130)
    plt.close()
    return importance.sort_values(ascending=False).round(3).to_dict()


def make_segment_risk_table(tree, data):
    proba = pd.DataFrame(tree.predict_proba(data[FEATURES]), columns=tree.classes_)
    proba["segment_id"] = data["segment_id"]
    proba["slot"] = data["slot"]
    proba["lighting_0to2"] = data["lighting_0to2"]

    table = proba.groupby(["segment_id", "slot"]).mean().reset_index()
    table["risk"] = (table["less safe"] + 0.5 * table["moderate"]).round(3)
    table = table.rename(columns={"less safe": "p_less_safe", "moderate": "p_moderate", "safer": "p_safer"})
    return label_all_segments(table.round(3))


def train():
    os.makedirs("results", exist_ok=True)
    data = load_data()
    X, y, groups = data[FEATURES], data["label"], data["segment_id"]

    depth, depth_scores = choose_tree_depth(X, y, groups)
    print(f"Best tree depth: {depth}   (macro-F1 per depth: {depth_scores})")

    predictions = cross_validate(X, y, groups, depth)
    metrics = {"tree_depth": depth, "depth_search_macro_f1": depth_scores,
               "models": {name: score(y, pred) for name, pred in predictions.items()}}
    save_confusion_matrices(y, predictions)
    print("\nCross-validated results (tested on unseen streets):")
    print(pd.DataFrame(metrics["models"]).T.to_string())

    final_tree = make_tree(depth).fit(X, y)
    joblib.dump({"model": final_tree, "features": FEATURES}, os.path.join(DATA, "decision_tree.joblib"))
    metrics["feature_importance"] = save_tree_pictures(final_tree)
    with open("results/metrics.json", "w") as f:
        json.dump(metrics, f, indent=2)

    make_segment_risk_table(final_tree, data).to_csv(os.path.join(DATA, "segment_risk.csv"), index=False)
    print("\nSaved results/, data/decision_tree.joblib and data/segment_risk.csv")

def route_cost(G, path, weight):
    return sum(edge_cost(G[a][b], weight) for a, b in zip(path, path[1:]))


def evaluate(segment_risk, slot):
    G = attach_risk(build_graph(), segment_risk, slot)
    rows = []
    dijkstra_counts = []

    for start, goal in combinations(G.nodes, 2):
        fastest_length = None
        for mode, weight in MODES.items():
            path, expanded = a_star(G, start, goal, weight)
            info = describe_route(G, path)

            best = nx.dijkstra_path_length(G, start, goal, weight=lambda u, v, e: edge_cost(e, weight))
            assert abs(route_cost(G, path, weight) - best) < 1e-6, "A* disagrees with Dijkstra!"

            if mode == "fastest":
                fastest_length = info["length_m"]
            rows.append({
                "start": start, "goal": goal, "mode": mode,
                "length_m": info["length_m"],
                "extra_distance_pct": round(100 * (info["length_m"] - fastest_length) / fastest_length, 1),
                "avg_risk": info["avg_risk"],
                "avg_safety": info["avg_safety"],
                "worst_risk": round(info["worst_segment"][1], 3),
                "junctions_expanded": expanded,
            })

        _, dijkstra_expanded = a_star(G, start, goal, MODES["balanced"], use_heuristic=False)
        dijkstra_counts.append(dijkstra_expanded)

    table = pd.DataFrame(rows)
    summary = table.groupby("mode")[["length_m", "extra_distance_pct", "avg_risk",
                                     "avg_safety", "worst_risk", "junctions_expanded"]].mean().round(3)
    summary = summary.loc[list(MODES)]
    return table, summary, sum(dijkstra_counts) / len(dijkstra_counts)


def evaluate_routes():
    os.makedirs("results", exist_ok=True)
    segment_risk = pd.read_csv(os.path.join(DATA, "segment_risk.csv"))

    all_summaries = {}
    for slot in SLOTS:
        table, summary, dijkstra = evaluate(segment_risk, slot)
        table.to_csv(f"results/routing_eval_{slot}.csv", index=False)
        print(f"\n=== {slot}: average over all {len(table) // 3} start/goal pairs ===")
        print(summary.to_string())
        print(f"Dijkstra (balanced) expands {dijkstra:.1f} junctions on average vs "
              f"A* {summary.loc['balanced', 'junctions_expanded']:.1f}")
        all_summaries[slot] = {"by_mode": summary.to_dict(orient="index"),
                               "dijkstra_expanded_balanced": round(dijkstra, 2)}
    with open("results/routing_summary.json", "w") as f:
        json.dump(all_summaries, f, indent=2)

    G = attach_risk(build_graph(), segment_risk, "11pm")
    start, goal = "Sir Syed / first side road", "Tehzeeb Bakers (MM Alam)"
    print(f"\nExample at 11 PM: {start} -> {goal}")
    for mode, weight in MODES.items():
        path, _ = a_star(G, start, goal, weight)
        info = describe_route(G, path)
        print(f"  {mode:13s} {info['length_m']:5d} m  safety {info['avg_safety']:.2f} "
              f"({info['band']})  via {' > '.join(info['segments'])}")


if __name__ == "__main__":
    make_data()
    train()
    evaluate_routes()
