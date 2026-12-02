"""
Safe Route Lahore - Step 6: the web app (what you show in the live demo)
========================================================================

Run on your laptop:   streamlit run app.py
Live version:         deployed on share.streamlit.io from the GitHub repo.

WHAT THE USER DOES:
  1. Picks where they start and where they're going.
  2. Picks the time (6, 9 or 11 PM).
     (or clicks any dot on the map and presses "Start here" / "Go here").
  3. Taps the route pills in the map's corner to show or hide each option:
        Fastest       (red)    - shortest distance, ignores safety
        Balanced      (yellow) - a less-safe street counts as up to 4x longer
        Safety-first  (green)  - a less-safe street counts as up to 11x longer

The map is a custom component (map_component.py + map_frontend/) that stays
loaded the whole time: changing From / To / time only sends it new data, and
the routes GROW from the place picked last. No black flash, no reload.
"""

import os

import pandas as pd
import streamlit as st

from road_graph import build_graph
from routing import MODES, a_star, attach_risk, describe_route
from hammy_widget import hammy_widget
from map_component import route_line, safer_map, street_name, walk_notes
from safety_tools import battery_warning, checkin_panel, panic_button, start_checkin
from theme import apply_theme, sidebar_brand

ICON = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "icon.png")   # "S" drawn as a road
st.set_page_config(page_title="Safe Route Lahore", page_icon=ICON, layout="wide")
apply_theme()

# Each route option has a traffic-light colour: red = fastest (ignores safety),
# yellow = balanced, green = safety-first.
ROUTE_STYLE = {
    #  mode:          (colour,    emoji, line width)
    "fastest":       ("#e53935", "🟥", 9),
    "balanced":      ("#f5b301", "🟨", 6),
    "safety-first":  ("#1e9e55", "🟩", 4),
}
SLOT_NAMES = {"6 PM": "6pm", "9 PM": "9pm", "11 PM": "11pm"}
# The user can pick ANY hour. Our street data was measured at 6, 9 and 11 PM,
# so each hour uses the nearest measured time:
#   6 AM - 7:59 PM  -> 6 PM data  (shops open, streets busy)
#   8 PM - 9:59 PM  -> 9 PM data
#   10 PM - 5:59 AM -> 11 PM data (late night)
HOURS = [f"{h % 12 or 12} {'AM' if h < 12 else 'PM'}" for h in range(24)]


def hour_to_slot(hour_label):
    h = HOURS.index(hour_label)
    if 6 <= h < 20:
        return "6 PM"
    if 20 <= h < 22:
        return "9 PM"
    return "11 PM"


# Colours for the safety ranges (same traffic-light idea as the routes).
BAND_COLOUR = {"Safer": "#1e9e55", "Be careful": "#f5b301", "Risky": "#e53935", "Avoid": "#b71c1c", "-": "#8a8a92"}


@st.cache_data
def load_risk():
    return pd.read_csv("segment_risk.csv")


# ---------------- sidebar: the user's choices ----------------
nodes = sorted(build_graph().nodes)
st.session_state.setdefault("from_sel", "Sir Syed / first side road")
st.session_state.setdefault("to_sel", "Tehzeeb Bakers (MM Alam)")

# A click on the map ("Start here" / "Go here") arrives as the map's value.
# Apply it BEFORE the dropdowns are drawn, so they show the new place.
click = st.session_state.get("safer_map")
if click and click.get("nonce") != st.session_state.get("last_click"):
    st.session_state.last_click = click["nonce"]
    st.session_state["from_sel" if click["action"] == "from" else "to_sel"] = click["place"]


def swap_places():
    st.session_state.from_sel, st.session_state.to_sel = st.session_state.to_sel, st.session_state.from_sel


# The sidebar fits on one screen (no scrolling): the walk, contacts and check-in
# are tabs you switch between, and the SOS card is always visible under them.
with st.sidebar:
    sidebar_brand()
    walk_tab, contacts_tab, checkin_tab = st.tabs(["Walk", "Contacts", "Check-in"])
    with walk_tab, st.container(key="card_plan"):
        start = st.selectbox("From", nodes, key="from_sel")
        goal = st.selectbox("To", nodes, key="to_sel")
        st.button("⇅ Swap", on_click=swap_places, use_container_width=True)
        hour_label = st.select_slider("Time", HOURS, value="11 PM")
        slot_label = hour_to_slot(hour_label)
    sos_box = st.container(key="card_sos")      # filled in below, once we know the last location
    st.markdown('<div class="side-foot"><b>Synthetic</b> data · CSC 241 prototype. '
                'Real danger: call <b>15</b>.</div>', unsafe_allow_html=True)

# Which end should the routes grow from? The one the user changed last.
prev = st.session_state.get("prev_pair")
if prev and goal != prev[1] and start == prev[0]:
    st.session_state.grow_from = "goal"
elif prev and start != prev[0]:
    st.session_state.grow_from = "start"
st.session_state.prev_pair = (start, goal)
grow_from = st.session_state.get("grow_from", "start")

segment_risk = load_risk()


# ---------------- compute every route ----------------
# Cached: the same From / To / time is only computed once.
@st.cache_data
def compute_routes(start, goal, slot):
    G = attach_risk(build_graph(), load_risk(), slot)
    out = {}
    for mode, weight in MODES.items():
        path, _ = a_star(G, start, goal, weight)
        info = describe_route(G, path)
        out[mode] = {"path": path, "info": info, "shape": route_line(G, path)}
    notes = walk_notes(G, out["safety-first"]["path"], slot.upper().replace("PM", " PM"))
    # "Where you are now" for the demo: the street halfway along the balanced route.
    p = out["balanced"]["path"]
    mid = G[p[max(0, len(p) // 2 - 1)]][p[max(1, len(p) // 2)]]
    here = (street_name(mid["segment_id"]), mid["band"])
    return out, notes, here


@st.cache_data
def map_basics():
    """Things the map needs once: every junction and every street shape."""
    G = build_graph()
    places = [{"name": n, "pos": list(G.nodes[n]["pos"])} for n in sorted(G.nodes)]
    streets = [[list(p) for p in d["shape"]] for *_, d in G.edges(data=True)]
    return places, streets, list(G.nodes["Hafeez road bend"]["pos"])


places, streets, centre = map_basics()
pos = {p["name"]: p["pos"] for p in places}
same_place = start == goal
if same_place:
    routes, notes = {m: {"path": [start], "info": {"length_m": 0, "avg_risk": 0.0, "avg_safety": 1.0, "band": "-", "segments": []},
                         "shape": []} for m in MODES}, []
    here = (start, "-")
else:
    routes, notes, here = compute_routes(start, goal, SLOT_NAMES[slot_label])

# ---------------- safety tools (simulated) ----------------
# "Last known location" for the demo: halfway along the balanced route.
balanced_shape = routes["balanced"]["shape"]
last_location = tuple(balanced_shape[len(balanced_shape) // 2]) if balanced_shape else tuple(pos[start])

with sos_box:
    st.markdown('<div class="card-h sos">Emergency</div>', unsafe_allow_html=True)
    panic_button(last_location)
    st.markdown('<div class="hotlines"><span><b>15</b> Police</span><span><b>1122</b> Rescue</span>'
                '<span><b>1043</b> Women\'s</span></div>'
                '<div class="sos-small">This will call all your contacts that you have given us and forward your '
                'location to every nearby facility for security.</div>', unsafe_allow_html=True)
with contacts_tab, st.container(key="card_contacts"):
    contacts_text = st.text_input("Who should know where you are?", "Ammi, Best friend",
                                  help="Separate names with commas.")
    st.markdown('<div class="card-p">🔒 Never saved or uploaded.</div>', unsafe_allow_html=True)
st.session_state.contacts = [c.strip() for c in contacts_text.split(",") if c.strip()]
with checkin_tab, st.container(key="card_checkin"):
    st.markdown('<div class="card-p">Off route? Hammy asks if you\'re okay. No answer: your contacts, '
                'then the PSCA Women Safety app, are alerted.</div>', unsafe_allow_html=True)
    battery = st.slider("Phone battery", 0, 100, 80, format="%d%%",
                        help="Simulated. At 15% your location is shared automatically.")
    fast = st.toggle("Fast demo (10 s)", value=True)
    if st.button("Test: I went off route", use_container_width=True):
        start_checkin(fast)

# Alerts live in one fixed, floating box, so showing or hiding one never
# moves (or reloads) the map, and the page still fits on one screen.
with st.container(key="alerts"):     # floats in the top-right corner, never pushes the map down
    battery_warning(battery, last_location)
    checkin_panel(last_location)

# ---------------- map ----------------
map_data = {
    "routes": [{"mode": m, "label": m.capitalize(), "colour": ROUTE_STYLE[m][0], "width": ROUTE_STYLE[m][2],
                "length_m": routes[m]["info"]["length_m"], "avg_safety": routes[m]["info"]["avg_safety"],
                "band": routes[m]["info"]["band"], "shape": [list(p) for p in routes[m]["shape"]]}
               for m in MODES],
    "start": {"name": start, "pos": pos[start]},
    "goal": {"name": goal, "pos": pos[goal]},
    "grow_from": grow_from,
    "slot": slot_label,
    "centre": centre,
    "places": places,
    "streets": streets,
    "walk_notes": notes,
    "contacts": st.session_state.contacts,
    "message": "Pick two different places 🙂" if same_place else "",
}

# Layout (no scrolling): the map fills the middle column. The right column has
# three small tabs on top (distance, time & risk, battery & place) and Hammy below.
middle, right = st.columns([1.75, 1], gap="medium")
with middle:
    safer_map(map_data, height=560)   # the map stretches itself to fit the screen

with right:
    with st.container(key="info_box"):
        dist_tab, risk_tab, phone_tab = st.tabs(["Distance", "Time & risk", "Battery & place"])
    hammy_widget()


def chip(band):
    """A small coloured label: green Safer, yellow Be careful, red Risky / Avoid."""
    return f'<span class="chip-band" style="background:{BAND_COLOUR.get(band, "#8a8a92")}">{band}</span>'


NAMES = {m: m.capitalize() for m in MODES}

# Tab 1: distance, and which route you picked.
with dist_tab:
    chosen = st.radio("Route", list(MODES), index=2, horizontal=True, key="chosen_route",
                      format_func=lambda m: NAMES[m], label_visibility="collapsed")
    info = routes[chosen]["info"]
    rows = "".join(f'<div class="row{" on" if m == chosen else ""}"><span>{ROUTE_STYLE[m][1]} {NAMES[m]}</span>'
                   f'<b>{routes[m]["info"]["length_m"]} m</b></div>' for m in MODES)
    st.markdown(f'<div class="info"><div class="big">{ROUTE_STYLE[chosen][1]} {NAMES[chosen]} · '
                f'{info["length_m"] / 1000:.2f} km</div>'
                f'<div class="sub">{start} → {goal}</div>{rows}</div>', unsafe_allow_html=True)

# Tab 2: time, and the risk of each route at that time (risk = 1 - safety score).
with risk_tab:
    rows = "".join(f'<div class="row"><span>{ROUTE_STYLE[m][1]} {NAMES[m]}</span>'
                   f'<span><b>{round((1 - routes[m]["info"]["avg_safety"]) * 100)}% risk</b> '
                   f'{chip(routes[m]["info"]["band"])}</span></div>' for m in MODES)
    st.markdown(f'<div class="info"><div class="big">⏰ {hour_label}</div>'
                f'<div class="sub">Uses our {slot_label} street data</div>{rows}</div>', unsafe_allow_html=True)

# Tab 3: phone battery, and the street you are on now (coloured by how safe it is).
with phone_tab:
    batt_col = "#1e9e55" if battery > 30 else "#f5b301" if battery > 15 else "#e53935"
    st.markdown(f'<div class="info"><div class="big">🔋 {battery}%</div>'
                f'<div class="bar"><div style="width:{battery}%;background:{batt_col}"></div></div>'
                f'<div class="sub" style="margin-top:10px">📍 You are on</div>'
                f'<div class="here" style="border-color:{BAND_COLOUR.get(here[1], "#8a8a92")}">'
                f'{here[0][0].upper() + here[0][1:]} {chip(here[1])}</div></div>', unsafe_allow_html=True)
