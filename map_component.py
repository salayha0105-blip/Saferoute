import os

import streamlit.components.v1 as components

_FRONTEND = os.path.join(os.path.dirname(os.path.abspath(__file__)), "map_frontend")
_map = components.declare_component("safer_map", path=_FRONTEND)

STREET_NAMES = {
    "MB": "Main Boulevard", "SS": "Sir Syed Road", "DG": "Dopatta Gali", "MM": "MM Alam Road",
    "TP": "Tipu Road", "HT": "Hafeez Centre road", "NJ": "Noor Jahan Road", "TQ": "Tariq Road",
    "CR": "the north curve road", "L": "the side lane",
}


def street_name(segment_id):
    letters = segment_id.rstrip("0123456789")
    return STREET_NAMES.get(letters, segment_id)


def walk_notes(G, path, slot_label):
    notes, last = [], None
    for u, v in zip(path, path[1:]):
        d = G[u][v]
        name = street_name(d["segment_id"])
        if name == last:
            continue
        last = name
        name = name[0].upper() + name[1:]
        band = d["band"]
        if band == "Avoid":
            text = f"{name} is one to avoid at {slot_label} if you can. Walk briskly, stay where it's lit, I'm right here 💛"
        elif band == "Risky":
            text = f"{name} is risky at {slot_label}. Stay on the lit side and keep your phone handy 📱"
        elif band == "Be careful":
            text = f"{name}: be a little careful at {slot_label} 👀"
        else:
            text = f"{name} is one of the safer streets at {slot_label} ✨"
        notes.append({"pos": list(G.nodes[u]["pos"]), "text": text})
    return notes


def route_line(G, path):
    line = []
    for a, b in zip(path, path[1:]):
        points = list(G[a][b]["shape"])
        a_lat, a_lon = G.nodes[a]["pos"]
        def dist2(p):
            return (p[0] - a_lat) ** 2 + (p[1] - a_lon) ** 2
        if dist2(points[-1]) < dist2(points[0]):
            points.reverse()
        if line and points and dist2(points[0]) < 1e-9 and line[-1] == points[0]:
            points = points[1:]
        line += [tuple(p) for p in points]

    clean = []
    for point in line:
        if len(clean) >= 2 and clean[-2] == point:
            clean.pop()
        else:
            clean.append(point)
    return clean


def safer_map(data, key="safer_map", height=600):
    data = dict(data, height=height)
    return _map(data=data, key=key, default=None)
