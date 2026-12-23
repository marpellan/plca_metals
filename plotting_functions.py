import pandas as pd
import numpy as np
import os
import math
# Matplotlib
import matplotlib.pyplot as plt
import matplotlib.cm as cm
from matplotlib import rcParams
from matplotlib.colors import to_rgb
from matplotlib.lines import Line2D
import seaborn as sns
import plotly.graph_objects as go


### SET GLOBAL MATPLOTLIB PARAMS
rcParams['pdf.fonttype'] = 42  # to Ensure TrueType fonts are embedded
rcParams['ps.fonttype'] = 42
rcParams['font.family'] = 'arial'
rcParams['font.size'] = 10
rcParams['axes.labelsize'] = 10
rcParams['legend.fontsize'] = 9
rcParams['xtick.labelsize'] = 9
rcParams['ytick.labelsize'] = 9
rcParams['axes.titlesize'] = 12

# TO AVOID CONFLICTS
sns.reset_orig()


### FUNCTIONS
def plot_metal_demand_scenarios(df_nze, df_sps, save_path, custom_colors_dict=None, scale="both"):
    """
    2x2 charts of metal demand (kt) by Technology and Metal for the SPS (top) and NZE (bottom)
    scenarios; metals below 1% of the total are grouped in 'Others'.

    scale: "linear" -> stacked areas (shows the total),
           "log"    -> one line per category on a log axis (shows the small ones next to
                       iron & steel; stacking is not meaningful on a log axis),
           "both"   -> both figures, the log one saved as <save_path>_log.
    """
    # --- Prepare data ---
    df_all = pd.concat([df_nze.assign(Scenario='NZE'), df_sps.assign(Scenario='SPS')], ignore_index=True)

    # Year columns may be read as int (2022) or str ("2022") depending on the source file
    year_cols = [col for col in df_all.columns if str(col).isdigit()]
    df_long = df_all.melt(id_vars=['Metal', 'Technology', 'Scenario'],
                          value_vars=year_cols, var_name='Year', value_name='Demand')
    df_long['Year'] = df_long['Year'].astype(int)

    # Same categories, order and colors in every panel and in both figures
    pivots = {}
    for scenario in ['SPS', 'NZE']:
        df_scenario = df_long[df_long['Scenario'] == scenario]
        for group_by in ['Technology', 'Metal']:
            df_grouped = df_scenario.groupby(['Year', group_by])['Demand'].sum().reset_index()
            if group_by == 'Metal':
                total_contrib = df_grouped.groupby(group_by)['Demand'].sum()
                significant = total_contrib[total_contrib / total_contrib.sum() >= 0.01].index
                df_grouped[group_by] = df_grouped[group_by].where(df_grouped[group_by].isin(significant), 'Others')
            pivots[scenario, group_by] = df_grouped.pivot_table(index='Year', columns=group_by,
                                                                values='Demand', aggfunc='sum').fillna(0)

    def colors_for(group_by, categories):
        if custom_colors_dict and group_by in custom_colors_dict:
            return {c: custom_colors_dict[group_by].get(c, 'gray') for c in categories}
        cmap = plt.get_cmap('tab20', len(categories))
        return {c: cmap(k) for k, c in enumerate(categories)}

    orders, color_dicts = {}, {}
    for group_by in ['Technology', 'Metal']:
        total = pd.concat([pivots[s, group_by].sum() for s in ['SPS', 'NZE']], axis=1).sum(axis=1)
        order = [c for c in total.sort_values(ascending=False).index if c != 'Others']
        orders[group_by] = order + (['Others'] if 'Others' in total.index else [])
        color_dicts[group_by] = colors_for(group_by, orders[group_by])

    scales = ['linear', 'log'] if scale == 'both' else [scale]
    for sc in scales:
        fig, axs = plt.subplots(2, 2, figsize=(10, 6.5), sharex=True)
        handles_dict = {}
        for row_i, scenario in enumerate(['SPS', 'NZE']):
            for col_j, group_by in enumerate(['Technology', 'Metal']):
                ax = axs[row_i, col_j]
                piv = pivots[scenario, group_by]
                cats = [c for c in orders[group_by] if c in piv.columns]
                cols = [color_dicts[group_by][c] for c in cats]
                if sc == 'linear':
                    ax.stackplot(piv.index, piv[cats].T, labels=cats, colors=cols, alpha=0.85,
                                 edgecolor='white', linewidth=0.4)
                else:
                    for c, colr in zip(cats, cols):
                        ax.plot(piv.index, piv[c].where(piv[c] > 0), color=colr, lw=1.6,
                                marker='o', ms=3, label=c, ls='--' if c == 'Others' else '-')
                    ax.set_yscale('log')
                ax.set_title(f"{scenario} - {group_by}", fontsize=10)
                ax.set_xticks(piv.index)
                ax.spines[['top', 'right']].set_visible(False)
                ax.grid(axis='y', linestyle='--', linewidth=0.5, alpha=0.4)
                if col_j == 0:
                    ax.set_ylabel("Demand (kt)" + (" – log scale" if sc == 'log' else ""))
                for h, l in zip(*ax.get_legend_handles_labels()):
                    handles_dict.setdefault(group_by, {})[l] = h
        # Shared y-limits per column, so SPS and NZE compare directly
        for col_j in range(2):
            lo = min(axs[r, col_j].get_ylim()[0] for r in range(2))
            hi = max(axs[r, col_j].get_ylim()[1] for r in range(2))
            for r in range(2):
                axs[r, col_j].set_ylim(lo, hi)

        fig.tight_layout()
        for group_by, x, loc in [('Technology', 0.27, 'upper center'), ('Metal', 0.76, 'upper center')]:
            hl = handles_dict.get(group_by, {})
            labs = [l for l in orders[group_by] if l in hl]
            fig.legend([hl[l] for l in labs], labs, loc=loc, bbox_to_anchor=(x, 0.0),
                       ncol=2, fontsize=9, frameon=False)

        path = save_path if sc == 'linear' or len(scales) == 1 else f"{save_path}_log"
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        fig.savefig(f"{path}.pdf", dpi=600, bbox_inches="tight")
        fig.savefig(f"{path}.png", dpi=600, bbox_inches="tight")
        plt.close(fig)


def plot_demand_vs_specific_impacts(lca_df, demand_df, save_path=None, show=False, ncols=4):
    """
    Generate a multi-panel plot of indexed LCA impacts and metal demand (base 2023 = 100).
    """
    # ---- Preprocess LCA ----
    lca_grouped = lca_df.groupby(["Year", "Metal"])[
        ["Total human health", "Total ecosystem quality"]].sum().reset_index()
    lca_melted = lca_grouped.melt(id_vars=["Year", "Metal"],
                                  value_vars=["Total human health", "Total ecosystem quality"],
                                  var_name="Variable", value_name="Value")

    # ---- Preprocess Demand ----
    demand_melted = demand_df.melt(id_vars=["Year", "Metal"],
                                   value_vars=["Energy transition (kt)", "Rest of the economy (kt)"],
                                   var_name="Variable", value_name="Value")

    # ---- Merge and Normalize ----
    combined_df = pd.concat([lca_melted, demand_melted], ignore_index=True)
    base_2023 = combined_df[combined_df["Year"] == 2023].set_index(["Metal", "Variable"])["Value"]
    combined_df["Base_2023"] = combined_df.set_index(["Metal", "Variable"]).index.map(base_2023)
    combined_df["Value_base100"] = combined_df["Value"] / combined_df["Base_2023"] * 100

    # ---- Plot settings ----
    rcParams['pdf.fonttype'] = 42  # to Ensure TrueType fonts are embedded
    rcParams['ps.fonttype'] = 42
    rcParams['font.family'] = 'arial'
    rcParams['font.size'] = 10
    rcParams['axes.labelsize'] = 10
    rcParams['legend.fontsize'] = 9
    rcParams['xtick.labelsize'] = 9
    rcParams['ytick.labelsize'] = 9
    rcParams['axes.titlesize'] = 12
    sns.reset_orig()

    colors = {
        "Total human health": "#a6dba0",  # Blue
        "Total ecosystem quality": "#008837",  # Orange
        "Energy transition (kt)": "#c2a5cf",  # Green
        "Rest of the economy (kt)": "#7b3294"  # Red
    }

    metals = combined_df['Metal'].unique()
    n = len(metals)
    nrows = math.ceil(n / ncols)
    fig, axes = plt.subplots(nrows, ncols, figsize=(ncols * 4, nrows * 3), squeeze=False)

    # ---- Plot each metal ----
    for idx, metal in enumerate(metals):
        r, c = divmod(idx, ncols)
        ax = axes[r][c]
        sub = combined_df[combined_df['Metal'] == metal]
        for var, color in colors.items():
            sub_var = sub[sub["Variable"] == var]
            linestyle = '--' if "kt" in var else '-'  # Dashed for demand, solid for LCA
            ax.plot(sub_var['Year'], sub_var['Value_base100'], marker='o', linestyle=linestyle, label=var, color=color)
        ax.set_title(metal)
        ax.set_xlabel('')
        ax.set_ylabel('Index (2023 = 100)')

    # ---- Shared legend in empty panel ----
    handles = [Line2D([0], [0], color=color, marker='o', label=label) for label, color in colors.items()]
    # Hide unused axes and place legend if any empty subplot
    # ---- Shared legend in empty panel if one exists ----
    handles = [Line2D([0], [0], color=color, marker='o', label=label) for label, color in colors.items()]

    # Indices of unused subplots (e.g., when n < nrows * ncols)
    for idx in range(n, nrows * ncols):
        r, c = divmod(idx, ncols)
        axes[r][c].axis('off')
        if idx == n:  # Only in the first unused subplot
            legend = axes[r][c].legend(
                handles=handles,
                loc='lower right',
                frameon=True,
                edgecolor='black',
                facecolor='white',
                fontsize=12,
                markerscale=1.5,
                handlelength=2.0,
                borderpad=1.0
            )
            legend.get_frame().set_linewidth(1.0)

    plt.tight_layout()

    if save_path:
        fig.savefig(f"{save_path}.pdf", format='pdf', dpi=600)
        # Optionally add PNG
        # fig.savefig(f"{save_path}.png", format='png', dpi=300)

    if show:
        plt.show()
    plt.close()


def _every_year(table):
    """Linear interpolation of a table indexed by Year to every year between the first and last
    one (same method as lca_functions.interpolate_and_cumulative)."""
    table = table.fillna(0)
    years = range(int(table.index.min()), int(table.index.max()) + 1)
    return table.reindex(years).interpolate(method="index")


def _cumulate(table):
    """Cumulative impact of a table (or Series) indexed by Year: sum of every year, first and
    last included, interpolated linearly between the scenario years. The only definition of
    'cumulative' in the figures, same as the *_detailed Excel files."""
    return _every_year(table).sum()


def plot_metal_lca_impacts(df, value_cols, group_by_options, titles, y_labels, custom_colors_dict, save_path,
                           mode="annual"):
    """
    Create a grid of stacked area plots: one row per value_col (e.g. EQ/HH, or a single
    midpoint), cols = Technology/Metal.
    Separate legends are added below for each group_by.

    mode: "annual"     -> annual impacts,
          "cumulative" -> one stacked bar per panel: sum over the whole period (see _cumulate),
                          with the share (%) of the categories above 4%,
          "both"       -> block "a Annual" above block "b Cumulative", with a single legend.
    """
    if mode not in ("annual", "cumulative", "both"):
        raise ValueError(f"Unknown mode: {mode}")

    rcParams['pdf.fonttype'] = 42
    rcParams['ps.fonttype'] = 42
    rcParams['font.family'] = 'arial'
    rcParams['font.size'] = 10
    rcParams['axes.labelsize'] = 10
    rcParams['legend.fontsize'] = 9
    rcParams['xtick.labelsize'] = 9
    rcParams['ytick.labelsize'] = 9
    rcParams['axes.titlesize'] = 12
    rcParams['text.usetex'] = False

    kinds = ["annual", "cumulative"] if mode == "both" else [mode]
    rows = [(kind, i) for kind in kinds for i in range(len(value_cols))]
    n_rows = len(rows)
    heights = [3 if kind == "annual" else 1.25 for kind, _ in rows]
    fig, axs = plt.subplots(n_rows, 2, figsize=(10, sum(heights)), squeeze=False,
                            gridspec_kw={"height_ratios": heights})
    plt.subplots_adjust(hspace=0.3, wspace=0.2)

    all_handles = {"Technology": [], "Metal": []}
    all_labels = {"Technology": [], "Metal": []}

    for r, (kind, i) in enumerate(rows):  # i: 0 = EQ, 1 = HH
        value_col = value_cols[i]
        for j, group_by in enumerate(group_by_options):  # 0 = Technology, 1 = Metal
            ax = axs[r, j]
            df_grouped = df.groupby(["Year", group_by])[value_col].sum().reset_index()

            # Optional thresholding
            if group_by == "Metal":
                total_contributions = df_grouped.groupby(group_by)[value_col].sum()
                threshold = 0.01
                significant = total_contributions[total_contributions / total_contributions.sum() >= threshold].index
                df_grouped[group_by] = df_grouped[group_by].apply(lambda x: x if x in significant else "Others")

            df_pivot = df_grouped.pivot_table(index="Year", columns=group_by, values=value_col, aggfunc="sum")
            sorted_categories = df_pivot.loc[df_pivot.index.min()].sort_values(ascending=False).index
            df_pivot = df_pivot[sorted_categories]
            unique_categories = df_pivot.columns
            custom_colors = custom_colors_dict.get(group_by, {})
            if custom_colors:
                color_dict = {cat: custom_colors.get(cat, "gray") for cat in unique_categories}
            else:
                cmap = cm.get_cmap("tab20", len(unique_categories))
                color_dict = {cat: cmap(k) for k, cat in enumerate(unique_categories)}

            colors = [color_dict.get(cat, "gray") for cat in df_pivot.columns]
            if kind == "annual":
                ax.stackplot(df_pivot.index, df_pivot.T, labels=df_pivot.columns, colors=colors, alpha=0.8)
                ax.set_ylabel(y_labels[i])
                ax.set_xticks(df_pivot.index)  # scenario years, from the base year
            else:  # same categories, colors and order as the annual panel
                totals = _cumulate(df_pivot)
                left = 0
                for cat, color in zip(totals.index, colors):
                    ax.barh(0, totals[cat], left=left, height=0.8, color=color, alpha=0.8, label=cat)
                    share = totals[cat] / totals.sum() * 100
                    if share >= 4:
                        # Dark or white text, depending on the luminance of the (80% opaque) color
                        rgb = 0.8 * np.array(to_rgb(color)) + 0.2
                        dark = rgb @ [0.299, 0.587, 0.114] > 0.5
                        ax.text(left + totals[cat] / 2, 0, f"{share:.0f}%", ha="center", va="center",
                                fontsize=8, color="black" if dark else "white")
                    left += totals[cat]
                ax.set_xlim(0, left * 1.02)
                ax.set_ylim(-0.6, 0.6)
                ax.set_yticks([])
                ax.set_xlabel(y_labels[i], labelpad=2)
            ax.set_title(titles[i][j], fontsize=10)
            ax.tick_params(labelsize=8)
            ax.tick_params(labelbottom=True)

            # Capture legend elements of both rows (EQ and HH may not show the same categories)
            handles, labels = ax.get_legend_handles_labels()
            for h, l in zip(handles, labels):
                if l not in all_labels[group_by]:
                    all_handles[group_by].append(h)
                    all_labels[group_by].append(l)

    # Shared legends below the plots, one per column, in several columns so they never
    # overlap the panels whatever the number of metals
    fig.tight_layout()
    if mode == "both":
        first, last = int(df["Year"].min()), int(df["Year"].max())
        for heading, r in (("a  Annual", 0), (f"b  Cumulative ({first}–{last})", len(value_cols))):
            axs[r, 0].annotate(heading, xy=(0, 1), xycoords="axes fraction", xytext=(-38, 26),
                               textcoords="offset points", fontsize=12, fontweight="bold")
        fig.tight_layout()  # room for the headings
    for group_by, x in zip(group_by_options, (0.27, 0.76)):
        pairs = sorted(zip(all_labels[group_by], all_handles[group_by]), key=lambda p: p[0] == "Others")
        n = len(pairs)
        fig.legend([h for _, h in pairs], [l for l, _ in pairs], loc="upper center",
                   bbox_to_anchor=(x, 0.0), ncol=2 if n > 4 else 1, fontsize=9, frameon=False)

    # Save
    fig.savefig(f"{save_path}.pdf", format="pdf", dpi=600, bbox_inches="tight")
    fig.savefig(f"{save_path}.png", format="png", dpi=600, bbox_inches="tight")
    plt.show()


def main_midpoints(df_damage, mappings, threshold=5):
    """
    Aggregated midpoint categories contributing at least `threshold` % (mean over the years,
    as in plot_cumulative_midpoint_contribution) to one of the damage totals.

    mappings: {total column: {damage column: aggregated category}}
    Returns a DataFrame [category x total column] of mean contributions (%).
    """
    shares = {}
    for total_col, mapping in mappings.items():
        yearly = df_damage.groupby("Year")[list(mapping) + [total_col]].sum()
        pct = yearly[list(mapping)].div(yearly[total_col], axis=0) * 100
        shares[total_col] = pct.mean().groupby(mapping).sum()
    shares = pd.DataFrame(shares)
    shares = shares[shares.max(axis=1) >= threshold]
    return shares.loc[shares.max(axis=1).sort_values(ascending=False).index]


def plot_midpoint_contribution(df, impact_columns, total_col, title, y_label="Percentage contribution (%)",
                               mapping_dict=None, threshold=0.01, save_path="plots/stacked_bar"):
    """
    Generate a stacked bar plot showing the contribution of different midpoint indicators to the total impact.
    Contributors below a threshold are grouped into "Others".

    Parameters:
    - df: DataFrame with data
    - impact_columns: List of original midpoint impact indicators
    - total_col: Column containing the total impact for normalization
    - title: Plot title
    - y_label: Label for Y-axis
    - mapping_dict: Dictionary mapping original categories to aggregated ones
    - threshold: Minimum percentage contribution to remain separate
    - save_path: Base filename for saving plots

    Outputs:
    - Saves PDF and PNG versions of the figure
    """

    from constants import mp_color_dict

    # Font and style setup
    rcParams['pdf.fonttype'] = 42
    rcParams['ps.fonttype'] = 42
    rcParams['font.family'] = 'arial'
    rcParams['font.size'] = 10
    rcParams['axes.labelsize'] = 10
    rcParams['legend.fontsize'] = 9
    rcParams['xtick.labelsize'] = 9
    rcParams['ytick.labelsize'] = 9
    rcParams['axes.titlesize'] = 12

    os.makedirs(os.path.dirname(save_path), exist_ok=True)

    # Step 1: Aggregate impact columns if a mapping is provided
    if mapping_dict:
        agg_df = pd.DataFrame(index=df.index)
        for original, aggregated in mapping_dict.items():
            if original in df.columns:
                if aggregated not in agg_df.columns:
                    agg_df[aggregated] = df[original]
                else:
                    agg_df[aggregated] += df[original]
        df = pd.concat([df.drop(columns=[col for col in impact_columns if col in df.columns]), agg_df], axis=1)
        impact_columns = sorted(set(mapping_dict.values()))

    # Step 2: Aggregate by year
    df_grouped = df.groupby("Year")[impact_columns + [total_col]].sum()

    # Step 3: Normalize to percentage
    df_percent = df_grouped[impact_columns].div(df_grouped[total_col], axis=0) * 100

    # Step 4: Apply threshold and group small ones into "Others"
    total_contributions = df_percent.mean()
    significant_categories = total_contributions[total_contributions >= threshold * 100].index.tolist()
    df_percent["Others"] = df_percent.drop(columns=significant_categories).sum(axis=1)
    df_percent = df_percent[significant_categories + ["Others"]]

    # Step 5: Sort categories by first year
    first_year = df_percent.index.min()
    sorted_categories = df_percent.loc[first_year].sort_values(ascending=False).index
    df_percent = df_percent[sorted_categories]

    # Step 6: Fixed color dictionary
    mp_color_dict = mp_color_dict
    color_dict = {cat: mp_color_dict.get(cat, "#BBBBBB") for cat in df_percent.columns}

    # Step 7: Plot
    fig, ax = plt.subplots(figsize=(7.2, 5))
    colors = [color_dict[col] for col in df_percent.columns]
    df_percent.plot(kind="bar", stacked=True, color=colors, ax=ax, width=0.8)

    ax.set_ylabel(y_label, fontsize=10)
    ax.set_xlabel("")
    ax.set_xticklabels(df_percent.index, rotation=360)

    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=3, fontsize=8, frameon=False)

    plt.tight_layout()
    plt.savefig(f"{save_path}.pdf", format="pdf", dpi=600)
    plt.savefig(f"{save_path}.png", format="png", dpi=600)
    plt.show()


def plot_cumulative_midpoint_contribution(df, impact_columns, total_col, title,
                                          y_label="Percentage contribution (%)",
                                          mapping_dict=None, threshold=0.01,
                                          save_path="plots/cumulative_midpoint"):
    """
    Generate a cumulative bar plot of midpoint contributions with error bars (min/max over time).
    Contributors below a threshold are grouped into "Others".

    Parameters:
    - df: DataFrame with midpoint and total values
    - impact_columns: Original midpoint columns (pre-aggregation)
    - total_col: Name of the column with total impact values
    - title: Plot title
    - y_label: Y-axis label
    - mapping_dict: Dictionary to aggregate original midpoint columns into fewer categories
    - threshold: Minimum contribution to appear individually
    - save_path: Path prefix for saving plots (without extension)

    Outputs:
    - Saves PDF and PNG plots
    """

    from constants import mp_color_dict

    # Font settings
    rcParams['pdf.fonttype'] = 42
    rcParams['ps.fonttype'] = 42
    rcParams['font.family'] = 'arial'
    rcParams['font.size'] = 10
    rcParams['axes.labelsize'] = 10
    rcParams['legend.fontsize'] = 9
    rcParams['xtick.labelsize'] = 9
    rcParams['ytick.labelsize'] = 9
    rcParams['axes.titlesize'] = 12

    os.makedirs(os.path.dirname(save_path), exist_ok=True)

    # Step 1: Aggregate midpoint categories if mapping provided
    if mapping_dict:
        agg_df = pd.DataFrame(index=df.index)
        for orig, agg in mapping_dict.items():
            if orig in df.columns:
                if agg not in agg_df.columns:
                    agg_df[agg] = df[orig]
                else:
                    agg_df[agg] += df[orig]
        df = pd.concat([df.drop(columns=[col for col in impact_columns if col in df.columns]), agg_df], axis=1)
        impact_columns = sorted(set(mapping_dict.values()))

    # Step 2: Group by year
    df_grouped = df.groupby("Year")[impact_columns + [total_col]].sum()

    # Step 3: Normalize by total
    df_percent = df_grouped[impact_columns].div(df_grouped[total_col], axis=0) * 100

    # Step 4: Compute stats
    mean_contributions = df_percent.mean()
    min_contributions = df_percent.min()
    max_contributions = df_percent.max()

    # Step 5: Group small categories into "Others"
    significant_categories = mean_contributions[mean_contributions >= threshold * 100].index.tolist()
    df_percent["Others"] = df_percent.drop(columns=significant_categories).sum(axis=1)
    mean_contributions["Others"] = df_percent["Others"].mean()
    min_contributions["Others"] = df_percent["Others"].min()
    max_contributions["Others"] = df_percent["Others"].max()

    mean_contributions = mean_contributions[significant_categories + ["Others"]]
    min_contributions = min_contributions[significant_categories + ["Others"]]
    max_contributions = max_contributions[significant_categories + ["Others"]]

    # Step 6: Sort
    sorted_categories = mean_contributions.sort_values(ascending=False).index
    mean_contributions = mean_contributions[sorted_categories]
    min_contributions = min_contributions[sorted_categories]
    max_contributions = max_contributions[sorted_categories]

    # Step 7: Fixed color mapping
    mp_color_dict = mp_color_dict
    color_dict = {cat: mp_color_dict.get(cat, "#BBBBBB") for cat in sorted_categories}

    # Step 8: Plot
    fig, ax = plt.subplots(figsize=(9, 5))
    x_positions = np.arange(len(sorted_categories))
    colors = [color_dict[col] for col in sorted_categories]

    # Bars
    bars = ax.bar(x_positions, mean_contributions, color=colors, alpha=0.8)

    # Error bars
    ax.errorbar(
        x_positions, mean_contributions,
        yerr=[mean_contributions - min_contributions, max_contributions - mean_contributions],
        fmt='none', ecolor='black', capsize=4, elinewidth=1
    )

    # Labels
    ax.set_ylabel(y_label, fontsize=10)
    ax.set_xticks(x_positions)
    ax.set_xticklabels(sorted_categories, rotation=45, ha="right", fontsize=8)

    plt.tight_layout()
    plt.savefig(f"{save_path}.pdf", format="pdf", dpi=600)
    plt.savefig(f"{save_path}.png", format="png", dpi=600)
    plt.show()


def create_sankey(
    df,
    total_col,
    impact_columns,
    #title,
    save_path,
    agg_mapping=None,
    metal_mapping=None,
    pct_threshold=5
):
    """
    Sankey: Metals → Technologies → (aggregated) Midpoints,
    with optional aggregation of both metals and midpoint indicators.

    Parameters
    ----------
    df : pd.DataFrame
        must contain columns ["Metal","Technology", *impact_columns, total_col]
    total_col : str
        e.g. 'Total ecosystem quality' or 'Total human health'
    impact_columns : list[str]
        your detailed midpoint columns (EQ or HH)
    title : str
    save_path : str
        path WITHOUT extension; .html (and optionally .png) will be added
    agg_mapping : dict | None
        maps each detailed midpoint → its aggregated label
    metal_mapping : dict | None
        maps each raw metal name → its aggregated metal group
        e.g. {"Dysprosium":"REE", "Neodymium":"REE", "Terbium":"REE",
               "Iridium":"PGM",   "Platinum":"PGM"}
    pct_threshold : float | None
        nodes representing at least this share (%) of total_col get it in their label
        (None: no percentages)

    Flows are cumulative impacts over the whole period, every year being interpolated
    between the scenario years.
    """
    os.makedirs(os.path.dirname(save_path), exist_ok=True)

    rcParams['pdf.fonttype'] = 42
    rcParams['ps.fonttype'] = 42
    rcParams['font.family'] = 'arial'
    rcParams['font.size'] = 10
    rcParams['axes.labelsize'] = 10
    rcParams['legend.fontsize'] = 9
    rcParams['xtick.labelsize'] = 9
    rcParams['ytick.labelsize'] = 9
    rcParams['axes.titlesize'] = 12
    rcParams['text.usetex'] = False

    # 0) apply metal aggregation if requested
    df_proc = df.copy()
    if metal_mapping:
        df_proc["Metal"] = df_proc["Metal"].map(metal_mapping).fillna(df_proc["Metal"])

    # 1) cumulative impacts (every year, interpolated)
    yearly = (
        df_proc
        .groupby(["Year", "Metal", "Technology"])[impact_columns + [total_col]]
        .sum()
        .unstack(["Metal", "Technology"])
    )
    df_cum = _cumulate(yearly).unstack(0).reset_index()

    # 2) pick off your metals (alphabetical!) and techs
    all_metals = sorted(df_cum["Metal"].unique().tolist())
    all_techs  = df_cum["Technology"].unique().tolist()

    # 3) build your (aggregated) midpoint list
    if agg_mapping:
        midpoints = []
        for m in impact_columns:
            agg = agg_mapping.get(m)
            if agg and agg not in midpoints:
                midpoints.append(agg)
        all_midpoints = midpoints
    else:
        all_midpoints = impact_columns

    # 4) assemble nodes
    node_labels = all_metals + all_techs + all_midpoints
    node_colors = (
        ["#d53e4f"] * len(all_metals) +
        ["#5ab4ac"] * len(all_techs)  +
        ["#3288bd"] * len(all_midpoints)
    )
    node_dict = {label: idx for idx, label in enumerate(node_labels)}

    # 5) build metal→tech links
    sources = []
    targets = []
    values  = []
    for _, row in df_cum.iterrows():
        sources.append(node_dict[row["Metal"]])
        targets.append(node_dict[row["Technology"]])
        values.append(row[total_col])

    # 6) build tech→midpoint links (summing all detailed columns into each agg‐bucket)
    for tech in all_techs:
        block = df_cum[df_cum["Technology"] == tech]
        for mid in all_midpoints:
            if agg_mapping:
                cols = [m for m in impact_columns if agg_mapping.get(m) == mid]
                flow = block[cols].sum().sum()
            else:
                flow = block[mid].sum()
            sources.append(node_dict[tech])
            targets.append(node_dict[mid])
            values.append(flow)

    # Share of each node in the total, shown in the label of the main ones
    if pct_threshold is not None:
        total = df_cum[total_col].sum()
        node_totals = {**df_cum.groupby("Metal")[total_col].sum(),
                       **df_cum.groupby("Technology")[total_col].sum()}
        for mid in all_midpoints:
            cols = [m for m in impact_columns if agg_mapping.get(m) == mid] if agg_mapping else [mid]
            node_totals[mid] = df_cum[cols].sum().sum()
        shares = {label: node_totals[label] / total * 100 for label in node_labels}
        node_labels = [f"{label} ({shares[label]:.0f}%)" if shares[label] >= pct_threshold else label
                       for label in node_labels]

    # 7) x positions (fixed columns)
    x_pos = (
        [0.1] * len(all_metals) +
        [0.5] * len(all_techs)  +
        [0.9] * len(all_midpoints)
    )

    # 8) draw
    fig = go.Figure(go.Sankey(
        arrangement="snap",  # or "fixed"
        node=dict(
            pad=15, thickness=20, line=dict(color="black", width=1),
            label=node_labels, color=node_colors, x=x_pos,
        ),
        link=dict(source=sources, target=targets, value=values)
    ))
    fig.update_layout(
        #title_text=title,
        font_family="Arial", font_color='black', font_size=16,
        width=1200, height=800,
        paper_bgcolor="white", plot_bgcolor="white"
    )

    # 9) save outputs
    fig.write_html(f"{save_path}.html")
    fig.write_image(f"{save_path}.pdf", format="pdf", width=1200, height=800, scale=2)

    return fig


def plot_lineplot_logscale(df, save_path=None, show=False):

    rcParams['pdf.fonttype'] = 42
    rcParams['ps.fonttype'] = 42
    rcParams['font.family'] = 'Arial'
    rcParams['font.size'] = 10
    rcParams['axes.labelsize'] = 10
    rcParams['legend.fontsize'] = 9
    rcParams['xtick.labelsize'] = 9
    rcParams['ytick.labelsize'] = 9
    rcParams['axes.titlesize'] = 12

    df["Year"] = pd.to_numeric(df["Year"], errors="coerce")
    pivot_df = df.pivot_table(
        index=["Year", "Sector", "Impact category"],
        columns="Scenario",
        values="Impact value"
    ).reset_index()
    pivot_df.columns.name = None
    scenario_1, scenario_2 = pivot_df.columns[3:]

    scenario_map = {
        "Net Zero Emissions by 2050 Scenario": "NZE",
        "Stated Policies Scenario": "STEPS"
    }

    # Find the HH and EQ categories whatever their naming in the input file
    # ("Climate change (HH)" / "Human Health damage", etc.)
    def _find_category(keys):
        for cat in pivot_df["Impact category"].unique():
            if any(k in cat.lower() for k in keys):
                return cat
        raise ValueError(f"No impact category matching {keys} in {pivot_df['Impact category'].unique()}")

    cat_hh = _find_category(["(hh)", "human health"])
    cat_eq = _find_category(["(eq)", "ecosystem quality"])
    impact_categories = [cat_hh, cat_eq]
    ylabels = {cat_hh: "DALY", cat_eq: "PDF·m²·yr"}
    all_years = np.sort(pivot_df["Year"].dropna().unique())
    fill_colors = {
        "Total energy system": "#99d8c9",
        "Energy transition": "#ffadad"
    }
    custom_labels = {
        "Total energy system": "Cumulative avoided impact",
        "Energy transition": "Cumulative additional impact"
    }

    sns.set_style("white")
    fig, axes = plt.subplots(1, 2, figsize=(12, 5), sharex=True)
    fig.subplots_adjust(hspace=0.3, wspace=0.25)

    for idx, impact_category in enumerate(impact_categories):
        ax = axes[idx]
        sub_df = pivot_df[pivot_df["Impact category"] == impact_category]

        for sector_idx, (sector, linestyle, linewidth, alpha) in enumerate(
            zip(["Total energy system", "Energy transition"], ["-", "--"], [2, 1.5], [1, 0.8])
        ):
            sub = sub_df[sub_df["Sector"] == sector].dropna(subset=[scenario_1, scenario_2]).sort_values("Year")
            years = sub["Year"].values
            val_1 = sub[scenario_1].values
            val_2 = sub[scenario_2].values

            ax.plot(years, val_1, marker='o', markersize=4, linestyle=linestyle, linewidth=linewidth,
                    alpha=alpha, color="#adc698", label=f"{scenario_map[scenario_1]} - {sector}")
            ax.plot(years, val_2, marker='s', markersize=4, linestyle=linestyle, linewidth=linewidth,
                    alpha=alpha, color="#c05746", label=f"{scenario_map[scenario_2]} - {sector}")

            # Fill area (not added to legend)
            ax.fill_between(
                years, val_1, val_2,
                interpolate=True,
                color=fill_colors[sector],
                alpha=0.3
            )

            # Δ annotation in matching color
            diff_area = _cumulate(pd.Series(val_1 - val_2, index=years))
            x_center = 0.50
            y_offset = 0.5 if sector == "Total energy system" else 0.3
            unit = ylabels[impact_category]
            ax.annotate(
                f"{custom_labels[sector]}\nΔ = {diff_area:.1e} {unit}",
                xy=(x_center, y_offset),
                xycoords='axes fraction',
                fontsize=10,
                fontweight='bold',
                ha='right',
                va='center',
                color="#333333",
                bbox=dict(facecolor=fill_colors[sector], edgecolor="none", boxstyle="round,pad=0.3", alpha=0.6)
            )

        ax.set_yscale('log')
        ax.set_title(impact_category)
        ax.set_ylabel(ylabels[impact_category])
        ax.set_xlabel("")
        ax.set_xticks(all_years)
        ax.set_xticklabels([int(y) for y in all_years])
        ax.spines[['top', 'right']].set_visible(False)
        ax.grid(axis='y', linestyle="--", linewidth=0.5, alpha=0.4)

    # Remove "Gap:" lines from legend
    handles, labels = axes[0].get_legend_handles_labels()
    clean_handles_labels = [(h, l) for h, l in zip(handles, labels) if not l.startswith("Gap:")]
    clean_handles, clean_labels = zip(*clean_handles_labels)
    fig.legend(clean_handles, clean_labels, loc='lower center', bbox_to_anchor=(0.5, -0.08), ncol=2, fontsize=10)

    plt.tight_layout(rect=[0, 0.05, 1, 1])

    if save_path:
        import os
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        plt.savefig(f"{save_path}.pdf", format="pdf", dpi=600, transparent=True, bbox_inches='tight')
        plt.savefig(f"{save_path}.png", format="png", dpi=600, bbox_inches='tight')

    if show:
        plt.show()
    else:
        plt.close()


def plot_all_metals_subplots(
        df,
        ncols=4,
        energy_color='#31a354',
        rest_color='#de2d26',
        save_path=None,
        show=False
):
    """
    Multi-panel line plot with shared legend placed in the empty bottom-right subplot.
    """

    rcParams['pdf.fonttype'] = 42
    rcParams['ps.fonttype'] = 42
    rcParams['font.family'] = 'arial'
    rcParams['font.size'] = 10
    rcParams['axes.labelsize'] = 10
    rcParams['legend.fontsize'] = 9
    rcParams['xtick.labelsize'] = 9
    rcParams['ytick.labelsize'] = 9
    rcParams['axes.titlesize'] = 12
    rcParams['text.usetex'] = False

    metals = df['Metal'].unique()
    n = len(metals)
    nrows = math.ceil(n / ncols)
    fig, axes = plt.subplots(nrows, ncols, figsize=(ncols * 4, nrows * 3), squeeze=False)

    # Plot each metal
    for idx, metal in enumerate(metals):
        r, c = divmod(idx, ncols)
        ax = axes[r][c]
        sub = df[df['Metal'] == metal]
        ax.plot(sub['Year'], sub['Energy transition (kt)'], marker='o',
                color=energy_color)
        ax.plot(sub['Year'], sub['Rest of the economy (kt)'], marker='s',
                color=rest_color)
        ax.set_title(metal)
        ax.set_xlabel('Year')
        ax.set_ylabel('Demand (kt)')

    # Prepare legend handles
    handles = [
        Line2D([0], [0], color=energy_color, marker='o', label='Energy transition'),
        Line2D([0], [0], color=rest_color, marker='s', label='Rest of the economy')
    ]

    # Hide unused subplots and place legend in the first empty spot
    for idx in range(n, nrows * ncols):
        r, c = divmod(idx, ncols)
        axes[r][c].axis('off')
        # place legend in that first empty subplot
        # axes[r][c].legend(handles=handles, loc='lower right', frameon=False)

        # after — framed and larger
        legend = axes[r][c].legend(
            handles=handles,
            loc='lower right',
            frameon=True,  # turn the box on
            edgecolor='black',  # box border color
            facecolor='white',  # box fill
            fontsize=12,  # larger text
            markerscale=1.5,  # bigger markers
            handlelength=2.0,  # longer line samples
            borderpad=1.0  # space between box and content
        )
        legend.get_frame().set_linewidth(1.0)  # thicker frame line
        break  # only use the first empty spot

    plt.tight_layout()

    # Save both PDF and PNG at high resolution
    if save_path:
        fig.savefig(f"{save_path}.pdf", format='pdf', dpi=600)
        fig.savefig(f"{save_path}.png", format='png', dpi=600)

    if show:
        plt.show()

    plt.close()


def plot_all_metals_subplots_damage(df_nze, df_ssp2, impact_type, save_path=None, ncols=4):
    """
    Multi-panel plot comparing NZE vs SSP2 for each metal, with NZE aggregated over all technologies.
    Fixes: enlarged legend and avoids drawing an empty grid cell.
    """
    # Aggregate NZE over all technologies

    rcParams['pdf.fonttype'] = 42
    rcParams['ps.fonttype'] = 42
    rcParams['font.family'] = 'arial'
    rcParams['font.size'] = 10
    rcParams['axes.labelsize'] = 10
    rcParams['legend.fontsize'] = 9
    rcParams['xtick.labelsize'] = 9
    rcParams['ytick.labelsize'] = 9
    rcParams['axes.titlesize'] = 12
    rcParams['text.usetex'] = False

    df_nze_agg = df_nze.groupby(["Year", "Metal"])[impact_type].sum().reset_index()
    df_ssp2_agg = df_ssp2.groupby(["Year", "Metal"])[impact_type].sum().reset_index()

    df_nze_agg["Scenario"] = "Energy transition"
    df_ssp2_agg["Scenario"] = "Rest of economy"

    df_all = pd.concat([df_nze_agg, df_ssp2_agg], ignore_index=True)

    # Only keep metals present in both scenarios
    metal_counts = df_all.groupby(["Metal", "Scenario"]).size().unstack().dropna()
    common_metals = metal_counts.index.tolist()
    df_all = df_all[df_all["Metal"].isin(common_metals)]

    # Global figure setup
    metals = sorted(df_all["Metal"].unique())
    n = len(metals)
    nrows = math.ceil(n / ncols)
    fig, axes = plt.subplots(nrows, ncols, figsize=(ncols * 4, nrows * 2.8), squeeze=False)

    # Plot per metal
    for idx, metal in enumerate(metals):
        r, c = divmod(idx, ncols)
        ax = axes[r][c]
        sub = df_all[df_all["Metal"] == metal]
        for scenario, marker, color in zip(["Energy transition", "Rest of economy"],
                                           ['o', 's'],
                                           ['#31a354', '#de2d26']):
            scenario_data = sub[sub["Scenario"] == scenario]
            ax.plot(scenario_data["Year"], scenario_data[impact_type],
                    label=scenario, marker=marker, color=color, linewidth=1.5)
        ax.set_title(metal)
        ax.set_xlabel('')
        ax.set_ylabel(impact_type if idx % ncols == 0 else "")

    # Remove all unused subplots
    for idx in range(n, nrows * ncols):
        r, c = divmod(idx, ncols)
        fig.delaxes(axes[r][c])

    # Create big legend outside the grid
    fig.legend(
        handles=[
            Line2D([0], [0], color='#31a354', marker='o', label='Energy transition'),
            Line2D([0], [0], color='#de2d26', marker='s', label='Rest of the economy')
        ],
        loc="lower center", ncol=2, frameon=True, edgecolor='black',
        facecolor='white', fontsize=12, markerscale=1.8,
        handlelength=2.5, borderpad=1.2
    )

    plt.tight_layout(rect=[0, 0.05, 1, 1])  # leave space at bottom for legend

    # Save
    if save_path:
        fig.savefig(f"{save_path}.pdf", format='pdf', dpi=600)
        fig.savefig(f"{save_path}.png", format='png', dpi=600)

    plt.show()


def plot_stacked_overlay_subplot(df_nze, df_ssp2,
                              group_by="Metal",
                              value_cols=["Total ecosystem quality", "Total human health"],
                              titles=["EQ damage by metal", "HH damage by metal"],
                              y_labels=["PDF·m²·yr", "DALY"],
                              color_palette="tab20",
                              custom_colors=None,
                              nze_color="#000000",
                              threshold=0.01,
                              save_path=None):

    rcParams['pdf.fonttype'] = 42
    rcParams['ps.fonttype'] = 42
    rcParams['font.family'] = 'arial'
    rcParams['font.size'] = 10
    rcParams['axes.labelsize'] = 10
    rcParams['legend.fontsize'] = 9
    rcParams['xtick.labelsize'] = 9
    rcParams['ytick.labelsize'] = 9
    rcParams['axes.titlesize'] = 12
    rcParams['text.usetex'] = False

    fig, axes = plt.subplots(2, 1, figsize=(8, 7), sharex=True)
    plt.subplots_adjust(hspace=0.3)

    all_handles = []
    all_labels = []

    for idx, (value_col, title, y_label) in enumerate(zip(value_cols, titles, y_labels)):
        ax = axes[idx]

        df_nze_ = df_nze.copy()
        df_ssp2_ = df_ssp2.copy()
        df_nze_["Scenario"] = "Energy transition"
        df_ssp2_["Scenario"] = "Rest of economy"
        df_all = pd.concat([df_nze_, df_ssp2_])

        total_contributions = df_all.groupby(group_by)[value_col].sum()
        significant = total_contributions[total_contributions / total_contributions.sum() >= threshold].index
        df_all[group_by] = df_all[group_by].apply(lambda x: x if x in significant else "Others")

        df_nze_ = df_all[df_all["Scenario"] == "Energy transition"]
        df_ssp2_ = df_all[df_all["Scenario"] == "Rest of economy"]

        df_ssp2_pivot = df_ssp2_.groupby(["Year", group_by])[value_col].sum().reset_index() \
            .pivot(index="Year", columns=group_by, values=value_col).fillna(0)
        ssp2_sorted_cols = df_ssp2_pivot.sum().sort_values(ascending=False).index
        df_ssp2_pivot = df_ssp2_pivot[ssp2_sorted_cols]

        df_nze_total = df_nze_.groupby("Year")[value_col].sum().reset_index()

        metals = df_ssp2_pivot.columns
        if custom_colors:
            color_dict = {m: custom_colors.get(m, "gray") for m in metals}
        else:
            cmap = cm.get_cmap(color_palette, len(metals))
            color_dict = {m: cmap(i) for i, m in enumerate(metals)}

        x_years = df_nze_total["Year"].to_numpy(dtype=np.float64)
        ssp2_bottom = np.zeros(len(df_ssp2_pivot))

        for metal in ssp2_sorted_cols:
            y = df_ssp2_pivot[metal].to_numpy(dtype=np.float64)
            patch = ax.fill_between(df_ssp2_pivot.index, ssp2_bottom, ssp2_bottom + y,
                                    color=color_dict[metal], alpha=0.8, label=metal)
            ssp2_bottom += y

        y1_bottom = ssp2_bottom
        y2_top = y1_bottom + df_nze_total[value_col].to_numpy(dtype=np.float64)
        ax.fill_between(x_years, y1_bottom, y2_top, color=nze_color, alpha=0.8, label="Energy transition")
        ax.plot(x_years, y1_bottom, color='black', linewidth=1.0)

        ax.set_title(title, fontsize=11)
        ax.set_ylabel(y_label)
        ax.tick_params(labelsize=8)
        ax.tick_params(labelbottom=True)
        ax.spines[['top', 'right']].set_visible(False)
        #ax.grid(axis='y', linestyle='--', linewidth=0.5, alpha=0.3)

        # Collect legend entries once
        handles, labels = ax.get_legend_handles_labels()
        all_handles.extend(handles)
        all_labels.extend(labels)

    # Deduplicate legend items
    unique_labels = dict(zip(all_labels, all_handles))  # Keeps last occurrence
    fig.legend(unique_labels.values(), unique_labels.keys(),
               loc='lower center', bbox_to_anchor=(0.5, -0.08),
               ncol=3, fontsize=10)

    axes[-1].set_xlabel("")

    if save_path:
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        fig.savefig(f"{save_path}.pdf", format="pdf", dpi=600, bbox_inches='tight')
        fig.savefig(f"{save_path}.png", format="png", dpi=600, bbox_inches='tight')

    plt.tight_layout(rect=[0, 0.05, 1, 1])
    plt.show()

# ---------------------------------------------------------------------------
# Energy transition (ET) vs rest of the economy (ROE)
# ---------------------------------------------------------------------------
ROE_COLOR = "#C8C8C8"


def _et_roe_by_metal(df_et, df_roe, value_col):
    """Year x Metal tables of ET and ROE impacts, aligned on the same years and metals."""
    et = df_et.groupby(["Year", "Metal"])[value_col].sum().unstack(fill_value=0)
    roe = df_roe.groupby(["Year", "Metal"])[value_col].sum().unstack(fill_value=0)
    idx = et.index.union(roe.index)
    cols = et.columns.union(roe.columns)
    return (et.reindex(index=idx, columns=cols, fill_value=0).astype(float),
            roe.reindex(index=idx, columns=cols, fill_value=0).astype(float))


def _fold_others(pivot, keep):
    """Keep the given columns, sum the rest into 'Others'."""
    out = pivot[list(keep)].copy()
    rest = [c for c in pivot.columns if c not in keep]
    if rest:
        out["Others"] = pivot[rest].sum(axis=1)
    return out


def _tint(color, amount=0.55):
    """Mix a color with white (amount = share of white)."""
    from matplotlib.colors import to_rgb
    r, g, b = to_rgb(color)
    return (r + (1 - r) * amount, g + (1 - g) * amount, b + (1 - b) * amount)


ET_HATCH = "////"


def _panel_title(ax, title, subtitle):
    """Left-aligned panel title with an explanatory line below, above the axis multiplier (1e12)."""
    ax.set_title(title, loc="left", fontsize=12, pad=32)
    ax.annotate(subtitle, xy=(0, 1), xycoords="axes fraction", xytext=(0, 18), textcoords="offset points",
                ha="left", va="bottom", fontsize=9.5, color="#555555")


def plot_et_vs_roe_overview(df_et, df_roe,
                            value_cols=("Total ecosystem quality", "Total human health"),
                            row_titles=("Ecosystem quality", "Human health"),
                            units=("PDF·m²·yr", "DALY"),
                            metal_colors=None,
                            top_n_area=8,
                            top_n_bars=10,
                            save_path=None,
                            show=True):
    """
    Figure 1 - energy transition (ET) vs rest of the economy (ROE), one row per damage category.

    Both parts are split by metal, with the same color per metal:
    ROE = light tint of the metal color, ET = full color with hatching,
    and a thick black line at the ROE / ET boundary.

    Left : annual damage, ROE stacked at the bottom and ET on top; ET share of the
           total written above each year.
    Right: cumulative damage per metal; ET segment starts at 0 (common baseline),
           ROE segment follows; ET share of each metal's total at the bar end.

    ET and ROE are assumed to be disjoint (total = ET + ROE).
    """
    metal_colors = metal_colors or {}
    color_of = lambda m: metal_colors.get(m, "#999999")
    rc = {"hatch.linewidth": 0.6, "hatch.color": "white"}

    with plt.rc_context(rc):
        fig, axes = plt.subplots(len(value_cols), 2, figsize=(12.5, 4.4 * len(value_cols)),
                                 gridspec_kw={"width_ratios": [1.25, 1]})
        axes = np.atleast_2d(axes)
        letters = iter("abcdefgh")
        metals_in_legend = []

        for row, (col, row_title, unit) in enumerate(zip(value_cols, row_titles, units)):
            et, roe = _et_roe_by_metal(df_et, df_roe, col)
            years = et.index.to_numpy(dtype=float)
            first, last = int(years.min()), int(years.max())
            cum_et, cum_roe = _cumulate(et), _cumulate(roe)
            cum_tot = cum_et + cum_roe

            # ---- Left: annual time series ----------------------------------
            ax = axes[row, 0]
            keep = cum_tot.sort_values(ascending=False).index[:top_n_area]
            et_area, roe_area = _fold_others(et, keep), _fold_others(roe, keep)
            order = list(roe_area.sum().sort_values(ascending=False).index.drop("Others", errors="ignore"))
            order += ["Others"] if "Others" in roe_area.columns else []
            for m in order:
                if m not in metals_in_legend:
                    metals_in_legend.append(m)

            bottom = np.zeros(len(years))
            for m in order:                               # ROE, light tints
                y = roe_area[m].to_numpy()
                ax.fill_between(years, bottom, bottom + y, facecolor=_tint(color_of(m)),
                                edgecolor="white", linewidth=0.4)
                bottom = bottom + y
            roe_top = bottom.copy()
            for m in order:                               # ET, full color + hatch
                y = et_area[m].to_numpy()
                ax.fill_between(years, bottom, bottom + y, facecolor=color_of(m),
                                hatch=ET_HATCH, edgecolor="white", linewidth=0.0)
                bottom = bottom + y
            ax.plot(years, roe_top, color="black", linewidth=2.0)   # ROE / ET boundary
            ax.plot(years, bottom, color="black", linewidth=0.6)

            share = et.sum(axis=1).to_numpy() / bottom * 100
            for i, (x, top, s) in enumerate(zip(years, bottom, share)):
                ha = "left" if i == 0 else "right" if i == len(years) - 1 else "center"
                ax.annotate(f"{s:.0f}%", (x, top), xytext=(3 if i == 0 else 0, 4), textcoords="offset points",
                            ha=ha, va="bottom", fontsize=8, color="#333333")
            ax.set_ylim(0, bottom.max() * 1.12)
            ax.set_xlim(years.min(), years.max())
            ax.set_xticks(years)
            ax.set_xticklabels([int(y) for y in years])
            ax.set_ylabel(f"{row_title} damage ({unit} per year)")
            _panel_title(ax, f"({next(letters)}) {row_title} – annual damage",
                         "%: share of the energy transition in the total damage of the year")

            # ---- Right: cumulative per metal -------------------------------
            ax = axes[row, 1]
            top_bar = cum_tot.sort_values(ascending=False).index[:top_n_bars]
            bars = pd.DataFrame({"ET": cum_et, "ROE": cum_roe})
            others = bars.drop(index=top_bar).sum()
            bars = bars.loc[top_bar]
            if others.sum() > 0:
                bars.loc["Others"] = others
            bars = bars.iloc[::-1]  # largest on top
            for m in bars.index:
                if m not in metals_in_legend:
                    metals_in_legend.append(m)

            ypos = np.arange(len(bars))
            ax.barh(ypos, bars["ET"], color=[color_of(m) for m in bars.index], hatch=ET_HATCH,
                    edgecolor="white", linewidth=0.0, height=0.7)
            ax.barh(ypos, bars["ROE"], left=bars["ET"], color=[_tint(color_of(m)) for m in bars.index],
                    edgecolor="white", linewidth=0.0, height=0.7)
            totals = bars.sum(axis=1)
            for y, (m, r) in zip(ypos, bars.iterrows()):
                ax.plot([r["ET"]] * 2, [y - 0.35, y + 0.35], color="black", linewidth=1.5)
                s = r["ET"] / totals[m] * 100 if totals[m] > 0 else 0
                ax.annotate(f"{s:.0f}%", (totals[m], y), xytext=(3, 0), textcoords="offset points",
                            ha="left", va="center", fontsize=8, color="#333333")
            ax.set_yticks(ypos)
            ax.set_yticklabels(bars.index)
            ax.set_xlim(0, totals.max() * 1.12)
            ax.set_xlabel(f"Cumulative damage {first}–{last} ({unit})")
            _panel_title(ax, f"({next(letters)}) {row_title} – cumulative damage by metal",
                         "%: share of the energy transition in the total damage of the metal")

            for a in axes[row]:
                a.spines[["top", "right"]].set_visible(False)
            axes[row, 0].grid(axis="y", linestyle="--", linewidth=0.5, alpha=0.4)
            axes[row, 1].grid(axis="x", linestyle="--", linewidth=0.5, alpha=0.4)

        # Two separate legends: part of the economy (style) on the left, metals (color) on the right
        from matplotlib.patches import Patch
        style = [Patch(facecolor="#777777", hatch=ET_HATCH, edgecolor="white", linewidth=0,
                       label="Energy transition (dark, hatched)"),
                 Patch(facecolor=_tint("#777777"), label="Rest of the economy (light)"),
                 Line2D([0], [0], color="black", linewidth=2, label="Boundary between the two")]
        metal_patches = [Patch(facecolor=color_of(m), label=m) for m in metals_in_legend]
        metal_patches.sort(key=lambda h: h.get_label() == "Others")  # "Others" last
        fig.tight_layout(h_pad=2)
        for handles, title, x, ncol in ((style, "Origin of the metal demand", 0.03, 1),
                                        (metal_patches, "Metal", 0.40, 4)):
            leg = fig.legend(handles=handles, title=title, loc="upper left", bbox_to_anchor=(x, -0.01),
                             ncol=ncol, frameon=False, fontsize=13, title_fontproperties={"size": 13, "weight": "bold"},
                             handlelength=2.2, handleheight=1.1, labelspacing=0.6, columnspacing=1.6)
            leg._legend_box.align = "left"
        fig.add_artist(Line2D([0.375, 0.375], [-0.025, -0.135], color="#BBBBBB", linewidth=1,
                              transform=fig.transFigure))

        if save_path:
            os.makedirs(os.path.dirname(save_path), exist_ok=True)
            fig.savefig(f"{save_path}.pdf", dpi=600, bbox_inches="tight")
            fig.savefig(f"{save_path}.png", dpi=600, bbox_inches="tight")
    if show:
        plt.show()
    else:
        plt.close(fig)
    return fig


def demand_long(df_demand, scenario=None, value_col="Demand (kt)", rename=None):
    """Wide demand sheet (one column per year, kt) -> long table Year / Metal / value_col,
    usable by the ET vs ROE functions in place of an LCA result table."""
    d = df_demand if scenario is None else df_demand[df_demand["Scenario"] == scenario]
    years = [c for c in d.columns if str(c).isdigit()]
    out = d.melt(id_vars=["Metal"], value_vars=years, var_name="Year", value_name=value_col)
    out["Year"] = out["Year"].astype(int)
    if rename:
        out["Metal"] = out["Metal"].replace(rename)
    return out.groupby(["Year", "Metal"], as_index=False)[value_col].sum()


def _share_tables(df_et, df_roe, col):
    """ET share (%) per year x metal, cumulative ET share per metal, and the tables themselves."""
    et, roe = _et_roe_by_metal(df_et, df_roe, col)
    cum_et, cum_roe = _cumulate(et), _cumulate(roe)
    with np.errstate(divide="ignore", invalid="ignore"):
        share = et / (et + roe) * 100
        cum_share = cum_et / (cum_et + cum_roe) * 100
    return share, cum_share, cum_et, et, roe


def _save_show(fig, save_path, show):
    if save_path:
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        fig.savefig(f"{save_path}.pdf", dpi=600, bbox_inches="tight")
        fig.savefig(f"{save_path}.png", dpi=600, bbox_inches="tight")
    if show:
        plt.show()
    else:
        plt.close(fig)


def plot_et_share_heatmap(df_et, df_roe,
                          value_cols=("Total ecosystem quality", "Total human health"),
                          titles=("Ecosystem quality", "Human health"),
                          top_n=None,
                          cmap="Blues",
                          save_path=None,
                          show=True):
    """
    Figure 2 - share (%) of each metal's damage caused by the energy transition,
    ET / (ET + ROE), per year and cumulated over the period (last column, bold).

    Rows: every metal with an ET damage (or the top_n by cumulative ET damage), in one
    order shared by all panels: by cumulative ET share of the first value_col.
    """
    tabs = {c: _share_tables(df_et, df_roe, c) for c in value_cols}
    cum_et0 = tabs[value_cols[0]][2]
    metals = cum_et0[cum_et0 > 0].sort_values(ascending=False).index
    if top_n:
        metals = metals[:top_n]
    order = tabs[value_cols[0]][1][metals].sort_values(ascending=False).index
    n = len(order)

    fig, axes = plt.subplots(1, len(value_cols), figsize=(3.6 * len(value_cols) + 1.6, 0.19 * n + 1.3),
                             sharey=True, layout="constrained")
    axes = np.atleast_1d(axes)
    for ax, col, title in zip(axes, value_cols, titles):
        share, cum_share = tabs[col][0], tabs[col][1]
        years = [int(y) for y in share.index]
        table = share.reindex(columns=order).T
        table["cum"] = cum_share.reindex(order)
        data = table.to_numpy(dtype=float)
        im = ax.imshow(data, cmap=cmap, vmin=0, vmax=100, aspect="auto")
        for i in range(data.shape[0]):
            for j in range(data.shape[1]):
                v = data[i, j]
                if np.isnan(v):
                    continue
                ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=6,
                        color="white" if v > 60 else "#333333",
                        fontweight="bold" if j == data.shape[1] - 1 else "normal")
        ax.axvline(data.shape[1] - 1.5, color="white", linewidth=2.5)
        ax.set_xticks(range(data.shape[1]))
        ax.set_xticklabels([str(y) for y in years] + [f"{years[0]}–\n{years[-1]}"], fontsize=7)
        ax.xaxis.tick_top()
        ax.set_yticks(range(n))
        ax.set_yticklabels(order, fontsize=7.5)
        ax.tick_params(length=0)
        for s in ax.spines.values():
            s.set_visible(False)
        ax.set_title(title, loc="left", fontsize=10)

    cbar = fig.colorbar(im, ax=axes.tolist(), shrink=0.5, aspect=30)
    cbar.set_label("Share of the energy transition in the total damage of the metal (%)\n"
                   "(total = energy transition + rest of the economy)", fontsize=8)
    cbar.ax.tick_params(labelsize=7)
    cbar.outline.set_visible(False)
    _save_show(fig, save_path, show)
    return fig


def plot_roe_projection_comparison(df_et, roe_projections,
                                   value_cols=("Total ecosystem quality", "Total human health"),
                                   row_titles=("Ecosystem quality", "Human health"),
                                   units=("PDF·m²·yr", "DALY"),
                                   demand_et=None, demand_roe=None,
                                   demand_col="Demand (kt)",
                                   et_color="#D55E00",
                                   roe_color="#4D4D4D",
                                   save_path=None,
                                   show=True):
    """
    Figure 3 - sensitivity to the projection of the rest of the economy (ROE).

    roe_projections: dict {label: LCA result df}, two entries, e.g.
        {"GDP-based": df_ssp2_damage_gdp, "Population-based": df_ssp2_damage_pop}
        The first is drawn solid / filled markers, the second dashed / open markers.
    demand_et, demand_roe (optional): demand in long format (see demand_long), demand_roe a
        dict with the same keys as roe_projections. Adds a first row for the metal demand.

    One row per indicator (demand, then each damage category):
      left : annual values of ROE under each projection, and of ET
      right: ET share of the total, ET / (ET + ROE), per year; thin lines = cumulative share
    """
    labels = list(roe_projections)
    if len(labels) != 2:
        raise ValueError("roe_projections must hold exactly two projections")
    styles = {labels[0]: dict(ls="-", mfc=None), labels[1]: dict(ls="--", mfc="white")}

    rows = []
    if demand_et is not None and demand_roe is not None:
        rows.append(dict(et=demand_et, roe=demand_roe, col=demand_col, title="Metal demand",
                         ylabel="Demand (kt per year)"))
    for col, t, u in zip(value_cols, row_titles, units):
        rows.append(dict(et=df_et, roe=roe_projections, col=col, title=t,
                         ylabel=f"{t} damage ({u} per year)"))

    fig, axes = plt.subplots(len(rows), 2, figsize=(11, 3.6 * len(rows)))
    axes = np.atleast_2d(axes)
    letters = iter("abcdefghij")

    for r, row in enumerate(rows):
        tables = {lab: _et_roe_by_metal(row["et"], row["roe"][lab], row["col"]) for lab in labels}
        et = tables[labels[0]][0]
        years = et.index.to_numpy(dtype=float)
        et_tot = et.sum(axis=1).to_numpy()
        roe_tot = {lab: tables[lab][1].sum(axis=1).to_numpy() for lab in labels}

        # ---- annual values ------------------------------------------------
        ax = axes[r, 0]
        ax.fill_between(years, roe_tot[labels[0]], roe_tot[labels[1]], color=roe_color, alpha=0.12, lw=0)
        for lab in labels:
            st = styles[lab]
            ax.plot(years, roe_tot[lab], color=roe_color, ls=st["ls"], marker="o",
                    mfc=st["mfc"] or roe_color, ms=4, lw=1.8)
        ax.plot(years, et_tot, color=et_color, lw=1.8, marker="s", ms=4)
        ax.annotate("Rest of the economy", (years[-1], max(roe_tot[l][-1] for l in labels)), xytext=(-4, 6),
                    textcoords="offset points", ha="right", va="bottom", fontsize=8, color="#333333")
        ax.annotate("Energy transition", (years[-1], et_tot[-1]), xytext=(-4, 6),
                    textcoords="offset points", ha="right", va="bottom", fontsize=8, color="#333333")
        ax.set_ylim(0, max(max(v.max() for v in roe_tot.values()), et_tot.max()) * 1.1)
        ax.set_ylabel(row["ylabel"])
        ax.set_title(f"({next(letters)}) {row['title']} – annual", loc="left", fontsize=11)

        # ---- ET share -----------------------------------------------------
        ax = axes[r, 1]
        for lab in labels:
            st = styles[lab]
            share = et_tot / (et_tot + roe_tot[lab]) * 100
            ax.plot(years, share, color=et_color, ls=st["ls"], marker="o",
                    mfc=st["mfc"] or et_color, ms=4, lw=1.8)
            ax.annotate(f"{share[-1]:.0f}%", (years[-1], share[-1]), xytext=(4, 0),
                        textcoords="offset points", ha="left", va="center", fontsize=8, color="#333333")
            ce, cr = _cumulate(et.sum(axis=1)), _cumulate(tables[lab][1].sum(axis=1))
            cum_share = ce / (ce + cr) * 100
            ax.axhline(cum_share, color=et_color, ls=st["ls"], lw=0.8, alpha=0.5)
            ax.annotate(f"{years[0]:.0f}–{years[-1]:.0f}: {cum_share:.0f}%", (years[0], cum_share), xytext=(2, 3),
                        textcoords="offset points", ha="left", va="bottom", fontsize=7.5, color="#555555")
        ax.set_ylim(0, None)
        ax.set_ylabel("Energy transition share of the total (%)")
        ax.set_title(f"({next(letters)}) {row['title']} – share of the energy transition", loc="left", fontsize=11)

        for a in axes[r]:
            a.set_xticks(years)
            a.set_xticklabels([int(y) for y in years])
            a.set_xlim(years.min() - 1, years.max() + 2.5)
            a.spines[["top", "right"]].set_visible(False)
            a.grid(axis="y", linestyle="--", linewidth=0.5, alpha=0.4)

    handles = [
        Line2D([0], [0], color="#777777", ls="-", marker="o", lw=1.8,
               label=f"{labels[0]} projection of the rest of the economy"),
        Line2D([0], [0], color="#777777", ls="--", marker="o", mfc="white", lw=1.8,
               label=f"{labels[1]} projection of the rest of the economy"),
        Line2D([0], [0], color=roe_color, lw=1.8, label="Rest of the economy"),
        Line2D([0], [0], color=et_color, lw=1.8, marker="s", label="Energy transition"),
    ]
    fig.legend(handles=handles, loc="lower center", ncol=2, frameon=False, bbox_to_anchor=(0.5, -0.01),
               fontsize=11)
    fig.tight_layout(rect=[0, 0.055, 1, 1])
    _save_show(fig, save_path, show)
    return fig


def plot_roe_projection_by_metal(df_et, roe_projections,
                                 value_cols=("Total ecosystem quality", "Total human health"),
                                 col_titles=("Ecosystem quality", "Human health"),
                                 demand_et=None, demand_roe=None,
                                 demand_col="Demand (kt)",
                                 et_color="#D55E00",
                                 save_path=None,
                                 show=True):
    """
    Figure 3b - cumulative ET share, ET / (ET + ROE), of every metal under the two ROE
    projections (filled = first, open = second), for the demand (optional) and each damage.
    One metal order shared by all panels: by ET share of the first panel, second projection.
    """
    labels = list(roe_projections)
    panels = []
    if demand_et is not None and demand_roe is not None:
        panels.append(("Metal demand", demand_et, demand_roe, demand_col))
    panels += [(t, df_et, roe_projections, c) for c, t in zip(value_cols, col_titles)]

    shares = []
    for title, et_df, roe_d, col in panels:
        sh = {lab: _share_tables(et_df, roe_d[lab], col) for lab in labels}
        shares.append((title, {lab: sh[lab][1] for lab in labels}, sh[labels[0]][2]))

    first_year, last_year = int(df_et["Year"].min()), int(df_et["Year"].max())

    first = shares[0]
    metals = first[2][first[2] > 0].index
    order = first[1][labels[1]].reindex(metals).sort_values().index
    n = len(order)

    fig, axes = plt.subplots(1, len(panels), figsize=(3.3 * len(panels) + 1.2, 0.2 * n + 1.4), sharey=True)
    axes = np.atleast_1d(axes)
    ypos = np.arange(n)
    for ax, (title, sh, _), letter in zip(axes, shares, "abcdef"):
        a0 = sh[labels[0]].reindex(order).to_numpy()
        a1 = sh[labels[1]].reindex(order).to_numpy()
        ax.hlines(ypos, a0, a1, color="#BBBBBB", lw=2)
        ax.plot(a0, ypos, "o", color=et_color, ms=4.5)
        ax.plot(a1, ypos, "o", color=et_color, mfc="white", ms=4.5, mew=1.2)
        ax.set_xlim(0, 102)
        ax.set_ylim(-0.7, n - 0.3)
        ax.set_xlabel(f"Share of the energy transition\nin the {first_year}–{last_year} total (%)", fontsize=9)
        ax.set_title(f"({letter}) {title}", loc="left", fontsize=10)
        ax.grid(axis="x", linestyle="--", linewidth=0.5, alpha=0.4)
        ax.grid(axis="y", linestyle=":", linewidth=0.4, alpha=0.3)
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(axis="y", length=0)
    axes[0].set_yticks(ypos)
    axes[0].set_yticklabels(order, fontsize=8)

    handles = [Line2D([0], [0], marker="o", ls="", color=et_color,
                      label=f"{labels[0]} projection of the rest of the economy"),
               Line2D([0], [0], marker="o", ls="", color=et_color, mfc="white", mew=1.2,
                      label=f"{labels[1]} projection of the rest of the economy")]
    fig.legend(handles=handles, loc="lower center", ncol=2, frameon=False, bbox_to_anchor=(0.5, -0.005))
    fig.tight_layout(rect=[0, 0.035, 1, 1])
    _save_show(fig, save_path, show)
    return fig
