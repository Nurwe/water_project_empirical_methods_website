from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import pycountry
import streamlit as st
import streamlit.components.v1 as components

import sys
sys.path.insert(0, str(Path(__file__).parent))  # so site_content.py is found
import site_content  # texts, extension table, model comparison chart, questions

st.set_page_config(page_title="Water Scarcity and Growth", page_icon="💧", layout="wide")

# Page styling (fonts, header banner, tabs, cards) lives in style.css
st.markdown(f"<style>{(Path(__file__).parent / 'style.css').read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)

REPO_URL = "https://github.com/Nurwe/water_project_empirical_methods_website"
SITE_URL = "https://water-project-empirical-methods.streamlit.app/"
PAPER_URL = "https://www.bis.org/publications/working-paper-1314-economics-water-scarcity"

# Chart style shared by all Plotly figures
FONT = "Inter, system-ui, sans-serif"
NAVY = "#0b2545"

# Data built from the repo's PS3 files by PS_4/prepare_data.py
DATA_FILE = Path(__file__).parent / "data" / "panel.csv"
MAP_START = 1990  # before 1990 fewer than about 100 countries have data

# What each variable is: colour scale, unit, what the two ends of the scale mean, and a definition.
# lo/hi: ends of the colour scale (values beyond them get the end colour); log: colours on a log scale.
VARIABLES = {
    "Water scarcity: % of renewable resources": dict(
        col="ws_renewable", source="paper", scale="OrRd", unit="% of renewable water withdrawn", lo=0, hi=100,
        fmt=".1f", suffix=" %", low="little water used", high="100 or more",
        definition="Freshwater withdrawn as a share of all renewable water resources. "
                   "Capped at 100, as in the paper."),
    "Water scarcity: % of internal resources": dict(
        col="ws_internal", source="paper", scale="OrRd", unit="% of internal water withdrawn", lo=0, hi=100,
        fmt=".1f", suffix=" %", low="little water used", high="100 or more",
        definition="Freshwater withdrawn as a share of the renewable water that originates inside the "
                   "country. Capped at 100, as in the paper."),
    "Water scarcity: % of available freshwater": dict(
        col="ws_stress", source="paper", scale="OrRd", unit="% of available freshwater withdrawn", lo=0, hi=100,
        fmt=".1f", suffix=" %", low="little water used", high="100 or more",
        definition="Water stress (SDG 6.4.2): freshwater withdrawn as a share of the renewable water left "
                   "after the needs of nature. Capped at 100, as in the paper."),
    "Water use per person": dict(
        col="withdrawal_pc", source="paper", scale="Blues", unit="m³ per person per year", lo=10, hi=5000, log=True,
        fmt=",.0f", suffix=" m³", low="less water", high="more water",
        definition="Total water withdrawn per person and year. Colours use a log scale."),
    "GDP growth": dict(
        col="gdp_growth", source="paper", scale="RdBu", unit="% per year", lo=-10, hi=10,
        fmt=".1f", suffix=" %", low="shrinking", high="growing",
        definition="Yearly growth of real GDP. Colours stop at −10 and +10; hover shows the exact value."),
    "GDP per person": dict(
        col="gdp_pc", source="paper", scale="Greens", unit="2017 US dollars (PPP)", lo=500, hi=100000, log=True,
        fmt=",.0f", suffix=" $", low="poorer", high="richer",
        definition="GDP per person in 2017 US dollars, adjusted for prices (PPP). Colours use a log scale."),
    "Capital stock": dict(
        col="capital", source="added", scale="Purples", unit="billion 2017 US dollars (PPP)", lo=1, hi=20000,
        log=True, fmt=",.1f", suffix=" bn $", low="less capital", high="more capital",
        definition="Value of a country's buildings, machines and equipment (Penn World Table). "
                   "Colours use a log scale."),
    "Labour": dict(
        col="workers", source="added", scale="YlGn", unit="million people employed", lo=0.05, hi=500,
        log=True, fmt=",.2f", suffix=" m", low="fewer workers", high="more workers",
        definition="Labour = number of people with a job (Penn World Table). Colours use a log scale."),
    "Rainfall vs average (SPI)": dict(
        col="spi", source="added", scale="BrBG", unit="standard deviations from the 1961–90 normal", lo=-3, hi=3,
        fmt=".2f", suffix="", low="drier than normal", high="wetter than normal",
        definition="Yearly rainfall compared with the country's 1961–90 average. 0 = normal year; "
                   "a drought starts below −1. Colours stop at −3 and +3."),
}


SOURCE_NOTE = ("**Paper's data:** water (FAO AQUASTAT) and GDP (World Bank). "
               "**Added by us** for the extension: rainfall and drought (CRU climate data), "
               "capital and workers (Penn World Table).")


def label(name):
    """Variable name as shown in menus: our additions are marked."""
    return f"{name} · added by us" if VARIABLES[name]["source"] == "added" else name


@st.cache_data
def read_data(path, changed):
    """Read a data file once; `changed` (the file's time stamp) makes the cache reload after an update."""
    return pd.read_csv(path)


def load_panel():
    return read_data(DATA_FILE, DATA_FILE.stat().st_mtime)


@st.cache_data
def world_countries():
    """All countries (ISO3 code -> short name), to show 'No data' on the map."""
    return {c.alpha_3: getattr(c, "common_name", c.name) for c in pycountry.countries}


def no_data_layer(df, col):
    """Grey map layer for countries without a value: hover shows the name and 'No data'."""
    have = set(df.loc[df[col].notna(), "iso3"])
    missing = {k: v for k, v in world_countries().items() if k not in have}
    return go.Choropleth(
        locations=list(missing), z=[0] * len(missing), text=list(missing.values()),
        colorscale=[[0, "#e3e8ed"], [1, "#e3e8ed"]], showscale=False,
        marker_line_color="#ffffff", marker_line_width=0.4,
        hovertemplate="<b>%{text}</b><br>No data<extra></extra>",
    )


def tick_label(t):
    """Short legend numbers: -1.5, 80, 3k."""
    if abs(t) >= 1000:
        return f"{t / 1000:.0f}k"
    return f"{round(t, -1):.0f}" if abs(t) >= 100 else f"{t:.2g}".replace("-", "−")


def map_frame(df, info):
    """One year of the map: coloured countries."""
    d = df.dropna(subset=[info["col"]])
    z = np.log10(d[info["col"]]) if info.get("log") else d[info["col"]]
    return go.Choropleth(
        locations=d["iso3"], z=z, text=d["country"], customdata=d[info["col"]], coloraxis="coloraxis",
        marker_line_color="#ffffff", marker_line_width=0.4,
        hovertemplate=f"<b>%{{text}}</b><br>%{{customdata:{info['fmt']}}}{info['suffix']}<extra></extra>",
    )


def map_legend(info, lo, hi):
    """Colour legend as HTML: gradient bar, numbers, and what the two ends mean.
    HTML wraps on small screens, unlike Plotly's built-in colour bar."""
    colors = px.colors.sample_colorscale(px.colors.get_colorscale(info["scale"]), list(np.linspace(0, 1, 7)))
    ticks = np.geomspace(lo, hi, 4) if info.get("log") else np.linspace(lo, hi, 5)
    nums = "".join(f"<span>{tick_label(t)}</span>" for t in ticks)
    return f"""
    <div class="legend">
      <div class="legend-unit">{info['unit']}</div>
      <div class="legend-bar" style="background: linear-gradient(to right, {', '.join(colors)});"></div>
      <div class="legend-nums">{nums}</div>
      <div class="legend-ends"><span>← {info['low']}</span><span>{info['high']} →</span></div>
    </div>"""


def section(eyebrow, title, lead=None):
    """Small coloured label, heading and optional intro line."""
    st.markdown(f'<div class="eyebrow">{eyebrow}</div>', unsafe_allow_html=True)
    st.header(title)
    if lead:
        st.markdown(f'<p class="lead">{lead}</p>', unsafe_allow_html=True)


def placeholder(text):
    st.markdown(f'<p class="placeholder">{text}</p>', unsafe_allow_html=True)


# --- Country chart over time (Explore the Data tab) ---
LINE_COLORS = ["#0b2545", "#1d6fa5", "#7fb3d5", "#0e7c86", "#2e8b57", "#c0392b",
               "#8e44ad", "#b9770e", "#6c7a89"]


def country_chart(one, names):
    """All chosen variables in one chart. Same unit: real values. Different units: each line scaled
    from the country's lowest year (0) to its highest year (100); hover always shows the real value."""
    units = {VARIABLES[n]["unit"] for n in names}
    scaled = len(units) > 1
    fig = go.Figure()
    series = []  # (x, y, real values) per line, for the animation frames
    for n in names:
        info = VARIABLES[n]
        y = one[info["col"]]
        if scaled:
            lo, hi = y.min(), y.max()
            y = (y - lo) / (hi - lo) * 100 if hi > lo else y * 0 + 50
        series.append((one["year"], y, one[info["col"]]))
        color = LINE_COLORS[list(VARIABLES).index(n) % len(LINE_COLORS)]
        fig.add_trace(go.Scatter(
            x=one["year"], y=y, customdata=one[info["col"]], mode="lines+markers", name=label(n),
            line=dict(color=color, width=2.2, dash="dot" if info["source"] == "added" else "solid"),
            marker=dict(size=4, color=color), connectgaps=False,
            hovertemplate=f"{n}: %{{customdata:{info['fmt']}}}{info['suffix']}<extra></extra>"))
    # Play button: frame for each year shows the lines up to that year
    years = one["year"].tolist()
    fig.frames = [go.Frame(name=str(yr), data=[go.Scatter(x=x[x <= yr], y=y[x <= yr], customdata=c[x <= yr])
                                               for x, y, c in series]) for yr in years]
    step = dict(frame=dict(duration=150, redraw=False), transition=dict(duration=0), fromcurrent=True)
    jump = dict(frame=dict(duration=0, redraw=False), transition=dict(duration=0), mode="immediate")
    fig.update_layout(
        updatemenus=[dict(type="buttons", direction="left", showactive=False, x=0.1, xanchor="right",
                          y=0, yanchor="top", pad=dict(r=10, t=95), buttons=[
                              dict(label="&#9654;", method="animate",
                                   args=[None, {**step, "fromcurrent": False}]),
                              dict(label="&#9724;", method="animate", args=[[None], jump])])],
        sliders=[dict(active=len(years) - 1, x=0.1, len=0.9, y=0, yanchor="top", pad=dict(b=10, t=85),
                      currentvalue=dict(prefix="Up to ", font=dict(size=14, color=NAVY)),
                      steps=[dict(label=str(yr), method="animate", args=[[str(yr)], jump]) for yr in years])])
    pad = 1
    fig.update_xaxes(range=[min(years) - pad, max(years) + pad])
    if scaled:
        fig.update_yaxes(range=[-5, 105])
    else:
        vals = pd.concat([c for _, _, c in series]).dropna()
        log_axis = all(VARIABLES[n].get("log") for n in names)
        if log_axis:
            vals = np.log10(vals[vals > 0])
        spread = (vals.max() - vals.min()) * 0.06 or 1
        fig.update_yaxes(range=[vals.min() - spread, vals.max() + spread])
    one_unit = next(iter(units)) if units else ""
    log = not scaled and names and all(VARIABLES[n].get("log") for n in names)
    fig.update_yaxes(title="Scaled: 0 = country's lowest year, 100 = highest" if scaled else one_unit,
                     type="log" if log else "linear", gridcolor="#e3e9ef", zeroline=not scaled,
                     zerolinecolor="#c9d3dd", fixedrange=True)
    fig.update_xaxes(gridcolor="#e3e9ef", fixedrange=True)
    fig.update_layout(height=560, margin=dict(l=10, r=10, t=10, b=10), dragmode=False, hovermode="x unified",
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(family=FONT, color="#1b2a3a"), showlegend=True,
                      legend=dict(orientation="h", x=0, y=1.02, yanchor="bottom"),
                      hoverlabel=dict(bgcolor="white", bordercolor="#d5dde5", font=dict(family=FONT, size=12)))
    return fig, scaled


# --- Results of the paper's main table (files built by PS_4/prepare_results.R from the group's R code) ---
RED = "#c0392b"
FIT_RANGE = (-30, 40)  # vertical axis of the fitted-values chart
MODELS = {  # R variable name -> label, in the order of the table's columns
    "Freshwater_withdrawal_rIR": "(1) % of internal resources",
    "FreshwaterWithdrawal_rtrwr": "(2) % of renewable resources",
    "WaterStress": "(3) % of available freshwater",
}


def load_result(name):
    path = Path(__file__).parent / "data" / f"paper_{name}.csv"
    return read_data(path, path.stat().st_mtime)


def stars(p):
    return "***" if p < 0.01 else "**" if p < 0.05 else "*" if p < 0.1 else ""


def est(x):
    return f"{x:.3f}".replace("-", "−")


def table3_html(t):
    def row(label, term):
        cells = ""
        for m in (1, 2, 3):
            r = t[(t["model"] == m) & (t["term"] == term)]
            cells += (f"<td>{est(r['estimate'].iloc[0])}{stars(r['p'].iloc[0])}<br>"
                      f"<span>({r['se'].iloc[0]:.3f})</span></td>" if len(r) else "<td></td>")
        return f"<tr><td>{label}</td>{cells}</tr>"

    def group(label):
        return f'<tr class="group"><td colspan="4">{label}</td></tr>'

    def stat(label, col, fmt):
        return f"<tr><td>{label}</td>" + "".join(
            f"<td>{t.loc[t['model'] == m, col].iloc[0]:{fmt}}</td>" for m in (1, 2, 3)) + "</tr>"

    return ('<div class="reg-wrap"><table class="reg"><thead><tr><th>Outcome: GDP growth (%)</th>'
            "<th>(1)</th><th>(2)</th><th>(3)</th></tr></thead><tbody>"
            + group("Water scarcity: freshwater withdrawal")
            + "".join(row(label[4:], term) for term, label in MODELS.items())
            + group("Water use") + row("ln(water use per person)", "lnTotal_water_withdrawal_pc")
            + group("Control") + row("ln(GDP per person, PPP)", "lnGDP")
            + '</tbody><tbody class="stats">'
            + "<tr><td>Country and year fixed effects</td><td>yes</td><td>yes</td><td>yes</td></tr>"
            + stat("Observations", "n", ",") + stat("Countries", "countries", "d") + stat("R²", "r2", ".3f")
            + "</tbody></table></div>").replace("*", "&#42;")


def result_style(fig):
    """Shared look of the charts in the two results tabs."""
    axis = dict(gridcolor="#e3e9ef", zeroline=True, zerolinecolor="#c9d3dd", fixedrange=True)
    fig.update_xaxes(**axis)
    fig.update_yaxes(**axis)
    fig.update_layout(height=430, margin=dict(l=10, r=10, t=10, b=10), dragmode=False,
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(family=FONT, color="#1b2a3a"),
                      legend=dict(orientation="h", x=0, y=1.02, yanchor="bottom"),
                      hoverlabel=dict(bgcolor="white", bordercolor="#d5dde5", font=dict(family=FONT, size=13)))
    return fig


# --- Extension: growth split into the pieces of our regression (files from PS_4/prepare_results.R) ---
PIECES = {  # column -> (label, colour)
    "capital": ("Capital", "#4c78a8"),
    "workers": ("Labour", "#f58518"),
    "scarcity": ("Water scarcity", "#0e7c86"),
    "water_use": ("Water use", "#7fb3d5"),
    "drought": ("Drought", "#8c564b"),
    "fixed_effects": ("Fixed effects (country + year)", "#9aa8b6"),
    "country_effect": ("Country fixed effect", "#9aa8b6"),
    "year_effect": ("Year fixed effect", "#d0d8e0"),
    "unexplained": ("Unexplained", "#e45756"),
}
EXT_TERMS = {"capital": "lncn_diff", "workers": "lnemp_diff", "water_use": "lnTotal_water_withdrawal_diff",
             "drought": "drought"}


def load_extension(name):
    path = Path(__file__).parent / "data" / f"extension_{name}.csv"
    return read_data(path, path.stat().st_mtime)


def growth_parts_chart(d, by, split_fe=False, marks=None):
    """Stacked bars: each piece of growth; diamond = actual growth. by: 'year' or 'decade'.
    split_fe: show country and year fixed effects as two pieces instead of one.
    marks: significance stars per piece, shown in the legend."""
    marks = marks or {}
    d = d.assign(fixed_effects=d["country_effect"] + d["year_effect"])
    drop = "fixed_effects" if split_fe else ("country_effect", "year_effect")
    cols = [c for c in PIECES if c not in drop]
    if by == "decade":
        d = d.assign(period=(d["year"] // 10 * 10)).groupby("period")[cols + ["actual"]].mean().reset_index()
        d["x"] = d["period"].astype(str) + "s"
    else:
        d = d.assign(x=d["year"])

    def traces(rows):
        out = [go.Bar(x=rows["x"], y=rows[c], name=PIECES[c][0] + marks.get(c, ""), marker_color=PIECES[c][1],
                      marker_line_width=0, hovertemplate=f"{PIECES[c][0]}: %{{y:+.2f}} points<extra></extra>")
               for c in cols]
        out.append(go.Scatter(x=rows["x"], y=rows["actual"], mode="markers", name="Actual growth",
                              marker=dict(symbol="diamond", size=10, color="#111111",
                                          line=dict(color="#ffffff", width=1)),
                              hovertemplate="<b>Actual growth: %{y:.2f} %</b><extra></extra>"))
        return out

    fig = go.Figure(traces(d))
    if by == "year":  # play button: bars appear year by year
        xs = d["x"].tolist()
        # Every frame keeps all bars (later years at height 0), so no new bar is ever created during the
        # animation: new bars are drawn black for a moment before they get their colour.
        def frame(x):
            shown = d["x"] <= x
            return [go.Bar(y=d[c].where(shown, 0)) for c in cols] + [go.Scatter(y=d["actual"].where(shown))]

        fig.frames = [go.Frame(name=str(x), data=frame(x)) for x in xs]
        step = dict(frame=dict(duration=200, redraw=False), transition=dict(duration=0), fromcurrent=False)
        jump = dict(frame=dict(duration=0, redraw=False), transition=dict(duration=0), mode="immediate")
        fig.update_layout(
            updatemenus=[dict(type="buttons", direction="left", showactive=False, x=0.1, xanchor="right",
                              y=0, yanchor="top", pad=dict(r=10, t=45), buttons=[
                                  dict(label="&#9654;", method="animate", args=[None, step]),
                                  dict(label="&#9724;", method="animate", args=[[None], jump])])],
            sliders=[dict(active=len(xs) - 1, x=0.1, len=0.9, y=0, yanchor="top", pad=dict(b=10, t=35),
                          currentvalue=dict(prefix="Up to ", font=dict(size=14, color=NAVY)),
                          steps=[dict(label=str(x), method="animate", args=[[str(x)], jump]) for x in xs])])
        fig.update_xaxes(range=[min(xs) - 1, max(xs) + 1])
        pos = d[cols].clip(lower=0).sum(axis=1).max()
        neg = d[cols].clip(upper=0).sum(axis=1).min()
        top, bottom = max(pos, d["actual"].max()), min(neg, d["actual"].min())
        fig.update_yaxes(range=[bottom - 1, top + 1])
    else:
        fig.update_xaxes(type="category")
    fig.add_hline(y=0, line=dict(color="#5b6b7c", width=1))
    fig.update_xaxes(gridcolor="#e3e9ef", fixedrange=True)
    fig.update_yaxes(title="Contribution to GDP growth (percentage points)", gridcolor="#e3e9ef",
                     zeroline=False, fixedrange=True)
    fig.update_layout(barmode="relative", bargap=0.25, height=500 if by == "year" else 430,  # +50 px for the legend row
                      margin=dict(l=10, r=10, t=75, b=10), dragmode=False, hovermode="x unified",
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(family=FONT, color="#1b2a3a"),
                      legend=dict(orientation="h", x=0, y=1.04, yanchor="bottom", traceorder="normal"),  # above the plot area
                      hoverlabel=dict(bgcolor="white", bordercolor="#d5dde5", font=dict(family=FONT, size=12)))
    return fig


# --- What-if calculator (Our Extension tab): growth of a typical year when the variables change ---
WHATIF = [  # (column in growth_parts, label, slider range in % change this year)
    ("scarcity", "Water scarcity", (-30.0, 30.0)),
    ("water_use", "Water use", (-30.0, 30.0)),
    ("capital", "Capital", (-10.0, 20.0)),
    ("workers", "Labour", (-10.0, 15.0)),
]


def whatif_inputs(parts, coefs, model, country):
    """Betas, the country's average yearly change of each variable (in %) and its typical growth.
    Typical year: country fixed effect + average year effect + beta x the country's average changes, no drought."""
    beta = {c: coefs.loc[t, "estimate"] for c, t in EXT_TERMS.items()}
    sc = coefs.loc[coefs.index.str.contains("Freshwater|WaterStress")].iloc[0]
    beta["scarcity"] = sc["estimate"]
    allm = parts[parts["model"] == model]
    d = allm[allm["country"] == country]
    avg = {c: (d[c].mean() / beta[c]) for c, _, _ in WHATIF}  # contribution = 100 x beta x change
    base = d["country_effect"].iloc[0] + allm["year_effect"].mean()
    typical = base + sum(d[c].mean() for c, _, _ in WHATIF)
    return beta, avg, base, typical


# "Copy link" button, drawn on top of the banner's top-right corner (see .st-key-share in style.css)
with st.container(key="share"):
    components.html(
        f"""
        <button id="b" onclick="copy()">🔗 Copy link</button>
        <script>
          function copy() {{
            const url = "{SITE_URL}", b = document.getElementById("b");
            const done = () => {{ b.textContent = "✓ Link copied"; setTimeout(() => b.textContent = "🔗 Copy link", 2000); }};
            // Fallback for browsers/iframes that block the clipboard API
            const old = () => {{ const t = document.createElement("textarea"); t.value = url;
              document.body.appendChild(t); t.select(); document.execCommand("copy"); t.remove(); done(); }};
            navigator.clipboard ? navigator.clipboard.writeText(url).then(done, old) : old();
          }}
        </script>
        <style>
          body {{ margin: 0; display: flex; justify-content: flex-end; background: transparent; }}
          button {{ font: 500 13px Inter, system-ui, sans-serif; color: #fff; cursor: pointer;
                    background: rgba(255,255,255,0.12); border: 1px solid rgba(255,255,255,0.35);
                    border-radius: 999px; padding: 6px 14px; }}
          button:hover {{ background: rgba(255,255,255,0.22); }}
        </style>
        """,
        height=36,
    )

# --- Header banner ---
st.markdown(
    f"""
    <div class="hero">
      <div class="kicker">Empirical Methods · UZH · Fall 2026</div>
      <h1>Water Scarcity and Economic Growth</h1>
      <p class="sub">A replication and extension: does water scarcity slow down growth,
      and what do weather shocks tell us about it?</p>
      <div class="paper">
        <span class="label">Paper</span>
        <a href="{PAPER_URL}" target="_blank" rel="noopener"><i>The economics of water scarcity</i> ↗</a>
        · Jon Frost, Carlos Madeira and
        Serafín Martínez Jaramillo · BIS Working Papers No 1314, December 2025
      </div>
      <div class="summary"><b>In short:</b> The paper asks whether water scarcity is linked to slower
      economic growth. The authors find a negative
      correlation: when a country uses a larger share of its available water, its economy tends to grow
      a bit more slowly.</div>
      <svg class="wave" viewBox="0 0 1200 46" preserveAspectRatio="none">
        <path d="M0,24 C200,46 400,2 600,22 C800,42 1000,6 1200,24 L1200,46 L0,46 Z"
              fill="#ffffff"/>
      </svg>
    </div>
    """,
    unsafe_allow_html=True,
)

tab_paper, tab_data, tab_results, tab_extension, tab_questions = st.tabs(
    ["The Paper", "Explore the Data", "Paper's Results", "Our Extension", "Questions"]
)

# --- Tab 1: the paper's discussion and main arguments ---
with tab_paper:
    col_text, col_facts = st.columns([2, 1], gap="large")
    with col_text:
        section("Background", "What is the paper about?")
        st.markdown(
            "The paper by Frost, Madeira and Martínez Jaramillo (2025) studies the relationship "
            "between water scarcity and economic growth.\n\n"
            "**Why does this matter?**\n\n"
            "1. It may help us understand why some countries grow faster than others, "
            "once water is also taken into account.\n"
            "2. Looking ahead, climate change could change how water is spread over the year "
            "and make it scarcer. Knowing how water scarcity is linked to growth helps us see "
            "how this could affect economic growth in the future.")

    with col_facts:
        with st.container(border=True, key="glance"):  # compact tiles (style.css), so no gap under the text
            st.markdown("**At a glance: full dataset**")
            facts = load_panel()
            st.metric("Countries", facts["iso3"].nunique())
            st.metric("Years", f"{facts['year'].min()}–{facts['year'].max()}")
            st.metric("Country-years", f"{len(facts):,}")

    # Everything below Background uses the full width (no empty column next to it)
    section("Theory", "How can water affect the economy?")
    st.markdown(
        "The authors start from a simple idea. What a country produces depends on its machines "
        "and buildings (capital), its workers (labour), and how efficiently it combines them "
        "(productivity). The authors add water to this list, and water matters in two ways:\n\n"
        "- **Directly:** water is an input of its own, because farms, factories and households "
        "need it to produce.\n"
        "- **Indirectly:** water makes machines and workers more productive.\n\n"
        "The scarcer water is, the less each extra unit adds to output, because getting it "
        "becomes harder and more costly.")
    with st.expander("Show the formula"):
        # One line on normal screens, two lines on narrow ones (switched in style.css)
        with st.container(key="formula_wide"):
            st.latex(r"Y_{c,t} = TFP_{c,t}\left(\frac{W_{c,t}}{1+WS_{c,t}}\right)^{1-\alpha-\theta}"
                     r"\big(K_{c,t}\,p(W_{c,t})\big)^{\alpha}\big(L_{c,t}\,h(W_{c,t})\big)^{\theta}")
        with st.container(key="formula_narrow"):
            st.latex(r"\begin{aligned}Y_{c,t} ={}& TFP_{c,t}\left(\frac{W_{c,t}}{1+WS_{c,t}}\right)^{1-\alpha-\theta}"
                     r"\\ &\times \big(K_{c,t}\,p(W_{c,t})\big)^{\alpha}\big(L_{c,t}\,h(W_{c,t})\big)^{\theta}\end{aligned}")
        st.markdown(
            "*Y* = output, *TFP* = productivity, *K* = capital, *L* = workers, *W* = water use, "
            "*WS* = water scarcity, for country *c* in year *t*. *α* and *θ* are the shares of "
            "output that go to capital and labour. *p(·)* and *h(·)* show how water makes "
            "capital and workers more productive.")

    section("Approach", "Method")
    site_content.paper_method()

    section("Argument", "Main arguments")
    site_content.paper_arguments()


# --- Tab 2: interactive data exploration ---
with tab_data:
    section("Interactive", "World map",
            "Pick a variable and press play to see how it changes over time. "
            "Hover over a country to see its values.")
    panel = load_panel()
    variable = st.selectbox("Variable", list(VARIABLES), format_func=label, help=SOURCE_NOTE)
    info = VARIABLES[variable]
    lo, hi = info["lo"], info["hi"]  # same colour range for all years, so changes over time are visible

    # Animated map: play button + year slider under the map; opens on the latest year.
    by_year = {y: d for y, d in panel[panel["year"] >= MAP_START].groupby("year")}
    years = list(by_year)
    layers = {y: [map_frame(d, info), no_data_layer(d, info["col"])] for y, d in by_year.items()}
    fig = go.Figure(data=layers[years[-1]],
                    frames=[go.Frame(data=layers[y], name=str(y)) for y in years])
    step = dict(frame=dict(duration=500, redraw=True), transition=dict(duration=0), fromcurrent=True)
    jump = dict(frame=dict(duration=0, redraw=True), transition=dict(duration=0), mode="immediate")
    fig.update_layout(
        coloraxis=dict(colorscale=info["scale"], showscale=False,
                       cmin=np.log10(lo) if info.get("log") else lo,
                       cmax=np.log10(hi) if info.get("log") else hi),
        updatemenus=[dict(type="buttons", direction="left", showactive=False, x=0.1, xanchor="right",
                          y=0, yanchor="top", pad=dict(r=10, t=35), buttons=[
                              dict(label="&#9654;", method="animate", args=[None, step]),
                              dict(label="&#9724;", method="animate", args=[[None], jump])])],
        sliders=[dict(active=len(years) - 1, x=0.1, len=0.9, y=0, yanchor="top", pad=dict(b=10, t=25),
                      currentvalue=dict(prefix="Year: ", font=dict(size=14, color=NAVY)),
                      steps=[dict(label=str(y), method="animate", args=[[str(y)], jump]) for y in years])],
    )
    fig.update_geos(projection_type="natural earth")
    fig.update_geos(showframe=False, showcoastlines=False, showcountries=True,
                    countrycolor="#ffffff", countrywidth=0.4,
                    showocean=True, oceancolor="#eef4f9", landcolor="#e3e8ed",
                    bgcolor="rgba(0,0,0,0)", lataxis_range=[-58, 85])  # cut off Antarctica
    # Static map: no dragging/rotating/zooming, hover only
    fig.update_layout(
        margin=dict(l=0, r=0, t=0, b=0), height=520, dragmode=False,  # height adjusted to screen width below
        font=dict(family=FONT, color="#1b2a3a"),
        hoverlabel=dict(bgcolor="white", bordercolor="#d5dde5", font=dict(family=FONT, size=13)),
    )
    with st.container(border=True, key="world_map_card"):
        st.markdown(map_legend(info, lo, hi), unsafe_allow_html=True)
        st.plotly_chart(fig, use_container_width=True, key="world_map",
                        config={"scrollZoom": False, "displayModeBar": False, "responsive": True})
        st.caption(f"**{variable}:** {info['definition']} Countries with no value that year are grey.")
    # Fit the map's height to its width (otherwise phones get a tiny map with empty space around it).
    # Runs in the page: map height = half its width + room for the play button/slider, max 520 px.
    components.html(
        """<script>
        const P = window.parent, doc = P.document;
        // Timer runs on the page (not this hidden frame, which browsers slow down); started only once
        if (!P.__mapFit) P.__mapFit = P.setInterval(() => {
          const gd = doc.querySelector('.st-key-world_map_card .js-plotly-plot');
          if (!gd || !gd.layout || !P.Plotly || gd.offsetWidth === 0) return;
          const h = Math.min(520, Math.round(gd.offsetWidth * 0.5 + 110));
          // Streamlit's wrappers keep their own height, so resize them too
          for (const sel of ['[data-testid="stPlotlyChart"]', '[data-testid="stFullScreenFrame"]',
                             '[data-testid="stElementContainer"]']) {
            const box = gd.closest(sel);
            if (box && box.style.height !== h + 'px') { box.style.height = h + 'px'; box.style.flexBasis = h + 'px'; }
          }
          if (Math.abs((gd.layout.height || 0) - h) > 4) P.Plotly.relayout(gd, {height: h});
        }, 300);
        </script>""",
        height=0,
    )

    # Country details: pick a country from the list
    section("By country", "Country details", "Pick a country to see how its variables changed over time.")
    countries = sorted(panel["country"].unique())
    country = st.selectbox("Country", countries, index=countries.index("Switzerland"))
    one = panel[panel["country"] == country].sort_values("year")
    paper_vars = [n for n, v in VARIABLES.items() if v["source"] == "paper"]
    added_vars = [n for n, v in VARIABLES.items() if v["source"] == "added"]
    picked = st.pills("From the paper's data", paper_vars, selection_mode="multi", key="vars_paper",
                      default=["Water scarcity: % of renewable resources", "GDP growth"])
    picked += st.pills("Added by us (extension)", added_vars, selection_mode="multi", key="vars_added")
    with st.container(border=True):
        names = [n for n in VARIABLES if n in picked]  # keep a fixed order
        if names:
            fig_c, scaled = country_chart(one, names)
            st.plotly_chart(fig_c, use_container_width=True, key="country_chart", config={"displayModeBar": False})
            st.caption(("The variables have different units, so each line runs from the country's lowest year (0) "
                        "to its highest (100). Hover to see the real values. " if scaled else "")
                       + "Press ▶ to watch the lines build up year by year. Dotted lines: data we added. "
                       "Gaps: no data that year.")
        else:
            placeholder("Pick at least one variable above.")
        st.caption(SOURCE_NOTE)
    table = one.set_index("year").sort_index(ascending=False)
    table = table[[v["col"] for v in VARIABLES.values()] + ["drought"]]
    table["drought"] = table["drought"].map({0: "no", 1: "yes"})
    table.columns = [*map(label, VARIABLES), "Drought · added by us"]
    table.index = table.index.astype(str)
    table.index.name = "Year"
    with st.expander("All values as a table"):
        st.dataframe(table.round(2), use_container_width=True, height=320)

    section("Interactive", "All countries together",
            "Look at one variable, or two against each other. Hover over a point to see the country.")
    mode = st.radio("Show", ["One variable", "Two variables"], horizontal=True, label_visibility="collapsed")
    c1, c2, c3 = st.columns([2, 2, 1.4])
    names = list(VARIABLES)
    x_name = c1.selectbox("Variable" if mode == "One variable" else "Horizontal axis", names, key="x_var",
                          format_func=label, help=SOURCE_NOTE)
    y_name = None
    if mode == "Two variables":
        y_name = c2.selectbox("Vertical axis", names, index=names.index("GDP per person"), key="y_var",
                              format_func=label)
    year = c3.select_slider("Year", years, value=years[-1], key="scatter_year")
    vx, vy = VARIABLES[x_name], VARIABLES[y_name] if y_name else None
    points = by_year[year].dropna(subset=[v["col"] for v in (vx, vy) if v])
    fig2 = go.Figure()
    hover = "<b>%{text}</b><br>"
    if vy:
        xs, ys = points[vx["col"]], points[vy["col"]]
        hover += (f"{x_name}: %{{x:{vx['fmt']}}}{vx['suffix']}<br>"
                  f"{y_name}: %{{y:{vy['fmt']}}}{vy['suffix']}<extra></extra>")
        fig2.update_xaxes(title=f"{x_name}<br>({vx['unit']})", type="log" if vx.get("log") else "linear")
        fig2.update_yaxes(title=f"{y_name}<br>({vy['unit']})", type="log" if vy.get("log") else "linear")
    else:  # every country is one point, sorted from lowest to highest
        points = points.sort_values(vx["col"])
        xs, ys = np.arange(1, len(points) + 1), points[vx["col"]]
        hover += f"%{{y:{vx['fmt']}}}{vx['suffix']}<extra></extra>"
        fig2.update_xaxes(title="Countries, from lowest to highest", showticklabels=False)
        fig2.update_yaxes(title=vx["unit"], type="log" if vx.get("log") else "linear")
    fig2.add_trace(go.Scatter(
        x=xs, y=ys, mode="markers", text=points["country"], hovertemplate=hover, showlegend=False,
        marker=dict(size=9, color="#1d6fa5", opacity=0.8, line=dict(color="#ffffff", width=1))))
    fig2.update_xaxes(gridcolor="#e3e9ef", zeroline=False, fixedrange=True)
    fig2.update_yaxes(gridcolor="#e3e9ef", zeroline=False, fixedrange=True)
    fig2.update_layout(height=460, margin=dict(l=10, r=10, t=10, b=10), dragmode=False,
                       paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                       font=dict(family=FONT, color="#1b2a3a"),
                       hoverlabel=dict(bgcolor="white", bordercolor="#d5dde5", font=dict(family=FONT, size=13)))
    with st.container(border=True):
        st.plotly_chart(fig2, use_container_width=True, key="scatter", config={"displayModeBar": False})
        st.caption(f"{len(points)} countries with data in {year}.")

# --- Tab 3: the paper's results ---
with tab_results:
    section("Findings", "Main results")
    site_content.main_results(load_result("table3"), load_result("fit"))

    section("The paper", "Main table",
            "Table 3 of the paper: yearly GDP growth and water scarcity. "
            "Our replication gives the same numbers.")
    with st.container(border=True):
        # Plain-language summary for everyone; the full regression table for readers who want it
        site_content.summary_table(load_result("table3"), list(MODELS), 1.0,
                                   "If scarcity is 1 percentage point higher, GDP growth is …")
        with st.expander("Show the full regression table"):
            # One line on normal screens, several lines on narrow ones (switched in style.css)
            with st.container(key="table3_eq_wide"):
                st.latex(r"\text{GDP growth}_{c,t} = \beta\,\text{Scarcity}_{c,t}"
                         r" + \gamma_1 \ln(\text{Water use per person})_{c,t}"
                         r" + \gamma_2 \ln(\text{GDP per person})_{c,t}"
                         r" + \alpha_c + \delta_t + \varepsilon_{c,t}")
            with st.container(key="table3_eq_narrow"):
                st.latex(r"""\begin{aligned}\text{GDP growth}_{c,t} ={}& \beta\,\text{Scarcity}_{c,t} \\
                             &+ \gamma_1 \ln(\text{Water use per person})_{c,t} \\
                             &+ \gamma_2 \ln(\text{GDP per person})_{c,t} \\
                             &+ \alpha_c + \delta_t + \varepsilon_{c,t}\end{aligned}""")
            st.markdown(table3_html(load_result("table3")), unsafe_allow_html=True)
            st.caption("c = country, t = year; α and δ are country and year fixed effects; ε is the error. "
                       "Only country-years with data for all variables are used. "
                       "Standard errors in parentheses, clustered by country. "
                       "\\*\\*\\* p < 0.01, \\*\\* p < 0.05, \\* p < 0.10.")

    section("The paper", "Fitted regression",
            "Choose how water scarcity is measured.")
    labels = list(MODELS.values())
    choice = st.radio("Scarcity measure", labels, horizontal=True, key="model")
    number = labels.index(choice) + 1
    coefs = load_result("table3")
    main = coefs[(coefs["model"] == number) & (coefs["term"] == list(MODELS)[number - 1])].iloc[0]

    with st.container(border=True):
        st.markdown(f"**Fitted and actual growth** · R² = **{main['r2']:.3f}** "
                    f"(the model explains {main['r2'] * 100:.0f} % of the differences in growth)")
        fit = load_result("fit")
        fit = fit[fit["model"] == number]
        shown = fit[fit["actual"].between(*FIT_RANGE)]
        fig4 = go.Figure([
            go.Scatter(x=shown["fitted"], y=shown["actual"], mode="markers", name="One country in one year",
                       marker=dict(size=5, color="#1d6fa5", opacity=0.3), customdata=shown[["country", "year"]],
                       hovertemplate="<b>%{customdata[0]}, %{customdata[1]}</b><br>Fitted: %{x:.1f} %"
                                     "<br>Actual: %{y:.1f} %<extra></extra>"),
            go.Scatter(x=[-10, 22], y=[-10, 22], mode="lines", line=dict(color=RED, width=2),
                       name="Perfect fit", hoverinfo="skip"),
        ])
        fig4.update_xaxes(title="GDP growth fitted by the model (%)", range=[-10, 23])
        fig4.update_yaxes(title="Actual GDP growth (%)", range=list(FIT_RANGE))
        st.plotly_chart(result_style(fig4), use_container_width=True, key="fit_chart",
                        config={"displayModeBar": False})
        st.caption("The closer a dot is to the red line, the better the model fits that country and year. "
                   f"To keep the chart readable, {len(fit) - len(shown)} of {len(fit):,} country-years with actual "
                   f"growth below −{-FIT_RANGE[0]} % or above {FIT_RANGE[1]} % are not shown.")

# --- Tab 4: our extension ---
with tab_extension:
    section("Our work", "Extension")
    site_content.extension(load_extension("coefs"), load_extension("growth_parts"), load_result("table3"))

    section("Our work", "What drives growth, year by year",
            "Each bar splits one year's GDP growth into the pieces of our extension's regression: "
            "each variable's coefficient times how much that variable changed.")
    parts_all = load_extension("growth_parts")
    # All choices on one row, so chart and controls fit on one screen
    e1, e2, e3, e4 = st.columns([1.5, 2, 1.1, 1.5], vertical_alignment="center")
    countries_ext = sorted(parts_all["country"].unique())
    ext_country = e1.selectbox("Country", countries_ext, index=countries_ext.index("Switzerland"), key="ext_country")
    ext_choice = e2.selectbox("Scarcity measure", list(MODELS.values()), key="ext_model")
    ext_by = e3.radio("Show", ["Every year", "By decade"], key="ext_by")
    split_fe = e4.toggle("Fixed effects separately", key="ext_split_fe",
                         help="Show the country and the year fixed effect as two pieces instead of one.")
    ext_model = list(MODELS.values()).index(ext_choice) + 1
    d_ext = parts_all[(parts_all["model"] == ext_model) & (parts_all["country"] == ext_country)].sort_values("year")
    ce = load_extension("coefs")
    ce = ce[ce["model"] == ext_model].set_index("term")
    sc = ce.loc[ce.index.str.endswith("_diff") & ce.index.str.contains("Freshwater|WaterStress")].iloc[0]
    marks = {"scarcity": stars(sc["p"]), **{c: stars(ce.loc[t, "p"]) for c, t in EXT_TERMS.items()}}
    with st.container(border=True):
        if len(d_ext):
            st.plotly_chart(growth_parts_chart(d_ext, "year" if ext_by == "Every year" else "decade", split_fe,
                                               marks),
                            use_container_width=True, key="growth_parts", config={"displayModeBar": False})
        else:
            placeholder("No year with all the variables for this country.")
        betas = [("Water scarcity", sc)] + [(PIECES[c][0], ce.loc[t]) for c, t in EXT_TERMS.items()]
        st.caption("Pieces add up to actual growth (♦). Stars show how significant each coefficient is.")
        with st.expander("How to read this chart"):
            st.caption("Coefficients used: " + " · ".join(
                f"{n} {est(r['estimate'])}{stars(r['p'])}" for n, r in betas)
                + f" (N = {int(ce['n'].iloc[0]):,}). "
                r"\*\*\* p < 0.01, \*\* p < 0.05, \* p < 0.10; no star = not significant. "
                "**Fixed effects:** the country fixed effect (the country's usual growth) plus the year fixed "
                "effect (shocks shared by all countries that year, e.g. 2009, 2020). "
                "**Unexplained** is what the model does not explain.")

    section("Try it", "What if?",
            "Change the variables and see how the model's predicted GDP growth for a typical year of a "
            "country changes. Choose the paper's model (Table 3) or our extension.")
    # Compact layout: the three choices on one row; sliders on the left, result and chart on the right
    w0, w1, w2 = st.columns([1.2, 1, 1.4])
    wi_kind = w0.radio("Model", ["Paper (Table 3)", "Our extension"], horizontal=True, key="wi_kind")
    paper_kind = wi_kind.startswith("Paper")
    wi_choice = w2.selectbox("Scarcity measure", list(MODELS.values()), key="wi_model")
    wi_model = list(MODELS.values()).index(wi_choice) + 1
    if paper_kind:
        wi_rows = load_result("whatif")
        wi_rows = wi_rows[wi_rows["model"] == wi_model]
        wi_countries = sorted(wi_rows["country"])
    else:
        wi_countries = countries_ext
    wi_country = w1.selectbox("Country", wi_countries,
                              index=wi_countries.index("Switzerland") if "Switzerland" in wi_countries else 0,
                              key=f"wi_country_{'paper' if paper_kind else 'ext'}")
    tag = f"{wi_kind}_{wi_model}_{wi_country}"  # new model/country: sliders start again at its averages
    with st.container(border=True):
        left, right = st.columns([1, 1.3], gap="large")
        s1 = s2 = left  # all sliders stacked in the left column
        if paper_kind:
            t3 = load_result("table3")
            t3 = t3[t3["model"] == wi_model].set_index("term")
            row = wi_rows[wi_rows["country"] == wi_country].iloc[0]
            b_sc = t3.loc[list(MODELS)[wi_model - 1]]
            b_w, b_g = t3.loc["lnTotal_water_withdrawal_pc"], t3.loc["lnGDP"]
            typical = row["typical"]
            sc_start = float(round(row["scarcity_avg"], 1))
            level = s1.slider(f"Water scarcity{stars(b_sc['p'])}: level (%)", 0.0, 100.0,
                              sc_start, 0.5, key=f"wi_sc_{tag}",
                              help=f"Country's average: {row['scarcity_avg']:.1f} %. Coefficient: {est(b_sc['estimate'])} "
                                   "per percentage point.")
            w_ch = s2.slider(f"Water use per person{stars(b_w['p'])}: vs. average (%)",
                             -50.0, 100.0, 0.0, 1.0, key=f"wi_w_{tag}",
                             help=f"Country's average: {row['water_pc_avg']:,.0f} m³ per person. "
                                  f"Coefficient: {est(b_w['estimate'])} on the log.")
            g_ch = s1.slider(f"GDP per person{stars(b_g['p'])}: vs. average (%)",
                             -50.0, 100.0, 0.0, 1.0, key=f"wi_g_{tag}",
                             help=f"Country's average: {row['gdp_pc_avg']:,.0f} US dollars. "
                                  f"Coefficient: {est(b_g['estimate'])} on the log.")
            effects = {"Water scarcity": b_sc["estimate"] * (level - sc_start),
                       "Water use": b_w["estimate"] * np.log1p(w_ch / 100),
                       "GDP per person": b_g["estimate"] * np.log1p(g_ch / 100)}
            note = ("**Typical year:** the country's fixed effect, the average year effect (a normal year for the "
                    "world, no crisis like 2009 or 2020) and the country's average values. Scarcity is a level, "
                    "so moving it by 1 point changes growth by the coefficient; water use and GDP per person enter "
                    "as logs, so +10 % changes growth by the coefficient × ln(1.1). ")
        else:
            wi_coefs = load_extension("coefs")
            wi_coefs = wi_coefs[wi_coefs["model"] == wi_model].set_index("term")
            beta, avg, base, typical = whatif_inputs(parts_all, wi_coefs, wi_model, wi_country)
            p_of = {c: wi_coefs.loc[t, "p"] for c, t in EXT_TERMS.items()}
            p_of["scarcity"] = wi_coefs.loc[wi_coefs.index.str.contains("Freshwater|WaterStress"), "p"].iloc[0]
            moved, start_of = {}, {}
            for n, (c, name, (lo, hi)) in enumerate(WHATIF):
                start = start_of[c] = float(np.clip(round(avg[c], 1), lo, hi))
                moved[c] = (s1 if n % 2 == 0 else s2).slider(
                    f"{name}{stars(p_of[c])}: growth this year (%)", lo, hi, start, 0.5, key=f"wi_{c}_{tag}",
                    help=f"Country's average: {avg[c]:+.1f} % per year. Coefficient: {est(beta[c])}.")
            drought_on = left.toggle(f"Drought this year{stars(p_of['drought'])}", key=f"wi_drought_{tag}")
            effects = {name: beta[c] * (moved[c] - start_of[c]) for c, name, _ in WHATIF}
            effects["Drought"] = 100 * beta["drought"] if drought_on else 0.0
            note = ("**Typical year:** the country's fixed effect, the average year effect (a normal year for the "
                    "world, no crisis like 2009 or 2020), each variable growing at the country's average rate, and "
                    "no drought. Each slider is this year's growth of the variable; the change in GDP growth is "
                    "coefficient × change. ")
        effects = {k: round(v, 4) + 0.0 for k, v in effects.items()}  # no "-0.00"
        new = typical + sum(effects.values())
        # Headline: typical year → with your changes (difference coloured green/red)
        diff = new - typical
        diff_html = (f'<span style="font-size:0.95rem;color:{"#2e8b57" if diff > 0 else "#c0392b"}">'
                     f'{diff:+.2f} points</span>' if abs(diff) >= 0.005 else "")
        right.markdown(
            f'<div style="color:var(--muted);font-size:0.88rem">Predicted GDP growth</div>'
            f'<div style="display:flex;align-items:baseline;gap:0.6rem;flex-wrap:wrap;margin-bottom:0.3rem">'
            f'<span style="color:var(--muted)">typical year {typical:.2f} % →</span>'
            f'<span style="font-size:1.7rem;font-weight:600;color:{NAVY}">{new:.2f} %</span>{diff_html}</div>'
            f'<div style="color:var(--muted);font-size:0.8rem">Effect of each change on growth (points)</div>',
            unsafe_allow_html=True)
        # Sideways bars: one per variable, only its effect (green = faster growth, red = slower)
        names, vals = list(effects)[::-1], list(effects.values())[::-1]  # first variable on top
        reach = max(0.5, max(abs(v) for v in vals) * 1.35)
        fig_w = go.Figure(go.Bar(
            x=vals, y=names, orientation="h", text=[f"{v:+.2f}" for v in vals], textposition="outside",
            cliponaxis=False, marker_color=["#2e8b57" if v > 0 else "#c0392b" for v in vals],
            hovertemplate="%{y}: %{x:+.2f} points<extra></extra>"))
        fig_w.update_xaxes(range=[-reach, reach], title=None, tickformat="+.1f", zeroline=True,
                           zerolinecolor="#8a99a8", zerolinewidth=1.5)
        fig_w.update_yaxes(showgrid=False)
        # One chart per model (own key), so the other model's bars can never stay on the axis
        right.plotly_chart(result_style(fig_w).update_layout(height=40 + 38 * len(vals), bargap=0.35,
                                                             margin=dict(l=10, r=40, t=0, b=10)),
                           use_container_width=True,
                        key=f"whatif_chart_{'paper' if paper_kind else 'ext'}",
                        config={"displayModeBar": False})
        st.caption(note + "The fixed effects stay the same when you move a slider, so they cancel out of the "
                   "change. The coefficients are the same for every country; only the typical year differs. "
                   "Stars: how significant each coefficient is (no star = not significant). "
                   + ("Note that in the extension the risk of reverse causality is still present: faster growth "
                      "can itself raise water use and scarcity." if not paper_kind else ""))

# --- Tab 5: exam-style questions ---
with tab_questions:
    section("Test yourself", "Questions",
            "Three exam-style questions. Think first, then open the answer.")
    QUESTIONS = {
        1: "Do you see any problems with using water scarcity on the right-hand side (RHS) of the "
           "equation? What are possible problems, in your opinion?",
        2: site_content.QUESTION_2,
        3: "Consider rainfall as a possible instrument to overcome the shortcomings of the water "
           "scarcity measure. Why could it be a good instrument? Why not?",
    }
    FIG_DIR = Path(__file__).parent / "figures"

    def svg_figure(name):
        """Diagram as inline SVG (sharp at any size; st.image would turn it into a blurry JPG)."""
        # One line, so markdown doesn't break the HTML at blank lines or treat indents as code
        svg = " ".join(line.strip() for line in (FIG_DIR / name).read_text(encoding="utf-8").splitlines())
        st.markdown(f'<div style="max-width:600px;margin:0.25rem 0 0.75rem">{svg}</div>',
                    unsafe_allow_html=True)

    for i in range(1, 4):
        with st.container(border=True):
            st.markdown(f"**Question {i}**")
            if i in QUESTIONS:
                st.markdown(QUESTIONS[i])
            else:
                placeholder("Question text.")
            if i == 1:
                # The paper's main regression (Table 3), scarcity highlighted: the RHS variable in question
                st.latex(r"""\begin{aligned}\text{GDP growth}_{c,t} ={}& \textcolor{#c0392b}{\beta\,\textbf{Scarcity}_{c,t}} \\
                             &+ \gamma_1 \ln(\text{Water use per person})_{c,t} \\
                             &+ \gamma_2 \ln(\text{GDP per person})_{c,t} \\
                             &+ \alpha_c + \delta_t + \varepsilon_{c,t}\end{aligned}""")
                st.caption("The paper's main regression (Table 3). c = country, t = year; α and δ are country "
                           "and year fixed effects; ε is the error.")
            if i == 3:
                svg_figure("rainfall_iv_question.svg")
            with st.expander("Show answer"):
                st.markdown(site_content.ANSWERS[i])
                if i == 3:
                    svg_figure("rainfall_iv_solution.svg")
                    # Pick any country and judge yourself: scarcity barely reacts to rainfall from year to year
                    st.markdown('<p style="margin-top:1.2rem;font-weight:600">Try it yourself: do rainfall and '
                                'water scarcity move together?</p>', unsafe_allow_html=True)  # space below the figure
                    st.markdown("Pick a country and compare the two lines. If rainfall were a good instrument, "
                                "dry years would show clearly higher scarcity.")
                    q3_panel = load_panel()
                    q3_countries = sorted(q3_panel["country"].unique())
                    q3_country = st.selectbox("Country", q3_countries, key="q3_country",
                                              index=q3_countries.index("Switzerland"))
                    q3_one = q3_panel[q3_panel["country"] == q3_country].sort_values("year")
                    fig_q3, _ = country_chart(q3_one, ["Water scarcity: % of renewable resources",
                                                       "Rainfall vs average (SPI)"])
                    fig_q3.update_layout(height=420)
                    st.plotly_chart(fig_q3, use_container_width=True, key="q3_chart",
                                    config={"displayModeBar": False})
                    st.caption("Each line runs from the country's lowest year (0) to its highest (100). "
                               "Hover to see the real values. Gaps: no data that year.")

# --- Footer ---
st.markdown(
    f"""<div class="footer">Group project for Empirical Methods, University of Zurich ·
    <a href="{REPO_URL}" target="_blank">Code on GitHub</a></div>""",
    unsafe_allow_html=True,
)
