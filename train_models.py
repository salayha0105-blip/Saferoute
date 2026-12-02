import json
import os

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.model_selection import GroupKFold
from sklearn.naive_bayes import GaussianNB
from sklearn.tree import DecisionTreeClassifier, plot_tree

from fuzzy_labels import label_all_segments

DATA_FILE = "safe_route_synthetic.csv"
LABELS = ["less safe", "moderate", "safer"]
SEED = 42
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


def main():
    os.makedirs("results", exist_ok=True)
    os.makedirs("models", exist_ok=True)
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
    joblib.dump({"model": final_tree, "features": FEATURES}, "models/decision_tree.joblib")
    metrics["feature_importance"] = save_tree_pictures(final_tree)
    with open("results/metrics.json", "w") as f:
        json.dump(metrics, f, indent=2)

    make_segment_risk_table(final_tree, data).to_csv("segment_risk.csv", index=False)
    print("\nSaved results/, models/decision_tree.joblib and segment_risk.csv")


if __name__ == "__main__":
    main()
