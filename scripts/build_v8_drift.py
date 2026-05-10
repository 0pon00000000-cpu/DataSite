# %% [markdown]
# # Phase 3 · Step 3.1 — V8 White hat · Frey vs AIOE methodological drift
#
# The honest counterpart to V7. Same two metrics (Frey-Osborne 2013 and AIOE
# Felten-Raj-Seamans 2021), same master table, but with every
# honest-by-construction rule applied:
#
#   1. Both axes shown at full range, no truncation.
#   2. Diverging RdBu palette (wage tier as colour, blue = low, red = high).
#   3. Methodology disclosed on the chart (n, ρ, p, sources).
#   4. Neutral descriptive title.
#   5. Annotations span all four quadrants, not cherry-picked.
#   6. Sample size and dropped-NaN count visible.
#
# Closes the T5 gap (Frey vs AIOE drift currently has only V7 black-hat and
# the EDA scratch chart 06_aioe_vs_frey.png as visual support). Pairs with V7
# as the white-hat / black-hat side-by-side that the report's "compare V7 to
# V1" argument implicitly requires.
#
# Output: data_out/figs/V8_drift_frey_vs_aioe.png

# %%
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[1]
MASTER = ROOT / "data_out" / "occupations_master.csv"
OUT = ROOT / "data_out" / "figs"
OUT.mkdir(parents=True, exist_ok=True)

PALETTE = {
    "low":      "#2166AC",
    "mid_low":  "#92C5DE",
    "mid_high": "#F4A582",
    "high":     "#B2182B",
    "neutral":  "#F7F7F7",
    "ink":      "#1A1A1A",
    "grid":     "#E5E5E5",
    "muted":    "#888888",
    "accent":   "#FFB000",
}

mpl.rcParams.update({
    "figure.facecolor":  "white",
    "axes.facecolor":    "white",
    "axes.edgecolor":    PALETTE["ink"],
    "axes.labelcolor":   PALETTE["ink"],
    "axes.titlesize":    14,
    "axes.titleweight":  "bold",
    "axes.titlecolor":   PALETTE["ink"],
    "axes.grid":         True,
    "grid.color":        PALETTE["grid"],
    "grid.linewidth":    0.6,
    "grid.linestyle":    "--",
    "xtick.color":       PALETTE["ink"],
    "ytick.color":       PALETTE["ink"],
    "font.family":       "DejaVu Sans",
    "font.size":         11,
    "savefig.dpi":       150,
    "savefig.bbox":      "tight",
})

# %% Load
m = pd.read_csv(MASTER)
n_full = len(m)
sub = m.dropna(subset=[
    "aioe_score", "frey_osborne_prob", "median_wage_annual", "tot_emp",
]).copy()
n_dropped = n_full - len(sub)
print(f"Sample for V8: {len(sub)} occupations "
      f"({n_dropped} dropped for missing AIOE / Frey / wage / employment)")

# %% Wage tier (matches V1, V5 colour encoding — diverging RdBu by wage)
WAGE_BINS   = [0, 35_000, 60_000, 95_000, np.inf]
WAGE_LABELS = ["< $35K", "$35K – $60K", "$60K – $95K", "> $95K"]
WAGE_COLORS = [PALETTE["low"], PALETTE["mid_low"],
               PALETTE["mid_high"], PALETTE["high"]]
sub["wage_tier"] = pd.cut(sub["median_wage_annual"],
                          bins=WAGE_BINS, labels=WAGE_LABELS, right=False)

# %% Statistics — printed on the chart, not hidden
rho, pval = spearmanr(sub["aioe_score"], sub["frey_osborne_prob"])
print(f"Spearman rho(AIOE, Frey) = {rho:+.3f}   p = {pval:.2e}   n = {len(sub)}")

# Employment-weighted Pearson (sanity check, reported in caption only)
w = sub["tot_emp"].values.astype(float)
x = sub["frey_osborne_prob"].values
y = sub["aioe_score"].values
xm = np.average(x, weights=w); ym = np.average(y, weights=w)
cov = np.average((x - xm) * (y - ym), weights=w)
sx  = np.sqrt(np.average((x - xm)**2, weights=w))
sy  = np.sqrt(np.average((y - ym)**2, weights=w))
r_emp_w = cov / (sx * sy)
print(f"Employment-weighted Pearson r = {r_emp_w:+.3f}")

# %% Plot
fig, ax = plt.subplots(figsize=(12, 7.5))

# Reference lines defining the four quadrants
ax.axhline(0.0, color=PALETTE["ink"], lw=1.0, alpha=0.5, zorder=1)
ax.axvline(0.5, color=PALETTE["ink"], lw=1.0, alpha=0.5, zorder=1)

# Quadrant background tints (very faint — guide the eye, don't dominate)
ax.axhspan(0,   3.5, xmin=0.5, xmax=1.0, color=PALETTE["high"],
           alpha=0.04, zorder=0)
ax.axhspan(-3.5, 0,  xmin=0.0, xmax=0.5, color=PALETTE["low"],
           alpha=0.04, zorder=0)

# Bubble sizes ∝ employment (sqrt-scaled so giants don't swamp the panel)
sizes = (np.sqrt(sub["tot_emp"]) /
         np.sqrt(sub["tot_emp"]).max() * 600 + 12)

# Plot per wage tier so the legend works cleanly
for tier, color in zip(WAGE_LABELS, WAGE_COLORS):
    mask = sub["wage_tier"] == tier
    ax.scatter(
        sub.loc[mask, "frey_osborne_prob"],
        sub.loc[mask, "aioe_score"],
        s=sizes[mask],
        color=color,
        alpha=0.72,
        edgecolors=PALETTE["ink"],
        linewidths=0.4,
        label=tier,
        zorder=3,
    )

# Quadrant labels (corner anchors, transparent boxes)
QUAD_LABEL_KW = dict(
    fontsize=9.5, ha="center", va="center", style="italic",
    color=PALETTE["ink"],
    bbox=dict(boxstyle="round,pad=0.4",
              facecolor="white", edgecolor=PALETTE["grid"],
              alpha=0.85, linewidth=0.8),
    zorder=10,
)
# Off-diagonal quadrant labels — these carry the analytical insight.
# The on-diagonal "agree" quadrants are self-explanatory from the axes,
# so we omit those labels to avoid clutter.
ax.text(0.62, 3.22,
        "Frey 2013 MISSED these  →  LLM-era cognitive jobs",
        ha="center", va="center", style="italic", fontsize=10,
        color=PALETTE["high"], fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.4",
                  facecolor="white", edgecolor=PALETTE["high"],
                  alpha=0.95, linewidth=0.8),
        zorder=10)
ax.text(0.40, -3.22,
        "Frey 2013 OVER-RATED these  →  2013 robotics-era prediction",
        ha="center", va="center", style="italic", fontsize=10,
        color=PALETTE["low"], fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.4",
                  facecolor="white", edgecolor=PALETTE["low"],
                  alpha=0.95, linewidth=0.8),
        zorder=10)

# %% Annotations — pick representative occupations from each off-diagonal
# quadrant (the rank-flippers). Honest selection: top-employment first,
# then most-extreme disagreement.
def short(t: str, n: int = 32) -> str:
    if len(t) <= n:
        return t
    return t[:n].rsplit(" ", 1)[0].rstrip(",") + "…"

# Top-left: high AIOE, low Frey  →  Frey 2013 missed these
missed = (sub.query("aioe_score >= 1.2 and frey_osborne_prob <= 0.20")
              .nlargest(3, "tot_emp"))
# Bottom-right: low AIOE, high Frey  →  Frey 2013 over-rated these
overrated = (sub.query("aioe_score <= -0.5 and frey_osborne_prob >= 0.85")
                 .nlargest(3, "tot_emp"))
# Top-right: both agree high
agree_high = (sub.query("aioe_score >= 1.2 and frey_osborne_prob >= 0.6")
                  .nlargest(2, "tot_emp"))
# Bottom-left: both agree low
agree_low = (sub.query("aioe_score <= -1.0 and frey_osborne_prob <= 0.20")
                 .nlargest(2, "tot_emp"))

annot_specs = [
    # (frame, dx, dy, ha, va, color)
    *[(r, +0.05, +0.30, "left",  "bottom", PALETTE["high"]) for _, r in missed.iterrows()],
    *[(r, -0.05, -0.30, "right", "top",    PALETTE["low"])  for _, r in overrated.iterrows()],
    *[(r, -0.04, +0.28, "right", "bottom", PALETTE["ink"])  for _, r in agree_high.iterrows()],
    *[(r, +0.04, -0.28, "left",  "top",    PALETTE["ink"])  for _, r in agree_low.iterrows()],
]

for r, dx, dy, ha, va, color in annot_specs:
    ax.annotate(
        short(r["occ_title"]),
        xy=(r["frey_osborne_prob"], r["aioe_score"]),
        xytext=(r["frey_osborne_prob"] + dx, r["aioe_score"] + dy),
        textcoords="data",
        ha=ha, va=va,
        fontsize=8.5, color=color, fontweight="bold",
        arrowprops=dict(arrowstyle="-",
                        color=color, lw=0.7, alpha=0.6),
        zorder=11,
    )

# %% Statistics box (top-left corner — visible, not hidden)
stats_txt = (
    f"Spearman ρ = {rho:+.3f}\n"
    f"p ≈ {pval:.0e}\n"
    f"n = {len(sub)} occupations\n"
    f"emp-weighted Pearson r = {r_emp_w:+.3f}"
)
ax.text(0.012, 0.985, stats_txt,
        transform=ax.transAxes, ha="left", va="top",
        fontsize=9.5, color=PALETTE["ink"], fontweight="bold",
        family="DejaVu Sans Mono",
        bbox=dict(boxstyle="round,pad=0.5", facecolor=PALETTE["neutral"],
                  edgecolor=PALETTE["ink"], linewidth=0.8, alpha=0.95),
        zorder=12)

# %% Axes & labels
ax.set_xlim(-0.02, 1.02)
ax.set_ylim(-3.5, 3.5)
ax.set_xlabel(
    "Frey-Osborne automation probability (2013, pre-LLM)",
    fontsize=11.5,
)
ax.set_ylabel(
    "AIOE z-score (Felten, Raj & Seamans 2021, post-2019 benchmark)",
    fontsize=11.5,
)

ax.set_title(
    "Two metrics, two eras: where Frey 2013 and AIOE 2021 disagree about AI exposure\n"
    "Each dot is a U.S. occupation · bubble area ∝ employment · colour = median wage tier",
    pad=14, loc="left",
)

# Legend: wage tier
legend_handles = [
    Line2D([0], [0], marker="o", linestyle="",
           markerfacecolor=c, markeredgecolor=PALETTE["ink"],
           markeredgewidth=0.4, markersize=9, label=lab, alpha=0.85)
    for lab, c in zip(WAGE_LABELS, WAGE_COLORS)
]
leg = ax.legend(
    handles=legend_handles, title="Median annual wage",
    loc="lower right", frameon=True, framealpha=0.95,
    fontsize=9, title_fontsize=9.5,
)
leg.get_frame().set_edgecolor(PALETTE["grid"])

for s in ["top", "right"]:
    ax.spines[s].set_visible(False)

# %% Methodological note (bottom — the white-hat transparency requirement)
note = (
    "Methodology: 686 U.S. occupations with non-null AIOE, Frey-Osborne probability, median wage and employment "
    f"({n_dropped} dropped). Spearman ρ tests rank correlation between the two exposure metrics. "
    "Both are exposure scores — neither is a measure of automation that has occurred. "
    "Frey-Osborne (2013) reflects pre-LLM robotics and classical-ML capabilities; AIOE (Felten et al., 2021) "
    "reflects the EAI 2019–2021 benchmark covering language, code, and judgement. The negative correlation is "
    "the methodological-drift signal interpreted in the report § 'Frey 2013 tells the opposite story'. "
    "Sources: BLS OEWS May 2024 (employment, wages); Felten, Raj & Seamans (2021); Frey & Osborne (2013)."
)
fig.text(0.012, 0.005, note, fontsize=8.3, color="#555", style="italic", wrap=True)

fig.tight_layout(rect=(0, 0.05, 1, 1))
out_png = OUT / "V8_drift_frey_vs_aioe.png"
fig.savefig(out_png)
plt.close(fig)
print(f"Wrote {out_png}  ({out_png.stat().st_size / 1024:.1f} KB)")
