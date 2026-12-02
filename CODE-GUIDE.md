# Code guide

One line per file. Run them in this order: 1 → 2 → 3 → 4 → 5 → app.

## The AI part (what Dr. Sidra will most likely ask about)

| Step | File | What it does |
|---|---|---|
| 1 | `generate_data.py` | Makes the **synthetic** street data: 43 streets × 3 times × 10 nights, rated by 5 pretend women. |
| 2 | `train_models.py` | Trains a **decision tree** and **Naive Bayes**, compares them with a rule-based baseline using GroupKFold, and writes each street's risk. |
| 3 | `road_graph.py` | Turns the map into a **graph**: junctions are nodes, streets are edges with a length. |
| 4 | `fuzzy_labels.py` | **Fuzzy logic**: mixes risk + lighting into one safety score (0-1) and a range (Safer / Be careful / Risky / Avoid). |
| 5 | `routing.py` | **A\* search**: finds the cheapest route, where cost = length × (1 + weight × risk). Also checks it against Dijkstra. |
| – | `hammy.py` | Hammy's brain: a **rule-based agent** (IF the message has these keywords THEN reply like this). |
| – | `simulated_survey.py` | A **SIMULATED** survey of 50 women, only to sanity-check the design. No real person answered it. |

## The app (how it looks, not AI)

| File | What it does |
|---|---|
| `app.py` | The Streamlit web app: sidebar, map tab, route details tab. |
| `map_component.py` + `map_frontend/` | The map (Leaflet). Python sends the routes; the browser draws them. |
| `safety_tools.py` | Panic button, "Are you okay?" check-in and battery warnings. All simulated, nobody is really called. |
| `hammy_widget.py` | Hammy's chat box and 3D look in the browser. |
| `theme.py` | Colours and fonts (CSS). |

## One-time tools (`tools/`)

| File | What it does |
|---|---|
| `fetch_osm.py`, `fetch_pois.py` | Download the real streets, police stations and hospitals from OpenStreetMap. |
| `hand_traced_map.py` | Our hand-drawn junctions and streets (pixel positions on `pilot-map-segments.png`). |
| `build_road_shapes.py` | Snaps our hand-drawn map onto the real streets and saves `data/road_shapes.json`. |

## Three things to remember

- **Cost formula:** `cost = length × (1 + weight × risk)`. Weight: fastest 0, balanced 3, safety-first 10.
- **Why A\* is correct:** the heuristic is the straight-line distance, which never over-estimates (it is *admissible*).
- **Why GroupKFold:** the test streets are never in training, so the score is honest.
