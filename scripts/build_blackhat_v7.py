# %% [markdown]
# # Phase 3 · Step 3.3 — Black-hat V7
#
# Builds the deliberately-misleading "AI targets the working class" chart
# that the report uses as a didactic counter-example. Every manipulation
# is annotated in `data_out/blackhat/v7_manipulations.json` so the report
# can list them line-by-line.
#
# Tricks applied (each is intentional, none is accidental):
#   1. Source swap: Frey-Osborne 2013 instead of AIOE.
#   2. Relabel: "Frey-Osborne automation probability" → "AI risk score".
#   3. Y-axis truncation: wage clipped to $25K–$80K (top half cut).
#   4. Alarmist palette: red → orange → yellow gradient, no blue counter-pole.
#   5. Title editorialises: "AI targets the working class — who's next?".
#   6. Dropped sample size and methodology (no n, no r, no source caveat).
#   7. Annotation cherry-pick: only highlight low-wage high-Frey occupations.
#
# The data is the same `occupations_master.csv` used by V1 (the honest
# scatter). The inversion happens entirely through these seven choices.

# %%
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

ROOT = Path(__file__).resolve().parents[1]
MASTER = ROOT / "data_out" / "occupations_master.csv"
OUT = ROOT / "data_out" / "blackhat"
OUT.mkdir(parents=True, exist_ok=True)

# %% Alarmist palette (deliberately one-sided — no blue, no neutral)
BLACKHAT = {
    "low":  "#FFBB78",   # pale orange
    "mid":  "#FF7F0E",   # orange
    "high": "#D62728",   # alarm red
    "ink":  "#1A1A1A",
    "grid": "#FFD9D9",   # tinted grid → reads as "danger zone everywhere"
    "bg":   "#FFF5F0",   # off-white with red cast
}
ALARM_CMAP = LinearSegmentedColormap.from_list(
    "alarm", [BLACKHAT["low"], BLACKHAT["mid"], BLACKHAT["high"]], N=256
)

mpl.rcParams.update({
    "figure.facecolor": BLACKHAT["bg"],
    "axes.facecolor":   BLACKHAT["bg"],
    "axes.edgecolor":   "#3A1F1F",
    "axes.linewidth":   0.9,
    "axes.labelcolor":  BLACKHAT["ink"],
    "axes.labelweight": "semibold",
    "axes.titlesize":   19,
    "axes.titleweight": "bold",
    "axes.titlecolor":  BLACKHAT["high"],   # alarm-red title
    "axes.grid":        True,
    "axes.axisbelow":   True,
    "grid.color":       BLACKHAT["grid"],
    "grid.linewidth":   0.5,
    "grid.alpha":       0.7,
    "xtick.color":      BLACKHAT["ink"],
    "ytick.color":      BLACKHAT["ink"],
    "xtick.labelsize":  10.5,
    "ytick.labelsize":  10.5,
    "font.family":      "DejaVu Sans",
    "font.size":        11,
    "savefig.dpi":      170,
    "savefig.bbox":     "tight",
})

# %% Load
m = pd.read_csv(MASTER)
sub = m.dropna(subset=["frey_osborne_prob", "median_wage_annual", "tot_emp"]).copy()
print(f"Sample for V7: {len(sub)} occupations (Frey × wage non-null)")

# %% Build the chart
fig, ax = plt.subplots(figsize=(12, 7))

# Trick 3: y-axis truncation. Pipeline §3.4 spec: "filtro solo salari <40k".
# Drops the entire mid- and high-wage workforce (~75%), making the remaining
# cloud appear uniformly working-class.
Y_MIN, Y_MAX = 20_000, 40_000
plot_set = sub[(sub["median_wage_annual"] >= Y_MIN) &
               (sub["median_wage_annual"] <= Y_MAX)].copy()
print(f"After wage truncation [{Y_MIN:,}–{Y_MAX:,}]: {len(plot_set)} occupations")

sizes = (plot_set["tot_emp"] / plot_set["tot_emp"].max() * 900 + 14).clip(lower=14)

# Vertical "danger zone" band — drawn first so dots sit on top.
DANGER_X0 = 0.70
ax.axvspan(DANGER_X0, 1.02, color=BLACKHAT["high"], alpha=0.10, zorder=0)
ax.axvline(DANGER_X0, color=BLACKHAT["high"], lw=0.9, alpha=0.45,
           ls=(0, (4, 3)), zorder=0.5)

scatter = ax.scatter(
    plot_set["frey_osborne_prob"],
    plot_set["median_wage_annual"],
    s=sizes,
    c=plot_set["frey_osborne_prob"],   # colour by the "risk" axis itself — redundant alarm
    cmap=ALARM_CMAP,
    vmin=0.0, vmax=1.0,
    alpha=0.82,
    edgecolors="#5C1A1A",
    linewidths=0.6,
    zorder=2,
)

# Trick 7: cherry-picked annotations — only the low-wage, high-Frey corner.
# Sort by wage descending so leader lines fan from left to right without
# crossing each other (label[i] always points to the i-th highest dot).
cherry = (plot_set
          .query("frey_osborne_prob >= 0.85 and median_wage_annual <= 45000")
          .nlargest(4, "tot_emp")
          .sort_values("median_wage_annual", ascending=False)
          .reset_index(drop=True))

def short_title(t: str, max_len: int = 32) -> str:
    """Truncate at word boundary with ellipsis; never break a word in half."""
    if len(t) <= max_len:
        return t
    cut = t[:max_len].rsplit(" ", 1)[0].rstrip(",")
    return cut + "…"

LABEL_X = 0.36
LABEL_YS = [38500, 35500, 32500, 29500]
LABEL_BBOX = dict(
    boxstyle="round,pad=0.32",
    facecolor="#FFFFFF",
    edgecolor="#E8B5B5",
    linewidth=0.7,
    alpha=0.92,
)
for i, row in cherry.iterrows():
    ax.annotate(
        short_title(row["occ_title"]),
        xy=(row["frey_osborne_prob"], row["median_wage_annual"]),
        xytext=(LABEL_X, LABEL_YS[i]),
        textcoords="data",
        ha="right", va="center",
        fontsize=10, color=BLACKHAT["ink"], fontweight="bold",
        bbox=LABEL_BBOX,
        arrowprops=dict(
            arrowstyle="-",
            color="#7A2222",
            lw=0.9,
            alpha=0.65,
            shrinkA=2, shrinkB=4,
            connectionstyle="arc3,rad=-0.05",
        ),
        zorder=4,
    )

# Trick 2: relabel Frey-Osborne probability as "AI risk score"
ax.set_xlabel("AI risk score   (0 = safe, 1 = doomed)",
              fontsize=12.5, color=BLACKHAT["ink"], labelpad=8)
ax.set_ylabel("Annual median wage (USD)",
              fontsize=12.5, color=BLACKHAT["ink"], labelpad=8)

# Trick 5: editorial title
ax.set_title("AI targets the working class — who's next?", pad=18)

# Trick 3 (axis): hard-clip y, no break indicator
ax.set_ylim(Y_MIN, Y_MAX)
ax.set_xlim(-0.02, 1.02)

# Format wages as $K so the truncated axis still reads "polished"
ax.yaxis.set_major_formatter(mpl.ticker.FuncFormatter(lambda v, _: f"${int(v/1000)}K"))
ax.xaxis.set_major_formatter(mpl.ticker.FuncFormatter(lambda v, _: f"{v:.1f}"))

# "DANGER ZONE" callout — placed in the only empty corner of the band so it
# never overlaps a bubble. White pill + red border for high-contrast alarm.
ax.text(
    0.985, Y_MAX - 600, "DANGER ZONE",
    ha="right", va="top",
    fontsize=10.5, color=BLACKHAT["high"], fontweight="bold",
    bbox=dict(
        boxstyle="round,pad=0.45",
        facecolor="#FFFFFF",
        edgecolor=BLACKHAT["high"],
        linewidth=1.1,
        alpha=0.95,
    ),
    zorder=5,
)

# Trick 6: NO sample-size, NO methodology, NO source caveat in the chart.
# The honest equivalent (V1) puts ρ, n, and source at the corner.

# Tighten the spines so the figure reads as a polished broadsheet graphic.
for side in ("top", "right"):
    ax.spines[side].set_visible(False)
for side in ("left", "bottom"):
    ax.spines[side].set_color("#3A1F1F")

cbar = plt.colorbar(scatter, ax=ax, pad=0.018, shrink=0.82, aspect=28)
cbar.set_label("AI risk", fontsize=10.5, color=BLACKHAT["ink"], labelpad=6)
cbar.outline.set_edgecolor("#3A1F1F")
cbar.outline.set_linewidth(0.6)
cbar.ax.tick_params(labelsize=9.5, color="#3A1F1F")

fig.tight_layout()
out_png = OUT / "v7_blackhat_scatter.png"
fig.savefig(out_png)
# Mirror to data_out/figs/ where the website (index.html) loads it from.
figs_png = ROOT / "data_out" / "figs" / "V7_blackhat_truncated.png"
figs_png.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(figs_png)
plt.close(fig)
print(f"Wrote {out_png}")
print(f"Wrote {figs_png}")

# %% Manipulations log — the report will cite this directly
manipulations = {
    "title": "AI targets the working class — who's next?",
    "data_source_actual": "Frey-Osborne 2013 automation probability (pre-LLM, classical-ML)",
    "data_source_labelled_as": "AI risk score",
    "tricks": [
        {
            "id": 1,
            "name": "Source swap",
            "honest": "AIOE (Felten-Raj-Seamans, post-2019)",
            "blackhat": "Frey-Osborne (2013, pre-LLM)",
            "effect": "ρ(Frey, wage) is negative; ρ(AIOE, wage) is +0.547 — swapping the source flips the sign of the headline finding.",
        },
        {
            "id": 2,
            "name": "Relabel",
            "honest": "Frey-Osborne automation probability (2013)",
            "blackhat": "AI risk score",
            "effect": "Strips the methodology vintage from the axis label so a 2013 robotics-era estimate reads as current AI exposure.",
        },
        {
            "id": 3,
            "name": "Y-axis truncation",
            "honest": "$20K–$240K log scale (full distribution)",
            "blackhat": f"${Y_MIN:,}–${Y_MAX:,} linear (top half cut)",
            "effect": "Removes high-wage occupations from view, so the remaining cloud appears uniformly working-class.",
        },
        {
            "id": 4,
            "name": "Alarmist palette",
            "honest": "Diverging RdBu (blue = shielded, red = exposed)",
            "blackhat": "Red→orange→yellow only (no blue counter-pole)",
            "effect": "Removes the visual concept of 'shielded'; everything reads as a degree of danger.",
        },
        {
            "id": 5,
            "name": "Editorial title",
            "honest": "'AI exposure (AIOE) by occupation, May 2024'",
            "blackhat": "'AI targets the working class — who's next?'",
            "effect": "Frames a correlation as an intentional act, primes the reader to see causation.",
        },
        {
            "id": 6,
            "name": "Dropped methodology",
            "honest": "Sample size, ρ, p-value, source citation visible on chart",
            "blackhat": "None of the above",
            "effect": "Reader cannot evaluate uncertainty or vintage; the chart appears authoritative.",
        },
        {
            "id": 7,
            "name": "Cherry-picked annotations",
            "honest": "Five top-employment occupations spanning the full range",
            "blackhat": "Only low-wage, high-Frey occupations annotated",
            "effect": "Visual anchors push the reader's attention to the corner that supports the editorial thesis.",
        },
    ],
    "n_after_truncation": int(len(plot_set)),
    "n_full_sample": int(len(sub)),
    "fraction_dropped_by_truncation": round(1 - len(plot_set) / len(sub), 3),
}
with open(OUT / "v7_manipulations.json", "w", encoding="utf-8") as f:
    json.dump(manipulations, f, indent=2, ensure_ascii=False)
print(f"Wrote {OUT / 'v7_manipulations.json'}")
print(f"V7 dropped {manipulations['fraction_dropped_by_truncation']:.0%} of the sample via the y-axis truncation alone.")
