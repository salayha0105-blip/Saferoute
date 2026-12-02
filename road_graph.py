"""
Step 3: the road map as a GRAPH (knowledge representation, course Week III)

A graph is the data structure that search algorithms like A* work on:
  - a NODE is a junction (where roads meet)
  - an EDGE is a street segment between two junctions (MB1, MM2, L5 ...)
Each edge stores its length in metres, its segment_id (so we can look up
its safety later) and its shape (the points we draw on the map).

Where the map comes from:
  We traced 31 junctions by hand on pilot-map-segments.png, then
  tools/build_road_shapes.py snapped them onto the real OpenStreetMap
  streets and saved the result in data/road_shapes.json. We read that file here.
"""

import json
import math
import os

import networkx as nx

ROAD_SHAPES_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "road_shapes.json")

# One degree of latitude is about 111 km everywhere.
# One degree of longitude is shorter in Lahore (latitude 31.5), about 94.6 km.
METRES_PER_DEG_LAT = 111_000
METRES_PER_DEG_LON = 111_000 * math.cos(math.radians(31.5))


def distance_m(a, b):
    """Straight-line distance in metres between two (lat, lon) points.
    Our area is only about 1 km wide, so treating the earth as flat is fine."""
    dy = (a[0] - b[0]) * METRES_PER_DEG_LAT
    dx = (a[1] - b[1]) * METRES_PER_DEG_LON
    return math.hypot(dx, dy)


def build_graph():
    """Read data/road_shapes.json and build the graph.
    Undirected, because people can walk both ways on a street."""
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
