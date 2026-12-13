# Midpoints for ecosystem quality
EQ = [
'Climate change, ecosystem quality, long term',
'Climate change, ecosystem quality, short term',
'Fisheries impact',
'Freshwater acidification',
'Freshwater ecotoxicity, long term',
'Freshwater ecotoxicity, short term',
'Freshwater eutrophication',
'Ionizing radiations, ecosystem quality',
'Land occupation, biodiversity',
'Land transformation, biodiversity',
'Marine acidification, long term',
'Marine acidification, short term',
'Marine ecotoxicity, long term',
'Marine ecotoxicity, short term',
'Marine eutrophication',
'Photochemical ozone formation, ecosystem quality',
'Terrestrial acidification',
'Terrestrial ecotoxicity, long term',
'Terrestrial ecotoxicity, short term',
'Thermally polluted water',
'Water availability, freshwater ecosystem',
'Water availability, terrestrial ecosystem'
]


## Aggregation for EQ
agg_mapping_eq = {'Freshwater ecotoxicity, long term': 'Freshwater ecotoxicity',
 'Freshwater ecotoxicity, short term': 'Freshwater ecotoxicity',
 'Terrestrial acidification': 'Terrestrial acidification',
 'Climate change, ecosystem quality, long term': 'Climate change',
 'Climate change, ecosystem quality, short term': 'Climate change',
 'Freshwater acidification': 'Freshwater acidification',
 'Terrestrial ecotoxicity, long term': 'Other ecotoxicities',
 'Marine ecotoxicity, long term': 'Other ecotoxicities',
 'Terrestrial ecotoxicity, short term': 'Other ecotoxicities',
 'Marine ecotoxicity, short term': 'Other ecotoxicities',
 'Land occupation, biodiversity': 'LULUC',
 'Land transformation, biodiversity': 'LULUC',
 'Water availability, freshwater ecosystem': 'Water',
 'Thermally polluted water': 'Water',
 'Water availability, terrestrial ecosystem': 'Water',
 'Marine eutrophication': 'Eutrophication',
 'Freshwater eutrophication': 'Eutrophication',
 'Marine acidification, long term': 'Marine acidification',
 'Marine acidification, short term': 'Marine acidification',
 'Photochemical ozone formation, ecosystem quality': 'Smog',
 'Fisheries impact': 'Fisheries impact',
 'Ionizing radiations, ecosystem quality': 'Ionizing radiations'}


# Midpoints for human health
HH = [
'Climate change, human health, long term',
'Climate change, human health, short term',
'Human toxicity cancer, long term',
'Human toxicity cancer, short term',
'Human toxicity non-cancer, long term',
'Human toxicity non-cancer, short term',
'Ionizing radiations, human health',
'Ozone layer depletion',
'Particulate matter formation',
'Photochemical ozone formation, human health',
'Water availability, human health'
]


## Aggregation for HH
agg_mapping_hh = {'Climate change, human health, long term': 'Climate change',
 'Climate change, human health, short term': 'Climate change',
 'Human toxicity cancer, long term': 'Human toxicity, cancer',
 'Human toxicity cancer, short term': 'Human toxicity, cancer',
 'Human toxicity non-cancer, long term': 'Human toxicity, non-cancer',
 'Human toxicity non-cancer, short term': 'Human toxicity, non-cancer',
 'Ionizing radiations, human health': 'Ionizing radiations',
 'Ozone layer depletion': 'Ozone layer depletion',
 'Particulate matter formation': 'Particulate matter',
 'Photochemical ozone formation, human health': 'Smog',
 'Water availability, human health': 'Water availability'}


# Midpoint indicator (column of the midpoints_results files, IW+ 2.1 unit) behind each
# aggregated category. Categories without a single midpoint equivalent are left out:
# marine acidification, other ecotoxicities, LULUC, eutrophication, fisheries impact.
# Climate change: short term = GWP100 (long term = GTP100 is also in the files).
MIDPOINT_INDICATORS = {
    "Climate change": ("Climate change, short term", "kg CO2 eq"),
    "Freshwater ecotoxicity": ("Freshwater ecotoxicity", "CTUe"),
    "Terrestrial acidification": ("Terrestrial acidification", "kg SO2 eq"),
    "Freshwater acidification": ("Freshwater acidification", "kg SO2 eq"),
    "Human toxicity, non-cancer": ("Human toxicity non-cancer", "CTUh"),
    "Human toxicity, cancer": ("Human toxicity cancer", "CTUh"),
    "Particulate matter": ("Particulate matter formation", "kg PM2.5 eq"),
    "Smog": ("Photochemical ozone formation", "kg NOx eq"),
    "Water": ("Water scarcity", "m3 world-eq"),
    "Water availability": ("Water scarcity", "m3 world-eq"),
    "Ionizing radiations": ("Ionizing radiations", "Bq C-14 eq"),
    "Ozone layer depletion": ("Ozone layer depletion", "kg CFC-11 eq"),
}


# Define custom colors for aggregated midpoints categories
mp_color_dict = {
        "Climate change": "#1f77b4",
        "Fisheries impact": "#aec7e8",
        "Freshwater acidification": "#ff7f0e",
        "Freshwater ecotoxicity": "#ffbb78",
        "Ionizing radiations": "#2ca02c",
        "LULUC": "#98df8a",
        "Marine acidification": "#d62728",
        "Other ecotoxicities": "#ff9896",
        "Eutrophication": "#9467bd",
        "Smog": "#c5b0d5",
        "Water": "#8c564b",
        "Human toxicity, cancer": "#e377c2",
        "Human toxicity, non-cancer": "#f7b6d2",
        "Ozone layer depletion": "#7f7f7f",
        "Particulate matter": "#c7c7c7",
        "Water availability": "#bcbd22",
        "Others": "#999999"
    }


# Names harmonised before plotting (the input data mix several spellings)
TECH_RENAME = {
    "Electricity Networks": "Electricity networks",
    "Electricity Generation (iron & steel)": "Electricity generation (iron & steel)",
    "Other low emissions power generation": "Low emissions power generation",
}
METAL_RENAME = {"Graphite (battery-grade)": "Graphite", "Iron & Steel": "Iron & steel"}

# One color per metal, the same in every figure (iron & steel in grey, Dec. 2026).
# Checked (OKLab, normal vision >= 15 and deutan/protan/tritan >= 8) on every pair of the
# NZE/SPS damage plots and of the demand plot, on neighbouring areas of the ET vs ROE
# overlay, and against the black "Energy transition" area of that overlay.
METAL_COLORS = {
    "Copper": "#B5532A",
    "Iron & steel": "#666666",
    "Nickel": "#332288",
    "Aluminium": "#882255",
    "Iridium": "#CC79A7",
    "PGMs": "#56B4E9",
    "Silicon": "#66A61E",
    "Chromium": "#B07AA1",
    "Zinc": "#E8C547",
    "Lead": "#59A14F",
    "Magnesium": "#88CCEE",
    "Graphite": "#44AA99",
    "Vanadium": "#006CD1",
    "Others": "#EBEBEB",  # metals below the plot threshold
}

# One color per technology; neighbouring areas checked as above, for the stacking order
# of the damage (EQ, HH) and demand plots of both scenarios.
TECH_COLORS = {
    "Electricity networks": "#ec4647",
    "Electricity generation (iron & steel)": "#f2a600",
    "Solar PV": "#257de0",
    "Electric vehicles": "#f47230",
    "Wind": "#00b894",
    "Low emissions power generation": "#6a4ce2",
    "Hydrogen technologies": "#008a17",
    "Grid battery storage": "#ee7fac",
}

# Former names, kept for the plotting notebook
custom_metal_colors = custom_metal_roe_colors = custom_metal_demand = METAL_COLORS
custom_tech_colors = TECH_COLORS


metal_map = {
    "Dysprosium":  "REE",
    "Lanthanum": "REE",
    "Neodymium":   "REE",
    "Praseodymium": "REE",
    "Terbium":     "REE",
    "Yttrium":    "REE",
    "Iridium":     "PGMs"
}