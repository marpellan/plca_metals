"""Build the page of the comparison with the literature: data/SI/SI_literature_comparison.html

Reads the values of data/SI/SI_literature_comparison.xlsx (recalculated in Excel after build_si_literature.py).
The page is self-contained: static SVG figures, tables, and a small script for the tooltips.
"""
import html
import math

import pandas as pd

from build_si_literature import METALS, STUDIES
from si_common import AFFILIATIONS, AUTHORS, FILES, TITLE

SRC, OUT = "data/SI/SI_literature_comparison.xlsx", "data/SI/SI_literature_comparison.html"
X = pd.read_excel(SRC, sheet_name=None, header=3)
TOT, ELE, OTH, PER, MET = (X[f"Comparison_{k}"].dropna(subset=["Metal"]) for k in ("total", "electricity", "other_uses", "periods", "metals"))
YEARS = [2023, 2030, 2035, 2040, 2045, 2050]
assert all(TOT[TOT.Study == "This study"][YEARS].notna().all()), "recalculate the workbook in Excel first"
esc = html.escape
NAME = {"Iron & steel": "Steel", "Aluminium": "Aluminium", "Copper": "Copper"}


def val(df, m, study, scen, y):
    r = df[(df.Metal == m) & (df.Study == study) & (df.Scenario == scen)]
    assert len(r) == 1, (m, study, scen)
    return float(r.iloc[0][y])


def num(v):
    """Three significant figures, thousands separators."""
    if v is None or pd.isna(v):
        return "–"
    if v == 0:
        return "0"
    d = 2 - math.floor(math.log10(abs(v)))
    return f"{round(v, d):,.{max(d, 0)}f}"


def nice(vmax):
    step = 10 ** math.floor(math.log10(vmax))
    step = next(s * step for s in (0.2, 0.5, 1, 2) if vmax / (s * step) <= 5)
    return step, math.ceil(vmax / step) * step


def tip(title, rows):
    return esc("\n".join([title] + [f"{num(v)}|{n}|{c}" for n, v, c in rows]), quote=True)


def line_panel(title, series, boxes=(), unit=1000):
    """series: [(name, end label, class, dashed, {year: kt})]; boxes: [(name, class, y0, y1, low, high)] in kt."""
    W, H, l, r, t, b = 360, 262, 44, 88, 30, 26
    x = lambda y: l + (y - 2023) / 27 * (W - l - r)
    vmax = max([v for s in series for v in s[4].values()] + [q[5] for q in boxes]) / unit
    step, top = nice(vmax)
    yy = lambda v: H - b - v / unit / top * (H - t - b)
    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{esc(title)}"><text class="pt" x="0" y="13">{esc(title)}</text>']
    k = 0
    while k * step <= top * 1.0001:
        v = k * step
        o.append(f'<line class="{"ax" if k == 0 else "gr"}" x1="{l}" x2="{W - r}" y1="{yy(v * unit):.1f}" y2="{yy(v * unit):.1f}"/>'
                 f'<text class="tk" x="{l - 6}" y="{yy(v * unit) + 4:.1f}" text-anchor="end">{v:,.10g}</text>')
        k += 1
    for y in (2023, 2030, 2040, 2050):
        o.append(f'<text class="tk" x="{x(y):.1f}" y="{H - 8}" text-anchor="middle">{y}</text>')
    for n, c, a, z, lo, hi in boxes:
        o.append(f'<rect class="f-{c}" x="{x(a) + 1:.1f}" width="{x(z) - x(a) - 2:.1f}" y="{yy(hi):.1f}" height="{max(yy(lo) - yy(hi), 2):.1f}" rx="2"/>')
    for n, e, c, dash, d in series:
        pts = " ".join(f"{x(y):.1f},{yy(v):.1f}" for y, v in d.items())
        o.append(f'<polyline class="l-{c}{" dash" if dash else ""}" points="{pts}"/>')
        o += [f'<circle class="m-{c}" cx="{x(y):.1f}" cy="{yy(v):.1f}" r="4"/>' for y, v in d.items() if y in (2023, 2050)]
    ends = sorted(([yy(list(s[4].values())[-1]), s[1]] for s in series), key=lambda q: q[0])
    for i in range(1, len(ends)):
        ends[i][0] = max(ends[i][0], ends[i - 1][0] + 12)
    shift = max(0, ends[-1][0] - (H - b))
    o += [f'<text class="lb" x="{W - r + 8}" y="{p - shift + 4:.1f}">{esc(n)}</text>' for p, n in ends]
    edges = [x(YEARS[0]) - 8] + [(x(a) + x(z)) / 2 for a, z in zip(YEARS, YEARS[1:])] + [x(2050) + 8]
    for i, y in enumerate(YEARS):
        rows = [(n, d.get(y), c) for n, _, c, _, d in series if y in d]
        rows += [(f"{n}, {a}–{z}: {w}", v, c) for n, c, a, z, lo, hi in boxes if a <= y <= z and (y != a or a == 2023) for w, v in (("lowest", lo), ("highest", hi))]
        o.append(f'<g class="hit" tabindex="0" data-tip="{tip(f"{title}, {y} (kt per year)", rows)}"><line class="cross" x1="{x(y):.1f}" x2="{x(y):.1f}" y1="{t}" y2="{H - b}"/>'
                 f'<rect x="{edges[i]:.1f}" y="{t}" width="{edges[i + 1] - edges[i]:.1f}" height="{H - t - b}"/></g>')
    return "".join(o) + "</svg>"


def row_of(df, m, study, scen):
    return {y: val(df, m, study, scen, y) for y in YEARS if not pd.isna(val(df, m, study, scen, y))}


def panels(df, projections):
    out = []
    for s, lit, ped in (("STEPS", "BL", True), ("NZE", "CP", False)):
        for m in METALS:
            if projections:
                se = [(f"This study, {s}, GDP", "This study, GDP", "a", False, row_of(df, m, "This study", f"{s}, GDP")),
                      (f"This study, {s}, population", "This study, pop.", "a", True, row_of(df, m, "This study", f"{s}, population"))]
            else:
                se = [(f"This study, {s}", "This study", "a", False, row_of(df, m, "This study", s))]
            se.append((f"Arp et al., {lit}", "Arp et al.", "b", False, row_of(df, m, "Arp et al. 2026", lit)))
            if ped and m == "Aluminium":
                se.append(("Pedneault et al., SSP2", "Pedneault et al.", "c", False, row_of(df, m, "Pedneault et al. 2022", "SSP2")))
            boxes = []
            if not projections:
                k = PER[(PER.Metal == m) & (PER.Study == "Kalt et al. 2022") & (PER.Estimate == "medium")
                        & PER.Scenario.isin(["High Coal", "Gas & Nuclear", "CCS & Renewables"] if s == "STEPS" else ["Fossil Phase-out", "Sustainability+"])]
                for a, z, c in ((2023, 2030, "2023-2030"), (2030, 2040, "2031-2040"), (2040, 2050, "2041-2050")):
                    boxes.append(("Kalt et al.", "d", a, z, k[c].min(), k[c].max()))
            out.append(line_panel(f"{NAME[m]} – {s}", se, boxes))
    return '<div class="grid">' + "".join(out) + "</div>"


W_ = X["Watari_2020"]


def dot_panel(scope, year, lo, hi, order):
    d = MET[(MET.Scope == scope) & (MET.Year == year)].set_index("Metal")
    W, l, r, t, h = 540, 88, 30, 30, 21
    H = t + h * len(order) + 26
    x = lambda v: l + (math.log10(v) - lo) / (hi - lo) * (W - l - r)
    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{scope}, {year}"><text class="pt" x="0" y="13">{scope}, {year}</text>']
    for k in range(lo, hi + 1):
        o.append(f'<line class="gr" x1="{x(10 ** k):.1f}" x2="{x(10 ** k):.1f}" y1="{t - 6}" y2="{H - 22}"/>')
        if k % 2 == 0:
            o.append(f'<text class="tk" x="{x(10 ** k):.1f}" y="{H - 7}" text-anchor="middle">{10 ** k if k >= 0 else 10.0 ** k:,}</text>')
    for i, m in enumerate(order):
        y = t + h * i + h / 2
        o.append(f'<text class="lb" x="{l - 8}" y="{y + 4:.1f}" text-anchor="end">{m}</text>')
        if m not in d.index:
            o.append(f'<text class="tk" x="{l + 4}" y="{y + 4:.1f}">no value</text>')
            continue
        q = d.loc[m]
        vals = W_[(W_.Metal == m) & (W_.Scope == scope)][year].dropna()
        a, b = q["This study: lowest"], q["This study: highest"]
        assert 10 ** lo <= min(vals.min(), a) and max(vals.max(), b) <= 10 ** hi, (m, scope, year)
        o.append(f'<line class="rg" x1="{x(vals.min()):.1f}" x2="{x(vals.max()):.1f}" y1="{y}" y2="{y}"/>')
        o.append(f'<rect class="ts" x="{x(a) - 4:.1f}" width="{x(b) - x(a) + 8:.1f}" y="{y - 4}" height="8" rx="4"/>')
        o += [f'<circle class="ld" cx="{x(v):.1f}" cy="{y}" r="3.5"/>' for v in vals]
        rows = [("This study, lowest", a, "a"), ("This study, highest", b, "a"), ("Literature, minimum", vals.min(), "d"),
                ("Literature, median", vals.median(), "d"), ("Literature, maximum", vals.max(), "d")]
        o.append(f'<g class="hit" tabindex="0" data-tip="{tip(f"{m}, {year} (kt per year; {len(vals)} values)", rows)}"><rect x="0" y="{y - h / 2:.1f}" width="{W}" height="{h}"/></g>')
    return "".join(o) + "</svg>"


def table(df, cols, heads=None, fmt=num):
    h = "".join(f'<th{"" if df[c].dtype == object else " class=n"}>{esc(str(t))}</th>' for c, t in zip(cols, heads or cols))
    body = ""
    for _, r in df.iterrows():
        ratio = r.get("Study") == "Ratio"
        body += f'<tr{" class=ratio" if ratio else ""}>' + "".join(
            f"<td>{esc(str(r[c]))}</td>" if isinstance(r[c], str) else
            f'<td class="n">{"–" if pd.isna(r[c]) else f"{r[c]:.2f}" if ratio or c == "2050 / 2030" else str(int(r[c])) if c in ("Year", "Values", "Studies") else fmt(r[c])}</td>'
            for c in cols) + "</tr>"
    return f'<div class="tw"><table><thead><tr>{h}</tr></thead><tbody>{body}</tbody></table></div>'


def legend(*items):
    return '<p class="lg">' + "".join(f'<span><i class="k-{c}"></i>{esc(n)}</span>' for c, n in items) + "</p>"


def ratio(df, m, a, b, y):
    return val(df, m, "This study", a, y) / val(df, m, *b, y)


ARP, PED = "Arp et al. 2026", "Pedneault et al. 2022"
def gap(m, component, sector):
    """Share (%) of the 2050 gap between NZE and CP explained by one component of the electricity system."""
    t, a = X["This_study"], X["Arp_2026"]
    ours = t[(t.Metal == m) & (t.Scenario == "NZE") & (t.Component == component)][2050].sum()
    arp = a[(a.Metal == m) & (a.Scenario == "CP") & (a.Sector == sector)][2050].sum()
    return round(100 * (arp - ours) / (val(ELE, m, ARP, "CP", 2050) - val(ELE, m, "This study", "NZE", 2050)))


rng = lambda df, a, b, y, ms=METALS: "{:.2f}–{:.2f}".format(*(f(ratio(df, m, a, b, y) for m in ms) for f in (min, max)))
gr = lambda df, m, st, sc: val(df, m, st, sc, 2050) / val(df, m, st, sc, 2030)
per = lambda m, st, sc, p: float(PER[(PER.Metal == m) & (PER.Study == st) & (PER.Scenario == sc) & PER.Estimate.isin(["central", "medium"])][p].iloc[0])
counts = MET.groupby(["Scope", "Position of this study"]).size()
n_scope = MET.groupby("Scope").size()
ok = {s: int(counts[s].get("within", 0) + counts[s].get("overlap", 0)) for s in n_scope.index}
out_list = {(s, p): ", ".join(f"{m.lower()} ({', '.join(str(y) for y in g.Year)})" for m, g in
            MET[(MET.Scope == s) & (MET["Position of this study"] == p)].groupby("Metal")) for s in n_scope.index for p in ("above", "below")}
A, L = "All end-uses", "Low-carbon technologies"
for m in METALS:  # statements of the text
    assert ratio(ELE, m, "STEPS", (ARP, "BL"), 2050) < 0.5 and ratio(ELE, m, "NZE", (ARP, "CP"), 2050) < 0.5
    assert per(m, "This study", "NZE", "2041-2050") < per(m, "Kalt et al. 2022", "Fossil Phase-out", "2041-2050")
    assert ratio(OTH, m, "STEPS, population", (ARP, "BL"), 2050) < ratio(OTH, m, "STEPS, GDP", (ARP, "BL"), 2050)
    assert val(ELE, m, "This study", "STEPS", 2050) < val(ELE, m, "This study", "NZE", 2050)

sup = lambda s: f"<sup>{esc(s)}</sup>"
studies = pd.DataFrame([(s[0], s[4], s[5], s[6], s[7]) for s in STUDIES], columns=["Study", "Metals", "Scope", "Scenarios", "Remarks"])
short = lambda d: d[~d.Scenario.isin(["RE-bo", "RE-total"])]
colsY = ["Metal", "Study", "Scenario"] + YEARS + ["2050 / 2030"]
el_note = "This study: electricity generation, storage and networks. Arp et al.: sectors elc_gen, storage and grid only."
both = ("a", "This study"), ("b", "Arp et al. 2026"), ("c", "Pedneault et al. 2022 (SSP2)")
order = sorted(MET.Metal.unique())

CSS = """
:root{--bg:#fff;--ink:#191919;--ink2:#666;--grid:#e7e7e7;--ax:#c2c2c2;--a:#257de0;--b:#f47230;--c:#00b894;--d:#9a9a9a;--box:#d9d9d9;--rule:#d5d5d5;color-scheme:light}
@media (prefers-color-scheme:dark){:root{--bg:#191919;--ink:#efefef;--ink2:#9c9c9c;--grid:#303030;--ax:#474747;--a:#338ced;--b:#e76624;--c:#00a888;--d:#8a8a8a;--box:#444;--rule:#444;color-scheme:dark}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Arial,Helvetica,sans-serif}
main{max-width:1160px;margin:0 auto;padding:40px 24px 80px}main>p,main>ul,main>ol,header{max-width:820px}
h1{font-size:26px;line-height:1.25;margin:6px 0 16px;text-wrap:balance}h2{font-size:20px;margin:44px 0 10px}
.si{color:var(--ink2);margin:0}.au{margin:0 0 10px}.af{font-size:13px;color:var(--ink2);margin:0;line-height:1.5}sup{font-size:.7em;line-height:0}
figure{margin:24px 0 8px}figcaption,.cap{font-size:14px;line-height:1.45;margin:10px 0 0;max-width:820px}.cap{margin:26px 0 8px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,320px),1fr));gap:22px 18px}.two{grid-template-columns:repeat(auto-fit,minmax(min(100%,440px),1fr))}
svg{width:100%;height:auto;display:block;font-family:Arial,Helvetica,sans-serif}
.pt{font-size:13px;font-weight:700;fill:var(--ink)}.tk{font-size:11px;fill:var(--ink2);font-variant-numeric:tabular-nums}.lb{font-size:11px;fill:var(--ink)}
.gr{stroke:var(--grid)}.ax{stroke:var(--ax)}polyline{fill:none;stroke-width:2;stroke-linejoin:round}.dash{stroke-dasharray:5 4}
.l-a{stroke:var(--a)}.l-b{stroke:var(--b)}.l-c{stroke:var(--c)}circle{stroke:var(--bg);stroke-width:2}.m-a{fill:var(--a)}.m-b{fill:var(--b)}.m-c{fill:var(--c)}.f-d{fill:var(--box)}
.rg{stroke:var(--ax);stroke-width:2}.ld{fill:var(--d);stroke-width:1}.ts{fill:var(--a);stroke:var(--bg);stroke-width:1.5}
.hit{outline:none}.hit rect{fill:transparent}.cross{stroke:var(--ink2);visibility:hidden}.hit:hover .cross,.hit:focus .cross{visibility:visible}
.lg{display:flex;flex-wrap:wrap;gap:4px 20px;font-size:13px;margin:0 0 14px;max-width:none}.lg i{display:inline-block;width:20px;height:0;border-top:3px solid;margin-right:7px;vertical-align:middle}
.lg .k-a{border-color:var(--a)}.lg .k-ad{border-color:var(--a);border-top-style:dashed}.lg .k-b{border-color:var(--b)}.lg .k-c{border-color:var(--c)}.lg .k-d{border:0;height:11px;background:var(--box)}.lg .k-e{border:0;width:9px;height:9px;border-radius:50%;background:var(--d)}.lg .k-f{border:0;height:8px;border-radius:4px;background:var(--a)}
.tw{overflow-x:auto}table{border-collapse:collapse;font-size:13px;line-height:1.35;width:100%;border-top:1.5px solid var(--ink);border-bottom:1.5px solid var(--ink)}
th,td{text-align:left;padding:5px 10px 5px 0;vertical-align:top}th{border-bottom:1px solid var(--ink)}.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}td{border-bottom:1px solid var(--grid)}.ratio td{font-weight:700}
a{color:var(--a)}#tip{position:fixed;pointer-events:none;background:var(--bg);color:var(--ink);border:1px solid var(--rule);border-radius:6px;padding:8px 10px;font-size:12px;line-height:1.5;box-shadow:0 2px 10px rgba(0,0,0,.15);max-width:330px;display:none}
#tip b{font-variant-numeric:tabular-nums;margin-right:6px}#tip i{display:inline-block;width:12px;border-top:3px solid var(--d);margin-right:6px;vertical-align:middle}#tip span{color:var(--ink2)}
@media print{main{max-width:none;padding:0}figure,tr{break-inside:avoid}h2{break-after:avoid}.tw{overflow:visible}body{font-size:11pt}.grid{grid-template-columns:repeat(3,1fr)}.two{grid-template-columns:1fr 1fr}}
"""
JS = """
const t=document.getElementById('tip');
function show(g,x,y){const L=g.dataset.tip.split('\\n');t.textContent='';const h=document.createElement('div');h.textContent=L[0];h.style.fontWeight=700;t.append(h);
for(const r of L.slice(1)){const[v,n,c]=r.split('|'),d=document.createElement('div'),i=document.createElement('i'),b=document.createElement('b'),s=document.createElement('span');
i.style.borderColor=`var(--${c})`;b.textContent=v;s.textContent=n;d.append(i,b,s);t.append(d)}
t.style.display='block';const q=t.getBoundingClientRect();t.style.left=Math.max(4,Math.min(x+14,innerWidth-q.width-6))+'px';t.style.top=Math.max(4,Math.min(y+14,innerHeight-q.height-6))+'px'}
document.querySelectorAll('.hit').forEach(g=>{g.addEventListener('pointermove',e=>show(g,e.clientX,e.clientY));g.addEventListener('pointerleave',()=>t.style.display='none');
g.addEventListener('focus',()=>{const q=g.getBoundingClientRect();show(g,q.right,q.top)});g.addEventListener('blur',()=>t.style.display='none')});
"""

body = f"""<header><p class="si">Supplementary Information – Comparison of the metal demand projections with the literature</p>
<h1>{esc(TITLE)}</h1>
<p class="au">{", ".join(esc(n) + sup(s) for n, s in AUTHORS)}</p>
{"".join(f'<p class="af">{sup(k)} {esc(v)}</p>' for k, v in AFFILIATIONS)}<p class="af">* Corresponding author</p></header>

<h2>1. Purpose and method</h2>
<p>This document compares the metal demand projected in this study with four published studies. The demand of this study is the sum of the demand of the energy transition (IEA scenarios STEPS and NZE) and of the rest of the economy, projected with GDP (central case) or population (sensitivity analysis) under SSP2.</p>
<p>Only values published in the supplementary files of the compared articles are used. Values read on graphs, quoted from another article, or that need additional assumptions are not included. All the data and the calculations are in SI_literature_comparison.xlsx.</p>
<p>Scenarios are compared by level of climate ambition: STEPS with the baseline (BL) of Arp et al. and with SSP2 of Pedneault et al.; NZE with the 1.5 °C climate policy scenario (CP) of Arp et al. These correspondences are approximate, because the underlying energy scenarios differ.</p>
<p class="cap"><b>Table 1.</b> Compared studies. Full references are at the end of the document.</p>
{table(studies, list(studies.columns))}

<h2>2. Total demand</h2>
<p>In 2030, the total demand of this study with the GDP projection is {rng(TOT, "STEPS, GDP", (ARP, "BL"), 2030)} times that of Arp et al. for the three metals in STEPS, and {rng(TOT, "NZE, GDP", (ARP, "CP"), 2030)} times in NZE. In 2050, aluminium remains close ({ratio(TOT, "Aluminium", "STEPS, GDP", (ARP, "BL"), 2050):.2f} and {ratio(TOT, "Aluminium", "NZE, GDP", (ARP, "CP"), 2050):.2f}), steel is higher in this study ({ratio(TOT, "Iron & steel", "STEPS, GDP", (ARP, "BL"), 2050):.2f} and {ratio(TOT, "Iron & steel", "NZE, GDP", (ARP, "CP"), 2050):.2f}) and copper is lower ({ratio(TOT, "Copper", "STEPS, GDP", (ARP, "BL"), 2050):.2f} and {ratio(TOT, "Copper", "NZE, GDP", (ARP, "CP"), 2050):.2f}).</p>
<p>Most of the gap for copper already exists in the base year: {num(val(TOT, "Copper", "This study", "STEPS, GDP", 2023) / 1000)} Mt of refined copper in this study, against {num(val(TOT, "Copper", ARP, "BL", 2023) / 1000)} Mt in Arp et al. Their projection starts above their own historical data: 36.1 Mt projected for 2020 (sum of the sectors in supp2), against 25.1 Mt of apparent consumption in their historical dataset (supp1). With the population projection, the steel demand of 2050 is {ratio(TOT, "Iron & steel", "STEPS, population", (ARP, "BL"), 2050):.2f} (STEPS) and {ratio(TOT, "Iron & steel", "NZE, population", (ARP, "CP"), 2050):.2f} (NZE) times that of Arp et al., closer than with the GDP projection. For aluminium and copper, the GDP projection is the closest.</p>
<p>Pedneault et al. project a lower aluminium demand, from {num(val(TOT, "Aluminium", PED, "SSP3", 2050) / 1000)} Mt (SSP3) to {num(val(TOT, "Aluminium", PED, "SSP5", 2050) / 1000)} Mt (SSP5) in 2050. The population projection of this study ({num(val(TOT, "Aluminium", "This study", "STEPS, population", 2050) / 1000)} Mt in STEPS) is slightly above their highest scenario.</p>
<figure>{legend(("a", "This study, GDP projection"), ("ad", "This study, population projection"), ("b", "Arp et al. 2026 (BL with STEPS, CP with NZE)"), ("c", "Pedneault et al. 2022 (SSP2)"))}
{panels(TOT, True)}<figcaption><b>Figure 1.</b> Total demand of steel, aluminium and copper (Mt per year), energy transition and rest of the economy.</figcaption></figure>
<p class="cap"><b>Table 2.</b> Total demand (kt per year) and ratio between this study and the literature.</p>
{table(short(TOT), colsY)}

<h2>3. Electricity system</h2>
<p>The demand of electricity generation, storage and networks is of the same order as in Arp et al. in 2030: {rng(ELE, "STEPS", (ARP, "BL"), 2030)} times their value in STEPS and {rng(ELE, "NZE", (ARP, "CP"), 2030)} times in NZE. The trends then differ. In this study, the demand grows little or decreases after 2035, whereas it keeps growing until at least 2045 in Arp et al. In 2050, the demand of this study is {rng(ELE, "STEPS", (ARP, "BL"), 2050)} times that of Arp et al. in STEPS and {rng(ELE, "NZE", (ARP, "CP"), 2050)} times in NZE.</p>
<p>Kalt et al. confirm this difference for the most ambitious scenarios. In 2041–2050, the average demand in NZE is {num(per("Iron & steel", "This study", "NZE", "2041-2050") / 1000)} Mt per year for steel, {num(per("Aluminium", "This study", "NZE", "2041-2050") / 1000)} Mt for aluminium and {num(per("Copper", "This study", "NZE", "2041-2050") / 1000)} Mt for copper, against {num(per("Iron & steel", "Kalt et al. 2022", "Fossil Phase-out", "2041-2050") / 1000)}, {num(per("Aluminium", "Kalt et al. 2022", "Fossil Phase-out", "2041-2050") / 1000)} and {num(per("Copper", "Kalt et al. 2022", "Fossil Phase-out", "2041-2050") / 1000)} Mt in their Fossil Phase-out scenario (1.5 °C). Their Sustainability+ scenario is higher.</p>
<p>Only the sectors elc_gen, grid and storage of Arp et al. are counted here, not their whole economy. In 2050, the gap between NZE and CP comes mainly from generation for steel ({gap("Iron & steel", "Electricity generation", "elc_gen")}% of the gap) and from networks for aluminium ({gap("Aluminium", "Electricity networks", "grid")}%) and copper ({gap("Copper", "Electricity networks", "grid")}%).</p>
<p>Several differences of method can contribute. For steel and aluminium, the generation and storage demand of this study covers net capacity additions only, without the replacement of plants at the end of their life, whereas the stock models of Arp et al. and Kalt et al. include it. The installed capacities of the energy scenarios, the grid models and the material intensities also differ, and Arp et al. and Kalt et al. include fossil power plants. After 2040, the metal demand of the electricity system in NZE is thus lower than in the compared 1.5 °C scenarios.</p>
<figure>{legend(*both, ("d", "Kalt et al. 2022, range of scenarios (average over the period)"))}
{panels(ELE, False)}<figcaption><b>Figure 2.</b> Demand of the electricity system (Mt per year). {el_note} Kalt et al., medium estimate without storage: High Coal, Gas &amp; Nuclear and CCS &amp; Renewables are shown with STEPS; Fossil Phase-out and Sustainability+ with NZE.</figcaption></figure>
<p class="cap"><b>Table 3.</b> Demand of the electricity system (kt per year). {el_note}</p>
{table(short(ELE), colsY)}
<p class="cap"><b>Table 4.</b> Demand of the electricity system without storage, average over three periods (kt per year). Kalt et al.: medium estimate; the low and high estimates are in the spreadsheet.</p>
{table(PER[PER.Estimate.isin(["central", "medium"])], ["Metal", "Study", "Scenario", "2023-2030", "2031-2040", "2041-2050"])}

<h2>4. Other uses</h2>
<p>Other uses are the rest of the economy, electric vehicles and hydrogen technologies in this study, and buildings, vehicles and all remaining sectors in Arp et al. This comparison tests the choice of GDP or population to project the rest of the economy.</p>
<p>For steel, demand grows by a factor of {gr(OTH, "Iron & steel", "This study", "STEPS, GDP"):.2f} between 2030 and 2050 with GDP and {gr(OTH, "Iron & steel", "This study", "STEPS, population"):.2f} with population, against {gr(OTH, "Iron & steel", ARP, "BL"):.2f} in Arp et al.: population is the closest. For aluminium, the factor is {gr(OTH, "Aluminium", "This study", "STEPS, GDP"):.2f} with GDP and {gr(OTH, "Aluminium", "This study", "STEPS, population"):.2f} with population, against {gr(OTH, "Aluminium", ARP, "BL"):.2f} in Arp et al. and {gr(OTH, "Aluminium", PED, "SSP2"):.2f} in Pedneault et al. For copper, it is {gr(OTH, "Copper", "This study", "STEPS, GDP"):.2f} and {gr(OTH, "Copper", "This study", "STEPS, population"):.2f}, against {gr(OTH, "Copper", ARP, "BL"):.2f} (BL) and {gr(OTH, "Copper", ARP, "CP"):.2f} (CP) in Arp et al.</p>
<p>The GDP and population projections therefore cover most of the growth found in the literature. The GDP projection may overestimate the growth of steel demand: Arp et al. represent a saturation of per-capita consumption with income (Gompertz function), which is not represented here.</p>
<figure>{legend(("a", "This study, GDP projection"), ("ad", "This study, population projection"), ("b", "Arp et al. 2026 (BL with STEPS, CP with NZE)"), ("c", "Pedneault et al. 2022 (SSP2)"))}
{panels(OTH, True)}<figcaption><b>Figure 3.</b> Demand of all uses except the electricity system (Mt per year).</figcaption></figure>
<p class="cap"><b>Table 5.</b> Demand of all uses except the electricity system (kt per year).</p>
{table(short(OTH), colsY)}

<h2>5. Other metals</h2>
<p>Watari et al. reviewed published projections for 48 elements and give the values of each study for 22 metals. Twenty of them are compared here. Platinum is excluded because this study groups platinum group metals, and germanium because it is not covered. The ranges are wide, often more than a factor of ten for low-carbon technologies, and some metals have only one or two values.</p>
<p>For all end-uses, the demand of this study is within or overlaps the range of the literature in {ok[A]} of {n_scope[A]} comparisons (metal and year). It is above the range for {out_list[A, "above"]}, and below it for {out_list[A, "below"]}. For low-carbon technologies, it is within or overlaps the range in {ok[L]} of {n_scope[L]} comparisons. It is above for {out_list[L, "above"]}, and below for {out_list[L, "below"]}.</p>
<p>The scope explains part of these gaps. For copper, the low-carbon technologies of the reviewed studies are solar, wind, electric vehicles and fuel cells. Electricity networks, which are included in this study, are not among them.</p>
<figure>{legend(("f", "This study, lowest to highest case"), ("e", "Studies reviewed by Watari et al. 2020"))}<div class="grid two">{dot_panel(A, 2030, -1, 6, order)}{dot_panel(A, 2050, -1, 6, order)}</div>
<figcaption><b>Figure 4.</b> Demand for all end-uses (kt per year, logarithmic scale). This study: energy transition and rest of the economy, STEPS or NZE, GDP or population.</figcaption></figure>
<figure>{legend(("f", "This study, STEPS and NZE"), ("e", "Studies reviewed by Watari et al. 2020"))}<div class="grid two">{dot_panel(L, 2030, -2, 5, order)}{dot_panel(L, 2050, -2, 5, order)}</div>
<figcaption><b>Figure 5.</b> Demand of low-carbon technologies (kt per year, logarithmic scale). This study: energy transition, electricity networks included.</figcaption></figure>
<p class="cap"><b>Table 6.</b> Comparison with the ranges of Watari et al. (kt per year). “Overlap”: only a part of the range of this study is in the range of the literature.</p>
{table(MET, ["Metal", "Scope", "Year", "Studies", "Values", "Literature: minimum", "Literature: median", "Literature: maximum", "This study: lowest", "This study: highest", "Position of this study"])}

<h2>6. Limits of the comparison</h2>
<ul><li>The definitions of demand differ. The base year of this study is the refined production of 2023, secondary production included. Arp et al. calibrate their total on apparent consumption. Pedneault et al. and Kalt et al. count the metal entering the stocks in use. Growth over time is easier to compare than levels.</li>
<li>In Arp et al., electricity generation includes fossil power plants, and vehicles include all types of vehicles. In this study, only the metals of electric vehicles covered by the IEA dataset are counted separately; the other metals of vehicles, such as steel and aluminium, are in the rest of the economy.</li>
<li>The values of 2023 are interpolated between 2020 and 2025 for Arp et al., and between 2020 and 2030 for Pedneault et al.</li>
<li>The annual flows of Kalt et al. change stepwise between decades. Averages over periods are compared.</li>
<li>Nearly half of the reviewed studies used here (19 of 40) were published before 2015, and their technology assumptions may be outdated.</li></ul>

<h2>References</h2>
<ol>{"".join(f'<li>{esc(s[1])} <a href="{s[2]}">{s[2]}</a>. Values: {esc(s[3])}.</li>' for s in STUDIES)}</ol>"""

page = (f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>Supplementary Information – Comparison with the literature</title><style>{CSS}</style></head>\n<body><main>{body}</main><div id=\"tip\"></div><script>{JS}</script></body></html>")
open(OUT, "w", encoding="utf-8").write(page)
print(OUT, len(page) // 1024, "kB")
