"""
Step 4: fuzzy logic safety score (course Week XI)

Turns the decision tree's RISK and the street's LIGHTING into one safety
score from 0 to 1, then shows it as a range:

      0.70 - 1.00   Safer        (never "safe": no street is guaranteed safe)
      0.50 - 0.70   Be careful
      0.30 - 0.50   Risky
      0.00 - 0.30   Avoid

THE 3 FUZZY STEPS (Sugeno style):
  1. FUZZIFY: each input belongs PARTLY to several words.
       risk 0.6 is 0.71 "medium" AND 0.29 "high" at the same time.
  2. RULES: 6 rules like "IF risk is medium AND it is dark THEN safety 0.40".
     Fuzzy AND = the smaller of the two memberships (min).
  3. DEFUZZIFY: weighted average of the rule outputs, weighted by how
     strongly each rule fired. That gives one crisp number.
  The 4 ranges are only the last step, for display.

WHY FUZZY (and not a hard cut-off like "risk > 0.5 = risky"):
  With a hard cut-off, 0.49 is fine and 0.51 is risky. Fuzzy rules change
  smoothly, and lighting can soften or sharpen the risk ("medium risk but well lit").

Written by hand (no fuzzy library) so every step is visible.
"""

# ---------------------------------------------------------------------------
# Membership shapes: how much (0 to 1) a value belongs to a word
# ---------------------------------------------------------------------------
def falling(x, full, zero):
    """1 up to `full`, then a straight line down to 0 at `zero`. (for 'low', 'dark')"""
    if x <= full:
        return 1.0
    if x >= zero:
        return 0.0
    return (zero - x) / (zero - full)


def rising(x, zero, full):
    """0 up to `zero`, then a straight line up to 1 at `full`. (for 'high', 'bright')"""
    if x <= zero:
        return 0.0
    if x >= full:
        return 1.0
    return (x - zero) / (full - zero)


def triangle(x, left, peak, right):
    """0 outside [left, right], 1 at the peak. (for 'medium')"""
    if x <= left or x >= right:
        return 0.0
    if x <= peak:
        return (x - left) / (peak - left)
    return (right - x) / (right - peak)


# ---------------------------------------------------------------------------
# Step 1: fuzzify
# ---------------------------------------------------------------------------
def fuzzify(risk, lighting):
    """risk is 0-1 (from the decision tree), lighting is 0-2 (dark to bright)."""
    return {
        "risk_low": falling(risk, 0.15, 0.5),
        "risk_medium": triangle(risk, 0.15, 0.5, 0.85),
        "risk_high": rising(risk, 0.5, 0.85),
        "dark": falling(lighting, 0.8, 1.6),
        "bright": rising(lighting, 0.8, 1.6),
    }


# ---------------------------------------------------------------------------
# Step 2: rules   (IF risk word AND light word THEN safety)
# ---------------------------------------------------------------------------
RULES = [
    ("risk_low", "bright", 0.90),
    ("risk_low", "dark", 0.70),
    ("risk_medium", "bright", 0.60),
    ("risk_medium", "dark", 0.40),
    ("risk_high", "bright", 0.30),
    ("risk_high", "dark", 0.10),
]


# ---------------------------------------------------------------------------
# Step 3: fire the rules and defuzzify
# ---------------------------------------------------------------------------
def safety_score(risk, lighting):
    m = fuzzify(risk, lighting)
    top = 0.0       # sum of (rule strength x rule output)
    bottom = 0.0    # sum of rule strengths
    for risk_word, light_word, output in RULES:
        strength = min(m[risk_word], m[light_word])     # fuzzy AND
        top += strength * output
        bottom += strength
    if bottom == 0:
        return 0.5
    return top / bottom


# ---------------------------------------------------------------------------
# Step 4: score -> range name
# ---------------------------------------------------------------------------
def safety_band(score):
    if score >= 0.70:
        return "Safer"
    if score >= 0.50:
        return "Be careful"
    if score >= 0.30:
        return "Risky"
    return "Avoid"


def night_phrase(band_at):
    """A few words about how one street changes over the evening.
    band_at example: {"6pm": "Safer", "9pm": "Safer", "11pm": "Risky"}
    -> "Safer before 11 PM, risky after" """
    b6, b9, b11 = band_at["6pm"], band_at["9pm"], band_at["11pm"]
    if b6 == b9 == b11:
        return f"{b6} all evening"
    if b9 == b11:
        return f"{b6} before 9 PM, {b9.lower()} after"
    if b6 == b9:
        return f"{b6} before 11 PM, {b11.lower()} after"
    return f"6 PM {b6.lower()} · 9 PM {b9.lower()} · 11 PM {b11.lower()}"


def label_all_segments(segment_risk):
    """Add the fuzzy safety score, its range and a night phrase to every row
    of the table made by train_models.py."""
    table = segment_risk.copy()
    table["safety_0to1"] = [round(safety_score(risk, light), 3)
                            for risk, light in zip(table["risk"], table["lighting_0to2"])]
    table["band"] = table["safety_0to1"].apply(safety_band)

    phrases = {}
    for segment, rows in table.groupby("segment_id"):
        phrases[segment] = night_phrase(dict(zip(rows["slot"], rows["band"])))
    table["night_phrase"] = table["segment_id"].map(phrases)
    return table


if __name__ == "__main__":
    import pandas as pd
    table = label_all_segments(pd.read_csv("segment_risk.csv"))
    table.to_csv("segment_risk.csv", index=False)
    print(table.drop_duplicates("segment_id")[["segment_id", "night_phrase"]].to_string(index=False))
    print("\nRange counts:", table["band"].value_counts().to_dict())
    print("Dark vs bright at risk 0.5:", round(safety_score(0.5, 0.5), 2), "vs", round(safety_score(0.5, 2.0), 2))
    print("No jump at 0.49 vs 0.51:", round(safety_score(0.49, 2.0), 3), "vs", round(safety_score(0.51, 2.0), 3))
