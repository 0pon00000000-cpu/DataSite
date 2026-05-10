# %% [markdown]
# # Phase 3 · Step 3.1 — V5 Creative viz (Matplotlib)
#
# Occupation Risk Landscape: AIOE × wage scatter with diagonal-gradient
# background encoding the joint exposure-wage space. Bottom-left fades to
# deep blue (shielded floor), top-right fades to deep red (exposure zone).
# Off-diagonal corners stay neutral. The dots are coloured independently by
# AIOE tier so the "vulnerability zone" emptiness is the visible argument.
#
# Pipeline §3.1 V5 spec: "Matplotlib scatter con sfondo gradiente diagonale".
# Output:  data_out/figs/V5_creative_landscape.png

# %%
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgba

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
    "axes.grid":         False,
    "xtick.color":       PALETTE["ink"],
    "ytick.color":       PALETTE["ink"],
    "font.family":       "DejaVu Sans",
    "font.size":         11,
    "savefig.dpi":       150,
    "savefig.bbox":      "tight",
})

# %%
m = pd.read_csv(MASTER)
sub = m.dropna(subset=["aioe_score", "median_wage_annual", "tot_emp"]).copy()
print(f"Sample: {len(sub)} occupations")

# AIOE tier (z-score thresholds at -1, 0, +1)
def tier(x):
    if x <= -1.0: return "low"
    if x <=  0.0: return "mid_low"
    if x <= +1.0: return "mid_high"
    return "high"
sub["aioe_tier"] = sub["aioe_score"].apply(tier)

# Spearman rho for the corner stat (compute from data, no scipy needed for chart)
from scipy.stats import spearmanr
rho, p = spearmanr(sub["aioe_score"], sub["median_wage_annual"])
n = len(sub)
print(f"Spearman ρ = {rho:+.3f}, p = {p:.2e}, n = {n}")

# %% Build the diagonal-gradient background as a 2-D RGBA array
# Corner colours: BL = aioe_low (deep blue), TR = aioe_high (deep red),
# TL and BR = neutral_mid. Bilinear interpolation between corners.
GRID = 256
xs = np.linspace(0, 1, GRID)   # 0 = left, 1 = right (low → high AIOE)
ys = np.linspace(0, 1, GRID)   # 0 = bottom, 1 = top (low → high wage)
XX, YY = np.meshgrid(xs, ys)

c_BL = np.array(to_rgba(PALETTE["low"]))      # bottom-left
c_TR = np.array(to_rgba(PALETTE["high"]))     # top-right
c_TL = np.array(to_rgba(PALETTE["neutral"]))  # top-left
c_BR = np.array(to_rgba(PALETTE["neutral"]))  # bottom-right

# Bilinear: c(x,y) = (1-x)(1-y) c_BL + x(1-y) c_BR + (1-x)y c_TL + xy c_TR
# Each corner contribution; sum gives the gradient that has solid corners and
# a smooth diagonal feel.
gradient = (
    ((1 - XX) * (1 - YY))[..., None] * c_BL
    +(XX * (1 - YY))[..., None]      * c_BR
    +((1 - XX) * YY)[..., None]      * c_TL
    +(XX * YY)[..., None]            * c_TR
)
# Soften by mixing with a near-white wash so dots remain readable
WHITE = np.array([1.0, 1.0, 1.0, 1.0])
gradient = 0.45 * gradient + 0.55 * WHITE
gradient[..., 3] = 0.85   # overall transparency

# %% Plot
fig, ax = plt.subplots(figsize=(12, 7))

# Background gradient
ax.imshow(
    gradient,
    extent=[-3, 3, np.log10(18000), np.log10(260000)],
    origin="lower", aspect="auto", interpolation="bilinear", zorder=0,
)

# Dots
tier_color = {k: PALETTE[k] for k in ["low", "mid_low", "mid_high", "high"]}
for t, group in sub.groupby("aioe_tier"):
    ax.scatter(
        group["aioe_score"],
        np.log10(group["median_wage_annual"]),
        s=np.sqrt(group["tot_emp"]) / 12,
        c=tier_color[t], edgecolor=PALETTE["ink"], linewidth=0.4,
        alpha=0.78, zorder=2,
    )

# Reference line at AIOE = 0
ax.axvline(0, color=PALETTE["grid"], ls="--", lw=0.9, zorder=1)

# BLS top-code reference at $239,200
ax.axhline(np.log10(239200), color=PALETTE["muted"], ls=":", lw=0.9, alpha=0.8, zorder=1)
ax.text(-2.95, np.log10(239200) + 0.012, "BLS top-code ≈ $239K",
        color=PALETTE["muted"], fontsize=9, ha="left")

# Quadrant labels — only the off-diagonal corners (the empty zones)
ax.text(-2.85, np.log10(180000), "← privileged shelter (low AIOE, high wage)",
        color="#666", fontsize=10, fontstyle="italic", ha="left", va="center")
ax.text(-2.85, np.log10(22000), "shielded floor (low AIOE, low wage)",
        color="#666", fontsize=10, fontstyle="italic", ha="left", va="center")
ax.text(2.85, np.log10(22000), "vulnerability zone (high AIOE, low wage) →",
        color="#666", fontsize=10, fontstyle="italic", ha="right", va="center")

# Annotate top-5 employment occupations
TOP_LABELS = [
    "11-1021",   # General and Operations Managers
    "29-1141",   # Registered Nurses
    "41-2031",   # Retail Salespersons
    "35-3023",   # Fast Food and Counter Workers
    "31-1120",   # Home Health and Personal Care Aides
]
for code in TOP_LABELS:
    row = sub[sub["occ_code"] == code]
    if len(row) == 0: continue
    r = row.iloc[0]
    ax.annotate(
        r["occ_title"][:32],
        xy=(r["aioe_score"], np.log10(r["median_wage_annual"])),
        xytext=(8, 8), textcoords="offset points",
        fontsize=9, color=PALETTE["ink"], fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.25", facecolor="white", edgecolor="none", alpha=0.7),
    )

# Corner stats
ax.text(2.85, np.log10(225000), f"ρ = {rho:+.3f}",
        ha="right", va="top", fontsize=15, fontweight="bold", color=PALETTE["ink"])
ax.text(2.85, np.log10(195000), f"Spearman, n = {n}",
        ha="right", va="top", fontsize=11, color=PALETTE["ink"])
ax.text(2.85, np.log10(170000), "(opposite sign vs. low-wage-targeting narrative)",
        ha="right", va="top", fontsize=10, color="#666", fontstyle="italic")

# Axes
ax.set_xlim(-3, 3)
ax.set_ylim(np.log10(18000), np.log10(260000))
ax.set_xlabel("AIOE — AI Occupational Exposure (z-score)", fontsize=12)
ax.set_ylabel("Median annual wage (USD, log scale)", fontsize=12)

# Y-axis: show actual dollar values (not log10 values)
yticks = [20000, 30000, 50000, 80000, 120000, 200000, 250000]
ax.set_yticks([np.log10(y) for y in yticks])
ax.set_yticklabels([f"${y/1000:.0f}K" for y in yticks])

ax.set_title(
    "Occupation Risk Landscape — U.S. occupations, May 2024\n"
    "Does AI threaten only the working class? The dots disagree.",
    pad=14, loc="left",
)

# Source citation
fig.text(0.02, 0.01,
         "Sources: BLS OEWS May 2024 · AIOE (Felten, Raj & Seamans 2021). "
         "Background gradient encodes the joint AIOE × wage space (BL = shielded, TR = exposed); "
         "off-diagonal corners (privileged shelter / vulnerability zone) stay neutral.",
         fontsize=9, color="#555", style="italic", wrap=True)

# Spine cleanup
for s in ["top", "right"]:
    ax.spines[s].set_visible(False)

fig.tight_layout(rect=(0, 0.03, 1, 1))
out = OUT / "V5_creative_landscape.png"
fig.savefig(out)
plt.close(fig)
print(f"Wrote {out}  ({out.stat().st_size / 1024:.1f} KB)")
