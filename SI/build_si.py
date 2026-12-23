"""Build the supplementary data workbook of the article (raw results + data behind the figures).

Run after "4. lca_calculations.ipynb":  python build_si.py
Output: data/SI/SI_lci_results.xlsx

The base year of the demand is 2023 (labelled 2022 in the input files, after the background
databases NZE_2022 / SPS_2022). It is written 2023 here, and cumulative values are the sum of
every year from 2023 to 2050, interpolated linearly between the scenario years, as in the figures.
"""
import os

import matplotlib
matplotlib.use("Agg")
import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from constants import EQ, HH, METAL_RENAME, TECH_RENAME, agg_mapping_eq, agg_mapping_hh, metal_map
from si_common import write_readme
from plotting_functions import _cumulate, _et_roe_by_metal, demand_long

OUT = "data/SI/SI_lci_results.xlsx"
RES = "results/lca_results/"
MID = RES + "midpoints_results/"
DEMAND = "data/data_metals.xlsx"
TOT = {"Ecosystem quality": "Total ecosystem quality", "Human health": "Total human health"}
UNIT = {"Ecosystem quality": "PDF.m2.yr", "Human health": "DALY"}
MAPPING = {"Ecosystem quality": agg_mapping_eq, "Human health": agg_mapping_hh}
EXCLUDE_FROM_ROE = ["Hafnium", "Terbium"]  # no rest-of-the-economy demand, as in the figures
SCENARIO = {"SPS": "STEPS", "Stated Policies Scenario": "STEPS", "Net Zero Emissions by 2050 Scenario": "NZE"}
MID_UNITS = {
    "Climate change, long term": "kg CO2 eq (long)", "Climate change, short term": "kg CO2 eq (short)",
    "Fossil and nuclear energy use": "MJ deprived", "Freshwater acidification": "kg SO2 eq",
    "Freshwater ecotoxicity": "CTUe", "Freshwater eutrophication": "kg PO4 P-lim eq",
    "Human toxicity cancer": "CTUh", "Human toxicity non-cancer": "CTUh",
    "Ionizing radiations": "Bq C-14 eq", "Land occupation, biodiversity": "m2 arable land eq.yr",
    "Land transformation, biodiversity": "m2 arable land eq", "Marine eutrophication": "kg N N-lim eq",
    "Mineral resources use": "kg deprived", "Ozone layer depletion": "kg CFC-11 eq",
    "Particulate matter formation": "kg PM2.5 eq", "Photochemical ozone formation": "kg NOx eq",
    "Terrestrial acidification": "kg SO2 eq", "Water scarcity": "m3 world-eq",
}


def clean(df):
    df = df.copy()
    if "Year" in df:
        df["Year"] = df["Year"].astype(int).replace(2022, 2023)
    for col, names in (("Metal", METAL_RENAME), ("Technology", TECH_RENAME), ("Scenario", SCENARIO)):
        if col in df:
            df[col] = df[col].replace(names)
    return df


def damage_unit(col):
    return "DALY" if col in HH or col == TOT["Human health"] else "PDF.m2.yr"


def with_units(df, units, per=""):
    return df.rename(columns={c: f"{c} [{units(c)}{per}]" for c in df.columns if units(c)})


damage_units = lambda c: damage_unit(c) if c in EQ + HH + list(TOT.values()) else None
damage_cols = EQ + [TOT["Ecosystem quality"]] + HH + [TOT["Human health"]]
sheets = []  # (name, group, description, DataFrame)


def add(name, group, description, df):
    sheets.append((name, group, description, df.reset_index(drop=True)))


# --------------------------------------------------------------------------- #
# Load
# --------------------------------------------------------------------------- #
nze, sps, roe_gdp, roe_pop = (clean(pd.read_csv(RES + f"df_{n}_regionalized.csv")) for n in
                              ("nze_damage", "sps_damage", "ssp2_damage_gdp", "ssp2_damage_pop"))
mid = {n: clean(pd.read_csv(MID + f"df_{f}_regionalized.csv")) for n, f in
       (("NZE", "nze_midpoints"), ("STEPS", "sps_midpoints"),
        ("GDP", "ssp2_midpoints_gdp"), ("pop", "ssp2_midpoints_pop"))}
burden = clean(pd.read_csv(RES + "comparaison_benefits_burden.csv"))
demand_raw = {k: pd.read_excel(DEMAND, sheet_name=s) for k, s in
              (("ET", "EI_markets_etm"), ("GDP", "EI_markets_roe_gdp"), ("pop", "EI_markets_roe_pop"))}
unit = pd.read_pickle(RES + "unit_impacts.pkl")
# Same correction as lca_functions.zero_category in the LCA notebook (not in the cached file)
vanadium = unit["Market"].str.contains("vanadium pentoxide production", regex=False)
assert vanadium.any()
for c in [c for c in unit.columns if isinstance(c, tuple) and c[2] == "Land transformation, biodiversity"]:
    if " Damage " in c[0]:
        t = (c[0], c[1], TOT["Ecosystem quality"])
        unit.loc[vanadium, [t]] = unit.loc[vanadium, [t]].to_numpy() - unit.loc[vanadium, [c]].to_numpy()
    unit.loc[vanadium, [c]] = 0.0

# --------------------------------------------------------------------------- #
# Raw data
# --------------------------------------------------------------------------- #
def demand_table(df):
    df = clean(df.rename(columns={2022: 2023}))
    return df.rename(columns={y: f"{y} [kt]" for y in df.columns if str(y).isdigit()})


add("R1_Demand_ET", "Raw", "Metal demand of the energy transition (kt per year), by metal, technology and "
    "scenario, with the life cycle inventory (market) used for each metal.", demand_table(demand_raw["ET"]))
for i, (k, txt) in enumerate((("GDP", "GDP (central case)"), ("pop", "population (sensitivity analysis)")), 2):
    add(f"R{i}_Demand_ROE_{k}", "Raw", f"Metal demand of the rest of the economy (kt per year), projected with {txt}, "
        "SSP2.", demand_table(demand_raw[k]))

ids = ["Scenario", "Year", "Market", "Reference Product", "Location"]
for i, (fam, name, txt) in enumerate((("Damage", "damage", "damage"), ("Midpoint", "midpoint", "midpoint impacts")), 4):
    cols = {c: c[2] for c in unit.columns if isinstance(c, tuple) and f" {fam} " in c[0]}
    u = pd.concat([unit[ids], unit[list(cols)].set_axis(list(cols.values()), axis=1)], axis=1)
    u = clean(u)
    order = damage_cols if fam == "Damage" else list(MID_UNITS)
    u = u[ids + order].sort_values(ids)
    add(f"R{i}_Unit_{name}", "Raw", f"Cradle-to-market {txt} of 1 kg of each market, by background scenario and year.",
        with_units(u, damage_units if fam == "Damage" else MID_UNITS.get, "/kg"))

n = 6
for k, d, txt in (("ET_NZE", nze, "metals of the energy transition, NZE scenario"),
                  ("ET_STEPS", sps, "metals of the energy transition, STEPS scenario"),
                  ("ROE_GDP", roe_gdp, "metals of the rest of the economy, GDP-based projection, NZE background"),
                  ("ROE_pop", roe_pop, "metals of the rest of the economy, population-based projection, NZE background")):
    add(f"R{n}_Damage_{k}", "Raw", f"Annual damage of the {txt}, by metal and technology.",
        with_units(d[["Scenario", "Year", "Metal", "Technology"] + damage_cols], damage_units))
    n += 1
for (k, d), txt in zip(mid.items(), ("metals of the energy transition, NZE scenario",
                                     "metals of the energy transition, STEPS scenario",
                                     "metals of the rest of the economy, GDP-based projection, NZE background",
                                     "metals of the rest of the economy, population-based projection, NZE background")):
    name = {"NZE": "ET_NZE", "STEPS": "ET_STEPS", "GDP": "ROE_GDP", "pop": "ROE_pop"}[k]
    add(f"R{n}_Midpoint_{name}", "Raw", f"Annual midpoint impacts of the {txt}, by metal and technology.",
        with_units(d[["Scenario", "Year", "Metal", "Technology"] + list(MID_UNITS)], MID_UNITS.get))
    n += 1

# --------------------------------------------------------------------------- #
# Figures
# --------------------------------------------------------------------------- #
# Figure 2: annual (a) and cumulative (b) damage by technology and by metal, NZE
annual, cumul = [], []
for cat, col in TOT.items():
    for by in ("Technology", "Metal"):
        t = nze.groupby(["Year", by])[col].sum().unstack(fill_value=0)
        a = t.T.rename_axis("Item").reset_index()
        a.insert(0, "Breakdown", by); a.insert(0, "Unit", UNIT[cat] + "/yr"); a.insert(0, "Damage category", cat)
        annual.append(a)
        c = _cumulate(t).sort_values(ascending=False)
        cumul.append(pd.DataFrame({"Damage category": cat, "Unit": UNIT[cat], "Breakdown": by, "Item": c.index,
                                   "Cumulative damage 2023-2050": c.values, "Share [%]": (c / c.sum() * 100).values}))
add("Fig2a_Annual", "Figure", "Figure 2a: annual damage of the metals of the energy transition (NZE), by technology "
    "and by metal. Metals below 1% of the total are grouped as 'Others' in the figure and detailed here.", pd.concat(annual))
add("Fig2b_Cumulative", "Figure", "Figure 2b: cumulative damage 2023-2050 of the metals of the energy transition (NZE), "
    "by technology and by metal.", pd.concat(cumul))

# Figure 3: Sankey links, cumulative, NZE
links = []
s = nze.assign(Metal=nze["Metal"].replace(metal_map))
for cat, col in TOT.items():
    m = MAPPING[cat]
    tab = s.groupby(["Year", "Metal", "Technology"])[list(m) + [col]].sum().unstack(["Metal", "Technology"])
    cum = _cumulate(tab).unstack(0)
    total = cum[col].sum()
    l1 = cum[col].rename("v").reset_index().set_axis(["Source", "Target", "v"], axis=1).assign(Link="Metal > technology")
    l2 = cum[list(m)].T.groupby(m).sum().T.groupby("Technology").sum().stack().rename("v").reset_index()
    l2 = l2.set_axis(["Source", "Target", "v"], axis=1).assign(Link="Technology > impact category")
    l = pd.concat([l1, l2])
    l["Share [%]"] = l["v"] / total * 100
    l["Damage category"], l["Unit"] = cat, UNIT[cat]
    links.append(l.rename(columns={"v": "Cumulative damage 2023-2050"}))
links = pd.concat(links)
add("Fig3_Sankey", "Figure", "Figure 3: cumulative flows 2023-2050 (NZE) from metals to technologies and from "
    "technologies to impact categories. REE: rare earth elements; PGMs: platinum-group metals, including iridium.",
    links[["Damage category", "Unit", "Link", "Source", "Target", "Cumulative damage 2023-2050", "Share [%]"]])

# Figure 4: energy transition (ET) vs rest of the economy (ROE)
et4 = nze[~nze["Metal"].isin(EXCLUDE_FROM_ROE)]


def et_roe(et_df, roe_df, col, labels):
    """Annual and cumulative ET / ROE values and ET share, per metal and for all metals."""
    et, roe = _et_roe_by_metal(et_df, roe_df, col)
    et, roe = et.assign(**{"All metals": et.sum(axis=1)}), roe.assign(**{"All metals": roe.sum(axis=1)})
    a = pd.concat([et.stack().rename("ET"), roe.stack().rename("ROE")], axis=1).reset_index()
    a.columns = ["Year", "Metal", "Energy transition", "Rest of the economy"]
    c = pd.DataFrame({"Energy transition": _cumulate(et), "Rest of the economy": _cumulate(roe)})
    c = c.sort_values("Rest of the economy", ascending=False).rename_axis("Metal").reset_index()
    for d in (a, c):
        tot = d["Energy transition"] + d["Rest of the economy"]
        d["Share of the energy transition [%]"] = (d["Energy transition"] / tot.where(tot > 0) * 100)
        for k, v in reversed(labels.items()):
            d.insert(0, k, v)
    return a, c


a4, c4 = zip(*(et_roe(et4, roe_gdp, col, {"Damage category": cat, "Unit": UNIT[cat]}) for cat, col in TOT.items()))
note4 = "Hafnium and terbium are left out (no demand from the rest of the economy)."
add("Fig4ac_Annual", "Figure", "Figure 4, left panels: annual damage of the metals of the energy transition (NZE) and of the "
    "rest of the economy (GDP-based), by metal. " + note4, pd.concat(a4))
add("Fig4bd_Cumulative", "Figure", "Figure 4, right panels: cumulative damage 2023-2050 of the energy transition (NZE) and of "
    "the rest of the economy (GDP-based), by metal. " + note4, pd.concat(c4))

# Figure 5: benefits and burdens
b = burden.pivot_table(index=["Impact category", "CF unit", "Sector", "Year"], columns="Scenario", values="Impact value")
add("Fig5_Annual", "Figure", "Figure 5: annual climate-related damage of the direct CO2 emissions of the energy system and of "
    "the metals of the energy transition. EQ includes marine acidification. Empty: no data for this year "
    "(interpolated for the cumulative values).", b.reset_index().rename(columns={"CF unit": "Unit"}))
rows = []
for (cat, un), g in b.groupby(level=[0, 1]):
    diff = {sec: _cumulate(d.dropna().droplevel([0, 1, 2]).pipe(lambda x: x["NZE"] - x["STEPS"]))
            for sec, d in g.groupby(level=2)}
    ben, bur = -diff["Total energy system"], diff["Energy transition"]
    rows.append([cat, un, ben, bur, ben / bur])
fig5 = pd.DataFrame(rows, columns=["Impact category", "Unit", "Cumulative avoided damage, energy system (STEPS - NZE)",
                                   "Cumulative additional damage, metals (NZE - STEPS)", "Benefit-to-burden ratio"])
add("Fig5_Cumulative", "Figure", "Figure 5: cumulative avoided and additional damage 2023-2050 of a switch from STEPS to NZE.", fig5)

# Other result figures
mp = []
for sc, d in (("NZE", nze), ("STEPS", sps)):
    for cat, col in TOT.items():
        t = d.groupby("Year")[list(MAPPING[cat])].sum().T.groupby(MAPPING[cat]).sum().T
        pct = t.div(t.sum(axis=1), axis=0).mul(100).T
        cum = _cumulate(t)
        pct["Cumulative 2023-2050"] = cum / cum.sum() * 100
        pct = pct.sort_values("Cumulative 2023-2050", ascending=False).rename_axis("Impact category").reset_index()
        pct.insert(0, "Damage category", cat); pct.insert(0, "Scenario", sc)
        mp.append(pct)
add("FigS_Midpoint_shares", "Figure", "Contribution of each impact category to the total damage (%), by year and over 2023-2050, "
    "metals of the energy transition.", pd.concat(mp))

dem_et = clean(demand_long(demand_raw["ET"], scenario="NZE"))
dem_et = dem_et[~dem_et["Metal"].isin(EXCLUDE_FROM_ROE)]
sa, sc = [], []
for proj, roe, key in (("GDP-based", roe_gdp, "GDP"), ("Population-based", roe_pop, "pop")):
    items = [("Metal demand", "kt", dem_et, clean(demand_long(demand_raw[key])), "Demand (kt)")]
    items += [(cat, UNIT[cat], et4, roe, col) for cat, col in TOT.items()]
    for cat, un, e, r, col in items:
        a, c = et_roe(e, r, col, {"Projection": proj, "Indicator": cat, "Unit": un})
        sa.append(a); sc.append(c)
add("FigS_ROE_proj_annual", "Figure", "Sensitivity to the projection of the rest of the economy (GDP or population): annual demand, "
    "damage and share of the energy transition, by metal (also the data of the heat map of shares). " + note4, pd.concat(sa))
add("FigS_ROE_proj_cumulative", "Figure", "Sensitivity to the projection of the rest of the economy (GDP or population): cumulative "
    "demand, damage and share of the energy transition 2023-2050, by metal. " + note4, pd.concat(sc))

# --------------------------------------------------------------------------- #
# Checks: totals = sum of the categories; demand x unit impact = damage
# --------------------------------------------------------------------------- #
for name, d in (("NZE", nze), ("STEPS", sps), ("ROE GDP", roe_gdp), ("ROE pop", roe_pop)):
    for tot, parts in ((TOT["Ecosystem quality"], EQ), (TOT["Human health"], HH)):
        assert np.allclose(d[parts].sum(axis=1), d[tot], rtol=1e-6), (name, tot)
dcols = [c for c in unit.columns if isinstance(c, tuple) and " Damage " in c[0]]
mcols = [c for c in unit.columns if isinstance(c, tuple) and " Midpoint " in c[0]]
for name, dem, res, m, db in (("NZE", demand_raw["ET"].query("Scenario=='NZE'"), nze, mid["NZE"], None),
                              ("STEPS", demand_raw["ET"].query("Scenario=='SPS'"), sps, mid["STEPS"], None),
                              ("ROE GDP", demand_raw["GDP"], roe_gdp, mid["GDP"], "NZE"),
                              ("ROE pop", demand_raw["pop"], roe_pop, mid["pop"], "NZE")):
    act = ["Market", "Reference Product", "Location"]
    long = dem.rename(columns=str).melt(id_vars=["Scenario", "Metal", "Technology", *act], var_name="Year",
                                        value_vars=["2022", "2030", "2035", "2040", "2045", "2050"], value_name="kt")
    long["Scenario"] = db or long["Scenario"]
    long = long.merge(unit, on=["Scenario", "Year", *act], how="left", validate="many_to_one")
    assert long[dcols][long["kt"] != 0].notna().all(axis=None), (name, "market without unit impact")
    for cols, ref in ((dcols, res), (mcols, m)):
        x = long[cols].mul(long["kt"] * 1e6, axis=0).groupby([long["Metal"].replace(METAL_RENAME), long["Year"]]).sum()
        y = ref.groupby(["Metal", "Year"])[[c[2] for c in cols]].sum()
        assert x.shape == y.shape and np.allclose(x.to_numpy(), y.to_numpy(), rtol=1e-6), (name, "demand x unit impacts")
print("Checks passed")

# --------------------------------------------------------------------------- #
# Write
# --------------------------------------------------------------------------- #
FONT = "Arial"
HEAD = {"Raw": "1F4E78", "Figure": "548235"}
wb = Workbook()
wb.remove(wb.active)
NOTES = [
    "Base year: the demand is that of 2023. Its impacts are computed with the 2022 background databases.",
    "Cumulative values: sum of every year from 2023 to 2050 (both included), interpolated linearly between "
    "2023, 2030, 2035, 2040, 2045 and 2050.",
    "Impact assessment: IMPACT World+ 2.1, regionalized. Damage units: DALY (human health), PDF.m2.yr (ecosystem quality). "
    "Midpoint climate change: short term = GWP100, long term = GTP100.",
    "The land transformation impact of vanadium is set to zero, because of an inventory flow without counterpart (see Methods).",
    "All values are results of the calculations, without rounding; only the display is rounded.",
]

for name, group, desc, df in sheets:
    assert len(name) <= 31, name
    ws = wb.create_sheet(name)
    ws.sheet_properties.tabColor = HEAD[group]
    ws["A1"] = desc
    ws["A1"].font = Font(name=FONT, size=10, bold=True)
    df = df.astype(object).where(df.notna(), None)
    header = [str(c) for c in df.columns]
    assert len(set(header)) == len(header), name
    for j, h in enumerate(header, 1):
        c = ws.cell(3, j, h)
        c.font = Font(name=FONT, size=10, bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor=HEAD[group])
        c.alignment = Alignment(wrap_text=True, vertical="top")
        texts = [len(v) for v in df.iloc[:, j - 1] if isinstance(v, str)]
        ws.column_dimensions[get_column_letter(j)].width = min(max(texts, default=0) + 3, 45) if texts else (
            8 if h == "Year" else 17)
    body = Font(name=FONT, size=10)
    for i, row in enumerate(df.itertuples(index=False), 4):
        for j, v in enumerate(row, 1):
            c = ws.cell(i, j, v)
            c.font = body
            if isinstance(v, (float, np.floating)):
                h = header[j - 1]
                pct = "%" in h or name == "FigS_Midpoint_shares"
                c.number_format = "0.0" if pct or "ratio" in h else "#,##0.00" if "[kt]" in h else "0.00E+00"
    ws.row_dimensions[3].height = 54 if len(header) > 12 else 42
    n_id = next((j for j, v in enumerate(df.iloc[0]) if isinstance(v, (float, np.floating))), 1)
    ws.freeze_panes = ws.cell(4, min(n_id, 5) + 1)
    ws.auto_filter.ref = f"A3:{get_column_letter(len(header))}{len(df) + 3}"

write_readme(wb, os.path.basename(OUT),
             [(n, d, {"Raw": "Raw data and results", "Figure": "Data of a figure"}[g]) for n, g, d, _ in sheets], NOTES, "Type")
os.makedirs(os.path.dirname(OUT), exist_ok=True)
wb.save(OUT)
print(OUT, len(sheets), "tables")
