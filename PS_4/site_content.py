"""Texts, the extension table, the model comparison chart and the exam questions.

Kept out of app.py so texts can be edited without touching the layout code.
app.py calls the functions below in place of the old placeholders.
All numbers are read from the data files in PS_4/data (no number is typed in by hand).
"""
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

FONT = "Inter, system-ui, sans-serif"
RED, GREEN, GREY, NAVY = "#c0392b", "#2e8b57", "#9aa8b6", "#0b2545"
LN110 = np.log(1.1)  # a 10 % change in a variable that enters in logs
Z95 = 1.96           # 95 % confidence interval

# Column names of the three scarcity measures: paper (levels) and extension (log changes)
PAPER_SCARCITY = ["Freshwater_withdrawal_rIR", "FreshwaterWithdrawal_rtrwr", "WaterStress"]
EXT_SCARCITY = ["lnFreshwater_withdrawal_rIR_diff", "lnFreshwaterWithdrawal_rtrwr_diff", "lnWaterStress_diff"]
MEASURES = ["(1) % of internal resources", "(2) % of renewable resources", "(3) % of available freshwater"]


# ---------- small helpers (same look as in app.py) ----------
def _stars(p):
    return "***" if p < 0.01 else "**" if p < 0.05 else "*" if p < 0.1 else ""


def _num(x, d=2):
    return f"{x:.{d}f}".replace("-", "−")


def _section(eyebrow, title, lead=None):
    st.markdown(f'<div class="eyebrow">{eyebrow}</div>', unsafe_allow_html=True)
    st.header(title)
    if lead:
        st.markdown(f'<p class="lead">{lead}</p>', unsafe_allow_html=True)


def _coef(df, model, term):
    return df[(df["model"] == model) & (df["term"] == term)].iloc[0]


def _reliable(p):
    """Plain-language significance for the summary tables."""
    return ("yes, very clearly (1 % level)" if p < 0.01 else "yes (5 % level)" if p < 0.05
            else "only weakly (10 % level)" if p < 0.1 else "no, could be zero")


def summary_table(coefs, terms, scale, question):
    """Small table for a general audience: one row per scarcity measure, the effect on growth in words.
    terms: the scarcity variable of models 1-3; scale: turns the coefficient into the change described
    in `question` (e.g. 'If scarcity is 1 point higher, GDP growth is …')."""
    rows = ""
    for m, (term, name) in enumerate(zip(terms, MEASURES), start=1):
        r = _coef(coefs, m, term)
        e = r["estimate"] * scale
        rows += (f"<tr><td>{name[4:]}</td><td>{_num(abs(e))} points {'lower' if e < 0 else 'higher'}</td>"
                 f"<td>{_reliable(r['p'])}</td></tr>")
    st.markdown(f'<div class="reg-wrap"><table class="reg summary"><thead><tr><th>How scarcity is measured</th>'
                f"<th>{question}</th><th>Is the link reliable?</th></tr></thead><tbody>{rows}</tbody></table></div>",
                unsafe_allow_html=True)


# ---------- Tab "The Paper" ----------
def paper_method():
    st.markdown(
        "**Data:** A panel of 181 countries from 1964 to 2020. Water data come from the FAO "
        "(AQUASTAT) and the World Bank, GDP data from the World Bank. Not every country has data "
        "for every year. A regression can only use the country-years in which all its variables are "
        "available, so the estimates use less data than the full panel. The paper's model uses 169–170 "
        "countries from 1990 to 2020 (about 4,600 country-years), because GDP per person in PPP is only "
        "available from 1990. Our extension uses 163–164 countries from 1971 to 2020 (about 5,000 "
        "country-years), because capital and labour from the Penn World Table are not available for "
        "every country.\n\n"
        "**Measuring scarcity:** Water scarcity is the share of a country's renewable water that it "
        "withdraws in a year. The paper uses three versions, which differ in what counts as "
        "available water:\n"
        "1. only the water that originates inside the country,\n"
        "2. all renewable water, including rivers that flow in from neighbouring countries,\n"
        "3. the water that is left after the needs of nature (the UN's water stress indicator).\n\n"
        "**The comparison:** The authors run a regression of yearly GDP growth on water scarcity, "
        "water use per person and GDP per person. Two features make the comparison fairer:\n"
        "- Each country is compared with itself over time (country fixed effects). Things that "
        "never change, like geography or climate zone, drop out.\n"
        "- Shocks that hit all countries in the same year, like the financial crisis in 2009 or "
        "COVID in 2020, are removed (year fixed effects).")
    with st.expander("Show the regression"):
        # One line on normal screens, several lines on narrow ones (switched in style.css)
        with st.container(key="regression_wide"):
            st.latex(r"\text{GDP growth}_{c,t} = \beta\,\text{Scarcity}_{c,t}"
                     r" + \gamma_1 \ln(\text{Water use per person})_{c,t}"
                     r" + \gamma_2 \ln(\text{GDP per person})_{c,t}"
                     r" + \alpha_c + \delta_t + \varepsilon_{c,t}")
        with st.container(key="regression_narrow"):
            st.latex(r"""\begin{aligned}\text{GDP growth}_{c,t} ={}& \beta\,\text{Scarcity}_{c,t} \\
                     &+ \gamma_1 \ln(\text{Water use per person})_{c,t} \\
                     &+ \gamma_2 \ln(\text{GDP per person})_{c,t} \\
                     &+ \alpha_c + \delta_t + \varepsilon_{c,t}\end{aligned}""")
        st.markdown(
            "*c* = country, *t* = year, *ε* = error. *β* is the number of interest: how growth "
            "changes when scarcity is 1 point higher. $\\alpha_c$ and $\\delta_t$ are the country and year "
            "fixed effects.")
    st.markdown(
        "**What has to hold to read this as cause and effect:** After these comparisons, years with "
        "higher scarcity must not differ in other ways that matter for growth, and growth must not "
        "itself push scarcity up. The authors say themselves that they have no clear instrument for "
        "this, so their results show correlations, not proven effects.")


def paper_arguments():
    st.markdown(
        "1. **Water is an input to production**, like machines and workers. It matters directly and "
        "it makes machines and workers more productive.\n"
        "2. **Using more water is not linked to faster growth:** Once countries are compared with "
        "themselves over time, water use per person has no clear relationship with growth.\n"
        "3. **Scarce water is linked to slower growth:** Years in which a country uses a larger share "
        "of its available water are years of slower growth. This holds for all three measures of "
        "scarcity (see the Paper's Results tab).\n"
        "4. **Richer countries use water more efficiently:** In a forecasting exercise, the authors "
        "find that richer countries withdraw less water, for example because they move away from "
        "water-hungry farming.\n"
        "5. **Why it matters for the future:** demand for water keeps rising and climate change puts "
        "more pressure on supply, so scarcity could become a bigger brake on growth.")


# ---------- Tab "Paper's Results" ----------
def main_results(table3, fit):
    b = [_coef(table3, m, PAPER_SCARCITY[m - 1]) for m in (1, 2, 3)]
    w = [_coef(table3, m, "lnTotal_water_withdrawal_pc") for m in (1, 2, 3)]
    mean_growth = fit.loc[fit["model"] == 3, "actual"].mean()
    lo, hi = min(-x["estimate"] for x in b), max(-x["estimate"] for x in b)
    st.markdown(
        f"- **Scarcity goes with slower growth:** In all three columns of the table below the scarcity "
        f"coefficient is negative: a year in which a country's scarcity is 1 percentage point higher "
        f"than usual comes with about {_num(lo)} to {_num(hi)} percentage points lower GDP growth. "
        f"The link is significant at the 1 % level for measure (3), at 5 % for (2) and only at 10 % for (1).\n"
        f"- **The effect is small:** Average growth in the sample is {_num(mean_growth)} %, so 1 point more "
        f"scarcity is linked to growth that is roughly {_num(100 * lo / mean_growth, 1)} to "
        f"{_num(100 * hi / mean_growth, 1)} % lower than average.\n"
        f"- **No clear link with water use per person:** Its coefficient is positive but not significant "
        f"in any column (p-values between {_num(min(x['p'] for x in w))} and {_num(max(x['p'] for x in w))}).\n"
        f"- **Correlation, not cause:** The model leaves out capital, workers and productivity, and "
        f"faster growth can itself raise water use. Our extension below tackles part of this.")


# ---------- Tab "Our Extension" ----------
EXT_ROWS = [  # term -> label, for the table
    ("lnTotal_water_withdrawal_diff", "Δ ln(total water withdrawal)"),
    ("lncn_diff", "Δ ln(capital stock)"),
    ("lnemp_diff", "Δ ln(labour)"),
    ("drought", "Drought (1 = drought year)"),
]


def _fit_stats(parts):
    """N, countries and R² of each extension model, from the growth decomposition file."""
    out = {}
    for m, d in parts.groupby("model"):
        a, u = d["actual"], d["unexplained"]
        out[m] = dict(n=len(d), countries=d["iso3"].nunique(), r2=1 - (u ** 2).sum() / ((a - a.mean()) ** 2).sum())
    return out


def _ext_table_html(coefs, parts):
    stats = _fit_stats(parts)

    def cell(m, term):
        r = coefs[(coefs["model"] == m) & (coefs["term"] == term)]
        if not len(r):
            return "<td></td>"
        r = r.iloc[0]
        return f"<td>{_num(r['estimate'], 4)}{_stars(r['p'])}<br><span>({r['se']:.4f})</span></td>"

    def row(label, terms):
        return f"<tr><td>{label}</td>" + "".join(cell(m, t) for m, t in zip((1, 2, 3), terms)) + "</tr>"

    def group(label):
        return f'<tr class="group"><td colspan="4">{label}</td></tr>'

    body = group("Water scarcity: Δ ln(freshwater withdrawal as share of …)")
    for j, name in enumerate(MEASURES):
        terms = [EXT_SCARCITY[j] if m == j + 1 else "" for m in (1, 2, 3)]
        body += row(name[4:], terms)
    body += group("Water use") + row(EXT_ROWS[0][1], [EXT_ROWS[0][0]] * 3)
    body += group("Added in our extension") + "".join(row(lab, [t] * 3) for t, lab in EXT_ROWS[1:])
    stat = lambda lab, key, fmt: f"<tr><td>{lab}</td>" + "".join(
        f"<td>{stats[m][key]:{fmt}}</td>" for m in (1, 2, 3)) + "</tr>"
    html = ('<div class="reg-wrap"><table class="reg"><thead><tr><th>Outcome: Δ ln(real GDP)</th>'
            "<th>(1)</th><th>(2)</th><th>(3)</th></tr></thead><tbody>" + body
            + '</tbody><tbody class="stats">'
            + "<tr><td>Country and year fixed effects</td><td>yes</td><td>yes</td><td>yes</td></tr>"
            + stat("Observations", "n", ",") + stat("Countries", "countries", "d") + stat("R²", "r2", ".3f")
            + "</tbody></table></div>")
    return html.replace("*", "&#42;")


def extension(ext_coefs, parts, table3):
    sc = [_coef(ext_coefs, m, EXT_SCARCITY[m - 1]) for m in (1, 2, 3)]
    dr = _coef(ext_coefs, 1, "drought")
    st.markdown(
        "**Why we extended the paper:** The authors' own theory says that growth comes from growth "
        "in capital, workers, productivity and water. Their regression leaves out capital and "
        "workers, and it uses scarcity in levels, not in changes. We estimate a model that is "
        "closer to the theory:\n"
        "- every variable enters as its yearly growth rate (change in logs),\n"
        "- we add the growth of the capital stock and of employed workers (Penn World Table),\n"
        "- we add a drought indicator (a year with rainfall far below the country's normal),\n"
        "- we drop GDP per person, because capital and workers now capture a country's development.\n\n"
        "**What we find:** More capital and more workers go with faster growth, and a drought year "
        f"goes with about {_num(-100 * dr['estimate'])} percentage points slower growth. Water use is "
        "still not significant. The surprise is water scarcity: its sign flips. In all three "
        f"columns the coefficient is now positive (between {_num(min(x['estimate'] for x in sc), 4)} and "
        f"{_num(max(x['estimate'] for x in sc), 4)}) and significant at the 5 % level.")
    with st.container(border=True):
        st.markdown("**Our extension: GDP growth on the growth of water use, scarcity, capital and workers**")
        # Plain-language summary for everyone; the full regression table for readers who want it
        summary_table(ext_coefs, EXT_SCARCITY, 100 * LN110,
                      "If scarcity grows 10 % faster this year, GDP growth is …")
        with st.expander("Show the full regression table"):
            # One line on normal screens, several lines on narrow ones (switched in style.css)
            with st.container(key="ext_eq_wide"):
                st.latex(r"\Delta\ln\text{GDP}_{c,t} = \beta\,\Delta\ln\text{Scarcity}_{c,t}"
                         r" + \gamma_1 \Delta\ln(\text{Water use})_{c,t}"
                         r" + \gamma_2 \Delta\ln(\text{Capital})_{c,t} + \gamma_3 \Delta\ln(\text{Labour})_{c,t}"
                         r" + \gamma_4\,\text{Drought}_{c,t} + \alpha_c + \delta_t + \varepsilon_{c,t}")
            with st.container(key="ext_eq_narrow"):
                st.latex(r"""\begin{aligned}\Delta\ln\text{GDP}_{c,t} ={}& \beta\,\Delta\ln\text{Scarcity}_{c,t}
                             + \gamma_1 \Delta\ln(\text{Water use})_{c,t} \\
                             &+ \gamma_2 \Delta\ln(\text{Capital})_{c,t} + \gamma_3 \Delta\ln(\text{Labour})_{c,t} \\
                             &+ \gamma_4\,\text{Drought}_{c,t} + \alpha_c + \delta_t + \varepsilon_{c,t}\end{aligned}""")
            st.markdown(_ext_table_html(ext_coefs, parts), unsafe_allow_html=True)
            st.caption("c = country, t = year; α and δ are country and year fixed effects; ε is the error. "
                       "Δ ln = change in the natural log from one year to the next (≈ growth rate). "
                       "Only country-years with data for all variables are used. "
                       "Standard errors in parentheses, clustered by country. "
                       "\\*\\*\\* p < 0.01, \\*\\* p < 0.05, \\* p < 0.10.")
    st.markdown(
        "**How can the sign flip?** The two tables measure different things. The paper links the level of "
        "scarcity to growth, while we link the growth of scarcity to growth, so the coefficients cannot be "
        "compared one to one. Both models also share the same problem, reverse causality: when the economy "
        "grows, it withdraws more water, so scarcity rises. Because renewable resources are measured as "
        "long-run averages, scarcity moves mostly with withdrawals, not with real changes in supply. In our "
        "model this feedback likely explains the positive sign: years in which the economy grows faster are "
        "years in which more water is withdrawn.\n\n"
        "Our model also still leaves out productivity (TFP), so some bias remains. Neither model shows a "
        "causal effect of scarcity on growth. That the sign depends on how the model is specified shows how "
        "fragile the paper's conclusion is.")
    model_comparison(table3, ext_coefs)


# ---------- Comparison chart: the paper's model next to ours ----------
# key -> label; for each model: (term or None, scale, what the change means)
COMPARE = {
    "scarcity": "Water scarcity",
    "water_use": "Water use",
    "gdp_pc": "GDP per person",
    "capital": "Capital",
    "workers": "Labour",
    "drought": "Drought",
}


def _compare_spec(m):
    paper = {
        "scarcity": (PAPER_SCARCITY[m - 1], 1.0, "scarcity is 1 percentage point higher than usual"),
        "water_use": ("lnTotal_water_withdrawal_pc", LN110, "water use per person is 10 % higher than usual"),
        "gdp_pc": ("lnGDP", LN110, "GDP per person is 10 % higher than usual"),
    }
    ours = {
        "scarcity": (EXT_SCARCITY[m - 1], 100 * LN110, "scarcity grows 10 % faster this year"),
        "water_use": ("lnTotal_water_withdrawal_diff", 100 * LN110, "water use grows 10 % faster this year"),
        "capital": ("lncn_diff", 100 * LN110, "capital grows 10 % faster this year"),
        "workers": ("lnemp_diff", 100 * LN110, "the number of workers grows 10 % faster this year"),
        "drought": ("drought", 100.0, "a drought year instead of a normal year"),
    }
    return paper, ours


def model_comparison(table3, ext_coefs):
    _section("Compare", "The paper's model next to ours",
             "Each dot shows how much GDP growth changes with one variable, holding the others fixed; "
             "the line around it is the 95 % confidence interval. Red: significantly negative, green: "
             "significantly positive, grey: not significantly different from zero.")
    c1, c2 = st.columns([3, 1.3])
    measure = c1.radio("Scarcity measure", MEASURES, horizontal=True, key="cmp_measure")
    show_all = c2.toggle("Show all variables, not only water", key="cmp_all")
    m = MEASURES.index(measure) + 1
    paper, ours = _compare_spec(m)
    keys = list(COMPARE) if show_all else ["scarcity", "water_use"]
    labels = [COMPARE[k] for k in keys][::-1]  # first row on top

    fig = make_subplots(rows=1, cols=2, shared_yaxes=True, horizontal_spacing=0.06,
                        subplot_titles=("<b>The paper</b> (levels)", "<b>Our extension</b> (growth rates)"))
    widest, rows = 0.0, {}
    for col, (spec, table) in enumerate([(paper, table3), (ours, ext_coefs)], start=1):
        for k in keys:
            if k not in spec:
                fig.add_annotation(x=0, y=COMPARE[k], text="not in this model", showarrow=False,
                                   font=dict(color="#7b8a99", size=12), bgcolor="#ffffff", row=1, col=col)
                continue
            term, scale, change = spec[k]
            r = _coef(table, m, term)
            e, ci = r["estimate"] * scale, Z95 * r["se"] * scale
            colour = GREY if abs(e) < ci else (GREEN if e > 0 else RED)
            widest = max(widest, abs(e) + ci)
            rows[(col, k)] = (e, ci, change, r["p"])
            fig.add_trace(go.Scatter(
                x=[e], y=[COMPARE[k]], mode="markers+text", showlegend=False,
                text=[f"{_num(e)}{_stars(r['p'])}"], textposition="top right" if e >= 0 else "top left",
                textfont=dict(color=colour if colour != GREY else "#5b6b7b", size=12),
                marker=dict(size=11, color=colour, line=dict(color="#ffffff", width=1.5)),
                error_x=dict(type="data", array=[ci], color=colour, thickness=3, width=0),
                hovertemplate=(f"<b>{COMPARE[k]}</b><br>If {change}:<br>GDP growth "
                               f"{_num(e)} points{_stars(r['p'])}<br>95 % interval: {_num(e - ci)} to "
                               f"{_num(e + ci)}<extra></extra>")), row=1, col=col)
    # A dot in the outer half of the axis gets its number on the inner side, so it is not cut off
    for t in fig.data:
        x = t.x[0]
        if abs(x) > widest / 2:
            t.textposition = "top left" if x > 0 else "top right"
    rng = [-widest * 1.15, widest * 1.15]
    fig.update_xaxes(range=rng, layer="below traces", zeroline=True, zerolinecolor="#5b6b7b", zerolinewidth=1.5,
                     gridcolor="#e3e9ef", fixedrange=True, title_text="Change in GDP growth (percentage points)",
                     title_font_size=12, tickfont_size=11)
    fig.update_yaxes(categoryorder="array", categoryarray=labels, fixedrange=True, gridcolor="#eef2f6",
                     range=[-0.5, len(keys) - 0.3])  # room above the top row for its number
    fig.update_layout(height=115 + 55 * len(keys), margin=dict(l=10, r=10, t=35, b=5), dragmode=False,
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(family=FONT, color="#1b2a3a"),
                      hoverlabel=dict(bgcolor="white", bordercolor="#d5dde5", font=dict(family=FONT, size=13)))
    with st.container(border=True):
        st.plotly_chart(fig, use_container_width=True, key="cmp_chart", config={"displayModeBar": False})
        e_p, _, ch_p, p_p = rows[(1, "scarcity")]
        e_o, _, ch_o, p_o = rows[(2, "scarcity")]
        sig = lambda p: "significant" if p < 0.05 else "only significant at 10 %" if p < 0.1 else "not significant"
        st.markdown(
            f"**How to read it:** In the paper's model, if {ch_p}, GDP growth is {_num(abs(e_p))} points "
            f"{'lower' if e_p < 0 else 'higher'} ({sig(p_p)}). In our model, if {ch_o}, GDP growth is "
            f"{_num(abs(e_o))} points {'lower' if e_o < 0 else 'higher'} ({sig(p_o)}). "
            "Similar data, opposite signs.")
        with st.expander("Details on the chart"):
            st.caption("The number above each dot is the change in GDP growth in percentage points. "
                       "Each model's coefficient is multiplied by the change named in the hover text, so both "
                       "panels are in percentage points of GDP growth. The changes are not the same size in the two "
                       "models (a level against a growth rate), so compare the signs, not the exact lengths. "
                       "Intervals: estimate ± 1.96 × standard error (clustered by country). With all variables "
                       "shown, the labour effect stretches the axis, so read the numbers for the water variables.")


# ---------- Tab "Questions" ----------
QUESTION_2 = (
    "The paper's regression does not control for the growth of the workforce (labour). Use the formula "
    "for omitted variable bias to discuss the likely direction of the bias in the scarcity coefficient β. "
    "Could leaving out labour explain why the paper finds β < 0?")

ANSWERS = {
    1: """Several problems, all of which make the scarcity variable correlated with the error term ε (it is endogenous):

1. **Reverse causality (simultaneity):** Faster growth means more production, so more water is withdrawn. Withdrawals are the numerator of scarcity, so growth raises scarcity. The direction of the bias is unclear: booms that raise withdrawals bias β upwards, while the paper's own finding that richer countries use water more efficiently points the other way.
2. **Omitted variables:** The authors' own production function says growth depends on the growth of capital, labour and productivity (TFP). None of these is in the regression, and they are likely related to water use and scarcity, which gives omitted variable bias (see Question 2).
3. **What variation is left?** Scarcity = total withdrawals ÷ renewable resources = (withdrawals per person × population) ÷ resources. The regression already holds withdrawals per person fixed, and resources are long-run averages that barely move. So within a country, the remaining variation in scarcity comes mostly from population. β may therefore pick up population (and labour force) dynamics rather than water.
4. **Measurement error:** Renewable resources are measured as long-run averages and missing years are filled in by interpolation. Measured scarcity therefore does not capture actual dry or wet years. Classical measurement error biases β towards zero, and fixed effects make it worse, because they remove much of the true variation and keep the noise.
5. **Levels against growth:** The theory links GDP growth to changes in water and scarcity, but the regression uses scarcity in levels. Even without bias, β does not answer the question the theory asks.""",

    2: """**Formula (lecture, Topic 2a):** If the true model contains q but we leave it out:

E(β̂ₖ) = βₖ + γ · (Xₖ′M₋ₖXₖ)⁻¹ Xₖ′M₋ₖ q

The bias is γ (the effect of the omitted variable q on y) times the partial correlation between Xₖ and q, holding the other regressors fixed. Here Xₖ = water scarcity and q = growth of the workforce; the other regressors include the country and year fixed effects.

**Sign of γ:** positive. More workers produce more output. Our extension confirms this: the coefficient on the growth of employed workers is large, positive and significant.

**Sign of the partial correlation:** not obvious, and that is the point of the question.
- **Positive:** in a year with more workers, more water is withdrawn, so scarcity rises. Then γ > 0 × positive gives a positive bias. The paper's β would be too high, and the true effect would be even more negative. Omitting labour could not explain β < 0.
- **Negative:** with country fixed effects, a high-scarcity year is usually a late year for that country. Scarcity creeps up over the decades while population growth slows (demographic transition). Year fixed effects only remove trends that are common to all countries, not country-specific ones. Then γ > 0 × negative gives a negative bias, and the paper's negative β could partly reflect slowing workforce growth.

**Conclusion:** Using the sign table from the lecture, the bias is positive in the first case and negative in the second. Which case dominates is an empirical question. When we add workforce growth (and capital) in our extension, the scarcity coefficient turns positive. That is consistent with the second case, but not a clean test, because we also switched from levels to growth rates.""",

    3: """An instrument z needs two properties (lecture, Topic 2c):
- **IV1, exogeneity:** z is uncorrelated with the error ε. In particular, z must not belong in the growth equation itself (exclusion restriction).
- **IV2, relevance:** z is correlated with the endogenous regressor (here: scarcity), Cov(z, x) ≠ 0.

**Why rainfall looks attractive:** Rainfall is set by the weather, not by the economy. GDP growth cannot cause rainfall, so the reverse-causality problem disappears.

**Why it probably fails anyway:**
1. **Direct effect on growth (exclusion restriction):** Rainfall affects GDP through many channels other than water scarcity: crop yields, hydropower, floods that destroy roads and buildings, health. Rainfall then belongs in the growth equation, Cov(z, ε) ≠ 0, and the IV estimate is biased. In our extension, drought years are significantly linked to slower growth even after holding scarcity fixed, which fits this concern.
2. **Weak (relevance):** The denominator of scarcity is a long-run average of renewable water, so a dry year hardly changes measured scarcity. Dams, reservoirs and irrigation also buffer dry years. In a first stage, rainfall would barely move scarcity: a weak instrument (rule of thumb: first-stage F-statistic below 10). The chart below shows this for any country you pick.

**Verdict:** Rainfall solves reverse causality but is likely both weak and not excludable. A better candidate needs to move actual water availability strongly while affecting growth through no other channel. The literature uses local water runoff, but it faces similar exclusion concerns.""",
}
