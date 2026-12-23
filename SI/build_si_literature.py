"""Build the workbook of the comparison with the literature (supplementary information of the article).

Run after build_si.py:  python build_si_literature.py            -> data/SI/SI_literature_comparison.xlsx
then open/recalculate the workbook in Excel, and run:  python build_si_literature_html.py
Only values published in the supplementary files of the compared articles are used (no graph reading,
no reconstructed value). All demands are in kt per year.
"""
import openpyxl
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter as L

from si_common import FONT, write_readme

OUT = "data/SI/SI_literature_comparison.xlsx"
REV = "data/review_demand/"
YEARS = [2023, 2030, 2035, 2040, 2045, 2050]
METALS = ["Iron & steel", "Aluminium", "Copper"]
POWER, OTHER = "Electricity system", "Other uses"
STUDIES = [
    ("Arp et al. 2026", "Arp, A.F., Daioglou, V., von Köckritz, L., Tettenborn, J., Deetman, S., et al. (2026). Projected futures for the consumption of metals and non-metallic minerals. "
     "Environmental Research Letters 21, 124043.", "https://doi.org/10.1088/1748-9326/ae7a92",
     "File supp2 (erlae7a92supp2.xlsx), sheets steel, aluminium, copper", "Steel, aluminium, copper",
     "Whole economy, 6 sectors, 26 regions (summed)", "BL: SSP2 baseline; CP: SSP2 with a 1.5 °C climate policy; "
     "RE-bo and RE-total: CP with resource efficiency measures", "Total calibrated on apparent consumption. All electricity generation is included, fossil plants as well. "
     "All vehicles are in one sector."),
    ("Pedneault et al. 2022", "Pedneault, J., Majeau-Bettez, G., Pauliuk, S., Margni, M. (2022). Sector-specific scenarios for "
     "future stocks and flows of aluminum: An analysis based on shared socioeconomic pathways. Journal of Industrial Ecology 26(5), 1728-1746.",
     "https://doi.org/10.1111/jiec.13321", "File SI3 (jiec13321-sup-0003-suppmat3.xlsx), sheet data_from_figure_4", "Aluminium",
     "Whole economy, 5 regions (summed)", "SSP1 to SSP5 (total); SSP2 by sector",
     "Flows entering the stocks in use. Generation and distribution of electricity are separate sectors (SSP2 only)."),
    ("Kalt et al. 2022", "Kalt, G., Thunshirn, P., Krausmann, F., Haberl, H. (2022). Material requirements of global electricity sector "
     "pathways to 2050 and associated greenhouse gas emissions. Journal of Cleaner Production 358, 132014.",
     "https://doi.org/10.1016/j.jclepro.2022.132014", "Spreadsheet appendix, sheet 'Mtrl stocks&flows (tons)', Element = Inflow, default "
     "material intensity of solar and wind", "Steel, aluminium, copper", "Electricity sector: power plants, transformers, transmission and "
     "distribution grids, 5 regions (summed)", "High Coal (above 2 °C); Gas & Nuclear and CCS & Renewables (lower 2 °C); Fossil Phase-out "
     "(1.5 °C, low overshoot); Sustainability+ (below 1.5 °C)", "Storage is not included. Annual flows change stepwise between decades: "
     "averages over periods are compared."),
    ("Watari et al. 2020", "Watari, T., Nansai, K., Nakajima, K. (2020). Review of critical metal dynamics to 2050 for 48 elements. "
     "Resources, Conservation and Recycling 155, 104669.", "https://doi.org/10.1016/j.resconrec.2019.104669",
     "Supplementary spreadsheet, one sheet per metal", "22 metals (no steel, no aluminium)",
     "World, low-carbon technologies or all end-uses", "Scenarios of the reviewed studies, 2030 and 2050",
     "Review of published studies: range of values, with one or two values (bounds) per study."),
]


def this_study():
    f = "data/SI/SI_lci_demand_data_metals.xlsx"
    et = pd.read_excel(f, sheet_name="EI_markets_etm")
    et["Component"] = et["Technology"].replace({
        "Solar PV": "Electricity generation", "Wind": "Electricity generation",
        "Other low emissions power generation": "Electricity generation",
        "Low emissions power generation": "Electricity generation"})
    et["System"] = et["Component"].isin(["Electricity generation", "Grid battery storage", "Electricity networks"]).map(
        {True: POWER, False: OTHER})
    et["Scenario"] = et["Scenario"].replace({"SPS": "STEPS"})
    out = [et]
    for s, n in (("gdp", "GDP"), ("pop", "population")):
        d = pd.read_excel(f, sheet_name=f"EI_markets_roe_{s}")
        d["Component"], d["System"], d["Scenario"] = f"Rest of the economy ({n})", OTHER, "All"
        out.append(d)
    d = pd.concat(out).groupby(["Metal", "Component", "System", "Scenario"], sort=False)[YEARS].sum().reset_index()
    return d.sort_values("Metal", kind="stable").reset_index(drop=True)


def arp():
    out = []
    for sheet, metal in (("steel", METALS[0]), ("aluminium", METALS[1]), ("copper", METALS[2])):
        d = pd.read_excel(REV + "Arp_2026/erlae7a92supp2.xlsx", sheet_name=sheet)
        d[["Scenario", "Sector"]] = d[["Scenario", "Sector"]].ffill()
        assert set(d["Unit"].dropna()) == {"Mt"} and d.groupby(["Scenario", "Sector"])["Region"].nunique().eq(26).all()
        ys = [2020, 2025, 2030, 2035, 2040, 2045, 2050]
        d = (d.groupby(["Scenario", "Sector"], sort=False)[ys].sum() * 1000).reset_index()
        d["Scenario"] = d["Scenario"].str.extract(r"\((.+)\)")[0]
        d.insert(0, "Metal", metal)
        d.insert(3, "System", d["Sector"].isin(["elc_gen", "grid", "storage"]).map({True: POWER, False: OTHER}))
        out.append(d)
    return pd.concat(out, ignore_index=True)


def pedneault():
    d = pd.read_excel(REV + "Pednault_alu_2022/jiec13321-sup-0003-suppmat3.xlsx", sheet_name="data_from_figure_4", header=None)
    ys = [2015, 2020, 2030, 2040, 2050]
    assert list(d.iloc[1, 3:8]) == ys and d.iloc[7, 1] == "Inflow" and list(d.iloc[1, 18:23]) == ys and d.iloc[13, 28] == "[Mt/y]"
    rows = [[d.iloc[r, 2], "Total", "Total"] + [v * 1000 for v in d.iloc[r, 3:8]] for r in range(7, 12)]
    group = d.iloc[13:24, 16].ffill()
    names = {"BC": "Building & construction", "Trans": "Transport", "EE": "Electrical engineering",
             "ME": "Machinery & equipment", "CD": "Consumer durables", "PC": "Packaging / other"}
    for r in range(13, 24):
        sub = d.iloc[r, 17]
        rows.append(["SSP2", names[group[r]] + (f": {sub}" if isinstance(sub, str) else ""),
                     POWER if group[r] == "EE" else OTHER] + [v * 1000 for v in d.iloc[r, 18:23]])
    d = pd.DataFrame(rows, columns=["Scenario", "Sector", "System"] + ys)
    a, b = d.loc[(d.Scenario == "SSP2") & (d.Sector != "Total"), ys].sum(), d.loc[(d.Scenario == "SSP2") & (d.Sector == "Total"), ys].iloc[0]
    assert (abs(a / b - 1) < 1e-3).all(), "sum of sectors"
    return d


def kalt():
    d = pd.read_excel(REV + "Kalt2022_SI.xlsx", sheet_name="Mtrl stocks&flows (tons)")
    d.columns = [str(c) for c in d.columns]
    ys = [str(y) for y in range(2021, 2051)]
    d = d[(d["Element"] == "Inflow") & d["Material"].isin(["Steel", "Aluminium", "Copper"])
          & (d[d.columns[4]] != "material-efficient solar & wind tech.")]
    d = d.assign(Metal=d["Material"].replace({"Steel": METALS[0]}), Component=d["Component"].str.strip())
    d = (d.groupby(["Metal", "Scenario", "Estimate", "Component"])[ys].sum() / 1000).reset_index()
    d.columns = [int(c) if c in ys else c for c in d.columns]
    order = {m: i for i, m in enumerate(METALS)}
    return d.sort_values("Metal", key=lambda s: s.map(order), kind="stable").reset_index(drop=True)


WATARI = {"Ag": "Silver", "Cd": "Cadmium", "Co": "Cobalt", "Cr": "Chromium", "Cu": "Copper", "Dy": "Dysprosium", "Ga": "Gallium",
          "Ge": "Germanium", "In": "Indium", "Li": "Lithium", "Mn": "Manganese", "Mo": "Molybdenum", "Nd": "Neodymium",
          "Ni": "Nickel", "Pb": "Lead", "Pt": "Platinum", "Se": "Selenium", "Si": "Silicon", "Sn": "Tin", "Ta": "Tantalum",
          "Te": "Tellurium", "Zn": "Zinc"}


def watari():
    """One row per value. The scope (low-carbon technologies / all end-uses) is given by the color of the cells."""
    f = REV + "Watari_2020_dynamics_review_SI.xlsx"
    a, v = openpyxl.load_workbook(f), openpyxl.load_workbook(f, data_only=True)
    out = []
    for ws in a.worksheets[4:]:
        w = v[ws.title]
        ref = author = uses = last = None
        first = next(r for r in range(1, 8) if w.cell(r, 2).value == "Reference number") + 1
        for r in range(first, ws.max_row + 1):
            fill = ws.cell(r, 4).fill
            if not fill.fill_type:
                continue
            scope = "All end-uses" if fill.fgColor.type == "theme" else "Low-carbon technologies"
            if scope != last:
                uses, last = None, scope
            if w.cell(r, 2).value is not None:
                ref, author = w.cell(r, 2).value, w.cell(r, 3).value
            uses = w.cell(r, 6).value or uses
            x, y = w.cell(r, 4).value, w.cell(r, 5).value
            if x is not None or y is not None:
                out.append([WATARI[ws.title], scope, author, ref, uses, x, y])
    d = pd.DataFrame(out, columns=["Metal", "Scope", "First author of the study", "Reference no. in Watari et al.", "End-uses", 2030, 2050])
    return d.sort_values(["Metal", "Scope"], kind="stable").reset_index(drop=True)


HEAD, FORMULA_HEAD = "1F4E78", "548235"


def header(ws, row, values, color=HEAD):
    for j, v in enumerate(values, 1):
        c = ws.cell(row, j, v)
        c.font = Font(name=FONT, size=10, bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor=color)
        c.alignment = Alignment(wrap_text=True, vertical="top")


def put(ws, row, values, fmt="#,##0", bold=False):
    for j, v in enumerate(values, 1):
        c = ws.cell(row, j, v)
        c.font = Font(name=FONT, size=10, bold=bold)
        if not isinstance(v, str) or v.startswith("="):
            c.number_format = fmt


def data_sheet(wb, name, title, df, source=None):
    ws = wb.create_sheet(name)
    ws.sheet_properties.tabColor = HEAD
    ws["A1"], ws["A2"] = title, source
    ws["A1"].font, ws["A2"].font = Font(name=FONT, size=10, bold=True), Font(name=FONT, size=10, italic=True)
    header(ws, 4, list(df.columns))
    for i, r in enumerate(df.astype(object).where(df.notna(), None).itertuples(index=False), 5):
        put(ws, i, r, "#,##0.00" if name in ("This_study", "Watari_2020") else "#,##0")
        for c in ws[i]:
            if isinstance(c.value, int) and df.columns[c.column - 1] != "Reference no. in Watari et al.":
                c.value = float(c.value)
            if "Reference no." in str(df.columns[c.column - 1]):
                c.number_format = "0"
    for j, h in enumerate(df.columns, 1):
        texts = [len(v) for v in df[h] if isinstance(v, str)]
        ws.column_dimensions[L(j)].width = min(max(texts) + 3, 48) if texts else 12
    ws.freeze_panes = ws.cell(5, sum(isinstance(c, str) for c in df.columns) + 1)
    ws.auto_filter.ref = f"A4:{L(len(df.columns))}{len(df) + 4}"
    return ws


def ref(df, sheet, col):
    j = L(list(df.columns).index(col) + 1)
    return f"{sheet}!${j}$5:${j}${len(df) + 4}"


def main():
    T, A, P, K, W = this_study(), arp(), pedneault(), kalt(), watari()
    wb = Workbook()
    wb.remove(wb.active)
    ws = wb.create_sheet("Studies")
    header(ws, 1, ["Study", "Reference", "DOI", "Source of the values", "Metals", "Scope", "Scenarios", "Remarks"])
    for i, r in enumerate(STUDIES, 2):
        put(ws, i, r)
        for c in ws[i]:
            c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.cell(i, 3).hyperlink = r[2]
    for j, w in enumerate((22, 48, 30, 42, 20, 34, 44, 44), 1):
        ws.column_dimensions[L(j)].width = w
    ws.freeze_panes = "B2"

    data_sheet(wb, "This_study", "Metal demand of this study (kt per year)", T,
               "Source: SI_lci_demand_data_metals.xlsx. The demand of the rest of the economy is the same in STEPS and NZE.")
    data_sheet(wb, "Arp_2026", "Arp et al. 2026: demand by sector, world (kt per year)", A, "Sum of the 26 regions of the file supp2; Mt converted to kt.")
    data_sheet(wb, "Pedneault_2022", "Pedneault et al. 2022: aluminium entering the stocks in use, world (kt per year)", P,
               "SI3, sheet data_from_figure_4; Mt converted to kt.")
    data_sheet(wb, "Kalt_2022", "Kalt et al. 2022: annual inflows of the electricity sector, world (kt per year)", K,
               "Sum of the 5 regions, default material intensity of solar and wind; tons converted to kt.")
    ww = data_sheet(wb, "Watari_2020", "Watari et al. 2020: values of the reviewed studies, world (kt per year)", W,
               "Two values for one study are the bounds of its scenarios.")

    def tcol(y): return ref(T, "This_study", y)
    TM, TC, TY, TS = (ref(T, "This_study", c) for c in ("Metal", "Component", "System", "Scenario"))

    def ours(m, scen, proj, system, y):
        parts = []
        if system in (None, POWER):
            parts.append(f'SUMIFS({tcol(y)},{TM},"{m}",{TS},"{scen}",{TY},"{POWER}")')
        if system in (None, OTHER):
            parts.append(f'SUMIFS({tcol(y)},{TM},"{m}",{TS},"{scen}",{TY},"{OTHER}")')
            parts.append(f'SUMIFS({tcol(y)},{TM},"{m}",{TC},"Rest of the economy ({proj})")')
        return "+".join(parts)

    def arp_f(m, scen, system, y):
        def one(yy):
            s = f'SUMIFS({ref(A, "Arp_2026", yy)},{ref(A, "Arp_2026", "Metal")},"{m}",{ref(A, "Arp_2026", "Scenario")},"{scen}"'
            return s + (f',{ref(A, "Arp_2026", "System")},"{system}")' if system else ")")
        return f"0.4*{one(2020)}+0.6*{one(2025)}" if y == 2023 else one(y)

    def ped_f(scen, system, y):
        def one(yy):
            return (f'SUMIFS({ref(P, "Pedneault_2022", yy)},{ref(P, "Pedneault_2022", "Scenario")},"{scen}",'
                    f'{ref(P, "Pedneault_2022", "System")},"{system or "Total"}")')
        return f"0.7*{one(2020)}+0.3*{one(2030)}" if y == 2023 else one(y) if y in (2030, 2040, 2050) else None

    def comparison(name, title, note, system):
        ws = wb.create_sheet(name)
        ws.sheet_properties.tabColor = FORMULA_HEAD
        ws["A1"], ws["A2"] = title, note
        ws["A1"].font, ws["A2"].font = Font(name=FONT, size=10, bold=True), Font(name=FONT, size=10, italic=True)
        header(ws, 4, ["Metal", "Study", "Scenario"] + YEARS + ["2050 / 2030"], FORMULA_HEAD)
        r = 5
        for m in METALS:
            pos = {}
            rows = []
            if system == POWER:
                rows += [("This study", s, lambda y, s=s: ours(m, s, None, system, y)) for s in ("STEPS", "NZE")]
            else:
                rows += [("This study", f"{s}, {p}", lambda y, s=s, p=p: ours(m, s, p, system, y))
                         for s in ("STEPS", "NZE") for p in ("GDP", "population")]
            rows += [("Arp et al. 2026", s, lambda y, s=s: arp_f(m, s, system, y)) for s in ("BL", "CP", "RE-bo", "RE-total")]
            if m == "Aluminium":
                rows += [("Pedneault et al. 2022", s, lambda y, s=s: ped_f(s, system, y))
                         for s in (["SSP2"] if system else ["SSP1", "SSP2", "SSP3", "SSP4", "SSP5"])]
            for study, scen, f in rows:
                vals = [f(y) for y in YEARS]
                put(ws, r, [m, study, scen] + ["=" + v if v else None for v in vals] + [f"=I{r}/E{r}"])
                ws.cell(r, 10).number_format = "0.00"
                pos[study, scen] = r
                r += 1
            g = "" if system == POWER else ", GDP"
            pairs = [(("This study", "STEPS" + g), ("Arp et al. 2026", "BL")), (("This study", "NZE" + g), ("Arp et al. 2026", "CP"))]
            if g:
                pairs += [(("This study", "STEPS, population"), ("Arp et al. 2026", "BL")), (("This study", "NZE, population"), ("Arp et al. 2026", "CP"))]
            if m == "Aluminium":
                pairs.append((("This study", "STEPS" + g), ("Pedneault et al. 2022", "SSP2")))
            for a, b in pairs:
                put(ws, r, [m, "Ratio", f"{a[1]} / {b[0].split()[0]} {b[1]}"] + [
                    f"={c}{pos[a]}/{c}{pos[b]}" if ws[f"{c}{pos[b]}"].value else None for c in "DEFGHI"], "0.00", bold=True)
                r += 1
            r += 1
        for c, w in zip("ABC", (14, 22, 34)):
            ws.column_dimensions[c].width = w
        for c in "DEFGHIJ":
            ws.column_dimensions[c].width = 13
        ws.freeze_panes = "D5"

    interp = "2023: linear interpolation between 2020 and 2025 (Arp et al.) or 2020 and 2030 (Pedneault et al.)."
    comparison("Comparison_total", "Total demand, energy transition and rest of the economy (kt per year)",
               "GDP and population: projection of the rest of the economy. " + interp, None)
    comparison("Comparison_electricity", "Electricity system: generation, storage and networks (kt per year)",
               "Arp et al.: sectors elc_gen (fossil plants included), storage and grid. Pedneault et al.: electricity generation and distribution. " + interp, POWER)
    comparison("Comparison_other_uses", "All uses except the electricity system (kt per year)",
               "This study: rest of the economy, electric vehicles and hydrogen technologies. Arp et al.: buildings, vehicles and rest_of. " + interp, OTHER)

    # Kalt et al.: averages over periods, electricity system without storage
    ws = wb.create_sheet("Comparison_periods")
    ws.sheet_properties.tabColor = FORMULA_HEAD
    ws["A1"] = "Electricity system without storage: average demand over three periods (kt per year)"
    ws["A2"] = ("Average of every year, interpolated linearly for this study and Arp et al. Kalt et al.: power plants, transformers and grids. "
                "The annual flows of Kalt et al. change stepwise between decades, so averages are compared.")
    ws["A1"].font, ws["A2"].font = Font(name=FONT, size=10, bold=True), Font(name=FONT, size=10, italic=True)
    header(ws, 4, ["Metal", "Study", "Scenario", "Estimate", "2023-2030", "2031-2040", "2041-2050"], FORMULA_HEAD)
    r = 5
    for m in METALS:
        for scen in ("STEPS", "NZE"):
            v = {y: "(" + "+".join(f'SUMIFS({tcol(y)},{TM},"{m}",{TS},"{scen}",{TC},"{c}")' for c in ("Electricity generation", "Electricity networks")) + ")" for y in YEARS}
            put(ws, r, [m, "This study", scen, "central", f"=({v[2023]}+{v[2030]})/2", f"=(2*{v[2030]}+5*{v[2035]}+3*{v[2040]})/10", f"=(2*{v[2040]}+5*{v[2045]}+3*{v[2050]})/10"])
            r += 1
        for scen in ("BL", "CP"):
            v = {y: "(" + "+".join(f'SUMIFS({ref(A, "Arp_2026", y)},{ref(A, "Arp_2026", "Metal")},"{m}",{ref(A, "Arp_2026", "Scenario")},"{scen}",{ref(A, "Arp_2026", "Sector")},"{c}")' for c in ("elc_gen", "grid")) + ")" for y in [2020, 2025] + YEARS[1:]}
            put(ws, r, [m, "Arp et al. 2026", scen, "central", f"=(0.6*{v[2020]}+4.4*{v[2025]}+3*{v[2030]})/8", f"=(2*{v[2030]}+5*{v[2035]}+3*{v[2040]})/10", f"=(2*{v[2040]}+5*{v[2045]}+3*{v[2050]})/10"])
            r += 1
        for scen in ("High Coal", "Gas & Nuclear", "CCS & Renewables", "Fossil Phase-out", "Sustainability+"):
            for e in ("low", "medium", "high"):
                k = K[(K.Metal == m) & (K.Scenario == scen) & (K.Estimate == e)]
                a, b = k.index[0] + 5, k.index[-1] + 5
                assert len(k) == b - a + 1 == 4
                cols = {y: L(list(K.columns).index(y) + 1) for y in (2023, 2030, 2031, 2040, 2041, 2050)}
                put(ws, r, [m, "Kalt et al. 2022", scen, e] + [f"=SUM(Kalt_2022!{cols[p]}{a}:{cols[q]}{b})/{q - p + 1}" for p, q in ((2023, 2030), (2031, 2040), (2041, 2050))])
                r += 1
        r += 1
    for c, w in zip("ABCDEFG", (14, 20, 20, 11, 14, 14, 14)):
        ws.column_dimensions[c].width = w
    ws.freeze_panes = "E5"

    # Watari et al.
    ws = wb.create_sheet("Comparison_metals")
    ws.sheet_properties.tabColor = FORMULA_HEAD
    ws["A1"] = "Comparison with the ranges of Watari et al. 2020 (kt per year)"
    ws["A2"] = ("All end-uses: total demand of this study, lowest and highest of the four cases (STEPS or NZE, GDP or population). Low-carbon technologies: "
                "energy transition of this study, STEPS and NZE. Platinum and germanium are not compared (no equivalent in this study).")
    ws["A1"].font, ws["A2"].font = Font(name=FONT, size=10, bold=True), Font(name=FONT, size=10, italic=True)
    header(ws, 4, ["Metal", "Scope", "Year", "Studies", "Values", "Literature: minimum", "Literature: median", "Literature: maximum",
                   "This study: lowest", "This study: highest", "Position of this study"], FORMULA_HEAD)
    r, pair = 5, {}
    et_metals = set(T.loc[T.Scenario != "All", "Metal"])
    for (m, scope), g in W.groupby(["Metal", "Scope"], sort=False):
        if m in ("Platinum", "Germanium"):
            continue
        if scope.startswith("Low") and m not in et_metals:
            print("not in the transition of this study:", m)
            continue
        for y, c in ((2030, "F"), (2050, "G")):
            sub = g[g[y].notna()]
            if sub.empty:
                continue
            rng = f"Watari_2020!{c}{g.index[0] + 5}:{c}{g.index[-1] + 5}"
            et = [f'SUMIFS({tcol(y)},{TM},A{r},{TS},"{s}")' for s in ("STEPS", "NZE")]
            roe = [f'SUMIFS({tcol(y)},{TM},A{r},{TC},"Rest of the economy ({p})")' for p in ("GDP", "population")]
            if scope.startswith("Low"):
                lo, hi = f"=MIN({et[0]},{et[1]})", f"=MAX({et[0]},{et[1]})"
            else:
                lo, hi = (f"={f}({et[0]},{et[1]})+{f}({roe[0]},{roe[1]})" for f in ("MIN", "MAX"))
            put(ws, r, [m, scope, y, sub["Reference no. in Watari et al."].nunique(), f"=COUNT({rng})", f"=MIN({rng})", f"=MEDIAN({rng})", f"=MAX({rng})", lo, hi,
                        f'=IF(J{r}<F{r},"below",IF(I{r}>H{r},"above",IF(AND(I{r}>=F{r},J{r}<=H{r}),"within","overlap")))'], "#,##0.00")
            for k in (3, 4, 5):
                ws.cell(r, k).number_format = "0"
            r += 1
    for j, w in enumerate((14, 26, 8, 9, 9, 13, 13, 13, 13, 13, 16), 1):
        ws.column_dimensions[L(j)].width = w
    ws.freeze_panes = "D5"
    ws.auto_filter.ref = f"A4:K{r - 1}"

    write_readme(wb, "SI_literature_comparison.xlsx", [
        ("Studies", "Compared articles: references, source of the values, scope, scenarios", "Description"),
        ("This_study", "Metal demand of this study by component and scenario", "Data"),
        ("Arp_2026", "Steel, aluminium and copper demand by sector and scenario", "Data"),
        ("Pedneault_2022", "Aluminium demand by scenario, and by sector for SSP2", "Data"),
        ("Kalt_2022", "Steel, aluminium and copper demand of the electricity sector, every year from 2021 to 2050", "Data"),
        ("Watari_2020", "Values of the studies reviewed for 22 metals, in 2030 and 2050", "Data"),
        ("Comparison_total", "Total demand: this study, Arp et al., Pedneault et al.", "Comparison"),
        ("Comparison_electricity", "Demand of the electricity system: this study, Arp et al., Pedneault et al.", "Comparison"),
        ("Comparison_other_uses", "Demand of all other uses: this study, Arp et al., Pedneault et al.", "Comparison"),
        ("Comparison_periods", "Demand of the electricity system without storage, averages over periods: this study, Arp et al., Kalt et al.", "Comparison"),
        ("Comparison_metals", "Demand of 20 other metals: this study and the ranges of Watari et al.", "Comparison"),
    ], [
        "The figures and the discussion are in SI_literature_comparison.html.",
        "All demands are in kt per year. The Comparison sheets are formulas reading the data sheets.",
        "Only values published in the supplementary files of the compared articles are used. Values read on graphs, quoted from another article, or that need additional assumptions are not included.",
        "Scenarios are compared by level of climate ambition: STEPS with BL (Arp et al.) and SSP2 (Pedneault et al.); NZE with CP (Arp et al.). These correspondences are approximate.",
        "The definitions of demand differ. This study: refined production of 2023, secondary production included, for the base year. Arp et al.: total calibrated on apparent consumption. Pedneault et al. and Kalt et al.: metal entering the stocks in use. The levels are therefore not strictly comparable; growth over time is more robust.",
    ], "Type")
    wb.save(OUT)
    print(OUT, "written")


if __name__ == "__main__":
    main()
