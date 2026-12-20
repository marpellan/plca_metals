# Révisions de l'article (Article_pLCA_metals-2.pdf)

- Numéros de ligne : ceux imprimés dans le PDF. « **Remplacer** » = supprimer ces lignes et coller le bloc ; « **Insérer** » = ajouter sans rien supprimer.
- Chiffres : résultats du 20/12/2026 (fer/acier et aluminium inclus, vanadium corrigé).
- Clés de citation reprises de `OLD/references.bib` : à vérifier si ton .bib a changé.

## Abstract (p. 1, sans numéros de ligne)

**Remplacer** « metals used for the energy transition account for XX-XX% of total metal-related damages to life by mid-century, with the remainder originating from non-energy sectors. »

```latex
metals used for the energy transition account for 16--19\% of total metal-related damages to life between 2023 and 2050, with the remainder originating from non-energy sectors.
```

**Remplacer** « avoided climate-change damages are on the order of hundreds of times larger than additional metal-related damages (approximately XX:1). »

```latex
avoided climate-change damages are on the order of hundreds of times larger than the additional climate-change damages from metal production (approximately 230:1).
```

## 2. Methods

**L. 135-137 : remplacer** « In parallel, we estimate the metal demand from the rest of the economy under both scenarios, indexed to projected economic growth, to compare the damage to life between metals used for the energy transition and those used by other economic sectors. » (une seule demande est calculée, avec l'arrière-plan NZE)

```latex
In parallel, we estimate the metal demand from the rest of the economy, indexed to projected economic growth and, as a sensitivity analysis, to population, to compare the damage to life between metals used for the energy transition and those used by other economic sectors under the NZE scenario.
```

**L. 158 : insérer** après « namely electricity generation, electricity networks and storage. »

```latex
This brings the total to 38 metals. Iron \& steel and aluminum used in electric vehicles and hydrogen technologies are not included, so that their contribution is a lower bound.
```

**L. 222 : insérer** après « (Engels et al., 2022). »

```latex
In the vanadium pentoxide inventory \citep{weberLifeCycleAssessment2018}, a land transformation flow from a slag dump site has no matching flow to this land use, which creates an artificial biodiversity credit. We therefore set the land transformation impact of vanadium to zero.
```

**L. 305-307 : remplacer** « we projected demand for the rest of the economy (RoE) to 2050. We then projected the RoE demand to 2050 by scaling it with a socio-economic driver: » (phrase répétée)

```latex
we projected the demand of the rest of the economy (RoE) to 2050 by scaling it with a socio-economic driver:
```

**L. 330 : insérer** après « consistent with the cause--effect chains defined in IW+ 2.1. » (définit le ratio, absent de la méthode)

```latex
The benefit-to-burden ratio $R$ divides the climate damage avoided by the energy system by the additional climate damage of metal production, when moving from the STEPS to the NZE scenario:
\begin{equation}
R = \frac{\sum_{t=2023}^{2050} \left( D^{\mathrm{CO_2}}_{\mathrm{STEPS},t} - D^{\mathrm{CO_2}}_{\mathrm{NZE},t} \right)}{\sum_{t=2023}^{2050} \left( D^{\mathrm{metals}}_{\mathrm{NZE},t} - D^{\mathrm{metals}}_{\mathrm{STEPS},t} \right)}
\end{equation}
where $D^{\mathrm{CO_2}}_{s,t}$ is the damage of the direct CO$_2$ emissions of the global energy system in scenario $s$ and year $t$, and $D^{\mathrm{metals}}_{s,t}$ the damage of the greenhouse gas emissions from the production of the metals required by the energy transition. Both terms cover the same impact categories: climate change for human health, and climate change and marine acidification for ecosystem quality. Values between the scenario years are interpolated linearly.
```

**Citations cassées (« ? »)** à compléter : l. 165-166, 170, 311, 550.

## 3.1 Metal-related damages rise during the transition

**L. 337-352 : remplacer** de « The results show a pronounced increase in annual environmental damage » jusqu'à « (see Supplementary Information Figure S1 and S4). »

```latex
The results show a pronounced increase in annual environmental damage, peaking in 2035 at 2.5 (ecosystem quality) and 2.1 (human health) times the 2023 level, followed by a gradual decline toward 2050. By mid-century, annual impacts remain 1.8 and 1.4 times higher than in 2023 for ecosystem quality and human health, respectively.

The largest contributing technologies to this burden are electricity networks and electric vehicles, with the latter driving the steepest increases. Electric vehicles account for only 11\% and 9\% of ecosystem and human health damage, respectively, in 2023, but these shares rise to 34\% and 28\% by 2050. Copper emerges as the dominant metal contributing to the damage to life. It is followed by nickel and iron \& steel for ecosystem quality, and by iron \& steel and aluminum for human health. While copper-related impacts nearly plateau after 2035, the damages from iron \& steel fall by almost 60\% between 2035 and 2050, driven by both a lower demand and lower impacts per kilogram. Aluminum-related damages remain below their 2023 level throughout the period, as cleaner production offsets the growing demand (see Supplementary Information Figures S1 and S4).
```

| Chiffre | Avant | Après |
|---|---|---|
| Pic 2035 / 2023 | presque 3 | 2,5 (EQ), 2,1 (HH) |
| 2050 / 2023 | 2,5 (EQ), 2,2 (HH) | 1,8 (EQ), 1,4 (HH) |
| Part des VE, 2023 | 14 %, 11 % | 11 %, 9 % |
| Part des VE, 2050 | 39 %, 35 % | 34 %, 28 % |

La phrase « the post-peak decline is steeper for damages than for demand » est retirée : 2035-2050, la demande baisse de 28 %, EQ de 29 % et HH de 32 %.

## 3.2 Copper, electricity networks, and toxicity-related impacts

**L. 353-354 : remplacer** le titre (en HH, le climat passe devant la toxicité)

```latex
\subsection{Copper, electricity networks, and toxicity- and climate-related impacts dominate life damages from metal demand toward net-zero}
```

**L. 357-362 : remplacer** de « Across both ecosystem quality and human health dimensions » jusqu'à « ahead of wind power. »

```latex
Copper is the main contributor to both ecosystem quality (43\%) and human health (40\%) damages. For ecosystem quality, it is followed by nickel (17\%), iron \& steel (15\%), aluminum (9\%), and platinum-group metals (PGMs---limited here to platinum and iridium, 7\%); for human health, by iron \& steel (21\%), aluminum (13\%), nickel (11\%), and graphite (7\%). Electricity networks (35\% and 39\% of ecosystem and human health damages, respectively) and electric vehicles (29\% and 24\%) emerge as the leading technological drivers of damage in both categories, followed by solar photovoltaics (PV) (14\% and 17\%).
```

**L. 363-369 : remplacer** de « Electricity network impacts are primarily driven by copper » jusqu'à « hydrogen-related impacts. »

```latex
Electricity network impacts are primarily driven by copper (23\% and 21\% of total ecosystem and human health damages, respectively), aluminum (7\% and 9\%), and iron \& steel (6\% and 8\%). For electric vehicles, the main drivers are nickel (14\% and 8\%), due to nickel-manganese-cobalt electric batteries, copper (9\% for both), and graphite (5\% and 6\%). In solar PV and wind technologies, copper is the principal contributor to ecosystem damage, and iron \& steel to human health damage. In contrast, PGMs are the main contributors to hydrogen-related impacts.
```

**L. 371-377 : remplacer** de « For ecosystems, freshwater ecotoxicity dominates » jusqu'à « extraction and processing stages. »

```latex
For ecosystems, freshwater ecotoxicity dominates (34\%), followed by terrestrial acidification (24\%), climate change (18\%), and freshwater acidification (8\%). In terms of human health, climate change represents the largest share (41\%), tied to fossil fuel use across the extraction and processing stages. This is followed by non-cancer human toxicity (30\%), which is linked to metal emissions during refining and tailings stages, and by particulate matter formation (24\%).
```

J'ai retiré « occurring primarily during the mining stage » pour les particules : je ne l'ai pas revérifié avec le fer et l'acier. L'attribution de la toxicité au raffinage et aux résidus est conservée du texte actuel, et à contrôler aussi.

## 3.3 Most metal-related life damages remain outside the energy transition

**L. 384-388 : remplacer** de « Metals used for the energy transition account over the full period » jusqu'à « driven by different mechanisms. »

```latex
Metals used for the energy transition account over the full period for 16\% and 19\% of total metal-related life damages, for human health and ecosystem quality impacts, respectively. The remaining 84\% and 81\% of the damages stem from metal production for the rest of the economy. By 2035, the share of the energy transition peaks at 19\% for human health and 22\% for ecosystem quality, before diminishing to 14\% and 17\% in 2050. When the demand of the rest of the economy follows population instead of GDP, this share reaches 19\% and 22\% over the full period.
```

**L. 389-391 : remplacer** « decreases the unit burden to life of metal production by 10-50% from 2023 to 2050 depending on the metal and the damage type considered »

```latex
decreases the unit burden to life of metal production from 2023 to 2050, with a median reduction across metals of 40\% for ecosystem quality and 47\% for human health
```

**L. 398 : remplacer** « leads to an overall 80% increase »

```latex
leads to an overall 90\% increase
```

**L. 400-402 : remplacer** « The decreasing environmental impact per unit of metal produced due to decarbonization helps to almost stabilize metal-related impacts from the rest of the economy over time. »

```latex
The decreasing environmental impact per unit of metal produced due to decarbonization more than offsets this growth: metal-related impacts from the rest of the economy are 6\% (ecosystem quality) and 15\% (human health) lower in 2050 than in 2023.
```

**L. 405-412 : remplacer** de « Within the broader economy, aluminum and copper emerge » jusqu'à « when considering impacts from iron. » (le paragraphe « iron is excluded » disparaît)

```latex
Within the broader economy, iron \& steel is by far the dominant contributor, with 55\% of ecosystem and 65\% of human health damages, followed by copper (18\% and 13\%) and aluminum (10\% and 12\%). The energy transition is responsible for only 6\% of the cumulative damages of iron \& steel, compared with 36\% for copper, nearly 40\% for nickel, and 81\% for graphite. The predominance of iron \& steel is consistent with previous estimates for greenhouse gas emissions \citep{vandervoetEnvironmentalImplicationsFuture2019}.
```

## 3.4 Additional metal-related damages are small

**L. 421-426 : remplacer** de « Under the scenarios and impact assessment assumptions tested » jusqu'à « avoided through direct CO2 mitigation. »

```latex
Under the scenarios and impact assessment assumptions tested, the additional climate-related damages of metal production associated with net zero are small relative to the avoided damages from climate mitigation through reduced direct CO$_2$ emissions in the energy system. Between 2023 and 2050, moving from STEPS to NZE avoids $3.3 \times 10^{9}$~DALY and $3.2 \times 10^{14}$~PDF$\cdot$m$^2\cdot$yr, while the production of additional metals causes $1.5 \times 10^{7}$~DALY and $1.4 \times 10^{12}$~PDF$\cdot$m$^2\cdot$yr. For both human health and ecosystem quality, the ratio of benefit to cost reaches approximately 230:1, meaning that for each unit of additional climate-related life damage from metal production for the energy transition, around 230 units of life damage are avoided through direct CO$_2$ mitigation.
```

**L. 429-431 : remplacer** « account for only 0.5% »

```latex
account for only 1.3\%
```

et « this share rises to 19% by 2050 »

```latex
this share rises to 27\% by 2050
```

Le « 97% » (l. 434) reste exact.

## 4. Discussion

**L. 462-468 : remplacer** de « We find that metals used in the energy transition » jusqu'à « (a ratio of 1:400). »

```latex
We find that metals used in the energy transition toward net-zero account for a minor part of total metal-related damages to life---their cumulative impact is limited compared to that of the metal demand from the broader economy (16--19\% vs 84--81\%). More strikingly, the marginal climate cost of accelerating decarbonization---the additional climate-related life damage from producing more metals in the net-zero scenario compared to a slower, business-as-usual pathway---is very small when weighed against the benefits of reducing direct CO$_2$ emissions (a ratio of about 1:230).
```

**L. 483 : remplacer** « such as those from concrete, energy inputs, and iron »

```latex
such as those from concrete and energy inputs
```

**L. 514-515 : remplacer** « relies on GDP-based extrapolation, a necessary simplification »

```latex
relies on GDP- and population-based extrapolations, a necessary simplification
```

**L. 526-527 : remplacer** « extending the scope beyond critical and strategic metals to include bulk materials such as iron and steel. »

```latex
extending the coverage of bulk materials such as iron \& steel and aluminum to electric vehicles and hydrogen technologies.
```

## 5. Conclusions

**L. 596-601 : remplacer** de « while low-carbon technologies would temporarily intensify » jusqu'à « roughly 1:400. »

```latex
while low-carbon technologies would temporarily intensify metal-related damages---mainly from copper, iron \& steel, nickel, and aluminum used in electricity networks, electric vehicles, and solar photovoltaics---these metals would represent less than one fifth of total metal-related life damages between 2023 and 2050. The additional climate-related life damage from producing metals for the net-zero transition would account for only about 0.4\% of the life benefits gained by avoiding climate impacts, corresponding to a burden-to-benefit ratio of roughly 1:230.
```

## Figures et légendes

- **Figures 2, 3, 4 et 5** : remplacer par les fichiers de `results/plots/` (`annual_and_cumulative_nze`, `sankey/nze_eq` et `nze_hh`, `et_vs_roe_overview`, `lineplot_logscale`).
- **Années** : les figures 2 et 4 affichent 2022, le texte 2023. Les données de base sont celles de 2023 (valeurs IEA) : ce sont les étiquettes des figures qu'il faut corriger.
- **Figure 5, légende : remplacer**

```latex
\caption{\textbf{Benefits and burdens of two energy transitions.} Climate-related damages to human health and ecosystem quality of direct CO$_2$ emissions from the energy system and of greenhouse gas emissions from the production of metals for the energy transition, in the STEPS (red) and NZE (green) scenarios; cumulative avoided and additional impacts (2023--2050) of a switch from STEPS to NZE. Other impact categories of metal production are not included.}
```
