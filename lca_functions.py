"""LCA helpers for the plca_metals project.

Approach
--------
An LCA score is linear in the demanded quantity, so impacts are computed once
per kilogram for every (scenario, year, market) and then multiplied by the
metal quantities. For each database the technosphere matrix is factorised once
and every activity is solved in a single call; every LCIA method is then
applied as a matrix product. This replaces one LCA object per
(row, year, method) in the previous version.
"""
import warnings

import numpy as np
import pandas as pd
import bw2data as bd
from bw2calc import LCA
from bw2data.backends.peewee import ActivityDataset as AD

try:
    from pypardiso import spsolve
except ImportError:  # pragma: no cover
    from scipy.sparse.linalg import spsolve

YEARS = ["2022", "2030", "2035", "2040", "2045", "2050"]
DB_NAME = "{scenario}_{year} - regionalized"
ACT_COLS = ["Market", "Reference Product", "Location"]
ID_COLS = ["Scenario", "Year", "Metal", "Technology"]


# --------------------------------------------------------------------------- #
# Inputs
# --------------------------------------------------------------------------- #
def load_metal_demand(path, sheet, years=YEARS):
    """Read a demand sheet; quantities are converted from kt to kg."""
    df = pd.read_excel(path, sheet_name=sheet)
    df.columns = df.columns.map(str)
    df[years] *= 1e6
    return df


# --------------------------------------------------------------------------- #
# Unit (per kg) impacts
# --------------------------------------------------------------------------- #
def find_activities(markets, scenarios, years=YEARS, db_name=DB_NAME):
    """Find the database key of each market for each scenario and year.

    markets: DataFrame with columns Market, Reference Product, Location.
    Returns a DataFrame [Scenario, Year, Market, Reference Product, Location, key].
    Markets that are not found are reported in a warning and left out.
    """
    markets = markets[ACT_COLS].drop_duplicates()
    wanted = set(map(tuple, markets.values))
    names = list(markets["Market"].unique())
    rows, missing = [], []
    for scenario in scenarios:
        for year in years:
            db = db_name.format(scenario=scenario, year=year)
            if db not in bd.databases:
                raise ValueError(f"Database '{db}' does not exist")
            query = AD.select(AD.name, AD.product, AD.location, AD.code).where(
                (AD.database == db) & (AD.name << names)
            )
            found = {}
            for a in query:
                found.setdefault((a.name, a.product, a.location), (db, a.code))
            for act in sorted(wanted):
                if act in found:
                    rows.append((scenario, year, *act, found[act]))
                else:
                    missing.append((db, *act))
    if missing:
        msg = "\n".join(f"  {m}" for m in sorted({m[1:] for m in missing}))
        warnings.warn(f"{len(missing)} market/database pairs not found; markets:\n{msg}")
    return pd.DataFrame(rows, columns=["Scenario", "Year", *ACT_COLS, "key"])


def compute_unit_impacts(activities, methods):
    """Impacts of 1 kg of each activity, for all methods.

    activities: output of find_activities.
    Returns activities without 'key', plus one column per method (tuple name).
    """
    methods = list(methods)
    if not methods:
        raise ValueError("No LCIA method given")
    out = []
    for (scenario, year), grp in activities.groupby(["Scenario", "Year"], sort=False):
        keys = list(grp["key"])
        lca = LCA({keys[0]: 1}, methods[0])
        lca.load_lci_data()
        rows = [lca.product_dict[k] for k in keys]
        demand = np.zeros((lca.technosphere_matrix.shape[0], len(keys)))
        demand[rows, range(len(keys))] = 1.0
        supply = spsolve(lca.technosphere_matrix, demand)
        supply = supply.reshape(lca.technosphere_matrix.shape[0], -1)
        inventory = lca.biosphere_matrix @ supply  # elementary flows x activities

        cfs = np.empty((len(methods), inventory.shape[0]))
        for i, method in enumerate(methods):
            lca.switch_method(method)
            cfs[i] = lca.characterization_matrix.diagonal()
        scores = cfs @ inventory  # methods x activities

        res = grp.drop(columns="key").reset_index(drop=True)
        res = pd.concat([res, pd.DataFrame(scores.T, columns=pd.Index(methods, tupleize_cols=False))], axis=1)
        out.append(res)
        print(f"{scenario} {year}: {len(keys)} activities x {len(methods)} methods")
    return pd.concat(out, ignore_index=True)


def unit_impacts_cached(path, markets, scenarios, methods, years=YEARS, force=False):
    """Load unit impacts from `path` (pickle), computing what is missing, and save them.

    The cache is reused only for the (scenario, year, market) it already holds: markets
    added or renamed in the demand sheets since the last run are computed and appended.
    `force=True` (or a new LCIA method) recomputes everything.
    """
    methods = list(methods)
    unit = None
    if not force:
        try:
            unit = pd.read_pickle(path)
            if not set(methods) <= set(unit.columns) or not len(unit):
                unit = None
        except FileNotFoundError:
            pass
    if unit is None:
        acts = find_activities(markets, scenarios, years)
        unit = compute_unit_impacts(acts, methods)
        unit.to_pickle(path)
        return unit

    wanted = markets[ACT_COLS].drop_duplicates()
    have = set(map(tuple, unit[["Scenario", "Year", *ACT_COLS]].astype(str).values))
    todo = [tuple(m) for m in wanted.values
            if any((s, str(y), *map(str, m)) not in have for s in scenarios for y in years)]
    if todo:
        print(f"{len(todo)} market(s) not in the cache, computing them:\n  " +
              "\n  ".join(" | ".join(t) for t in todo))
        acts = find_activities(pd.DataFrame(todo, columns=ACT_COLS), scenarios, years)
        if len(acts):
            new = compute_unit_impacts(acts, methods)
            unit = pd.concat([unit, new], ignore_index=True).drop_duplicates(
                ["Scenario", "Year", *ACT_COLS], keep="last")
            unit.to_pickle(path)
    return unit


def zero_category(unit, market, category, total="Total ecosystem quality"):
    """Copy of the unit impacts with one impact category set to 0 for the markets whose name
    contains `market`. The damage is also removed from `total`, so that the total remains the
    sum of its categories; the midpoint of the same name is set to 0 too. The cache on disk
    is not modified."""
    unit = unit.copy()
    rows = unit["Market"].str.contains(market, regex=False)
    cols = [c for c in unit.columns if isinstance(c, tuple) and c[2] == category]
    if not rows.any() or not cols:
        raise ValueError(f"Nothing to correct for market '{market}' and category '{category}'")
    for col in cols:
        for tot in (c for c in unit.columns if isinstance(c, tuple) and c[0] == col[0] and c[2] == total):
            unit.loc[rows, [tot]] = unit.loc[rows, [tot]].to_numpy() - unit.loc[rows, [col]].to_numpy()
        unit.loc[rows, [col]] = 0.0
    print(f"'{category}' set to 0 for {sorted(unit.loc[rows, 'Market'].unique())}")
    return unit


def check_coverage(df_demand, results, name="", years=YEARS, raise_error=True):
    """Metals with a demand but no (or zero) LCA result.

    df_demand: demand sheet (as load_metal_demand); results: output of impacts().
    Returns a DataFrame [Metal, Demand (kg), Total impact] of the uncovered metals and
    raises an AssertionError (or only warns, raise_error=False) if there is any.
    """
    demand = df_demand.groupby("Metal")[list(years)].sum().sum(axis=1)
    totals = [c for c in ("Total human health", "Total ecosystem quality") if c in results.columns]
    impact_cols = totals or [c for c in results.columns if c not in ID_COLS]
    impact = results.groupby("Metal")[impact_cols].sum().abs().sum(axis=1)
    impact = impact.reindex(demand.index, fill_value=0)
    bad = pd.DataFrame({"Demand (kg)": demand, "Total impact": impact})
    bad = bad[(bad["Demand (kg)"] > 0) & (bad["Total impact"] == 0)].reset_index()
    if len(bad):
        msg = f"{name}: {len(bad)} metal(s) with a demand but no LCA result: {', '.join(bad['Metal'])}"
        if raise_error:
            raise AssertionError(msg)
        warnings.warn(msg)
    else:
        print(f"{name}: every metal with a demand has LCA results")
    return bad


# --------------------------------------------------------------------------- #
# Scaling by demand
# --------------------------------------------------------------------------- #
def impacts(df_demand, unit, methods, db_scenario=None, per_kg=False, years=YEARS):
    """Impacts of a demand table, in the previous output format.

    df_demand: rows Metal/Technology/Market/... with one column per year.
    unit: output of compute_unit_impacts / unit_impacts_cached.
    db_scenario: scenario whose databases are used (default: df 'Scenario' column).
    per_kg: if True, impacts of 1 kg (the former 'specific' results).
    Returns [Scenario, Year, Metal, Technology, <method[2]>...].
    """
    methods = list(methods)
    long = df_demand.melt(
        id_vars=["Scenario", "Metal", "Technology", *ACT_COLS],
        value_vars=years, var_name="Year", value_name="Quantity",
    )
    long["DB scenario"] = db_scenario or long["Scenario"]
    u = unit[["Scenario", "Year", *ACT_COLS, *methods]].rename(columns={"Scenario": "DB scenario"})
    res = long.merge(u, on=["DB scenario", "Year", *ACT_COLS], how="left", indicator=True)
    lost = res[(res["_merge"] == "left_only") & (res["Quantity"] != 0)]
    if len(lost):
        warnings.warn("No unit impact (market not found or not computed) for:\n  " + "\n  ".join(
            sorted({f"{r.Metal} | {r.Market} | {r.Location}" for r in lost.itertuples()})))
    res = res[res["_merge"] == "both"].drop(columns="_merge")
    qty = 1.0 if per_kg else res["Quantity"].to_numpy()[:, None]
    values = res[methods].to_numpy() * qty
    out = res[ID_COLS].copy()
    out[[m[2] for m in methods]] = values
    out["Year"] = out["Year"].astype(int)
    return out.sort_values(ID_COLS, kind="stable").reset_index(drop=True)


# --------------------------------------------------------------------------- #
# Post-processing
# --------------------------------------------------------------------------- #
def transform_co2_impact(iea_df, cf_df):
    """Impacts of the IEA CO2 emissions (Mt) with the IW+ CO2 fossil CFs."""
    cf = cf_df.loc[cf_df["Elem flow name"] == "Carbon dioxide, fossil",
                   ["Impact category", "CF value", "CF unit"]]
    df = iea_df[["SCENARIO", "YEAR", "VALUE"]].merge(cf, how="cross")
    df["Impact value"] = df["VALUE"] * 1e9 * df["CF value"]
    return (df.rename(columns={"SCENARIO": "Scenario", "YEAR": "Year"})
              [["Scenario", "Year", "Impact category", "Impact value", "CF unit"]]
              .sort_values(["Scenario", "Year", "Impact category"]).reset_index(drop=True))


def climate_damage_long(df, scenario_label, categories):
    """Sum impacts by year and reshape to the long format of transform_co2_impact."""
    out = (df.groupby(["Scenario", "Year"])[categories].sum().reset_index()
             .melt(id_vars=["Scenario", "Year"], var_name="Impact category", value_name="Impact value"))
    out["Scenario"] = scenario_label
    out["CF unit"] = np.where(out["Impact category"].str.lower().str.contains("human health"),
                              "DALY", "PDF.m2.yr")
    return out


def interpolate_and_cumulative(df):
    """Linear interpolation of every year between the first and last one,
    by (Scenario, Metal, Technology), and the sum over all years."""
    group_cols = ["Scenario", "Metal", "Technology"]
    impact_cols = [c for c in df.columns if c not in ID_COLS]
    all_years = range(df["Year"].min(), df["Year"].max() + 1)
    wide = (df.drop_duplicates(group_cols + ["Year"])
              .set_index(group_cols + ["Year"])[impact_cols]
              .unstack(group_cols)
              .reindex(all_years)
              .interpolate(method="index", limit_direction="both"))
    df_interp = (wide.stack(group_cols, future_stack=True).reset_index()
                     .sort_values(group_cols + ["Year"]).reset_index(drop=True))
    df_interp = df_interp[["Year"] + group_cols + impact_cols]
    df_cumulative = df_interp.groupby(group_cols)[sorted(impact_cols)].sum().reset_index()
    return df_interp, df_cumulative


def impact_shares(df_yearly, df_cumulative):
    """Shares (%) of impacts by metal, technology and both, cumulative and yearly."""
    impact_cols = df_cumulative.columns.difference(["Scenario", "Year", "Metal", "Technology"])

    def share(df, by, per_year=False):
        g = df.groupby((["Year"] if per_year else []) + by)[impact_cols].sum().reset_index()
        total = g.groupby("Year")[impact_cols].transform("sum") if per_year else g[impact_cols].sum()
        g[impact_cols] = g[impact_cols] / total * 100
        return g

    return {
        "pct_metal_cum": share(df_cumulative, ["Metal"]),
        "pct_tech_cum": share(df_cumulative, ["Technology"]),
        "pct_metal_tech_cum": share(df_cumulative, ["Metal", "Technology"]),
        "pct_metal": share(df_yearly, ["Metal"], per_year=True),
        "pct_tech": share(df_yearly, ["Technology"], per_year=True),
        "pct_metal_tech": share(df_yearly, ["Metal", "Technology"], per_year=True),
    }


def midpoint_shares(df_yearly, df_cumulative, EQ, HH):
    """Share (%) of each midpoint damage in Total EQ / Total HH, cumulative and yearly."""
    def shares(total):
        eq = total[EQ] / total["Total ecosystem quality"] * 100
        hh = total[HH] / total["Total human health"] * 100
        return pd.concat([
            pd.DataFrame({"Impact category": EQ, "Relative to Total EQ (%)": eq.values}),
            pd.DataFrame({"Impact category": HH, "Relative to Total HH (%)": hh.values}),
        ], ignore_index=True)

    yearly = pd.concat(
        [shares(g.sum(numeric_only=True)).assign(Year=y) for y, g in df_yearly.groupby("Year")],
        ignore_index=True,
    )
    yearly = yearly[["Year", "Impact category", "Relative to Total EQ (%)", "Relative to Total HH (%)"]]
    return {
        "midpoint_percent_total_cumulative": shares(df_cumulative.sum(numeric_only=True)),
        "midpoint_percent_total_yearly": yearly,
    }


def to_excel(path, sheets):
    """Write a dict {sheet name: DataFrame} to one Excel file."""
    with pd.ExcelWriter(path, engine="xlsxwriter") as writer:
        for name, df in sheets.items():
            df.to_excel(writer, sheet_name=name[:31], index=False)
