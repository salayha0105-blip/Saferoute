import heapq
from itertools import combinations

import networkx as nx
import pandas as pd

from fuzzy_labels import safety_band
from road_graph import build_graph, distance_m

MODES = {"fastest": 0, "balanced": 3, "safety-first": 10}
SLOTS = ["6pm", "9pm", "11pm"]


def attach_risk(G, segment_risk, slot):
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
    goal_pos = G.nodes[goal]["pos"]

    def h(node):
        if not use_heuristic:
            return 0
        return distance_m(G.nodes[node]["pos"], goal_pos)

    open_list = [(h(start), 0.0, start)]
    best_g = {start: 0.0}
    came_from = {}
    expanded = 0

    while open_list:
        f, g, node = heapq.heappop(open_list)
        if g > best_g[node]:
            continue
        expanded += 1

        if node == goal:
            path = [node]
            while node in came_from:
                node = came_from[node]
                path.append(node)
            return path[::-1], expanded

        for neighbour, edge in G[node].items():
            new_g = g + edge_cost(edge, weight)
            if new_g < best_g.get(neighbour, float("inf")):
                best_g[neighbour] = new_g
                came_from[neighbour] = node
                heapq.heappush(open_list, (new_g + h(neighbour), new_g, neighbour))

    return None, expanded


def describe_route(G, path):
    length = 0.0
    risk_times_length = 0.0
    segments = []
    worst = None

    for u, v in zip(path, path[1:]):
        edge = G[u][v]
        length += edge["length"]
        risk_times_length += edge["length"] * edge["risk"]
        if not segments or segments[-1] != edge["segment_id"]:
            segments.append(edge["segment_id"])
        if worst is None or edge["risk"] > worst[1]:
            worst = (edge["segment_id"], edge["risk"], edge["night_phrase"])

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
