"""Builds PS_4/data/panel.csv, the one data file the website reads.

Same steps as PS3_files/Rscript.R (merge, name matching, cap at 100, SPI, drought rule,
capital and workers from the Penn World Table file used in the extension).
Adapted for display: no 99th-percentile winsorization (that is only needed for the regressions)
and only the columns the website shows.

Run from anywhere:  python PS_4/prepare_data.py   (needs: pandas, xlrd)
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "PS3_files" / "Data"

AQUASTAT_VARS = {
    "MDG 7.5. Freshwater withdrawal as % of total renewable water resources": "ws_renewable",
    "SDG 6.4.2. Water Stress": "ws_stress",
    "Total water withdrawal": "withdrawal_total",
    "Total water withdrawal per capita": "withdrawal_pc",
}
WB_FILES = {
    "GDP growth at constant local currency": "gdp_growth",
    "GDP pc PPP constant 2017 USD": "gdp_pc",
    "freshwater withdrawals as a fraction of available internal resources": "ws_internal",
}
# Country-name dictionaries, copied from Rscript.R
AQUASTAT_NAMES = {
    "Antigua and Barbuda": "Antigua And Barbuda",
    "Bolivia (Plurinational State of)": "Bolivia",
    "Bosnia and Herzegovina": "Bosnia",
    "Congo": "Congo, Rep.",
    "Democratic Republic of the Congo": "Congo, Dem. Rep.",
    "Côte d'Ivoire": "Cote D'Ivoire",
    "Czechia": "Czech Republic",
    "Democratic People's Republic of Korea": "N Korea",
    "Iran (Islamic Republic of)": "Iran",
    "Lao People's Democratic Republic": "Lao",
    "Netherlands (Kingdom of the)": "Netherlands",
    "Republic of Korea": "S Korea",
    "Republic of Moldova": "Moldova",
    "Saint Kitts and Nevis": "St. Kitts And Nevis",
    "Saint Lucia": "St. Lucia",
    "Saint Vincent and the Grenadines": "St. Vincent And The Grenadines",
    "Sao Tome and Principe": "SãO Tomé And PríNcipe",
    "Syrian Arab Republic": "Syria",
    "Trinidad and Tobago": "Trinidad And Tobago",
    "Türkiye": "Turkey",
    "United Kingdom of Great Britain and Northern Ireland": "United Kingdom",
    "United Republic of Tanzania": "Tanzania",
    "United States of America": "USA",
    "Venezuela (Bolivarian Republic of)": "Venezuela",
    "Viet Nam": "Vietnam",
}
CLIMATE_NAMES = {
    "Antigua_and_Barbuda": "Antigua and Barbuda",
    "Bosnia-Herzegovinia": "Bosnia and Herzegovina",
    "Brunei": "Brunei Darussalam",
    "Burkina_Faso": "Burkina Faso",
    "Cape_Verde_Isl": "Cabo Verde",
    "Central_African_Rep": "Central African Republic",
    "Congo": "Congo, Rep.",
    "Costa_Rica": "Costa Rica",
    "Czech_Republic": "Czechia",
    "DR_Congo": "Congo, Dem. Rep.",
    "Dominican_Republic": "Dominican Republic",
    "East_Timor": "Timor-Leste",
    "Egypt": "Egypt, Arab Rep.",
    "El_Salvador": "El Salvador",
    "Equatorial_Guinea": "Equatorial Guinea",
    "Gambia": "Gambia, The",
    "Iran": "Iran, Islamic Rep.",
    "Ivory_Coast": "Cote d'Ivoire",
    "Kyrgyzstan": "Kyrgyz Republic",
    "Laos": "Lao PDR",
    "Macedonia": "North Macedonia",
    "New_Zealand": "New Zealand",
    "North_Korea": "Korea, Dem. People's Rep.",
    "Papua_New_Guinea": "Papua New Guinea",
    "Puerto_Rica": "Puerto Rico",
    "Russia": "Russian Federation",
    "Sao_Tome_+_Principe": "Sao Tome and Principe",
    "Saudi_Arabia": "Saudi Arabia",
    "Sierra_Leone": "Sierra Leone",
    "Slovakia": "Slovak Republic",
    "South_Africa": "South Africa",
    "South_Korea": "Korea, Rep.",
    "South_Sudan": "South Sudan",
    "Sri_Lanka": "Sri Lanka",
    "St_Kitts_and_Nevis": "St. Kitts and Nevis",
    "St_Lucia": "St. Lucia",
    "St_Vincent": "St. Vincent and the Grenadines",
    "Swaziland": "Eswatini",
    "Syria": "Syrian Arab Republic",
    "Trinidad_and_Tobago": "Trinidad and Tobago",
    "Turkey": "Turkiye",
    "USA": "United States",
    "United_Arab_Emirates": "United Arab Emirates",
    "United_Kingdom": "United Kingdom",
    "Venezuela": "Venezuela, RB",
    "Vietnam": "Viet Nam",
    "Yemen": "Yemen, Rep.",
}


def read_aquastat():
    df = pd.read_csv(next((DATA / "Paperdata" / "CSV").glob("AQUASTAT*.csv")),
                     usecols=["Country", "Variable", "Year", "Value"], encoding="utf-8")
    df = df[df["Variable"].isin(AQUASTAT_VARS)]
    df["Variable"] = df["Variable"].map(AQUASTAT_VARS)
    wide = (df.groupby(["Country", "Year", "Variable"])["Value"].mean()  # mean of duplicates
              .unstack("Variable").reset_index())
    wide["Country"] = wide["Country"].replace(AQUASTAT_NAMES)
    match = pd.read_stata(DATA / "Paperdata" / "Stata" / "CountryDataMatching_vs0.dta",
                          columns=["CountryName", "iso3", "Reg"])
    wide = wide.merge(match, left_on="Country", right_on="CountryName", how="left")
    return wide.drop(columns=["Country", "CountryName"]).dropna(subset=["iso3"])


def read_world_bank():
    out = None
    for file, name in WB_FILES.items():
        df = pd.read_excel(DATA / "Paperdata" / "Excel" / f"WB {file}.xls", sheet_name="Data", header=0)
        df = df.iloc[:, [0, 1, *range(4, 67)]]
        df.columns = ["CountryName", "iso3", *range(1960, 2023)]
        df = df.melt(["CountryName", "iso3"], var_name="Year", value_name=name)
        df["Year"] = df["Year"].astype(int)
        df[name] = pd.to_numeric(df[name], errors="coerce")
        out = df if out is None else out.merge(df, on=["CountryName", "iso3", "Year"], how="outer")
    return out


def find_drought(spi):
    """1 from SPI < -1 until SPI is back at 0 or above (WMO rule, as in Rscript.R)."""
    result, active = [], False
    for x in spi:
        if pd.isna(x):
            result.append(None)
            continue
        if x < -1:
            active = True
        if x >= 0:
            active = False
        result.append(int(active))
    return result


def read_climate():
    frames = []
    for f in sorted((DATA / "Externaldata" / "Climate" / "pre").glob("*.per")):
        x = pd.read_csv(f, skiprows=3, sep=r"\s+", usecols=["YEAR", "ANN"], na_values=["-999.0", "-999"])
        x = x.sort_values("YEAR")
        ref = x.loc[x["YEAR"].between(1961, 1990), "ANN"]
        # As in R: a missing reference year makes the SPI missing
        mean, sd = ref.mean(skipna=False), ref.std(skipna=False)
        x["spi"] = (x["ANN"] - mean) / sd if sd > 0 else float("nan")
        x["drought"] = find_drought(x["spi"])
        name = f.name.split("2025.")[1].removesuffix(".pre.per")
        x["CountryName"] = CLIMATE_NAMES.get(name, name)
        frames.append(x)
    return pd.concat(frames).rename(columns={"YEAR": "Year", "ANN": "rain_mm"})


def read_pwt():
    """Capital stock and persons employed (Penn World Table), as merged in Rscript.R's extension."""
    pwt = pd.read_csv(DATA / "Externaldata" / "df_pwt.csv", usecols=["iso3", "year", "cn", "emp"],
                      encoding="utf-8-sig")
    pwt["capital"] = pwt["cn"] / 1000  # millions -> billions of 2017 US dollars
    return pwt.rename(columns={"year": "Year", "emp": "workers"})[["iso3", "Year", "capital", "workers"]]


def build():
    df = read_world_bank().merge(read_aquastat(), on=["iso3", "Year"], how="inner")
    for v in ["ws_internal", "ws_renewable", "ws_stress"]:
        df[v] = df[v].clip(upper=100)  # capped at 100, as in the paper
    df = df.merge(read_climate(), on=["CountryName", "Year"], how="left")
    df = df.merge(read_pwt(), on=["iso3", "Year"], how="left")
    df = df.rename(columns={"CountryName": "country", "Year": "year", "Reg": "region"})
    cols = ["country", "iso3", "region", "year", "ws_renewable", "ws_internal", "ws_stress",
            "withdrawal_pc", "gdp_growth", "gdp_pc", "capital", "workers", "rain_mm", "spi", "drought"]
    return df[cols].sort_values(["country", "year"])


if __name__ == "__main__":
    panel = build()
    out = Path(__file__).parent / "data" / "panel.csv"
    panel.to_csv(out, index=False, float_format="%.6g", encoding="utf-8")
    print(f"{out}: {len(panel)} rows, {panel['iso3'].nunique()} countries")
