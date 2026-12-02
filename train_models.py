"""
Step 2: train and compare the safety models (course Week XII)

The models look at a street's features (lighting, shops, cameras, police,
guards, main road vs gali, distance to police/hospital, time...) and guess
its label: less safe / moderate / safer. We compare THREE methods:

  1. Rule-based baseline  - a few if/else rules written by hand, no learning.
                            An AI method must beat this to be worth using.
  2. Decision tree        - learns its own if/else questions from the data.
  3. Naive Bayes          - probabilistic: uses Bayes' rule for P(label | features).

FAIR TESTING: GroupKFold, grouped by street.
  If street MM2 is in the test set, NONE of MM2's rows are in training.
  So each model is tested on streets it has never seen. A random split
  would leak the same street (other nights) into training and look too good.

Run:      python train_models.py
Creates:  results/metrics.json, results/*.png, models/decision_tree.joblib,
          segment_risk.csv (risk + fuzzy safety for every street and time, used by the app)
"""

import json
import os

import joblib
import matplotlib
matplotlib.use("Agg")                 # save charts to files, no screen needed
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

# The columns the models may see. NOT the ratings or the label:
# those ARE the answer, so using them would be cheating ("leakage").
FEATURES = [
    "hour", "weekend_yn",
    "footpath_yn", "safe_city_camera_yn", "private_cctv_count",
    "police_yn", "guards_yn", "dead_frontage_yn", "isolated_spot_yn",
    "ride_stand_yn", "lighting_0to2", "shops_open",
    "main_road_yn", "gali_yn", "dist_police_m", "dist_hospital_m",
]


def load_data():
    data = pd.read_csv(DATA_FILE)
    data["hour"] = data["slot"].map(SLOT_TO_HOUR)     # models need numbers, not "9pm"
    return data


def make_tree(depth):
    # min_samples_leaf=10: every leaf needs 10+ rows, so the tree can't memorise single rows
    return DecisionTreeClassifier(max_depth=depth, min_samples_leaf=10, random_state=SEED)


# ---------------------------------------------------------------------------
# Method 1: rule-based baseline (no learning)
# ---------------------------------------------------------------------------
def rule_based_baseline(row):
    if row["lighting_0to2"] == 0 or (row["isolated_spot_yn"] == 1 and row["shops_open"] == 0):
        return "less safe"                    # dark, or a hidden corner with nothing open
    if row["lighting_0to2"] == 2 and row["shops_open"] >= 3:
        return "safer"                        # bright and several shops open
    return "moderate"


# ---------------------------------------------------------------------------
# Choosing the tree's depth
# ---------------------------------------------------------------------------
def choose_tree_depth(X, y, groups):
    """Too deep = memorises the data (overfitting). Too shallow = too simple
    (underfitting). Try depths 2-8 and keep the best by cross-validation."""
    scores = {}
    best_depth, best_f1 = None, -1
    for depth in range(2, 9):
        f1s = []
        for train, test in GroupKFold(n_splits=5).split(X, y, groups):
            tree = make_tree(depth).fit(X.iloc[train], y.iloc[train])
            f1s.append(f1_score(y.iloc[test], tree.predict(X.iloc[test]), average="macro"))
        scores[depth] = round(float(np.mean(f1s)), 3)
        if scores[depth] > best_f1 + 0.005:   # only go deeper if it clearly helps
            best_depth, best_f1 = depth, scores[depth]
    return best_depth, scores


# ---------------------------------------------------------------------------
# Cross-validation: every row is predicted once, by models that never saw its street
# ---------------------------------------------------------------------------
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
    """accuracy      = share of rows labelled correctly
    macro_f1         = F1 averaged over the 3 labels, so the small 'moderate' class counts equally
    less_safe_recall = of all truly less-safe rows, how many we caught (matters most!)
    less_safe_called_safer = the worst mistake for our users"""
    cm = confusion_matrix(y, pred, labels=LABELS)
    return {
        "accuracy": round(accuracy_score(y, pred), 3),
        "macro_f1": round(f1_score(y, pred, average="macro"), 3),
        "less_safe_recall": round(float(cm[0, 0] / cm[0].sum()), 3),
        "less_safe_called_safer": int(cm[0, 2]),
    }


# ---------------------------------------------------------------------------
# Charts
# ---------------------------------------------------------------------------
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


# ---------------------------------------------------------------------------
# Risk table for the route planner
# ---------------------------------------------------------------------------
def make_segment_risk_table(tree, data):
    """For each street and time slot, average the tree's probabilities over
    the 10 nights. risk = P(less safe) + 0.5 * P(moderate), from 0 to 1.
    Then fuzzy logic turns risk + lighting into the safety score."""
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

    # The final tree is trained on ALL the data, for the app.
    final_tree = make_tree(depth).fit(X, y)
    joblib.dump({"model": final_tree, "features": FEATURES}, "models/decision_tree.joblib")
    metrics["feature_importance"] = save_tree_pictures(final_tree)
    with open("results/metrics.json", "w") as f:
        json.dump(metrics, f, indent=2)

    make_segment_risk_table(final_tree, data).to_csv("segment_risk.csv", index=False)
    print("\nSaved results/, models/decision_tree.joblib and segment_risk.csv")


if __name__ == "__main__":
    main()
