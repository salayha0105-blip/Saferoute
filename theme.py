"""
Safe Route Lahore - colours, fonts and the sky banner
=====================================================

The look (SheRoute layout, Snaf's colours): dark plum, black and road grey
only. Black top bar and sidebar, grey cards, dark plum buttons, the Poppins
font. Red is used only for SOS / emergency parts.

The top bar is black and the page is road grey, like the road in the S logo.
The bar still shows the sky at the chosen time of night:
  6 PM  -> sunset icon
  9 PM  -> dusk, first stars
  11 PM -> night, moon and twinkling stars
"""

import random

import streamlit as st

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700&display=swap');

/* Dark look: dark plum + black + road grey only. Red only for SOS. */
:root { --plum: #6b2f55; --plum-dark: #4e2140; --plum-tint: #3a2532; --bg: #1f1f23; --road: #2b2b2f; --card: #2b2b30; --card2: #35353b;
        --navy: #ececf0; --navy-soft: #a6a6ae; --line: #3a3a41; --sos: #e02b2b; --teal: #22a05a; --amber: #d98a00; }

html, body, .stApp, .stMarkdown, p, label, li, input, textarea, button { font-family: "Poppins", system-ui, sans-serif; }
h1, h2, h3, h4, h5, [data-testid="stHeading"] *, .stTabs button p { font-family: "Poppins", sans-serif !important; font-weight: 600 !important; }
.stApp { background: var(--bg); }

/* Nothing fades or goes grey while the app thinks. */
[data-stale="true"], .stale-element { opacity: 1 !important; transition: none !important; }

/* sidebar: a black phone-style panel */
[data-testid="stSidebar"] { background: #141416; border-right: 1px solid var(--line); }
[data-testid="stSidebar"] [data-testid="stHeading"] h1 { font-size: 1.4rem; }
[data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"] > div,
[data-testid="stSidebar"] .stTextInput input { border-radius: 10px; border: 1px solid var(--line); background: var(--card2); }

/* buttons: rounded rectangles, plum main action, outlined secondary */
.stButton > button { border-radius: 12px; font-weight: 600; border: 1.5px solid var(--plum); color: var(--navy);
  background: var(--card2); transition: transform .12s, background .15s; }
.stButton > button:hover { transform: translateY(-1px); background: var(--plum-tint); border-color: var(--plum); color: var(--navy); }
.stButton > button[kind="primary"] { background: var(--plum); color: #fff; border: none; box-shadow: 0 6px 14px rgba(0, 0, 0, .35); }
.stButton > button[kind="primary"]:hover { background: var(--plum-dark); color: #fff; }
.stButton > button[kind="primary"] p { color: #fff; }

/* toggles, sliders and radio dots in plum */
[data-testid="stSlider"] [role="slider"] { background: var(--plum) !important; box-shadow: 0 0 0 4px rgba(118, 56, 94, .18) !important; }

/* tabs as plum pills (like the SheRoute screen titles) */
.stTabs [role="tablist"] { gap: 10px; border-bottom: none !important; box-shadow: none !important; }
.stTabs [role="tab"] { background: var(--card); border-radius: 10px !important; padding: 7px 22px !important; height: auto !important;
  border: 1.5px solid var(--plum) !important; }
.stTabs [role="tab"] p { font-size: .95rem !important; color: var(--navy) !important; }
.stTabs [role="tab"][aria-selected="true"] { background: var(--plum); }
.stTabs [role="tab"][aria-selected="true"] p { color: #fff !important; }
.stTabs [role="tab"]::after, .stTabs [role="tab"]::before { display: none !important; }
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] { display: none !important; }

/* cards for alerts and tables */
[data-testid="stAlert"], [data-testid="stDataFrame"], [data-testid="stExpander"] { border-radius: 14px; }
[data-testid="stExpander"] { background: var(--card); border: 1px solid var(--line); }
/* Everything fits on one screen: small top gap, no header bar, no page scroll. */
.block-container { padding-top: 0.8rem !important; padding-bottom: 0 !important; }
[data-testid="stHeader"] { display: none; }
.stTabs [role="tabpanel"] { padding-top: 0.6rem; }
[data-testid="stMainBlockContainer"] > div { gap: 0.6rem; }

/* the top bar: black like the night road, with the sky at the chosen time */
.sky { position: relative; overflow: hidden; border-radius: 18px; padding: 12px 22px; margin-bottom: 4px; color: #fff;
       display: flex; align-items: center; gap: 16px; flex-wrap: wrap;
       box-shadow: 0 10px 26px rgba(0, 0, 0, .45); border: 1px solid var(--line); }
.sky h1 { font-family: "Poppins", sans-serif !important; font-weight: 600 !important; margin: 0; padding: 0; font-size: 1.45rem;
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

/* ---------- serious, trustworthy safety UI ---------- */
[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] { padding-top: 1rem; }
[data-testid="stSidebarHeader"] { display: none; }
[data-testid="stSidebar"] { min-width: 330px !important; max-width: 330px !important; }
[class*="st-key-card_"] [data-testid="stMarkdownContainer"] p { margin-bottom: 0; }
[class*="st-key-card_"] .stElementContainer:has(.card-h) { margin-bottom: 2px; }
.brand { display: flex; align-items: center; gap: 10px; margin: 0 0 12px; }
.brand .logo { width: 46px; height: 46px; border-radius: 14px; flex: none; box-shadow: 0 6px 14px rgba(0, 0, 0, .4); }
.brand .name { font: 600 1.18rem "Poppins", sans-serif; color: var(--navy); line-height: 1.1; }
.brand .tag { font-size: .76rem; color: var(--navy-soft); font-weight: 500; }

[class*="st-key-card_"] { background: var(--card); border: 1px solid var(--line); border-radius: 16px; padding: 14px 16px 12px;
  box-shadow: 0 3px 12px rgba(0, 0, 0, .25); gap: .55rem; }
/* card titles are plum pills, like the SheRoute screen headers */
.card-h { display: block; text-align: center; font: 500 .9rem "Poppins", sans-serif; color: #fff; background: var(--plum);
  border-radius: 8px; padding: 5px 10px; margin-bottom: 8px; }
.card-p { font-size: .8rem; color: var(--navy-soft); line-height: 1.45; padding-bottom: 6px; }
[class*="st-key-card_"] label p { font-weight: 600 !important; color: var(--navy) !important; font-size: .84rem !important; }

/* Emergency card: the big red SOS button with rings */
.st-key-card_sos { border: 1px solid #5a2a2a; background: var(--card); }
.card-h.sos { background: none; color: var(--navy); text-align: left; padding: 0; font-weight: 600; font-size: 1rem;
  display: flex; align-items: center; gap: 8px; }
.card-h.sos::before { content: ""; width: 10px; height: 10px; border-radius: 50%; background: var(--sos);
  box-shadow: 0 0 0 4px rgba(224, 43, 43, .18); }
.st-key-panic { display: flex; justify-content: center; padding: 26px 0 24px; }
.st-key-panic > div, .st-key-panic .stButton { width: 100% !important; display: flex !important; justify-content: center; }
.st-key-panic button { width: 150px !important; height: 150px !important; min-height: 150px; border-radius: 50% !important; margin: 0 auto !important; flex: none;
  background: radial-gradient(circle at 50% 40%, #f04848 0%, var(--sos) 70%) !important; border: none !important;
  box-shadow: 0 0 0 12px rgba(224, 43, 43, .16), 0 0 0 24px rgba(224, 43, 43, .08), 0 10px 22px rgba(224, 43, 43, .35) !important;
  animation: sosPulse 2.2s ease-in-out infinite; }
.st-key-panic button:hover { background: #c81f1f !important; }
.st-key-panic button p { font-weight: 500 !important; font-size: .78rem !important; color: #fff !important; line-height: 1.3; white-space: normal; padding: 0 14px; opacity: .92; }
.st-key-panic button p::before { content: "SOS"; display: block; font-size: 2.4rem; font-weight: 700; letter-spacing: .04em; line-height: 1.05; opacity: 1; }
@keyframes sosPulse { 50% { box-shadow: 0 0 0 16px rgba(224, 43, 43, .14), 0 0 0 32px rgba(224, 43, 43, .06), 0 10px 22px rgba(224, 43, 43, .35); } }
/* quick-call tiles */
.hotlines { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; }
.hotlines span { background: var(--card2); border-radius: 12px; padding: 8px 4px; font-size: .72rem; color: var(--navy-soft);
  text-align: center; line-height: 1.25; }
.hotlines b { display: block; color: #ff5a5a; font-size: 1rem; }
.hotlines b::before { content: "📞 "; font-size: .8rem; }
.side-foot { font-size: .74rem; color: var(--navy-soft); margin-top: 10px; line-height: 1.4; }

/* alert cards: clean pop-ups, coloured icon circle */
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

/* route summary strip above the map */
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
</style>
"""

SKY = {
    "6 PM": ("s6pm", "🌇", 0, "Sunset in Gulberg. Shops are open and streets are busy."),
    "9 PM": ("s9pm", "🌆", 10, "Dusk. Some lanes get quieter, the main roads stay bright."),
    "11 PM": ("s11pm", "🌙", 26, "Late night. This is when the safer route matters most."),
}


def apply_theme():
    st.markdown(CSS, unsafe_allow_html=True)


def sky_banner(slot_label):
    cls, icon, n_stars, line = SKY[slot_label]
    rng = random.Random(7)                      # same stars every time (no jumping around)
    stars = "".join(
        f'<span class="star" style="left:{rng.uniform(2, 92):.1f}%;top:{rng.uniform(6, 90):.1f}%;'
        f'animation-delay:{rng.uniform(0, 2.4):.2f}s"></span>'
        for _ in range(n_stars))
    st.markdown(
        f'<div class="sky {cls}">{stars}<div class="moon">{icon}</div>'
        f'<h1>Safe Route Lahore</h1>'
        f'<p>Find the <b>safer</b> way home, apa. 💛 {line}</p>'
        f'<span class="chip">📍 Gulberg III pilot · {slot_label} · synthetic data</span></div>',
        unsafe_allow_html=True)


def _icon_uri():
    """The app icon (an "S" drawn as a road on dark plum) as an inline image."""
    import base64
    import os
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "icon.svg")
    with open(path, "rb") as f:
        return "data:image/svg+xml;base64," + base64.b64encode(f.read()).decode()


def sidebar_brand():
    st.markdown(f'<div class="brand"><img class="logo" src="{_icon_uri()}" alt="Safe Route logo"><div>'
                '<div class="name">Safe Route Lahore</div>'
                '<div class="tag">Your companion for safer night walks</div></div></div>', unsafe_allow_html=True)


def summary_strip(routes, same_place, slot_label, contacts, battery, worst=None):
    """Four small cards above the map: the key facts about tonight's walk."""
    if same_place:
        cards = [("🧭", "#efeaff", "Plan your walk", "Pick two places", "From and To are the same")]
    else:
        safe, fast = routes["safety-first"]["info"], routes["fastest"]["info"]
        extra = safe["length_m"] - fast["length_m"]
        cards = [
            ("🛡️", "#efeaff", "Safety-first route", f"{safe['length_m'] / 1000:.2f} km",
             f"+{extra} m vs fastest" if extra > 0 else "Same as the fastest way"),
            ("📉", "#e6f7f3", f"Risk at {slot_label}", f"{safe['avg_risk']:.2f} average",
             f"Fastest way: {fast['avg_risk']:.2f} (lower is safer)"),
            ("⚠️", "#fff3dc", "Take care on", (worst[0][0].upper() + worst[0][1:]) if worst else "-", worst[1] if worst else ""),
        ]
    who = ", ".join(contacts) if contacts else "No contacts yet"
    cards.append(("👥", "#efeaff", "Watching over you", who, f"Phone battery {battery}%"))
    html = "".join(f'<div class="stat"><div class="ic" style="background:{bg}">{ic}</div><div>'
                   f'<div class="k">{k}</div><div class="v">{v}</div><div class="s">{sub}</div></div></div>'
                   for ic, bg, k, v, sub in cards)
    st.markdown(f'<div class="strip">{html}</div>', unsafe_allow_html=True)
