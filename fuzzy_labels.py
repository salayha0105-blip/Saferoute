def falling(x, full, zero):
    if x <= full:
        return 1.0
    if x >= zero:
        return 0.0
    return (zero - x) / (zero - full)


def rising(x, zero, full):
    if x <= zero:
        return 0.0
    if x >= full:
        return 1.0
    return (x - zero) / (full - zero)


def triangle(x, left, peak, right):
    if x <= left or x >= right:
        return 0.0
    if x <= peak:
        return (x - left) / (peak - left)
    return (right - x) / (right - peak)


def fuzzify(risk, lighting):
    return {
        "risk_low": falling(risk, 0.15, 0.5),
        "risk_medium": triangle(risk, 0.15, 0.5, 0.85),
        "risk_high": rising(risk, 0.5, 0.85),
        "dark": falling(lighting, 0.8, 1.6),
        "bright": rising(lighting, 0.8, 1.6),
    }


RULES = [
    ("risk_low", "bright", 0.90),
    ("risk_low", "dark", 0.70),
    ("risk_medium", "bright", 0.60),
    ("risk_medium", "dark", 0.40),
    ("risk_high", "bright", 0.30),
    ("risk_high", "dark", 0.10),
]


def safety_score(risk, lighting):
    m = fuzzify(risk, lighting)
    top = 0.0
    bottom = 0.0
    for risk_word, light_word, output in RULES:
        strength = min(m[risk_word], m[light_word])
        top += strength * output
        bottom += strength
    if bottom == 0:
        return 0.5
    return top / bottom


def safety_band(score):
    if score >= 0.70:
        return "Safer"
    if score >= 0.50:
        return "Be careful"
    if score >= 0.30:
        return "Risky"
    return "Avoid"


def night_phrase(band_at):
    b6, b9, b11 = band_at["6pm"], band_at["9pm"], band_at["11pm"]
    if b6 == b9 == b11:
        return f"{b6} all evening"
    if b9 == b11:
        return f"{b6} before 9 PM, {b9.lower()} after"
    if b6 == b9:
        return f"{b6} before 11 PM, {b11.lower()} after"
    return f"6 PM {b6.lower()} · 9 PM {b9.lower()} · 11 PM {b11.lower()}"


def label_all_segments(segment_risk):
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
