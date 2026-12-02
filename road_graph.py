import json
import math
import os

import networkx as nx

ROAD_SHAPES_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "road_shapes.json")

METRES_PER_DEG_LAT = 111_000
METRES_PER_DEG_LON = 111_000 * math.cos(math.radians(31.5))


def distance_m(a, b):
    dy = (a[0] - b[0]) * METRES_PER_DEG_LAT
    dx = (a[1] - b[1]) * METRES_PER_DEG_LON
    return math.hypot(dx, dy)


def build_graph():
    with open(ROAD_SHAPES_FILE) as f:
        road_map = json.load(f)

    G = nx.Graph()
    for name, (lat, lon) in road_map["junctions"].items():
        G.add_node(name, pos=(lat, lon))
    for seg in road_map["segments"]:
        G.add_edge(seg["u"], seg["v"],
                   segment_id=seg["segment_id"],
                   length=seg["length"],
                   shape=[tuple(p) for p in seg["shape"]])
    return G


if __name__ == "__main__":
    G = build_graph()
    segment_ids = {d["segment_id"] for _, _, d in G.edges(data=True)}
    total_km = sum(d["length"] for _, _, d in G.edges(data=True)) / 1000
    print(f"{G.number_of_nodes()} junctions, {G.number_of_edges()} street pieces, {len(segment_ids)} segments")
    print("Can every junction reach every other?", nx.is_connected(G))
    print(f"Total street length: {total_km:.2f} km")
