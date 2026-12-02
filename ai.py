import heapq
import json
import math
import os
import random

import networkx as nx


DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
ROAD_SHAPES_FILE = os.path.join(DATA, "road_shapes.json")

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

MODES = {"fastest": 0, "balanced": 3, "safety-first": 10}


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

INTENTS = [
    ("followed", ["follow", "peecha", "peechay", "pichay", "someone behind", "stalk", "chasing"], [
        "Okay, stay calm, I'm right here. 💙 Walk towards the nearest **open shop or a main road** "
        "with people, don't go into a gali. If it feels serious, press **🆘 PANIC** now: it shows **15** and **1043**.",
        "Listen to me: don't stop, and don't look scared. Head to a lit, busy place (a shop, a petrol pump, "
        "a guard). Call Ammi on speaker so they hear you're not alone. The **🆘 PANIC** button is right there if you need it.",
    ]),
    ("scared", ["scared", "afraid", "dar", "darr", "nervous", "anxious", "ghabra", "unsafe", "fear"], [
        "Hey, I'm with you. 🐹 Take a slow breath. You're on the route I picked to keep you on brighter, busier roads. "
        "Want me to tell you how far you have left?",
        "It's okay to feel scared, apa. Keep your phone in your hand, stay on the main road, and walk with confidence. "
        "I'll check on you if you go off route.",
    ]),
    ("alone", ["alone", "akeli", "akela", "lonely", "nobody", "koi nahi"], [
        "You're not alone, I'm here! 🐹 Tell me about your day while you walk. Also, maybe share your route with "
        "Ammi or a friend so someone knows where you are.",
        "Main hoon na! Let's talk till you reach. Stay where it's lit and shops are open if you can.",
    ]),
    ("lost", ["lost", "rasta", "where am i", "kidhar", "wrong way", "off route"], [
        "No problem, let's fix it. 🗺️ Go back to the last main road you remember and check the blue line on the map. "
        "Avoid shortcuts through galis.",
        "Stop near a shop or a guard (not in a dark spot) and look at the map. Your route is the coloured line. "
        "If you can't find it, ask a shopkeeper. They're usually helpful.",
    ]),
    ("battery", ["battery", "charge", "phone dying", "phone dead"], [
        "🔋 Low battery is serious: if your phone dies, I can't help you. Turn on battery saver, close other apps, "
        "and tell someone your route **now**.",
        "Please charge soon! If you can't, send your location to Ammi first, so someone knows where you are.",
    ]),
    ("ride", ["rickshaw", "taxi", "cab", "uber", "careem", "indrive", "ride", "bykea"], [
        "Good idea to take a ride. 🚕 Before you get in: check the number plate matches the app, share the "
        "trip with someone, and sit in the back.",
        "Book from a lit, busy spot, not a dark corner. Share the live trip with a friend, and trust your gut: "
        "if something feels off, cancel.",
    ]),
    ("help", ["help", "emergency", "police", "madad", "bachao", "danger"], [
        "🆘 If you're in danger, press **PANIC** in the sidebar: it shows **15** (Police), **1122** (Rescue) "
        "and **1043** (Women's Helpline). Move towards people and light if you can.",
    ]),
    ("reached", ["reached", "home", "ghar", "pohanch", "arrived", "made it"], [
        "Yayyy, you made it! 🎉 Proud of you. Drink some water and rest. 💙",
        "Shukar! 🐹 Glad you're home safe and sound. Let Ammi know too!",
    ]),
    ("thanks", ["thank", "shukriya", "thanks", "ty"], [
        "Anytime! That's what little brothers are for. 🐹",
        "Hehe, no need to thank me. I'm always here.",
    ]),
    ("greeting", ["hi", "hello", "salam", "assalam", "hey", "aoa"], [
        "Salam apa! 🐹 I'm Hammy, your little brother for the walk. How are you feeling?",
        "Hiii! Hammy here. 🐹 Tell me if anything feels off, or just talk to me while you walk.",
    ]),
]

FALLBACK = [
    "I'm listening. 🐹 Keep walking on the main road and tell me if anything feels off.",
    "Hmm, I didn't fully get that, but I'm here! You can tell me if you're scared, lost, or your battery is low.",
]


def detect_intent(message):
    text = message.lower()
    for mark in "!,.?":
        text = text.replace(mark, " ")
    text = f" {text} "
    for name, keywords, _ in INTENTS:
        for word in keywords:
            if len(word) <= 3:
                found = f" {word} " in text
            else:
                found = word in text
            if found:
                return name
    return None


def reply(message):
    intent = detect_intent(message)
    for name, _, answers in INTENTS:
        if name == intent:
            return random.choice(answers)
    return random.choice(FALLBACK)
