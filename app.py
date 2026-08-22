"""
TrustOffer — Fake Internship & Job Offer Verifier
Layer 1 prototype · Hacks 11.0 × Elicit'26

Run:  streamlit run app.py
"""

import html
import re

import streamlit as st

from trustoffer.engine import WEIGHTS, highlight_spans, score
from trustoffer.extract import normalize
from trustoffer.samples import SAMPLES
from trustoffer.schema import RiskResult
from trustoffer.verify import domain_diff, verification_paths

# --------------------------------------------------------------------------
# Page config + theme
# --------------------------------------------------------------------------

st.set_page_config(
    page_title="TrustOffer — Job Offer Verifier",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

VIOLET = "#6C4CE6"
VIOLET_DK = "#4C2FCC"
CORAL = "#FF5A5F"
TEAL = "#00B39F"
AMBER = "#FFA62B"
INK = "#1B2140"
MUTE = "#5B6689"
SOFT = "#F3F5FC"
SOFT2 = "#E8ECF9"

st.markdown(f"""
<style>
  @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@500;700;800&family=Inter:wght@400;500;600;700&display=swap');

  #MainMenu, footer, header {{visibility: hidden;}}

  [data-testid="stAppViewContainer"] {{
    background:
      radial-gradient(1100px 480px at 12% -8%, rgba(108,76,230,0.10), transparent 60%),
      radial-gradient(900px 420px at 96% 8%, rgba(0,179,159,0.08), transparent 55%),
      #FBFBFE;
  }}

  .block-container {{padding-top: 2.4rem; padding-bottom: 3.5rem; max-width: 1180px;}}

  html, body, [class*="css"] {{
    font-family: "Inter", -apple-system, "Segoe UI", Roboto, sans-serif;
  }}

  @keyframes toFadeUp {{
    from {{ opacity: 0; transform: translateY(10px); }}
    to   {{ opacity: 1; transform: translateY(0); }}
  }}
  @keyframes toPulse {{
    0%, 100% {{ box-shadow: 0 0 0 0 rgba(108,76,230,0.0); }}
    50%      {{ box-shadow: 0 0 0 10px rgba(108,76,230,0.0); }}
  }}

  .to-header {{
    display: flex; align-items: flex-start; gap: 1rem;
    animation: toFadeUp 0.5s ease both;
  }}
  .to-logo {{
    width: 52px; height: 52px; border-radius: 15px; flex: 0 0 auto;
    background: linear-gradient(135deg, {VIOLET} 0%, {VIOLET_DK} 100%);
    box-shadow: 0 6px 18px rgba(108,76,230,0.35);
    display: flex; align-items: center; justify-content: center;
    font-size: 1.55rem;
  }}
  .to-brand {{
    font-family: "Plus Jakarta Sans", sans-serif;
    font-size: 2.35rem; font-weight: 800; color: {INK};
    letter-spacing: -0.03em; line-height: 1.05; margin-bottom: 0.18rem;
  }}
  .to-brand span {{
    background: linear-gradient(120deg, {VIOLET} 0%, #8F6BFF 100%);
    -webkit-background-clip: text; background-clip: text; color: transparent;
  }}
  .to-tag {{ color: {MUTE}; font-size: 1.0rem; margin-bottom: 0.4rem; max-width: 640px; }}
  .to-badge {{
    display: inline-block; text-align: right; padding: 0.32rem 0.75rem;
    border-radius: 999px; background: {SOFT}; border: 1px solid {SOFT2};
    color: {VIOLET}; font-weight: 700; font-size: 0.76rem; letter-spacing: 0.02em;
    white-space: nowrap;
  }}
  .to-kicker {{
    font-family: "Plus Jakarta Sans", sans-serif;
    color: {VIOLET}; font-size: 0.72rem; font-weight: 700;
    letter-spacing: 0.14em; text-transform: uppercase; margin: 1.7rem 0 0.6rem 0;
  }}

  .to-card {{
    background: #fff; border: 1px solid {SOFT2};
    border-radius: 16px; padding: 1.15rem 1.3rem; margin-bottom: 0.75rem;
    box-shadow: 0 2px 10px rgba(27,33,64,0.04);
  }}

  /* ---- score gauge ---- */
  .to-score-wrap {{
    border-radius: 20px; padding: 1.6rem; color: #fff;
    display: flex; align-items: center; gap: 1.3rem;
    animation: toFadeUp 0.5s ease both;
  }}
  .to-gauge {{
    width: 108px; height: 108px; border-radius: 50%; flex: 0 0 auto;
    display: flex; align-items: center; justify-content: center;
    box-shadow: 0 0 0 6px rgba(255,255,255,0.12);
  }}
  .to-gauge-inner {{
    width: 84px; height: 84px; border-radius: 50%;
    display: flex; flex-direction: column; align-items: center; justify-content: center;
  }}
  .to-score-num {{ font-size: 1.9rem; font-weight: 800; line-height: 1; }}
  .to-score-max {{ font-size: 0.68rem; opacity: 0.8; margin-top: 0.1rem; }}
  .to-score-band {{
    font-family: "Plus Jakarta Sans", sans-serif;
    font-size: 1.05rem; font-weight: 800; letter-spacing: 0.04em;
    text-transform: uppercase;
  }}
  .to-score-sub {{ font-size: 0.87rem; opacity: 0.92; margin-top: 0.35rem; line-height: 1.4; }}

  .to-flag {{
    background: #fff; border: 1px solid {SOFT2}; border-left: 4px solid {SOFT2};
    border-radius: 12px; padding: 0.9rem 1.1rem; margin-bottom: 0.6rem;
    box-shadow: 0 2px 8px rgba(27,33,64,0.04);
    transition: transform 0.15s ease, box-shadow 0.15s ease;
    animation: toFadeUp 0.45s ease both;
  }}
  .to-flag:hover {{ transform: translateY(-2px); box-shadow: 0 8px 20px rgba(27,33,64,0.09); }}
  .to-flag-top {{ display: flex; align-items: center; gap: 0.6rem; }}
  .to-dot {{
    width: 11px; height: 11px; border-radius: 50%; flex: 0 0 auto;
  }}
  .to-flag-label {{ font-weight: 700; color: {INK}; font-size: 0.98rem; }}
  .to-flag-w {{
    margin-left: auto; font-size: 0.74rem; font-weight: 700;
    color: {MUTE}; background: {SOFT}; padding: 0.16rem 0.55rem; border-radius: 20px;
  }}
  .to-flag-ev {{
    font-family: ui-monospace, "SF Mono", Menlo, monospace;
    font-size: 0.82rem; color: {INK}; background: {SOFT};
    padding: 0.35rem 0.6rem; border-radius: 7px; margin: 0.5rem 0 0.45rem 0;
    word-break: break-word;
  }}
  .to-flag-why {{ color: {MUTE}; font-size: 0.87rem; line-height: 1.5; }}

  .to-msg {{
    background: #fff; border: 1px solid {SOFT2}; border-radius: 14px;
    padding: 1rem 1.15rem; font-size: 0.88rem; line-height: 1.65;
    color: {INK}; white-space: pre-wrap; max-height: 400px; overflow-y: auto;
    box-shadow: 0 2px 10px rgba(27,33,64,0.04);
  }}
  .to-hl {{
    background: #FFE2E3; color: #B3282D; font-weight: 600;
    padding: 0.05rem 0.22rem; border-radius: 4px;
  }}

  .to-dom {{
    font-family: ui-monospace, Menlo, monospace; font-size: 1.28rem;
    font-weight: 700; letter-spacing: 0.02em;
  }}
  .to-dom-bad {{ color: {CORAL}; background: #FFE2E3; border-radius: 4px; padding: 0 2px; }}

  .to-link {{
    display: block; background: #fff; border: 1px solid {SOFT2};
    border-radius: 12px; padding: 0.85rem 1.05rem;
    margin-bottom: 0.55rem; text-decoration: none;
    box-shadow: 0 2px 8px rgba(27,33,64,0.04);
    transition: transform 0.15s ease, box-shadow 0.15s ease, border-color 0.15s ease;
  }}
  .to-link:hover {{
    transform: translateY(-2px) translateX(2px);
    box-shadow: 0 10px 22px rgba(108,76,230,0.14);
    border-color: {VIOLET};
  }}
  .to-link-label {{ display: block; font-weight: 700; color: {VIOLET}; font-size: 0.95rem; }}
  .to-link-note {{ display: block; color: {MUTE}; font-size: 0.84rem; margin-top: 0.2rem; line-height: 1.45; }}

  .to-empty {{
    background: linear-gradient(155deg, {SOFT} 0%, #fff 100%);
    border: 1px dashed {SOFT2}; border-radius: 18px; padding: 3rem 1.5rem;
    text-align: center; color: {MUTE};
  }}
  .to-empty-icon {{ font-size: 2rem; margin-bottom: 0.6rem; }}

  .stButton > button {{
    border-radius: 10px; border: 1px solid {SOFT2}; background: #fff;
    color: {INK}; font-weight: 600; font-size: 0.85rem; padding: 0.45rem 0.7rem;
    width: 100%; transition: all 0.15s ease;
  }}
  .stButton > button:hover {{
    border-color: {VIOLET}; color: {VIOLET};
    box-shadow: 0 4px 12px rgba(108,76,230,0.18); transform: translateY(-1px);
  }}
  .stButton > button[kind="primary"] {{
    background: linear-gradient(120deg, {VIOLET} 0%, {VIOLET_DK} 100%);
    border: none; color: #fff; box-shadow: 0 6px 16px rgba(108,76,230,0.32);
  }}
  .stButton > button[kind="primary"]:hover {{
    filter: brightness(1.06); color: #fff; transform: translateY(-1px);
  }}

  .stTextArea textarea {{
    border-radius: 12px !important; border: 1px solid {SOFT2} !important;
  }}
  .stTextArea textarea:focus {{
    border-color: {VIOLET} !important; box-shadow: 0 0 0 3px rgba(108,76,230,0.14) !important;
  }}

  .stTabs [data-baseweb="tab-list"] {{ gap: 0.4rem; }}
  .stTabs [data-baseweb="tab"] {{
    border-radius: 9px 9px 0 0; font-weight: 600; color: {MUTE};
  }}
  .stTabs [aria-selected="true"] {{ color: {VIOLET} !important; }}

  [data-testid="stExpander"] {{
    border-radius: 12px !important; border: 1px solid {SOFT2} !important;
    box-shadow: 0 2px 8px rgba(27,33,64,0.03);
  }}

  [data-testid="stAlert"] {{
    background: {SOFT} !important; border: 1px solid {SOFT2} !important;
    border-radius: 12px !important;
  }}
  [data-testid="stAlert"] p, [data-testid="stAlert"] span {{
    color: {INK} !important;
  }}

  [data-testid="stCheckbox"] label p, [data-testid="stCheckbox"] span {{
    color: {INK} !important;
  }}

  [data-testid="stMarkdownContainer"] p {{ color: {INK}; }}
</style>
""", unsafe_allow_html=True)


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------

def render_highlighted(text: str, spans) -> str:
    """Escape the message, then wrap each flagged span in a highlight."""
    escaped = html.escape(text)
    for span in sorted(spans, key=len, reverse=True):
        esc_span = html.escape(span)
        if not esc_span.strip():
            continue
        escaped = re.sub(
            f"(?<!>)({re.escape(esc_span)})",
            r'<mark class="to-hl">\1</mark>',
            escaped,
            flags=re.IGNORECASE,
        )
    return escaped


def score_panel(result: RiskResult):
    color = result.color
    verdict = {
        "HIGH RISK": "Do not pay, do not send documents.",
        "CAUTION": "Several warning signs — verify before acting.",
        "LIKELY GENUINE": "No structural scam markers found.",
    }[result.band]
    dark = {
        "HIGH RISK": "#C23F43",
        "CAUTION": "#CC8317",
        "LIKELY GENUINE": "#00816F",
    }[result.band]
    pct = f"{max(0, min(100, result.score)) * 3.6:.1f}deg"

    st.markdown(f"""
    <div class="to-score-wrap" style="background:linear-gradient(155deg,{color} 0%,{dark} 100%);box-shadow:0 14px 34px -8px {color}55;">
      <div class="to-gauge" style="background:conic-gradient(#fff {pct},rgba(255,255,255,0.28) 0);">
        <div class="to-gauge-inner" style="background:{color};">
          <div class="to-score-num">{result.score}</div>
          <div class="to-score-max">/ 100</div>
        </div>
      </div>
      <div>
        <div class="to-score-band">{result.band}</div>
        <div class="to-score-sub">{verdict}</div>
      </div>
    </div>
    """, unsafe_allow_html=True)


def flag_card(hit, color, delay=0.0):
    icon = "🚩" if hit.weight >= 25 else ("⚠️" if hit.weight >= 12 else "❗")
    st.markdown(f"""
    <div class="to-flag" style="border-left-color:{color};animation-delay:{delay}s;">
      <div class="to-flag-top">
        <div class="to-dot" style="background:{color};"></div>
        <div class="to-flag-label">{icon} {html.escape(hit.label)}</div>
        <div class="to-flag-w">+{hit.weight}</div>
      </div>
      <div class="to-flag-ev">{html.escape(hit.evidence)}</div>
      <div class="to-flag-why">{html.escape(hit.explanation)}</div>
    </div>
    """, unsafe_allow_html=True)


# --------------------------------------------------------------------------
# Header
# --------------------------------------------------------------------------

left, right = st.columns([3, 1])
with left:
    st.markdown("""
    <div class="to-header">
      <div class="to-logo">🛡️</div>
      <div>
        <div class="to-brand">Trust<span>Offer</span></div>
        <div class="to-tag">Paste a suspicious job offer. Get a risk score, the evidence
        behind it, and a way to verify it yourself.</div>
      </div>
    </div>
    """, unsafe_allow_html=True)
with right:
    st.markdown(
        '<div style="text-align:right;padding-top:0.9rem;">'
        '<span class="to-badge">✨ Layer 1 prototype</span></div>',
        unsafe_allow_html=True,
    )

st.markdown("<hr style='margin:1.3rem 0 0.4rem 0;border:none;border-top:1px solid #E8ECF9;'>",
            unsafe_allow_html=True)


# --------------------------------------------------------------------------
# Input
# --------------------------------------------------------------------------

if "text" not in st.session_state:
    st.session_state.text = ""

st.markdown('<div class="to-kicker">Try a sample</div>', unsafe_allow_html=True)
cols = st.columns(len(SAMPLES))
for col, (name, body) in zip(cols, SAMPLES.items()):
    with col:
        if st.button(name, key=f"s_{name}"):
            st.session_state.text = body

st.markdown('<div class="to-kicker">The message</div>', unsafe_allow_html=True)

tab_paste, tab_img, tab_pdf = st.tabs(["Paste text", "Screenshot", "PDF"])

with tab_paste:
    st.session_state.text = st.text_area(
        "Paste the forwarded offer",
        value=st.session_state.text,
        height=210,
        label_visibility="collapsed",
        placeholder="Paste the WhatsApp forward or email here…",
    )

with tab_img:
    st.info("Screenshot OCR arrives with the ingestion layer — Layer 1 scoring is complete "
            "and already accepts text from any source.", icon="🖼️")

with tab_pdf:
    st.info("PDF routing (text-layer extraction vs rasterise-then-OCR) arrives with the "
            "ingestion layer.", icon="📄")

c1, c2, c3 = st.columns([1.1, 1.5, 4])
with c1:
    go = st.button("Verify offer", type="primary")
with c2:
    whois_on = st.checkbox("Check domain age (slower)", value=False)


# --------------------------------------------------------------------------
# Results
# --------------------------------------------------------------------------

text = st.session_state.text.strip()

if not text:
    st.markdown(
        '<div class="to-empty"><div class="to-empty-icon">🔍</div>'
        'Pick a sample above or paste a message to begin.</div>',
        unsafe_allow_html=True,
    )
    st.stop()

msg = normalize(text, source_channel="paste")
result = score(msg, check_whois=whois_on)
spans = highlight_spans(msg)

st.markdown("<div style='height:1.2rem;'></div>", unsafe_allow_html=True)

col_score, col_flags = st.columns([1, 2])

with col_score:
    score_panel(result)

    st.markdown('<div class="to-kicker">What we extracted</div>', unsafe_allow_html=True)
    rows = [
        ("Company", msg.company_name),
        ("Role", msg.role),
        ("Sender", msg.sender_email),
        ("Domain", msg.domain),
        ("Fee", f"₹{msg.fee_demanded:,.0f}" if msg.fee_demanded else None),
        ("UPI", ", ".join(msg.upi_ids) if msg.upi_ids else None),
        ("Phone", ", ".join(msg.phone_numbers) if msg.phone_numbers else None),
        ("Documents", ", ".join(msg.documents_requested) if msg.documents_requested else None),
    ]
    body = "".join(
        f"<div style='display:flex;gap:0.7rem;padding:0.28rem 0;font-size:0.85rem;'>"
        f"<div style='color:{MUTE};min-width:80px;'>{k}</div>"
        f"<div style='color:{INK};font-weight:600;word-break:break-word;'>{html.escape(str(v))}</div></div>"
        for k, v in rows if v
    ) or f"<div style='color:{MUTE};font-size:0.85rem;'>No entities found.</div>"
    st.markdown(f'<div class="to-card">{body}</div>', unsafe_allow_html=True)

with col_flags:
    if result.hits:
        st.markdown(
            f'<div class="to-kicker">Red flags detected · {len(result.hits)}</div>',
            unsafe_allow_html=True,
        )
        for i, hit in enumerate(sorted(result.hits, key=lambda h: -h.weight)):
            flag_card(hit, result.color, delay=i * 0.05)
    else:
        st.markdown('<div class="to-kicker">Red flags detected · 0</div>', unsafe_allow_html=True)
        st.markdown(
            f'<div class="to-card" style="border-color:{TEAL};">'
            f'<b style="color:{TEAL};">✅ No structural scam markers fired.</b><br>'
            f'<span style="color:{MUTE};font-size:0.88rem;">This message asks for no money, '
            f'requests no identity documents, and uses no impersonated domain. Verify '
            f'independently anyway — the links below take under a minute.</span></div>',
            unsafe_allow_html=True,
        )

# ---- highlighted message ------------------------------------------------
st.markdown('<div class="to-kicker">The message, with flagged phrases marked</div>',
            unsafe_allow_html=True)
st.markdown(f'<div class="to-msg">{render_highlighted(text, spans)}</div>',
            unsafe_allow_html=True)

# ---- verify the real way ------------------------------------------------
paths = verification_paths(msg)

st.markdown('<div class="to-kicker">Verify the real way</div>', unsafe_allow_html=True)
st.markdown(
    f"<div style='color:{MUTE};font-size:0.92rem;margin-bottom:0.85rem;'>"
    f"Don't take our score on trust. These paths let you confirm or disprove the offer "
    f"yourself, independently of anything in the message.</div>",
    unsafe_allow_html=True,
)

vc1, vc2 = st.columns([1.35, 1])

with vc1:
    for link in paths["links"]:
        st.markdown(
            f'<a class="to-link" href="{link["url"]}" target="_blank">'
            f'<span class="to-link-label">{html.escape(link["label"])} ↗</span>'
            f'<span class="to-link-note">{html.escape(link["note"])}</span></a>',
            unsafe_allow_html=True,
        )

with vc2:
    diff = domain_diff(paths["claimed_domain"], paths["real_domain"])
    if diff:
        rendered = "".join(
            f'<span class="to-dom-bad">{html.escape(ch)}</span>' if bad else html.escape(ch)
            for ch, bad in diff
        )
        st.markdown(f"""
        <div class="to-card" style="border-color:{CORAL};">
          <div style="color:{MUTE};font-size:0.74rem;font-weight:700;letter-spacing:0.1em;">IN THE MESSAGE</div>
          <div class="to-dom" style="margin:0.3rem 0 0.9rem 0;">{rendered}</div>
          <div style="color:{MUTE};font-size:0.74rem;font-weight:700;letter-spacing:0.1em;">THE REAL DOMAIN</div>
          <div class="to-dom" style="color:{TEAL};margin-top:0.3rem;">{html.escape(paths["real_domain"])}</div>
        </div>
        """, unsafe_allow_html=True)
    elif paths["claimed_domain"]:
        st.markdown(f"""
        <div class="to-card">
          <div style="color:{MUTE};font-size:0.74rem;font-weight:700;letter-spacing:0.1em;">SENDER DOMAIN</div>
          <div class="to-dom" style="margin-top:0.3rem;color:{INK};">{html.escape(paths["claimed_domain"])}</div>
          <div style="color:{MUTE};font-size:0.84rem;margin-top:0.6rem;">
            Not a near-copy of a known recruiter domain. Confirm it belongs to the company
            using the links on the left.</div>
        </div>
        """, unsafe_allow_html=True)

    with st.expander("Copy-ready message to official HR"):
        st.code(paths["hr_template"], language=None)

# ---- how scoring works --------------------------------------------------
with st.expander("How this score is calculated"):
    st.markdown(
        "Layer 1 scores **structural invariants** — properties a scam cannot remove "
        "without ceasing to be profitable. It must eventually ask for money, ask for "
        "identity documents, or divert you to a non-official channel. These are not a "
        "keyword list we maintain; they are requirements of the fraud itself."
    )
    fired = {h.key for h in result.hits}
    md = "| Marker | Weight | Fired |\n|---|---|---|\n"
    for key, w in sorted(WEIGHTS.items(), key=lambda kv: -kv[1]):
        label = key.replace("_", " ").capitalize()
        md += f"| {label} | {w} | {'✅' if key in fired else '—'} |\n"
    st.markdown(md)
    st.caption("Total is capped at 100.  Under 30 likely genuine · 30–60 caution · above 60 high risk.")

st.markdown(
    f"<div style='color:{MUTE};font-size:0.78rem;margin-top:2rem;text-align:center;'>"
    f"TrustOffer · Layer 1 prototype · Layers 2 (semantic) and 3 (crowdsourced adaptation) "
    f"in development</div>",
    unsafe_allow_html=True,
)
