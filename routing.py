"""
Step 5: A* search for the best route (course Week III)

THE COST OF WALKING ONE STREET:
      cost = length_in_metres * (1 + weight * risk)
  - risk = 1 - safety score (from fuzzy_labels.py). 0 = safer, 1 = risky.
  - weight says how much the user cares about safety:
        fastest      weight 0   -> cost is just the distance
        balanced     weight 3   -> a fully risky street "feels" 4x longer
        safety-first weight 10  -> a fully risky street "feels" 11x longer
  A risky street is never forbidden. It just looks longer, so the search
  only takes it when going around it would be much longer.

A* IN SHORT:
  Always expand the junction with the smallest f = g + h
     g = cost of the path so far
     h = guess of the cost still to go = straight-line distance to the goal
  h never over-estimates (every street costs at least its length, and its
  length is at least the straight-line distance). So h is ADMISSIBLE, and
  A* is guaranteed to find the cheapest route.
  With h = 0, the same code is Dijkstra. We use that to show A* does less work.

WHY A* AND NOT A GENETIC ALGORITHM:
  The map is small (31 junctions) and A* always finds the best route
  instantly. A GA gives "good" routes, not guaranteed best ones.
"""

import heapq
from itertools import combinations

import networkx as nx
import pandas as pd

from fuzzy_labels import safety_band
from road_graph import build_graph, distance_m

MODES = {"fastest": 0, "balanced": 3, "safety-first": 10}   # mode -> safety weight
SLOTS = ["6pm", "9pm", "11pm"]


def attach_risk(G, segment_risk, slot):
    """Copy each street's safety (for one time slot) onto the graph edges."""
    table = segment_risk[segment_risk["slot"] == slot].set_index("segment_id")
    for _, _, edge in G.edges(data=True):
        row = table.loc[edge["segment_id"]]
        edge["safety"] = float(row["safety_0to1"])
        edge["risk"] = round(1 - edge["safety"], 3)
        edge["band"] = row["band"]
        edge["night_phrase"] = row["night_phrase"]
    return G


def edge_cost(edge, weight):
    return edge["length"] * (1 + weight * edge["risk"])


def a_star(G, start, goal, weight, use_heuristic=True):
    """A* search, written step by step.
    Returns (path as a list of junctions, how many junctions we expanded).
    use_heuristic=False turns it into Dijkstra (h = 0)."""
    goal_pos = G.nodes[goal]["pos"]

    def h(node):
        if not use_heuristic:
            return 0
        return distance_m(G.nodes[node]["pos"], goal_pos)   # straight-line metres

    open_list = [(h(start), 0.0, start)]    # priority queue of (f, g, junction)
    best_g = {start: 0.0}                   # cheapest cost found so far to each junction
    came_from = {}                          # which junction we came from (to rebuild the path)
    expanded = 0

    while open_list:
        f, g, node = heapq.heappop(open_list)        # junction with the smallest f
        if g > best_g[node]:                         # an old, worse entry: skip it
            continue
        expanded += 1

        if node == goal:                             # done: walk back to the start
            path = [node]
            while node in came_from:
                node = came_from[node]
                path.append(node)
            return path[::-1], expanded

        for neighbour, edge in G[node].items():
            new_g = g + edge_cost(edge, weight)
            if new_g < best_g.get(neighbour, float("inf")):   # found a cheaper way there
                best_g[neighbour] = new_g
                came_from[neighbour] = node
                heapq.heappush(open_list, (new_g + h(neighbour), new_g, neighbour))

    return None, expanded


def describe_route(G, path):
    """Length, average safety and riskiest street of a route, for the app."""
    length = 0.0
    risk_times_length = 0.0
    segments = []
    worst = None                       # (segment_id, risk, night phrase)

    for u, v in zip(path, path[1:]):
        edge = G[u][v]
        length += edge["length"]
        risk_times_length += edge["length"] * edge["risk"]
        if not segments or segments[-1] != edge["segment_id"]:   # a street split in 2 shows once
            segments.append(edge["segment_id"])
        if worst is None or edge["risk"] > worst[1]:
            worst = (edge["segment_id"], edge["risk"], edge["night_phrase"])

    # average risk, weighted by how many metres you walk on each street
    avg_risk = round(risk_times_length / length, 3) if length else 0.0
    return {
        "segments": segments,
        "length_m": round(length),
        "avg_risk": avg_risk,
        "avg_safety": round(1 - avg_risk, 3),
        "band": safety_band(1 - avg_risk),
        "worst_segment": worst,
    }


def route_cost(G, path, weight):
    return sum(edge_cost(G[a][b], weight) for a, b in zip(path, path[1:]))


def evaluate(segment_risk, slot):
    """Our routing evaluation for the report: every start/goal pair, all 3 modes."""
    G = attach_risk(build_graph(), segment_risk, slot)
    rows = []
    dijkstra_counts = []

    for start, goal in combinations(G.nodes, 2):
        fastest_length = None
        for mode, weight in MODES.items():
            path, expanded = a_star(G, start, goal, weight)
            info = describe_route(G, path)

            # check: our A* must give exactly the same cost as networkx's Dijkstra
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

        # how much work Dijkstra (h = 0) does on the same trip, for comparison
        _, dijkstra_expanded = a_star(G, start, goal, MODES["balanced"], use_heuristic=False)
        dijkstra_counts.append(dijkstra_expanded)

    table = pd.DataFrame(rows)
    summary = table.groupby("mode")[["length_m", "extra_distance_pct", "avg_risk",
                                     "avg_safety", "worst_risk", "junctions_expanded"]].mean().round(3)
    summary = summary.loc[list(MODES)]          # keep the order fastest, balanced, safety-first
    return table, summary, sum(dijkstra_counts) / len(dijkstra_counts)


def main():
    import json
    import os
    os.makedirs("results", exist_ok=True)
    segment_risk = pd.read_csv("segment_risk.csv")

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

    # one worked example for the presentation
    G = attach_risk(build_graph(), segment_risk, "11pm")
    start, goal = "Sir Syed / first side road", "Tehzeeb Bakers (MM Alam)"
    print(f"\nExample at 11 PM: {start} -> {goal}")
    for mode, weight in MODES.items():
        path, _ = a_star(G, start, goal, weight)
        info = describe_route(G, path)
        print(f"  {mode:13s} {info['length_m']:5d} m  safety {info['avg_safety']:.2f} "
              f"({info['band']})  via {' > '.join(info['segments'])}")


if __name__ == "__main__":
    main()
