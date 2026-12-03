import json
import os
import time

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from ai import (DATA, FALLBACK, INTENTS, MODES, a_star, attach_risk, build_graph,
                describe_route)

WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")


CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700&display=swap');


:root { --plum: #6b2f55; --plum-dark: #4e2140; --plum-tint: #3a2532; --bg: #1f1f23; --road: #2b2b2f; --card: #2b2b30; --card2: #35353b;
        --navy: #ececf0; --navy-soft: #a6a6ae; --line: #3a3a41; --sos: #e02b2b; --teal: #22a05a; --amber: #d98a00; }

html, body, .stApp, .stMarkdown, p, label, li, input, textarea, button { font-family: "Poppins", system-ui, sans-serif; }
h1, h2, h3, h4, h5, [data-testid="stHeading"] *, .stTabs button p { font-family: "Poppins", sans-serif !important; font-weight: 600 !important; }
.stApp { background: var(--bg); }


[data-stale="true"], .stale-element { opacity: 1 !important; transition: none !important; }


[data-testid="stSidebar"] { background: #141416; border-right: 1px solid var(--line); }
[data-testid="stSidebar"] [data-testid="stHeading"] h1 { font-size: 1.4rem; }
[data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"] > div,
[data-testid="stSidebar"] .stTextInput input { border-radius: 10px; border: 1px solid var(--line); background: var(--card2); }


.stButton > button { border-radius: 12px; font-weight: 600; border: 1.5px solid var(--plum); color: var(--navy);
  background: var(--card2); transition: transform .12s, background .15s; }
.stButton > button:hover { transform: translateY(-1px); background: var(--plum-tint); border-color: var(--plum); color: var(--navy); }
.stButton > button[kind="primary"] { background: var(--plum); color: #fff; border: none; box-shadow: 0 6px 14px rgba(0, 0, 0, .35); }
.stButton > button[kind="primary"]:hover { background: var(--plum-dark); color: #fff; }
.stButton > button[kind="primary"] p { color: #fff; }


[data-testid="stSlider"] [role="slider"] { background: var(--plum) !important; box-shadow: 0 0 0 4px rgba(118, 56, 94, .18) !important; }


.stTabs [role="tablist"] { gap: 10px; border-bottom: none !important; box-shadow: none !important; }
.stTabs [role="tab"] { background: var(--card); border-radius: 10px !important; padding: 7px 22px !important; height: auto !important;
  border: 1.5px solid var(--plum) !important; }
.stTabs [role="tab"] p { font-size: .95rem !important; color: var(--navy) !important; }
.stTabs [role="tab"][aria-selected="true"] { background: var(--plum); }
.stTabs [role="tab"][aria-selected="true"] p { color: #fff !important; }
.stTabs [role="tab"]::after, .stTabs [role="tab"]::before { display: none !important; }
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] { display: none !important; }


[data-testid="stAlert"], [data-testid="stDataFrame"], [data-testid="stExpander"] { border-radius: 14px; }
[data-testid="stExpander"] { background: var(--card); border: 1px solid var(--line); }

.block-container { padding-top: 0.8rem !important; padding-bottom: 0 !important; }
[data-testid="stHeader"] { display: none; }
.stTabs [role="tabpanel"] { padding-top: 0.6rem; }
[data-testid="stMainBlockContainer"] > div { gap: 0.6rem; }


.sky { position: relative; overflow: hidden; border-radius: 18px; padding: 14px 24px; margin-bottom: 4px; color: #fff; background: #000;
       display: flex; align-items: center; gap: 16px; flex-wrap: wrap;
       box-shadow: 0 10px 26px rgba(0, 0, 0, .45); border: 1px solid var(--line); }
.sky h1 { font-family: "Poppins", sans-serif !important; font-weight: 700 !important; margin: 0; padding: 0; font-size: 2.1rem;
          color: #fff; line-height: 1.15; white-space: nowrap; }
.sky p { margin: 0; font-size: .92rem; opacity: .95; flex: 1; min-width: 200px; }
.sky .chip { display: inline-block; margin-right: 44px; background: rgba(255,255,255,.08); border: 1px solid rgba(255,255,255,.2);
             border-radius: 10px; padding: 4px 12px; font-weight: 500; font-size: .82rem; }
.sky .moon { position: absolute; right: 18px; top: 50%; transform: translateY(-50%); font-size: 30px; filter: drop-shadow(0 0 16px rgba(255,236,170,.8)); }
.sky .star { position: absolute; width: 3px; height: 3px; border-radius: 50%; background: #fff;
             animation: twinkle 2.4s ease-in-out infinite alternate; }
@keyframes twinkle { from { opacity: .15; transform: scale(.6); } to { opacity: 1; transform: scale(1.2); } }
.sky.s6pm  { background: linear-gradient(120deg, #2b2b2f 0%, #151517 100%); }
.sky.s9pm  { background: linear-gradient(120deg, #222225 0%, #0f0f11 100%); }
.sky.s11pm { background: linear-gradient(120deg, #18181a 0%, #000000 100%); }
@media (max-width: 640px) { .sky h1 { font-size: 1.4rem; } .sky .moon { font-size: 24px; right: 12px; } .sky .chip { display: none; } }


[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] { padding-top: .8rem; padding-bottom: .4rem; }
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap: .55rem; }

[data-testid="stSidebar"] .stTabs [role="tablist"] { gap: 6px; }
[data-testid="stSidebar"] .stTabs [role="tab"] { padding: 3px 0 !important; flex: 1; justify-content: center; border-radius: 8px !important; }
[data-testid="stSidebar"] .stTabs [role="tab"] p { font-size: .74rem !important; }
[data-testid="stSidebar"] .stTabs [role="tabpanel"] { padding-top: .45rem; }
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] { margin-bottom: 0; min-height: 0; }
[data-testid="stSidebarHeader"] { display: none; }
[data-testid="stSidebar"] { min-width: 330px !important; max-width: 330px !important; }
[class*="st-key-card_"] [data-testid="stMarkdownContainer"] p { margin-bottom: 0; }
[class*="st-key-card_"] .stElementContainer:has(.card-h) { margin-bottom: 2px; }
.brand { display: flex; align-items: center; gap: 12px; margin: 0 0 8px; }
.brand .logo { width: 48px; height: 48px; border-radius: 14px; flex: none; box-shadow: 0 6px 14px rgba(0, 0, 0, .4); }
.brand .name { white-space: nowrap; font: 700 1.42rem "Poppins", sans-serif; letter-spacing: -.01em; color: var(--navy); line-height: 1.1; }
.brand .tag { font-size: .78rem; color: var(--navy-soft); font-weight: 500; }

[class*="st-key-card_"] { background: var(--card); border: 1px solid var(--line); border-radius: 16px; padding: 14px 16px 12px;
  box-shadow: 0 3px 12px rgba(0, 0, 0, .25); gap: .55rem; }

.card-h { display: block; text-align: center; font: 500 .9rem "Poppins", sans-serif; color: #fff; background: var(--plum);
  border-radius: 8px; padding: 5px 10px; margin-bottom: 8px; }
.card-p { font-size: .8rem; color: var(--navy-soft); line-height: 1.45; padding-bottom: 6px; }
[class*="st-key-card_"] label p { font-weight: 600 !important; color: var(--navy) !important; font-size: .84rem !important; }


.st-key-card_sos { border: 1px solid #5a2a2a; background: var(--card); }
.card-h.sos { background: none; color: var(--navy); text-align: left; padding: 0; font-weight: 600; font-size: 1rem;
  display: flex; align-items: center; gap: 8px; }
.card-h.sos::before { content: ""; width: 10px; height: 10px; border-radius: 50%; background: var(--sos);
  box-shadow: 0 0 0 4px rgba(224, 43, 43, .18); }
.st-key-panic { display: flex; justify-content: center; padding: 16px 0 14px; }
.st-key-panic > div, .st-key-panic .stButton { width: 100% !important; display: flex !important; justify-content: center; }
.st-key-panic button { width: 124px !important; height: 124px !important; min-height: 124px; border-radius: 50% !important; margin: 0 auto !important; flex: none;
  background: radial-gradient(circle at 50% 40%, #f04848 0%, var(--sos) 70%) !important; border: none !important;
  box-shadow: 0 0 0 9px rgba(224, 43, 43, .16), 0 0 0 18px rgba(224, 43, 43, .08), 0 10px 22px rgba(224, 43, 43, .35) !important;
  animation: sosPulse 2.2s ease-in-out infinite; }
.st-key-panic button:hover { background: #c81f1f !important; }
.st-key-panic button p { font-weight: 500 !important; font-size: .78rem !important; color: #fff !important; line-height: 1.3; white-space: normal; padding: 0 14px; opacity: .92; }
.st-key-panic button p::before { content: "SOS"; display: block; font-size: 2rem; font-weight: 700; letter-spacing: .04em; line-height: 1.05; opacity: 1; }
@keyframes sosPulse { 50% { box-shadow: 0 0 0 12px rgba(224, 43, 43, .14), 0 0 0 22px rgba(224, 43, 43, .06), 0 10px 22px rgba(224, 43, 43, .35); } }

.hotlines { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; }
.hotlines span { background: var(--card2); border-radius: 10px; padding: 5px 4px; font-size: .72rem; color: var(--navy-soft);
  text-align: center; line-height: 1.25; }
.hotlines b { display: block; color: #ff5a5a; font-size: 1rem; }
.hotlines b::before { content: "📞 "; font-size: .8rem; }
.side-foot { font-size: .72rem; color: var(--navy-soft); margin-top: 0; line-height: 1.35; }


.alert { display: flex; gap: 12px; align-items: flex-start; background: var(--card); border-radius: 16px; padding: 12px 16px;
  border: 1px solid var(--line); box-shadow: 0 4px 14px rgba(0, 0, 0, .25); margin-bottom: 4px; }
.alert .al-icon { flex: none; width: 36px; height: 36px; border-radius: 50%; display: flex; align-items: center; justify-content: center;
  font-weight: 700; color: #fff; background: var(--teal); font-size: 16px; }
.alert .al-title { font: 600 .98rem "Poppins", sans-serif; color: var(--navy); }
.alert .al-body { font-size: .85rem; color: var(--navy-soft); line-height: 1.45; }
.alert .al-foot { font-size: .74rem; color: #8a8a92; margin-top: 4px; }
.alert.caution .al-icon { background: #f5a524; }
.alert.urgent { background: #331f22; border-color: #5a2a2a; } .alert.urgent .al-icon { background: var(--sos); }
.steps { list-style: none; padding: 0; margin: 6px 0; }
.steps li { display: flex; align-items: center; gap: 10px; padding: 8px 0; border-bottom: 1px solid var(--line); color: var(--navy); font-size: .9rem; flex-wrap: wrap; }
.steps .num { min-width: 46px; text-align: center; font-weight: 700; color: #fff; background: var(--sos); border-radius: 8px; padding: 2px 6px; }
.steps .ok { margin-left: auto; color: var(--teal); font-weight: 600; font-size: .8rem; }
.calm-note { background: var(--plum-tint); color: var(--navy); border-radius: 12px; padding: 10px 12px; font-size: .86rem; font-weight: 500; }

.st-key-alerts { position: fixed; top: 14px; right: 22px; width: min(470px, calc(100vw - 32px)); z-index: 999990; gap: .5rem; }
.st-key-alerts:has(.alert) { background: var(--card); border-radius: 18px; padding: 10px 12px 12px;
  box-shadow: 0 18px 44px rgba(0, 0, 0, .5); border: 1px solid var(--line); }
.st-key-alerts .alert { box-shadow: none; border: none; margin: 0; }
.st-key-alerts button[kind="primary"] { background: var(--sos) !important; box-shadow: 0 8px 18px rgba(224, 43, 43, .3) !important; }
.st-key-alerts button[kind="secondary"] { background: var(--card2); }
.st-key-alerts [data-testid="stProgress"] div[role="progressbar"] > div > div { background: var(--sos); }
[data-testid="stDialog"] [role="dialog"] { border-radius: 20px; background: var(--card); }
[data-testid="stDataFrame"] { border: 1px solid var(--line); }


.strip { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 10px; margin-bottom: 2px; }
.stat { display: flex; gap: 10px; align-items: center; background: var(--card); border: 1px solid var(--line); border-radius: 14px;
  padding: 9px 12px; box-shadow: 0 3px 12px rgba(0, 0, 0, .25); min-width: 0; }
.stat .ic { flex: none; width: 36px; height: 36px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 17px;
  background: var(--card2) !important; }
.stat .k { font-size: .68rem; font-weight: 600; color: var(--navy-soft); text-transform: uppercase; letter-spacing: .04em; }
.stat .v { font: 600 .98rem "Poppins", sans-serif; color: var(--navy); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.stat .s { font-size: .72rem; color: var(--navy-soft); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.stat > div:last-child { min-width: 0; }
@media (max-width: 900px) { .strip { grid-template-columns: repeat(2, minmax(0, 1fr)); } }


.block-container { padding-top: 1rem !important; padding-left: 1.5rem !important; padding-right: 1.5rem !important; max-width: none !important; }
.st-key-info_box { height: 262px !important; max-height: 262px !important; flex: 0 0 262px !important; overflow: hidden; }
.st-key-info_box .stTabs [role="tablist"] { gap: 6px; }
.st-key-info_box .stTabs [role="tab"] { padding: 3px 0 !important; flex: 1; justify-content: center; border-radius: 8px !important; }
.st-key-info_box .stTabs [role="tab"] p { font-size: .74rem !important; }
.st-key-info_box .stTabs [role="tabpanel"] { padding-top: .5rem; }
.st-key-info_box .strip { grid-template-columns: 1fr; gap: 6px; }
.st-key-info_box .stat { padding: 6px 10px; gap: 10px; border-radius: 12px; }
.st-key-info_box .stat .ic { width: 28px; height: 28px; font-size: 14px; }
.st-key-info_box .stat > div:last-child { display: grid; grid-template-columns: max-content minmax(0, 1fr); column-gap: 8px; align-items: baseline; width: 100%; }
.st-key-info_box .stat .k { grid-column: 1 / -1; font-size: .62rem; }
.st-key-info_box .stat .v { font-size: .86rem; }
.st-key-info_box .stat .s { font-size: .68rem; text-align: right; }
table.rt { width: 100%; border-collapse: collapse; font-size: .78rem; color: var(--navy); background: var(--card);
  border-radius: 12px; overflow: hidden; margin-bottom: 4px; }
table.rt th { text-align: left; font-weight: 600; color: var(--navy-soft); font-size: .68rem; text-transform: uppercase; letter-spacing: .03em; }
table.rt th, table.rt td { padding: 5px 9px; border-bottom: 1px solid var(--line); }
table.rt tr:last-child td { border-bottom: none; }
.small-note { font-size: .74rem; color: var(--navy-soft); margin: 2px 0 4px; }
.paths { font-size: .76rem; color: var(--navy-soft); line-height: 1.55; }
.paths b { color: var(--navy); font-weight: 600; }
ul.how { margin: 0; padding: 12px 14px 12px 28px; background: var(--card); border: 1px solid var(--line); border-radius: 14px;
  font-size: .8rem; line-height: 1.45; color: var(--navy-soft); }
ul.how li { margin-bottom: 6px; } ul.how b { color: var(--navy); font-weight: 600; }


.st-key-card_plan { gap: .3rem !important; padding-top: 10px !important; }
.st-key-card_plan [data-testid="stWidgetLabel"] p { font-size: .76rem !important; }
.st-key-card_plan .stButton button { min-height: 32px; padding: 2px 10px; }
.st-key-card_plan [data-testid="stSlider"] { padding-bottom: 4px; }

.sos-small { font-size: .6rem; line-height: 1.3; color: var(--navy-soft); text-align: center; margin-top: 6px; }

.info { background: var(--card); border: 1px solid var(--line); border-radius: 14px; padding: 10px 12px; }
.info .big { font: 600 1.05rem "Poppins", sans-serif; color: var(--navy); }
.info .sub { font-size: .72rem; color: var(--navy-soft); margin-bottom: 6px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.info .row { display: flex; justify-content: space-between; align-items: center; font-size: .76rem; color: var(--navy-soft);
  padding: 4px 6px; border-radius: 8px; }
.info .row b { color: var(--navy); font-weight: 600; }
.info .row.on { background: var(--card2); color: var(--navy); }
.chip-band { display: inline-block; color: #fff; font-size: .64rem; font-weight: 600; border-radius: 6px; padding: 1px 6px; margin-left: 4px; }
.info .bar { height: 8px; background: var(--card2); border-radius: 6px; overflow: hidden; margin-top: 6px; }
.info .bar div { height: 100%; border-radius: 6px; }
.info .here { border-left: 4px solid; padding: 6px 10px; background: var(--card2); border-radius: 8px; font-size: .86rem; color: var(--navy); font-weight: 600; }
.st-key-info_box [data-testid="stRadio"] { margin-bottom: -6px; }
[data-testid="stSliderThumbValue"], [data-testid="stSliderThumbValue"] * { color: var(--navy) !important; font-weight: 600; }
.st-key-info_box [data-testid="stRadio"] label p { font-size: .74rem !important; }
</style>
"""

def apply_theme():
    st.markdown(CSS, unsafe_allow_html=True)


def _icon_uri():
    import base64
    import os
    path = os.path.join(WEB, "icon.svg")
    with open(path, "rb") as f:
        return "data:image/svg+xml;base64," + base64.b64encode(f.read()).decode()


def sidebar_brand():
    st.markdown(f'<div class="brand"><img class="logo" src="{_icon_uri()}" alt="Safe Route logo"><div>'
                '<div class="name">Safe Route Lahore</div></div></div>', unsafe_allow_html=True)


def summary_strip(routes, same_place, slot_label, contacts, battery, worst=None):
    if same_place:
        cards = [("🧭", "#efeaff", "Plan your walk", "Pick two places", "From and To are the same")]
    else:
        safe, fast = routes["safety-first"]["info"], routes["fastest"]["info"]
        extra = safe["length_m"] - fast["length_m"]
        cards = [
            ("🛡️", "#efeaff", "Safety-first route", f"{safe['length_m'] / 1000:.2f} km",
             f"+{extra} m vs fastest" if extra > 0 else "Same as the fastest way"),
            ("📈", "#e6f7f3", f"Safety at {slot_label}", f"{safe['avg_safety']:.2f} · {safe['band']}",
             f"Fastest way: {fast['avg_safety']:.2f} · {fast['band']}"),
            ("⚠️", "#fff3dc", "Take care on", (worst[0][0].upper() + worst[0][1:]) if worst else "-", worst[1] if worst else ""),
        ]
    who = ", ".join(contacts) if contacts else "No contacts yet"
    cards.append(("👥", "#efeaff", "Watching over you", who, f"Phone battery {battery}%"))
    html = "".join(f'<div class="stat"><div class="ic" style="background:{bg}">{ic}</div><div>'
                   f'<div class="k">{k}</div><div class="v">{v}</div><div class="s">{sub}</div></div></div>'
                   for ic, bg, k, v, sub in cards)
    st.markdown(f'<div class="strip">{html}</div>', unsafe_allow_html=True)

EMERGENCY_NUMBERS = [
    ("15", "Police"),
    ("1122", "Rescue / ambulance"),
    ("1043", "Punjab Women's Helpline"),
]


def _contacts():
    return st.session_state.get("contacts") or ["Ammi", "Best friend"]


def _location_text(location):
    lat, lon = location
    return f"{lat:.5f}, {lon:.5f} (Gulberg III)"


def alert_card(level, icon, title, body, foot=""):
    foot_html = f'<div class="al-foot">{foot}</div>' if foot else ""
    st.markdown(f'<div class="alert {level}"><div class="al-icon">{icon}</div>'
                f'<div class="al-text"><div class="al-title">{title}</div>'
                f'<div class="al-body">{body}</div>{foot_html}</div></div>', unsafe_allow_html=True)


@st.dialog("Emergency alert", width="small")
def _panic_dialog(location):
    alert_card("urgent", "🆘", "Help is being alerted",
               "In the real app, all of this happens the moment you press the button.")
    steps = "".join(f'<li><span class="num">{number}</span> {name} <span class="ok">calling…</span></li>'
                    for number, name in EMERGENCY_NUMBERS)
    st.markdown(f'<ul class="steps">{steps}<li><span class="num">📍</span> Live location sent to '
                f'<b>{", ".join(_contacts())}</b><br><small>{_location_text(location)}</small></li></ul>',
                unsafe_allow_html=True)
    st.markdown('<div class="calm-note">Stay where it is lit and people are around. '
                'Keep the call open. Help knows where you are.</div>', unsafe_allow_html=True)
    st.caption("Simulation only: nobody was actually called or messaged.")


def panic_button(location):
    if st.button("PANIC: get help now", type="primary", use_container_width=True, key="panic"):
        _panic_dialog(location)


def _reset_checkin():
    st.session_state.checkin = None


@st.fragment(run_every=1)
def checkin_panel(location):
    state = st.session_state.get("checkin")
    if state is None:
        return
    wait = state["wait"]
    elapsed = time.time() - state["started"]

    if state.get("answered"):
        alert_card("calm", "✓", "Glad you're okay",
                   "Hammy keeps watching your route. Nobody was alerted.")
        if st.button("Close", key="close_ok"):
            _reset_checkin()
            st.rerun()
        return

    if elapsed < wait:
        alert_card("caution", "!", "You've left your route. Are you okay?",
                   f"If you don't answer in <b>{int(wait - elapsed)} s</b>, your trusted contacts "
                   f"({', '.join(_contacts())}) get your last location.")
        st.progress(elapsed / wait)
    elif elapsed < 2 * wait:
        alert_card("urgent", "📍", "No answer: trusted contacts alerted",
                   f"{', '.join(_contacts())} received your last known location: {_location_text(location)}. "
                   f"The PSCA Women Safety app is alerted in <b>{int(2 * wait - elapsed)} s</b>.")
        st.progress((elapsed - wait) / wait)
    else:
        alert_card("urgent", "🚨", "PSCA Women Safety app alerted",
                   f"Punjab Safe Cities has your last known location: {_location_text(location)}.",
                   "Simulation only: no real alert was sent.")
    c1, c2, c3 = st.columns([1, 1, 1])
    if elapsed < 2 * wait:
        if c1.button("✓ I'm okay", key="ok", use_container_width=True):
            state["answered"] = True
            st.rerun(scope="fragment")
        if c2.button("🆘 I need help", key="help", type="primary", use_container_width=True):
            state["started"] -= 2 * wait
            st.rerun(scope="fragment")
    elif c1.button("End demo", key="end_checkin", use_container_width=True):
        _reset_checkin()
        st.rerun()


def start_checkin(fast):
    st.session_state.checkin = {"started": time.time(), "wait": 10 if fast else 60}


def battery_warning(battery, location):
    if battery <= 15:
        alert_card("urgent", "🔋", f"Battery {battery}%: location shared",
                   f"Your last location ({_location_text(location)}) was shared with "
                   f"{', '.join(_contacts())} automatically. Once your phone dies, Safe Route can't help, "
                   "so please charge it or tell someone where you are.")
    elif battery <= 30:
        alert_card("caution", "🔋", f"Battery {battery}%: please charge soon",
                   "If your phone dies, the app can't watch over your route or alert anyone.")

_map = components.declare_component("safer_map", path=WEB)

STREET_NAMES = {
    "MB": "Main Boulevard", "SS": "Sir Syed Road", "DG": "Dopatta Gali", "MM": "MM Alam Road",
    "TP": "Tipu Road", "HT": "Hafeez Centre road", "NJ": "Noor Jahan Road", "TQ": "Tariq Road",
    "CR": "the north curve road", "L": "the side lane",
}


# Real shops and spots (from OpenStreetMap) shown instead of junction names.
SPOT = {
    "Main Blvd / North curve": "Gulberg Centre", "Main Blvd / L8": "Samba Bank",
    "Hafeez Centre": "Hafeez Centre", "Main Blvd / L9": "Pace Mall",
    "Main Blvd / Noor Jahan": "Big City Tower", "Sir Syed / North curve": "Sapphire",
    "Sir Syed / first side road": "Molecule Coffee", "Sir Syed / L8": "Ambassador Travel",
    "Sir Syed / Hafeez road": "Askari Bank", "Sir Syed / L9": "Bank Al Habib",
    "Sir Syed south end": "Aashiana Shopping Centre", "Crumble (MM Alam)": "Cafe Zouk",
    "Junaid Jamshed (MM Alam)": "Blue Mall", "MM Alam middle": "Sana Safinaz",
    "Tehzeeb Bakers (MM Alam)": "Pizza Hut", "MM Alam / Tariq Road": "Hardee's",
    "MM Alam roundabout": "Hussain Chowk", "Tipu Road north": "Tipu Road (north)",
    "Tipu Road middle": "Tipu Road (middle)", "Tipu Road south": "Gourmet Bakers",
    "Dopatta Gali top": "CIN International", "Dopatta Gali / L11": "Dopatta Gali (north)",
    "Dopatta Gali / Hafeez road": "JS Bank", "Dopatta Gali / L10": "Dopatta Gali (south)",
    "Parking loop": "Liberty Market", "Hafeez road bend": "First Women Bank",
    "Lane junction (L10/L12)": "Back lane, Tariq Road", "Tariq Road bend": "Liberty Plaza",
    "Noor Jahan first junction": "H. Karim Buksh", "Dopatta Gali / Noor Jahan": "Benazir Kulfa",
    "Noor Jahan / L14": "Gully Bites",
}
SHOP_ICON = {"mall": "🏬", "marketplace": "🛍️", "clothes": "👗", "bank": "🏦", "fuel": "⛽", "cafe": "☕",
             "coffee": "☕", "fast_food": "🍔", "bakery": "🥐", "ice_cream": "🍦", "supermarket": "🛒"}


def spot(node):
    return SPOT.get(node, node)


@st.cache_data
def shops_for_map(streets):
    points = [p for line in streets for p in line]
    near = lambda a: min(((a[0] - b[0]) * 111000) ** 2 + ((a[1] - b[1]) * 95000) ** 2 for b in points) < 45 ** 2
    with open(os.path.join(DATA, "shops.json")) as f:
        rows = json.load(f)
    seen, out = set(), []
    for r in rows:
        icon = SHOP_ICON.get(r["kind"].replace("shop:", ""))
        name = r["name_en"] or r["name"]
        if icon and name.lower() not in seen and near((r["lat"], r["lon"])):
            seen.add(name.lower())
            out.append({"name": name, "icon": icon, "pos": [r["lat"], r["lon"]]})
    return out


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

GREETING = "Hi apa! I am here to accompany you like a lil brother."

HTML = r"""
<!doctype html>
<html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
  :root { --card:#2b2b30; --ink:#ececf0; --muted:#a6a6ae; --me:#4e2140; --him:#35353b; --accent:#ececf0; --rose:#6b2f55; }
  * { box-sizing:border-box; font-family:"Poppins", system-ui, sans-serif; }
  body { margin:0; background:transparent; color:var(--ink); }
  .wrap { display:flex; flex-direction:column; gap:4px; }
  #stage { width:100%; height:260px; flex:none; overflow:hidden; position:relative; border-radius:26px;
           background: transparent; }
  #stage canvas { display:block; }
  #name { position:absolute; top:12px; left:14px; font:600 14px "Poppins", sans-serif; color:var(--accent);
          background:#141416; border-radius:10px; padding:3px 12px; box-shadow:0 4px 12px rgba(0,0,0,.35); }
  #status { display:none; position:absolute; bottom:10px; left:0; right:0; text-align:center; font:600 13px "Poppins", sans-serif; color:var(--muted); }
  #bubble { position:absolute; top:12px; right:10px; max-width:40%; background:#35353b; color:var(--ink); border-radius:18px 18px 4px 18px; padding:7px 11px;
            font-size:12px; font-weight:700; box-shadow:0 6px 16px rgba(0,0,0,.35); opacity:0; transform:translateY(6px) scale(.95);
            transition:opacity .25s, transform .25s; pointer-events:none; }
  #bubble.on { opacity:1; transform:none; }
  .chat { background:var(--card); border-radius:22px; padding:12px; box-shadow:0 8px 24px rgba(0,0,0,.3); border:1px solid #3a3a41;
          flex:1; display:flex; flex-direction:column; min-width:0; }
  #log { flex:none; overflow-y:auto; height:120px; padding:4px; scroll-behavior:smooth; }
  .msg { padding:8px 12px; border-radius:16px; margin:5px 0; max-width:90%; line-height:1.4; font-size:12.5px; animation:in .25s ease-out; }
  @keyframes in { from { opacity:0; transform:translateY(6px) } to { opacity:1; transform:none } }
  .him { background:var(--him); border-bottom-left-radius:4px; }
  .me { background:var(--me); margin-left:auto; border-bottom-right-radius:4px; }
  .row { display:flex; gap:6px; margin-top:8px; }
  input { flex:1; min-width:0; padding:10px 14px; border-radius:10px; border:1px solid #3a3a41; background:#35353b; color:var(--ink); font-size:14px; outline:none; }
  input:focus { border-color:#6b2f55; }
  input::placeholder { color:#8a8a92; }
  button { border:none; border-radius:999px; width:42px; height:42px; cursor:pointer; font-size:17px; color:white; flex:none;
           background:#6b2f55; transition:transform .12s; }
  button:hover { transform:scale(1.06); }
  button.mic { background:#4e2140; }
  button.mic.on { animation:pulse 1s infinite; }
  @keyframes pulse { 50% { box-shadow:0 0 0 8px rgba(107,47,85,.4) } }
  button.ghost { background:#35353b; color:var(--ink); font-size:15px; }
  .note { font-size:11px; color:var(--muted); margin-top:6px; } .note:empty { display:none; }
</style></head>
<body>
<div class="wrap">
  <div id="stage"><div id="bubble"></div><div id="status"></div></div>
  <div class="chat">
    <div id="log"></div>
    <div class="row">
      <input id="text" placeholder="Talk to Hammy… (English or Roman Urdu)">
      <button id="send" title="Send">➤</button>
      <button id="mic" class="mic" title="Hold to talk">🎤</button>
      <button id="mute" class="ghost" title="Voice on/off">🔊</button>
    </div>
    <div class="note" id="note"></div>
  </div>
</div>
<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
<script>
const INTENTS = __INTENTS__;
const FALLBACK = __FALLBACK__;
const GREETING = __GREETING__;


function detectIntent(message) {
  const text = " " + message.toLowerCase().replace(/[!,.?]/g, " ") + " ";
  for (const [name, keywords] of INTENTS) {
    for (const w of keywords) {
      if ((w.length <= 3 && text.includes(" " + w + " ")) || (w.length > 3 && text.includes(w))) return name;
    }
  }
  return null;
}
function pick(list) { return list[Math.floor(Math.random() * list.length)]; }
function replyTo(message) {
  const intent = detectIntent(message);
  for (const [name, , answers] of INTENTS) if (name === intent) return {intent, text: pick(answers)};
  return {intent: null, text: pick(FALLBACK)};
}


const log = document.getElementById("log");
function bold(s) { return s.replace(/\*\*(.+?)\*\*/g, "<b>$1</b>"); }
function add(who, text) {
  const d = document.createElement("div");
  d.className = "msg " + who; d.innerHTML = bold(text);
  log.appendChild(d); log.scrollTop = log.scrollHeight;
  if (who === "him") {
    const b = document.getElementById("bubble");
    b.innerHTML = bold(text.length > 90 ? text.slice(0, 88) + "…" : text); b.classList.add("on");
    clearTimeout(add.t); add.t = setTimeout(() => b.classList.remove("on"), 4500);
  }
}


let muted = false, talking = false;
function speak(text) {
  if (muted || !("speechSynthesis" in window)) return;
  const clean = text.replace(/\*\*/g, "").replace(/[\u{1F300}-\u{1FAFF}☀-➿]/gu, "");
  const u = new SpeechSynthesisUtterance(clean);
  const voices = speechSynthesis.getVoices();
  const v = voices.find(v => /en[-_](IN|GB|US)/i.test(v.lang) && /male|boy|david|rishi|daniel|alex/i.test(v.name))
         || voices.find(v => /^en/i.test(v.lang));
  if (v) u.voice = v;
  u.pitch = 1.35; u.rate = 1.02;
  u.onstart = () => { talking = true; setStatus("Hammy is talking…"); };
  u.onend = u.onerror = () => { talking = false; setStatus(""); };
  speechSynthesis.cancel(); speechSynthesis.speak(u);
}
document.getElementById("mute").onclick = (e) => {
  muted = !muted; e.target.textContent = muted ? "🔇" : "🔊";
  if (muted && "speechSynthesis" in window) speechSynthesis.cancel();
};

function handle(message) {
  if (!message.trim()) return;
  add("me", message);
  const r = replyTo(message);
  setTimeout(() => { add("him", r.text); speak(r.text); if (r.intent === "greeting") { wave = 1.6; hop = 1; } }, 350);
}
const input = document.getElementById("text");
document.getElementById("send").onclick = () => { handle(input.value); input.value = ""; };
input.addEventListener("keydown", e => { if (e.key === "Enter") { handle(input.value); input.value = ""; } });


const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
const mic = document.getElementById("mic");
let rec = null, listening = false;
if (!SR) {
  mic.disabled = true; mic.style.opacity = .4;
  document.getElementById("note").textContent = "Voice input isn't supported in this browser. Type instead (Hammy still talks back).";
} else {
  rec = new SR(); rec.lang = "en-US"; rec.interimResults = false; rec.maxAlternatives = 1;
  rec.onresult = e => handle(e.results[0][0].transcript);
  rec.onend = () => { listening = false; mic.classList.remove("on"); setStatus(""); };
  rec.onerror = e => { document.getElementById("note").textContent =
      e.error === "not-allowed" ? "Microphone blocked. Allow it in the browser, or just type." : "Didn't catch that. Try again or type."; };
  const start = () => { if (listening) return; try { rec.start(); listening = true; mic.classList.add("on"); setStatus("Listening…"); } catch (_) {} };
  const stop = () => { if (listening) rec.stop(); };
  mic.addEventListener("mousedown", start); mic.addEventListener("touchstart", e => { e.preventDefault(); start(); });
  mic.addEventListener("mouseup", stop); mic.addEventListener("mouseleave", stop); mic.addEventListener("touchend", stop);
}
function setStatus(s) { document.getElementById("status").textContent = s; }


let wave = 0, hop = 0, happy = 0;
function fit() {
  try {
    const fe = window.frameElement, top = fe.getBoundingClientRect().top;
    if (top <= 0) return;
    const avail = Math.max(330, window.parent.innerHeight - top - 70);
    const chat = document.querySelector(".chat").offsetHeight;
    document.getElementById("stage").style.height = Math.max(150, Math.min(300, avail - chat - 10)) + "px";
    const h = Math.min(avail, document.querySelector(".wrap").offsetHeight + 4) + "px";
    fe.style.height = h; const box = fe.closest(".stElementContainer") || fe.parentElement;
    for (const [k, v] of [["height", h], ["min-height", "0"], ["flex", "0 0 " + h]]) box.style.setProperty(k, v, "important");
  } catch (_) {}
}
fit(); setTimeout(fit, 400); setTimeout(fit, 1500);
(function build() {
  if (!window.THREE) { setStatus("🐹 (3D needs internet)"); return; }
  const stage = document.getElementById("stage");
  const W = stage.clientWidth, H = stage.clientHeight; let H0 = H;
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(26, W / H, 0.1, 100);
  camera.position.set(0, 1.25, 7.2); camera.lookAt(0, 1.12, 0);
  const renderer = new THREE.WebGLRenderer({antialias: true, alpha: true});
  renderer.setClearColor(0x000000, 0);
  renderer.setSize(W, H); renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
  stage.prepend(renderer.domElement);
  scene.add(new THREE.AmbientLight(0xffffff, 0.35));
  const key = new THREE.DirectionalLight(0xffffff, 0.7); key.position.set(1.5, 3, 6); scene.add(key);

  const grad = new THREE.DataTexture(new Uint8Array([175, 175, 175, 215, 215, 215, 240, 240, 240, 255, 255, 255]), 4, 1, THREE.RGBFormat);
  grad.minFilter = grad.magFilter = THREE.NearestFilter; grad.needsUpdate = true;
  const toon = (c) => new THREE.MeshToonMaterial({color: c, gradientMap: grad});
  const flat = (c, o) => new THREE.MeshBasicMaterial(Object.assign({color: c}, o || {}));
  const lineM = new THREE.MeshBasicMaterial({color: 0x3a2418, side: THREE.BackSide});
  const outline = (m, k = 1.06) => { const o = new THREE.Mesh(m.geometry, lineM); o.scale.setScalar(k); m.add(o); return m; };

  const skin = toon(0xf6c3a2), hairM = toon(0x7a4528), hoodie = toon(0xbfc3ce), hoodieDark = toon(0xa7acb9),
        jeans = toon(0x5d7fb8), shoeM = toon(0xff7a95), soleM = toon(0xffffff), starM = toon(0xffc93c);
  const S = (r, m, w = 40, h = 30) => new THREE.Mesh(new THREE.SphereGeometry(r, w, h), m);
  const C = (r1, r2, h, m) => new THREE.Mesh(new THREE.CylinderGeometry(r1, r2, h, 32), m);
  const at = (o, x, y, z) => { o.position.set(x, y, z); return o; };

  const boy = new THREE.Group(); scene.add(boy);
  const body = new THREE.Group(); boy.add(body);

  const sh = new THREE.Mesh(new THREE.CircleGeometry(0.62, 40), flat(0x9b7fd6, {transparent: true, opacity: 0.18}));
  sh.rotation.x = -Math.PI / 2; sh.position.y = 0.005; scene.add(sh);

  for (const x of [-0.15, 0.15]) {
    body.add(outline(at(C(0.12, 0.12, 0.3, jeans), x, 0.27, 0), 1.08));
    const shoe = outline(at(S(0.15, shoeM), x, 0.1, 0.05)); shoe.scale.set(1, 0.62, 1.35); body.add(shoe);
    const sole = at(S(0.152, soleM), x, 0.06, 0.05); sole.scale.set(1.02, 0.28, 1.37); body.add(sole);
  }
  const torso = outline(at(S(0.4, hoodie), 0, 0.66, 0), 1.045); torso.scale.set(1, 1.0, 0.86); body.add(torso);
  const hem = at(C(0.36, 0.36, 0.07, hoodieDark), 0, 0.37, 0); body.add(hem);
  const hood = outline(at(S(0.3, hoodieDark), 0, 0.98, -0.2)); hood.scale.set(1.25, 0.55, 0.75); body.add(hood);
  for (const x of [-0.07, 0.07]) {
    body.add(at(C(0.013, 0.013, 0.22, soleM), x, 0.83, 0.33));
    body.add(at(S(0.024, soleM), x, 0.71, 0.345));
  }
  const star = new THREE.Shape();
  for (let k = 0; k < 10; k++) { const r = k % 2 ? 0.035 : 0.08, a = Math.PI / 2 + k * Math.PI / 5;
    k ? star.lineTo(Math.cos(a) * r, Math.sin(a) * r) : star.moveTo(Math.cos(a) * r, Math.sin(a) * r); }
  const patch = at(new THREE.Mesh(new THREE.ShapeGeometry(star), starM), 0.19, 0.76, 0.345);
  patch.rotation.set(-0.1, 0.35, 0.15); body.add(patch);

  const arms = [];
  for (const side of [-1, 1]) {
    const pivot = at(new THREE.Group(), 0.34 * side, 0.86, 0); body.add(pivot);
    pivot.add(outline(at(C(0.09, 0.105, 0.34, hoodie), 0, -0.17, 0), 1.08));
    pivot.add(at(C(0.105, 0.105, 0.05, hoodieDark), 0, -0.34, 0));
    pivot.add(outline(at(S(0.095, skin), 0, -0.42, 0), 1.08));
    pivot.rotation.z = 0.35 * side; arms.push(pivot);
  }

  const head = at(new THREE.Group(), 0, 1.58, 0); body.add(head);
  const face = outline(S(0.7, skin, 56, 40), 1.025); face.scale.set(1.06, 0.95, 0.92); head.add(face);
  for (const x of [-0.72, 0.72]) { const ear = outline(at(S(0.12, skin), x, -0.06, 0)); ear.scale.set(0.5, 0.9, 0.7); head.add(ear); }

  const eyes = [];
  for (const x of [-0.25, 0.25]) {
    const eye = at(new THREE.Group(), x, -0.08, 0.59); head.add(eye);
    const iris = S(0.17, flat(0x3d1f10)); iris.scale.set(0.78, 1.1, 0.3); eye.add(iris);
    const low = at(S(0.11, flat(0x8f5129)), 0, -0.07, 0.02); low.scale.set(0.85, 0.6, 0.3); eye.add(low);
    eye.add(at(S(0.06, flat(0xffffff)), 0.045, 0.065, 0.05));
    eye.add(at(S(0.028, flat(0xffffff)), -0.05, -0.075, 0.05));
    eye.rotation.y = x * 0.6;
    eyes.push(eye);
    const b = at(new THREE.Mesh(new THREE.TorusGeometry(0.07, 0.014, 6, 16, Math.PI * 0.7), flat(0x6b3a20)), x, 0.15, 0.62);
    b.rotation.z = Math.PI * 0.15; b.rotation.y = x * 0.5; head.add(b);
    const cheek = at(new THREE.Mesh(new THREE.CircleGeometry(0.085, 24), flat(0xff8fa3, {transparent: true, opacity: 0.55})),
                     x * 1.6, -0.27, 0.55);
    cheek.scale.set(1.3, 0.75, 1); cheek.rotation.y = x * 1.3; head.add(cheek);
  }
  head.add(at(S(0.035, toon(0xf5b99a)), 0, -0.15, 0.645));
  const mouth = at(new THREE.Group(), 0, -0.29, 0.615); head.add(mouth);
  mouth.add(new THREE.Mesh(new THREE.CircleGeometry(0.095, 24, Math.PI, Math.PI), flat(0x7a2430)));
  mouth.add(at(new THREE.Mesh(new THREE.CircleGeometry(0.05, 20, Math.PI, Math.PI), flat(0xff7d8c)), 0, -0.04, 0.002));
  mouth.scale.set(1, 0.55, 1);

  const cap = outline(at(new THREE.Mesh(new THREE.SphereGeometry(0.75, 48, 32, 0, Math.PI * 2, 0, Math.PI * 0.55), hairM), 0, 0.06, -0.03), 1.02);
  cap.rotation.x = -0.28; cap.scale.set(1.05, 1, 0.98); head.add(cap);
  const back = outline(at(S(0.7, hairM), 0, 0.02, -0.12), 1.02); back.scale.set(1.06, 0.97, 0.88); head.add(back);
  const clumps = [
    [-0.66, -0.05, 0.12, 0.2, 0.5], [0.66, -0.05, 0.12, 0.2, -0.5], [-0.6, 0.22, 0.28, 0.22, 0.6], [0.6, 0.22, 0.28, 0.22, -0.6],
    [-0.46, 0.34, 0.47, 0.21, 0.9], [-0.22, 0.4, 0.56, 0.22, 1.1], [0.04, 0.4, 0.58, 0.22, 1.2], [0.29, 0.36, 0.55, 0.21, 1.25],
    [0.5, 0.27, 0.47, 0.19, 1.3],
    [-0.32, 0.27, 0.6, 0.14, 1.0], [-0.08, 0.3, 0.64, 0.15, 1.2], [0.17, 0.28, 0.63, 0.14, 1.3],
  ];
  for (const [x, y, z, r, tilt] of clumps) {
    const c = outline(at(S(r, hairM, 24, 18), x, y, z), 1.06); c.scale.set(1, 0.62, 0.62); c.rotation.z = -tilt; head.add(c);
  }
  const curl = outline(at(new THREE.Mesh(new THREE.TorusGeometry(0.11, 0.035, 10, 24, Math.PI * 1.4), hairM), 0.05, 0.8, 0.05), 1.1);
  curl.rotation.set(0, 0.4, 0.6); head.add(curl);

  renderer.domElement.addEventListener("click", () => { hop = 1; happy = 1.2; setStatus(""); });

  let mouseX = 0, mouseY = 0;
  document.addEventListener("mousemove", e => { mouseX = e.clientX / innerWidth - 0.5; mouseY = e.clientY / innerHeight - 0.5; });
  let nextBlink = 2, t0 = performance.now(), last = t0;
  wave = 2.0;
  function tick(now) {
    const t = (now - t0) / 1000, dt = Math.min(0.05, (now - last) / 1000); last = now;
    const b = Math.sin(t * 3.2);
    body.scale.set(1 + b * 0.015, 1 - b * 0.02, 1 + b * 0.015);
    let y = 0;
    if (hop > 0) { hop = Math.max(0, hop - dt * 1.6); y = Math.sin((1 - hop) * Math.PI) * 0.35; }
    boy.position.y = y; sh.scale.setScalar(1 - y * 0.8);
    boy.rotation.y = Math.sin(t * 0.7) * 0.08;
    head.rotation.y += ((mouseX * 0.8) - head.rotation.y) * 0.08;
    head.rotation.x += ((mouseY * 0.3) - head.rotation.x) * 0.08;
    head.rotation.z = Math.sin(t * 1.1) * 0.05 + (happy > 0 ? Math.sin(t * 9) * 0.06 : 0);
    happy = Math.max(0, happy - dt);
    curl.rotation.z = 0.6 + Math.sin(t * 4) * 0.12;
    const blinking = t > nextBlink && t < nextBlink + 0.12;
    for (const e of eyes) e.scale.y += ((blinking ? 0.1 : 1) - e.scale.y) * 0.6;
    if (t > nextBlink + 0.12) nextBlink = t + 1.8 + Math.random() * 3;
    const open = talking ? 0.45 + Math.abs(Math.sin(t * 13)) * 0.75 : (happy > 0 ? 1 : 0.55);
    mouth.scale.y += (open - mouth.scale.y) * 0.35;
    if (wave > 0) { wave -= dt; arms[1].rotation.z = -2.4 + Math.sin(t * 11) * 0.4; }
    else arms[1].rotation.z += (0.35 - arms[1].rotation.z) * 0.1;
    arms[0].rotation.z = -0.35 - (hop > 0 ? 0.9 * Math.sin((1 - hop) * Math.PI) : 0);
    if (stage.clientHeight !== H0) {
      H0 = stage.clientHeight; renderer.setSize(stage.clientWidth, H0); camera.aspect = stage.clientWidth / H0; camera.updateProjectionMatrix();
    }
    renderer.render(scene, camera);
    requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
})();


try {
  const ch = new BroadcastChannel("saferoute-hammy");
  ch.onmessage = (e) => {
    const m = e.data || {}; if (!m.text) return;
    add("him", m.text); speak(m.text);
    if (m.mood === "cheer") { hop = 1; happy = 1.5; wave = 1.2; }
  };
} catch (_) {}

add("him", GREETING);
</script></body></html>
"""


def hammy_widget(height=480):
    intents = [[name, keywords, answers] for name, keywords, answers in INTENTS]
    html = (HTML.replace("__INTENTS__", json.dumps(intents))
                .replace("__FALLBACK__", json.dumps(FALLBACK))
                .replace("__GREETING__", json.dumps(GREETING)))
    components.html(html, height=height)


ICON = os.path.join(WEB, "icon.png")
st.set_page_config(page_title="Safe Route Lahore", page_icon=ICON, layout="wide")
apply_theme()

ROUTE_STYLE = {
    "fastest":       ("#e53935", "🟥", 9),
    "balanced":      ("#f5b301", "🟨", 6),
    "safety-first":  ("#1e9e55", "🟩", 4),
}
SLOT_NAMES = {"6 PM": "6pm", "9 PM": "9pm", "11 PM": "11pm"}
HOURS = [f"{h % 12 or 12} {'AM' if h < 12 else 'PM'}" for h in range(24)]


def hour_to_slot(hour_label):
    h = HOURS.index(hour_label)
    if 6 <= h < 20:
        return "6 PM"
    if 20 <= h < 22:
        return "9 PM"
    return "11 PM"


BAND_COLOUR = {"Safer": "#1e9e55", "Be careful": "#f5b301", "Risky": "#e53935", "Avoid": "#b71c1c", "-": "#8a8a92"}


@st.cache_data
def load_risk():
    return pd.read_csv(os.path.join(DATA, "segment_risk.csv"))


nodes = sorted(build_graph().nodes)
st.session_state.setdefault("from_sel", "Sir Syed / first side road")
st.session_state.setdefault("to_sel", "Tehzeeb Bakers (MM Alam)")

click = st.session_state.get("safer_map")
if click and click.get("nonce") != st.session_state.get("last_click"):
    st.session_state.last_click = click["nonce"]
    st.session_state["from_sel" if click["action"] == "from" else "to_sel"] = click["place"]


def swap_places():
    st.session_state.from_sel, st.session_state.to_sel = st.session_state.to_sel, st.session_state.from_sel


with st.sidebar:
    sidebar_brand()
    walk_tab, contacts_tab, checkin_tab = st.tabs(["Walk", "Contacts", "Check-in"])
    with walk_tab, st.container(key="card_plan"):
        start = st.selectbox("From", nodes, key="from_sel", format_func=spot)
        goal = st.selectbox("To", nodes, key="to_sel", format_func=spot)
        st.button("⇅ Swap", on_click=swap_places, use_container_width=True)
        hour_label = st.select_slider("Time", HOURS, value="11 PM")
        slot_label = hour_to_slot(hour_label)
    sos_box = st.container(key="card_sos")
    st.markdown('<div class="side-foot"><b>Synthetic</b> data · CSC 241 prototype. '
                'Real danger: call <b>15</b>.</div>', unsafe_allow_html=True)

prev = st.session_state.get("prev_pair")
if prev and goal != prev[1] and start == prev[0]:
    st.session_state.grow_from = "goal"
elif prev and start != prev[0]:
    st.session_state.grow_from = "start"
st.session_state.prev_pair = (start, goal)
grow_from = st.session_state.get("grow_from", "start")

segment_risk = load_risk()


@st.cache_data
def compute_routes(start, goal, slot):
    G = attach_risk(build_graph(), load_risk(), slot)
    out = {}
    for mode, weight in MODES.items():
        path, _ = a_star(G, start, goal, weight)
        info = describe_route(G, path)
        out[mode] = {"path": path, "info": info, "shape": route_line(G, path)}
    notes = walk_notes(G, out["safety-first"]["path"], slot.upper().replace("PM", " PM"))
    p = out["balanced"]["path"]
    mid = G[p[max(0, len(p) // 2 - 1)]][p[max(1, len(p) // 2)]]
    here = (street_name(mid["segment_id"]), mid["band"])
    return out, notes, here


@st.cache_data
def map_basics():
    G = build_graph()
    places = [{"name": n, "label": spot(n), "pos": list(G.nodes[n]["pos"])} for n in sorted(G.nodes)]
    streets = [[list(p) for p in d["shape"]] for *_, d in G.edges(data=True)]
    return places, streets, list(G.nodes["Hafeez road bend"]["pos"])


places, streets, centre = map_basics()
pos = {p["name"]: p["pos"] for p in places}
same_place = start == goal
if same_place:
    routes, notes = {m: {"path": [start], "info": {"length_m": 0, "avg_risk": 0.0, "avg_safety": 1.0, "band": "-", "segments": []},
                         "shape": []} for m in MODES}, []
    here = (spot(start), "-")
else:
    routes, notes, here = compute_routes(start, goal, SLOT_NAMES[slot_label])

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

with st.container(key="alerts"):
    battery_warning(battery, last_location)
    checkin_panel(last_location)

map_data = {
    "routes": [{"mode": m, "label": m.capitalize(), "colour": ROUTE_STYLE[m][0], "width": ROUTE_STYLE[m][2],
                "length_m": routes[m]["info"]["length_m"], "avg_safety": routes[m]["info"]["avg_safety"],
                "band": routes[m]["info"]["band"], "shape": [list(p) for p in routes[m]["shape"]]}
               for m in MODES],
    "start": {"name": start, "label": spot(start), "pos": pos[start]},
    "goal": {"name": goal, "label": spot(goal), "pos": pos[goal]},
    "grow_from": grow_from,
    "slot": slot_label,
    "centre": centre,
    "places": places,
    "streets": streets,
    "shops": shops_for_map(streets),
    "walk_notes": notes,
    "contacts": st.session_state.contacts,
    "message": "Pick two different places 🙂" if same_place else "",
}

middle, right = st.columns([1.75, 1], gap="medium")
with middle:
    safer_map(map_data, height=560)

with right:
    with st.container(key="info_box"):
        dist_tab, risk_tab, phone_tab = st.tabs(["Distance", "Time & risk", "Battery & place"])
    hammy_widget()


def chip(band):
    return f'<span class="chip-band" style="background:{BAND_COLOUR.get(band, "#8a8a92")}">{band}</span>'


NAMES = {m: m.capitalize() for m in MODES}

with dist_tab:
    chosen = st.radio("Route", list(MODES), index=2, horizontal=True, key="chosen_route",
                      format_func=lambda m: NAMES[m], label_visibility="collapsed")
    info = routes[chosen]["info"]
    rows = "".join(f'<div class="row{" on" if m == chosen else ""}"><span>{ROUTE_STYLE[m][1]} {NAMES[m]}</span>'
                   f'<b>{routes[m]["info"]["length_m"]} m</b></div>' for m in MODES)
    st.markdown(f'<div class="info"><div class="big">{ROUTE_STYLE[chosen][1]} {NAMES[chosen]} · '
                f'{info["length_m"] / 1000:.2f} km</div>'
                f'<div class="sub">{spot(start)} → {spot(goal)}</div>{rows}</div>', unsafe_allow_html=True)

with risk_tab:
    rows = "".join(f'<div class="row"><span>{ROUTE_STYLE[m][1]} {NAMES[m]}</span>'
                   f'<span><b>{round((1 - routes[m]["info"]["avg_safety"]) * 100)}% risk</b> '
                   f'{chip(routes[m]["info"]["band"])}</span></div>' for m in MODES)
    st.markdown(f'<div class="info"><div class="big">⏰ {hour_label}</div>'
                f'<div class="sub">Uses our {slot_label} street data</div>{rows}</div>', unsafe_allow_html=True)

with phone_tab:
    batt_col = "#1e9e55" if battery > 30 else "#f5b301" if battery > 15 else "#e53935"
    st.markdown(f'<div class="info"><div class="big">🔋 {battery}%</div>'
                f'<div class="bar"><div style="width:{battery}%;background:{batt_col}"></div></div>'
                f'<div class="sub" style="margin-top:10px">📍 You are on</div>'
                f'<div class="here" style="border-color:{BAND_COLOUR.get(here[1], "#8a8a92")}">'
                f'{here[0][0].upper() + here[0][1:]} {chip(here[1])}</div></div>', unsafe_allow_html=True)
