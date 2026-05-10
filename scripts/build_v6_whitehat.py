# %% [markdown]
# # Phase 3 · Step 3.1 — V6 White hat (Matplotlib)
#
# Pipeline §3.1 V6 spec: distribuzione rischio per decile salariale.
# Pipeline §3.4 spec: scala onesta, titolo descrittivo, annotazione
# metodologica, mostrare outlier ad alto salario ad alto rischio.
#
# Output:  data_out/figs/V6_whitehat_decile.png

# %%
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib as mpl
import matplotlib.pyplot as plt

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

# %%
m = pd.read_csv(MASTER)
sub = m.dropna(subset=["aioe_score", "median_wage_annual", "tot_emp"]).copy()
sub["high_exposure"] = (sub["aioe_score"] >= 1.0).astype(int)
print(f"Sample: {len(sub)} occupations · {sub['tot_emp'].sum()/1e6:.1f}M workers")

# %% Employment-weighted wage decile assignment
sub_sorted = sub.sort_values("median_wage_annual").copy()
sub_sorted["emp_cumshare"] = sub_sorted["tot_emp"].cumsum() / sub_sorted["tot_emp"].sum()
DECILE_LABELS = [f"D{i+1}" for i in range(10)]
sub_sorted["wage_decile"] = pd.cut(
    sub_sorted["emp_cumshare"],
    bins=[0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.000001],
    labels=DECILE_LABELS, include_lowest=True,
)
sub_d = sub_sorted.copy()

# Within each decile: total workers + high-exposure workers
agg = (
    sub_d.groupby("wage_decile", observed=True)
        .apply(lambda d: pd.Series({
            "decile_total_emp": d["tot_emp"].sum(),
            "decile_high_emp":  d.loc[d["high_exposure"] == 1, "tot_emp"].sum(),
            "wage_min": d["median_wage_annual"].min(),
            "wage_max": d["median_wage_annual"].max(),
        }), include_groups=False)
        .reset_index()
)
agg["share_high_in_decile"] = agg["decile_high_emp"] / agg["decile_total_emp"]
agg["decile_order"] = agg["wage_decile"].astype(str).str[1:].astype(int)
agg = agg.sort_values("decile_order")
print(agg[["wage_decile", "wage_min", "wage_max", "decile_total_emp", "decile_high_emp", "share_high_in_decile"]].to_string(index=False))

# %% Plot
fig, ax = plt.subplots(figsize=(11, 6.5))

# Bar colours: same wage-decile gradient as V2B (blue → red across deciles)
def decile_color(i):
    palette = ["#2166AC", "#4393C3", "#92C5DE", "#D1E5F0", "#F7F7F7",
               "#FDDBC7", "#F4A582", "#D6604D", "#B2182B", "#8B0000"]
    return palette[i]

bars = ax.bar(
    range(10),
    agg["share_high_in_decile"] * 100,
    color=[decile_color(i) for i in range(10)],
    edgecolor=PALETTE["ink"], linewidth=0.6,
    zorder=2,
)

# Bar labels (percentage values)
for i, (b, v) in enumerate(zip(bars, agg["share_high_in_decile"])):
    ax.text(b.get_x() + b.get_width()/2, v*100 + 1.0, f"{v*100:.1f}%",
            ha="center", va="bottom", fontsize=10, fontweight="bold")

# Reference line at 60% — the pre-registered reject threshold (Variant B)
ax.axhline(60, color=PALETTE["accent"], ls="--", lw=1.6, zorder=1)
ax.text(9.4, 61.5, "60% reject threshold (pre-registered)",
        color=PALETTE["accent"], fontsize=10, ha="right", fontweight="bold")

# X-axis: decile labels with wage range underneath
ax.set_xticks(range(10))
xlabs = []
for i in range(10):
    r = agg.iloc[i]
    if i == 0:
        xlabs.append(f"D{i+1}\n≤ ${int(r['wage_max']/1000)}K")
    elif i == 9:
        xlabs.append(f"D{i+1}\n> ${int(r['wage_min']/1000)}K")
    else:
        xlabs.append(f"D{i+1}\n${int(r['wage_min']/1000)}–${int(r['wage_max']/1000)}K")
ax.set_xticklabels(xlabs, fontsize=9)

ax.set_ylim(0, 70)
ax.set_xlabel("Employment-weighted wage decile (each holds ~15.4M U.S. workers)", fontsize=11)
ax.set_ylabel("Share of workers in decile with high AI exposure (AIOE ≥ +1σ)", fontsize=11)
ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0f}%"))

ax.set_title(
    "AI exposure is concentrated at the TOP of the wage distribution, not the bottom\n"
    "Share of workers with AIOE ≥ +1σ within each wage decile · U.S., May 2024",
    pad=14, loc="left",
)

# Methodological note (white-hat transparency)
note = (
    "Methodology: Each decile contains ≈15.4M U.S. workers (employment-weighted). "
    "High AI exposure is defined as AIOE z-score ≥ +1σ relative to the U.S. mean. "
    "AIOE source: Felten, Raj & Seamans (2021), based on the EAI 2019–2021 benchmark. "
    "60% reject threshold pre-registered before observation (see phase1_step1_4_limitations.md §methodological-cherry-picking-bias)."
)
fig.text(0.02, 0.005, note, fontsize=8.5, color="#555", style="italic", wrap=True)

# High-wage outlier callouts: name the top occupations in D9-D10 with high AIOE
high_top = (
    sub.loc[(sub["median_wage_annual"] >= 100000) & (sub["aioe_score"] >= 1.5)]
       .nlargest(3, "tot_emp")
)
if len(high_top) > 0:
    callout_text = "Outliers in top deciles with HIGH AIOE:\n" + "\n".join(
        f"  • {r['occ_title'][:36]} — AIOE {r['aioe_score']:+.2f}, ${r['median_wage_annual']/1000:.0f}K"
        for _, r in high_top.iterrows()
    )
    ax.text(0.02, 0.98, callout_text,
            transform=ax.transAxes, ha="left", va="top",
            fontsize=9, color=PALETTE["ink"],
            bbox=dict(boxstyle="round,pad=0.5", facecolor=PALETTE["neutral"],
                      edgecolor=PALETTE["high"], linewidth=1.0))

# Spine cleanup
for s in ["top", "right"]:
    ax.spines[s].set_visible(False)

fig.tight_layout(rect=(0, 0.04, 1, 1))
out = OUT / "V6_whitehat_decile.png"
fig.savefig(out)
plt.close(fig)
print(f"Wrote {out}  ({out.stat().st_size / 1024:.1f} KB)")
