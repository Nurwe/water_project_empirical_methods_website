from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import pycountry
import streamlit as st
import streamlit.components.v1 as components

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
    "Workers": dict(
        col="workers", source="added", scale="YlGn", unit="million people employed", lo=0.05, hi=500,
        log=True, fmt=",.2f", suffix=" m", low="fewer workers", high="more workers",
        definition="Number of people with a job (Penn World Table). Colours use a log scale."),
    "Rainfall compared with normal (SPI)": dict(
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
    # Drought spells shaded
    spans = []
    for yr in one.loc[one["drought"] == 1, "year"]:
        if spans and yr == spans[-1][1] + 1:
            spans[-1][1] = yr
        else:
            spans.append([yr, yr])
    for a, b in spans:
        fig.add_vrect(x0=a - 0.5, x1=b + 0.5, fillcolor="#e8a33d", opacity=0.16, line_width=0, layer="below")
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
    """Shared look of the charts in the Results tab."""
    axis = dict(gridcolor="#e3e9ef", zeroline=True, zerolinecolor="#c9d3dd", fixedrange=True)
    fig.update_xaxes(**axis)
    fig.update_yaxes(**axis)
    fig.update_layout(height=430, margin=dict(l=10, r=10, t=10, b=10), dragmode=False,
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(family=FONT, color="#1b2a3a"),
                      legend=dict(orientation="h", x=0, y=1.02, yanchor="bottom"),
                      hoverlabel=dict(bgcolor="white", bordercolor="#d5dde5", font=dict(family=FONT, size=13)))
    return fig


# --- Extension: growth split into the pieces of our regression (files from PS_4/prepare_extension.R) ---
PIECES = {  # column -> (label, colour)
    "capital": ("Capital", "#4c78a8"),
    "workers": ("Workers", "#f58518"),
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
        fig.frames = [go.Frame(name=str(x), data=traces(d[d["x"] <= x])) for x in xs]
        step = dict(frame=dict(duration=200, redraw=True), transition=dict(duration=0), fromcurrent=False)
        jump = dict(frame=dict(duration=0, redraw=True), transition=dict(duration=0), mode="immediate")
        fig.update_layout(
            updatemenus=[dict(type="buttons", direction="left", showactive=False, x=0.1, xanchor="right",
                              y=0, yanchor="top", pad=dict(r=10, t=60), buttons=[
                                  dict(label="&#9654;", method="animate", args=[None, step]),
                                  dict(label="&#9724;", method="animate", args=[[None], jump])])],
            sliders=[dict(active=len(xs) - 1, x=0.1, len=0.9, y=0, yanchor="top", pad=dict(b=10, t=50),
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
    fig.update_layout(barmode="relative", bargap=0.25, height=560 if by == "year" else 460,
                      margin=dict(l=10, r=10, t=10, b=10), dragmode=False, hovermode="x unified",
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(family=FONT, color="#1b2a3a"),
                      legend=dict(orientation="h", x=0, y=1.02, yanchor="bottom", traceorder="normal"),
                      hoverlabel=dict(bgcolor="white", bordercolor="#d5dde5", font=dict(family=FONT, size=12)))
    return fig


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
      <div class="summary"><b>In short:</b> placeholder for the summary – research question,
      method and main findings in three or four sentences.</div>
      <svg class="wave" viewBox="0 0 1200 46" preserveAspectRatio="none">
        <path d="M0,24 C200,46 400,2 600,22 C800,42 1000,6 1200,24 L1200,46 L0,46 Z"
              fill="#ffffff"/>
      </svg>
    </div>
    """,
    unsafe_allow_html=True,
)

tab_paper, tab_data, tab_results, tab_questions = st.tabs(
    ["The Paper", "Explore the Data", "Results", "Questions"]
)

# --- Tab 1: the paper's discussion and main arguments ---
with tab_paper:
    col_text, col_facts = st.columns([2, 1], gap="large")
    with col_text:
        section("Background", "What is the paper about?")
        placeholder("Research question, motivation and context.")

        section("Approach", "Method")
        placeholder("Data, specification and identifying assumptions.")

        section("Argument", "Main arguments")
        placeholder("The paper's key arguments.")

    with col_facts:
        with st.container(border=True):
            st.markdown("**At a glance**")
            facts = load_panel()
            st.metric("Countries", facts["iso3"].nunique())
            st.metric("Years", f"{facts['year'].min()}–{facts['year'].max()}")
            st.metric("Country-years", f"{len(facts):,}")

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
                       "Shaded years: drought. Gaps: no data that year.")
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
        st.caption(f"{len(points)} countries with data in {year}. This shows patterns, not causes.")

# --- Tab 3: main results ---
with tab_results:
    section("Findings", "Main results")
    placeholder("The paper's main results and the arguments behind them.")

    section("The paper", "Main table",
            "Table 3 of the paper: yearly GDP growth and water scarcity. "
            "Our replication gives the same numbers.")
    with st.container(border=True):
        st.latex(r"""\begin{aligned}\text{GDP growth}_{c,t} ={}& \beta\,\text{Scarcity}_{c,t} \\
                     &+ \gamma_1 \ln(\text{Water use per person})_{c,t} \\
                     &+ \gamma_2 \ln(\text{GDP per person})_{c,t} \\
                     &+ \alpha_c + \delta_t + \varepsilon_{c,t}\end{aligned}""")
        st.markdown(table3_html(load_result("table3")), unsafe_allow_html=True)
        st.caption("c = country, t = year; α and δ are country and year fixed effects; ε is the error. "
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
                   f"growth below −{-FIT_RANGE[0]} % or above {FIT_RANGE[1]} % are not shown. Most of the fit comes from "
                   f"the country and year effects: scarcity, water use and GDP per person explain only about "
                   f"{main['within_r2'] * 100:.1f} % of what those effects leave unexplained.")

    section("Our work", "Extension")
    placeholder("Our extension's results.")

    section("Our work", "What drives growth, year by year",
            "Each bar splits one year's GDP growth into the pieces of our extension's regression: "
            "each variable's coefficient times how much that variable changed.")
    parts_all = load_extension("growth_parts")
    e1, e2, e3 = st.columns([2, 2.4, 1.3])
    countries_ext = sorted(parts_all["country"].unique())
    ext_country = e1.selectbox("Country", countries_ext, index=countries_ext.index("Switzerland"), key="ext_country")
    ext_choice = e2.selectbox("Scarcity measure", list(MODELS.values()), key="ext_model")
    ext_by = e3.radio("Show", ["Every year", "By decade"], key="ext_by")
    split_fe = st.toggle("Show country and year fixed effects separately", key="ext_split_fe")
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
        st.caption("Coefficients used: " + " · ".join(
            f"{n} {est(r['estimate'])}{stars(r['p'])}" for n, r in betas)
            + f" (N = {int(ce['n'].iloc[0]):,}). Stars show how significant each coefficient is: "
            "\*\*\* p < 0.01, \*\* p < 0.05, \* p < 0.10; no star = not significant. "
            "Pieces add up to actual growth (♦). "
            "**Fixed effects:** the country fixed effect (the country's usual growth) plus the year fixed effect "
            "(shocks shared by all countries that year, e.g. 2009, 2020). "
            "**Unexplained** is what the model does not explain. "
            "This splits the model's prediction; it does not show what caused growth.")

# --- Tab 4: exam-style questions ---
with tab_questions:
    section("Test yourself", "Questions",
            "Three exam-style questions. Think first, then open the answer.")
    for i in range(1, 4):
        with st.container(border=True):
            st.markdown(f"**Question {i}**")
            placeholder("Question text.")
            with st.expander("Show answer"):
                placeholder("Answer.")

# --- Footer ---
st.markdown(
    f"""<div class="footer">Group project for Empirical Methods, University of Zurich ·
    <a href="{REPO_URL}" target="_blank">Code on GitHub</a></div>""",
    unsafe_allow_html=True,
)
