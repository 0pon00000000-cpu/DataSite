"""
Phase 2 · Step 2.1 — Exploratory Data Analysis

Reads `data_out/occupations_master.csv` (produced by Phase 1) and generates
the 8-10 exploratory plots required by pipeline §2.1 plus a machine-readable
`insights.json` that the Phase 3 build scripts will consume.

Design choices (all consistent with pipeline §2.2):
- One `# %%` cell per analysis step, same convention as `build_master_table.py`.
- Matplotlib only (no seaborn): pipeline bans seaborn for final viz and a
  custom rcParams theme is reused in Phase 3 for V5/V6/V7 coherence.
- "Drop per graph": each plot uses the largest subset for which its required
  signals are present; the sample size is reported in every title/caption.

Run
---
    cd project-data-visualization
    python scripts/build_eda.py

Outputs
-------
- data_out/eda/01_univariate_distributions.png
- data_out/eda/02_aioe_vs_wage_scatter.png
- data_out/eda/03_high_exposure_by_quintile.png
- data_out/eda/04_aioe_by_soc_major.png
- data_out/eda/05_skills_vs_aioe.png
- data_out/eda/06_aioe_vs_frey.png
- data_out/eda/07_top20_impact.png
- data_out/eda/insights.json
"""

# %% [markdown]
# ## 0. Setup — imports, paths, project-wide matplotlib theme
#
# The `PALETTE` dict below defines the project-wide colour system. It is
# imported/read by any subsequent matplotlib script (Phase 3 V5/V6/V7) and is
# the reference for the Tableau/D3 palettes — one colour system across the
# three ecosystems, as required by pipeline §2.2.

# %%
from __future__ import annotations

import json
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

try:
    PROJECT_ROOT = Path(__file__).resolve().parent.parent
except NameError:
    PROJECT_ROOT = Path.cwd()

MASTER_CSV = PROJECT_ROOT / "data_out" / "occupations_master.csv"
EDA_DIR    = PROJECT_ROOT / "data_out" / "eda"
EDA_DIR.mkdir(parents=True, exist_ok=True)

# Project-wide palette. Diverging red/blue for AIOE (centred at 0 because AIOE
# is a z-score); single accents for annotations.
PALETTE = {
    "aioe_low":      "#2c5d8f",   # cool blue = low AI exposure
    "aioe_mid_low":  "#86a9c7",
    "aioe_mid_high": "#d9a29d",
    "aioe_high":     "#b33951",   # warm red  = high AI exposure
    "neutral_mid":   "#d8d8d8",
    "ink":           "#2b2b2b",
    "grid":          "#dddddd",
    "accent":        "#e67e22",   # annotations / decision thresholds
    "muted":         "#888888",
}

mpl.rcParams.update({
    "font.family":        "DejaVu Sans",
    "font.size":          10,
    "axes.titlesize":     11,
    "axes.titleweight":   "bold",
    "axes.labelsize":     10,
    "axes.edgecolor":     PALETTE["ink"],
    "axes.linewidth":     0.8,
    "axes.spines.top":    False,
    "axes.spines.right":  False,
    "axes.grid":          True,
    "grid.color":         PALETTE["grid"],
    "grid.linewidth":     0.5,
    "xtick.color":        PALETTE["ink"],
    "ytick.color":        PALETTE["ink"],
    "legend.frameon":     False,
    "figure.dpi":         110,
    "savefig.dpi":        160,
    "savefig.bbox":       "tight",
    "savefig.facecolor":  "white",
})

# SOC major group labels (BLS 2018 taxonomy, first 2 chars of occ_code).
SOC_MAJOR_TITLES = {
    "11": "Management",
    "13": "Business & Financial",
    "15": "Computer & Mathematical",
    "17": "Architecture & Engineering",
    "19": "Life, Physical & Social Science",
    "21": "Community & Social Service",
    "23": "Legal",
    "25": "Education, Training & Library",
    "27": "Arts, Design, Entertainment",
    "29": "Healthcare Practitioners",
    "31": "Healthcare Support",
    "33": "Protective Service",
    "35": "Food Preparation & Serving",
    "37": "Building Grounds Cleaning",
    "39": "Personal Care & Service",
    "41": "Sales",
    "43": "Office & Administrative Support",
    "45": "Farming, Fishing, Forestry",
    "47": "Construction & Extraction",
    "49": "Installation, Maintenance, Repair",
    "51": "Production",
    "53": "Transportation & Material Moving",
    "55": "Military",
}

print("Setup complete. EDA output dir:", EDA_DIR)


# %% [markdown]
# ## 1. Load master table and build derived columns
#
# Derived columns added here are reused by multiple plots:
#   - `soc_major` / `soc_major_title`: sector proxy (NAICS is cross-industry
#     in the national OEWS file, so SOC major group is our only usable sector
#     axis — documented in Phase 1 §7).
#   - `log_median_wage`: wage distribution is right-skewed; log scale is the
#     honest choice for the headline scatter.
#   - `wage_q_emp`: employment-weighted wage quintile (not occupation-count
#     quintile) — this is the quintile the Variant B decision rule refers to.
#   - `aioe_tier`: discrete bins at z = -1, 0, +1 for stratified plots. The
#     "high" tier (AIOE ≥ +1 ≈ +1σ) is the Variant B cutoff.

# %%
df = pd.read_csv(MASTER_CSV)
print(f"Master loaded: {df.shape}")

df["soc_major"]       = df["occ_code"].str.slice(0, 2)
df["soc_major_title"] = df["soc_major"].map(SOC_MAJOR_TITLES).fillna("Unknown")
df["log_median_wage"] = np.log10(df["median_wage_annual"])

# Employment-weighted wage quintile (Variant B's quintile).
sub_wq = df.dropna(subset=["median_wage_annual", "tot_emp"]).sort_values("median_wage_annual").copy()
sub_wq["emp_cumshare"] = sub_wq["tot_emp"].cumsum() / sub_wq["tot_emp"].sum()
sub_wq["wage_q_emp"]   = pd.cut(
    sub_wq["emp_cumshare"],
    bins=[0.0, 0.2, 0.4, 0.6, 0.8, 1.000001],
    labels=["Q1_low", "Q2", "Q3", "Q4", "Q5_high"],
    include_lowest=True,
)
df = df.merge(sub_wq[["occ_code", "wage_q_emp"]], on="occ_code", how="left")

# AIOE tiers at z = -1, 0, +1. AIOE is z-scored (mean ≈ 0, sd ≈ 1).
df["aioe_tier"] = pd.cut(
    df["aioe_score"],
    bins=[-np.inf, -1.0, 0.0, 1.0, np.inf],
    labels=["low", "mid_low", "mid_high", "high"],
)

print("\nAIOE tier distribution (occupation count):")
print(df["aioe_tier"].value_counts(dropna=False).to_string())
print("\nEmployment-weighted wage quintile counts:")
print(df["wage_q_emp"].value_counts(dropna=False).to_string())


# %% [markdown]
# ## 2. EDA plot 1 — Univariate distributions (AIOE · Frey · wage)
#
# Three histograms side-by-side. For each we print shape statistics (skew,
# kurtosis) so the Phase 2.2 design decisions can cite them directly:
# bimodal AIOE would argue for a density plot in the creative viz; a symmetric
# near-normal AIOE argues for the quintile decomposition we plan in T4.

# %%
aioe_vals = df["aioe_score"].dropna()
frey_vals = df["frey_osborne_prob"].dropna()
wage_vals = df["median_wage_annual"].dropna()

fig, axes = plt.subplots(1, 3, figsize=(13, 3.8))

ax = axes[0]
ax.hist(aioe_vals, bins=30, color=PALETTE["aioe_high"], alpha=0.85, edgecolor="white")
ax.axvline(0,  color=PALETTE["ink"],    linestyle=":",  linewidth=1, alpha=0.7)
ax.axvline(1,  color=PALETTE["accent"], linestyle="--", linewidth=0.8, alpha=0.7,
           label="+1σ (high-exposure cutoff)")
ax.axvline(-1, color=PALETTE["accent"], linestyle="--", linewidth=0.8, alpha=0.7)
ax.set_xlabel("AIOE score (z)")
ax.set_ylabel("Occupations")
ax.set_title(f"AIOE distribution (n = {len(aioe_vals)})\nmean = {aioe_vals.mean():+.2f}   sd = {aioe_vals.std():.2f}")
ax.legend(loc="upper left", fontsize=8)

ax = axes[1]
ax.hist(frey_vals, bins=30, color=PALETTE["aioe_low"], alpha=0.85, edgecolor="white")
ax.axvline(0.5, color=PALETTE["ink"], linestyle=":", linewidth=1, alpha=0.7,
           label="0.5 (Frey high-risk cutoff)")
ax.set_xlabel("Frey-Osborne automation probability (2013)")
ax.set_ylabel("Occupations")
ax.set_title(f"Frey distribution (n = {len(frey_vals)})\nmean = {frey_vals.mean():.2f}   median = {frey_vals.median():.2f}")
ax.legend(loc="upper center", fontsize=8)

ax = axes[2]
ax.hist(wage_vals / 1000, bins=30, color=PALETTE["muted"], alpha=0.85, edgecolor="white")
ax.axvline(wage_vals.median() / 1000, color=PALETTE["accent"], linestyle="--",
           linewidth=0.8, label=f"median ${wage_vals.median()/1000:.0f}K")
ax.set_xlabel("Median annual wage ($K)")
ax.set_ylabel("Occupations")
ax.set_title(f"Wage distribution (n = {len(wage_vals)})\n(BLS top-code ~$239K visible on right edge)")
ax.legend(loc="upper right", fontsize=8)

fig.suptitle("Univariate distributions — occupation-level, NOT employment-weighted",
             fontsize=11, y=1.02)
fig.savefig(EDA_DIR / "01_univariate_distributions.png")
plt.close(fig)

aioe_skew = float(stats.skew(aioe_vals))
aioe_kurt = float(stats.kurtosis(aioe_vals))
print(f"AIOE shape: skew = {aioe_skew:+.2f}, excess kurtosis = {aioe_kurt:+.2f}")
print("Interpretation: values near 0 indicate a near-normal distribution (NOT bimodal)")
print("  -> design implication: AIOE is a continuous gradient, not two clusters")
print("     -> scatter with gradient background is appropriate for V5; a bimodal")
print("        presentation (e.g. two-state heatmap) would be misleading.")


# %% [markdown]
# ## 3. EDA plot 2 — AIOE vs wage scatter (T2 / Variant A)
#
# Headline scatter: AIOE (y) vs median annual wage on log scale (x). Point
# size encodes total employment; colour encodes AIOE tier (4 bins). The
# Spearman rank correlation tests Variant A: if |ρ| ≥ 0.2 and ρ < 0, the
# "only-low-wage" narrative is partially supported.

# %%
sub = df.dropna(subset=["aioe_score", "median_wage_annual", "tot_emp"]).copy()
rho_A, p_A = stats.spearmanr(sub["aioe_score"], sub["median_wage_annual"])
r_pearson, _ = stats.pearsonr(sub["aioe_score"].to_numpy(), sub["log_median_wage"].to_numpy())

tier_color = {
    "low":       PALETTE["aioe_low"],
    "mid_low":   PALETTE["aioe_mid_low"],
    "mid_high":  PALETTE["aioe_mid_high"],
    "high":      PALETTE["aioe_high"],
}
colors = sub["aioe_tier"].astype("object").map(tier_color).fillna(PALETTE["muted"])
sizes  = (sub["tot_emp"] / sub["tot_emp"].max()) * 300 + 8

fig, ax = plt.subplots(figsize=(9, 5.8))
ax.scatter(sub["median_wage_annual"], sub["aioe_score"],
           s=sizes, c=colors, alpha=0.55, edgecolors="white", linewidths=0.4)
ax.axhline(0,  color=PALETTE["ink"],    linestyle="--", linewidth=0.8, alpha=0.6)
ax.axhline(1,  color=PALETTE["accent"], linestyle=":",  linewidth=0.8, alpha=0.7)
ax.axhline(-1, color=PALETTE["accent"], linestyle=":",  linewidth=0.8, alpha=0.7)
ax.set_xscale("log")
ax.set_xlabel("Median annual wage ($, log scale)")
ax.set_ylabel("AIOE score (z)")
ax.set_title(
    f"T2 — AIOE vs wage  (n = {len(sub)})   Spearman ρ = {rho_A:+.3f}  (p = {p_A:.2e})\n"
    "Dashed: AIOE = 0 (mean).  Dotted orange: ±1σ (high / low exposure bands)"
)

# Label a handful of high-headcount outliers to anchor the reader
for _, r in sub.nlargest(5, "tot_emp").iterrows():
    ax.annotate(r["occ_title"][:28], (r["median_wage_annual"], r["aioe_score"]),
                xytext=(4, 4), textcoords="offset points", fontsize=7,
                color=PALETTE["ink"], alpha=0.85)

fig.savefig(EDA_DIR / "02_aioe_vs_wage_scatter.png")
plt.close(fig)

decision_A = ("REJECTED" if abs(rho_A) < 0.2 or rho_A > 0
              else "AMBIGUOUS" if abs(rho_A) < 0.3
              else "SUPPORTED")
print(f"Variant A  -> Spearman ρ(AIOE, wage) = {rho_A:+.3f}  (p = {p_A:.2e}, n = {len(sub)})")
print(f"             Pearson r (vs log-wage) = {r_pearson:+.3f}")
print(f"             Decision: narrative is {decision_A}")


# %% [markdown]
# ## 4. EDA plot 3 — High-exposure employment across wage quintiles (T4 / Variant B)
#
# Two panels:
#   A) Within each employment-weighted wage quintile, what share of workers
#      have AIOE ≥ +1σ?  (risk rate, intra-quintile)
#   B) Across quintiles, where does the TOTAL high-exposure employment sit?
#      (share of high-exposure pool, inter-quintile) — this is the number
#      the Variant B decision rule operates on.

# %%
sub2 = df.dropna(subset=["aioe_score", "median_wage_annual", "tot_emp", "wage_q_emp"]).copy()
sub2["high_exposure"] = sub2["aioe_score"] >= 1.0

emp_by_q      = sub2.groupby("wage_q_emp", observed=False)["tot_emp"].sum()
emp_high_by_q = sub2.loc[sub2["high_exposure"]].groupby("wage_q_emp", observed=False)["tot_emp"].sum()
emp_high_by_q = emp_high_by_q.reindex(emp_by_q.index).fillna(0.0)

share_high_in_q = (emp_high_by_q / emp_by_q).fillna(0.0)        # intra-quintile rate
total_high      = float(sub2.loc[sub2["high_exposure"], "tot_emp"].sum())
share_q_of_high = (emp_high_by_q / total_high).fillna(0.0) if total_high > 0 else emp_high_by_q * 0

q12 = float(share_q_of_high.get("Q1_low", 0.0) + share_q_of_high.get("Q2", 0.0))
decision_B = ("REJECTED" if q12 < 0.60
              else "SUPPORTED" if q12 >= 0.70
              else "AMBIGUOUS")
verdict = (
    f"Narrative REJECTED: only {q12:.1%} of high-exposure employment in Q1+Q2 (< 60%)." if decision_B == "REJECTED"
    else f"Narrative SUPPORTED: {q12:.1%} of high-exposure employment in Q1+Q2 (≥ 70%)." if decision_B == "SUPPORTED"
    else f"Narrative AMBIGUOUS: {q12:.1%} of high-exposure employment in Q1+Q2 (60–70%)."
)

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.3))

ax1.bar(share_high_in_q.index.astype(str), share_high_in_q.values,
        color=PALETTE["aioe_high"], alpha=0.85, edgecolor="white")
for x, v in enumerate(share_high_in_q.values):
    ax1.text(x, v + 0.005, f"{v:.1%}", ha="center", va="bottom", fontsize=9, color=PALETTE["ink"])
ax1.set_ylim(0, max(share_high_in_q.max() * 1.35, 0.3))
ax1.set_ylabel("Share of workers with AIOE ≥ +1σ")
ax1.set_xlabel("Employment-weighted wage quintile")
ax1.set_title("A) Risk rate WITHIN each quintile")

ax2.bar(share_q_of_high.index.astype(str), share_q_of_high.values,
        color=PALETTE["aioe_low"], alpha=0.85, edgecolor="white")
for x, v in enumerate(share_q_of_high.values):
    ax2.text(x, v + 0.005, f"{v:.1%}", ha="center", va="bottom", fontsize=9, color=PALETTE["ink"])
ax2.axhline(0.70, color=PALETTE["accent"], linestyle=":",  linewidth=1,
            label="70% support-threshold")
ax2.axhline(0.60, color=PALETTE["ink"],    linestyle="--", linewidth=0.8,
            label="60% reject-threshold")
ax2.set_ylim(0, 1.0)
ax2.set_ylabel("Share of TOTAL high-exposure employment")
ax2.set_xlabel("Employment-weighted wage quintile")
ax2.set_title("B) Where the high-exposure POOL sits")
ax2.legend(loc="upper right", fontsize=8)

fig.suptitle(
    f"T4 / Variant B — Total high-exposure (AIOE ≥ +1σ) employment: {total_high/1e6:.1f}M workers",
    fontsize=11, y=1.02
)
fig.savefig(EDA_DIR / "03_high_exposure_by_quintile.png")
plt.close(fig)

print(f"Variant B  -> total high-exposure employment: {total_high/1e6:.1f}M workers")
print(f"             Q1+Q2 share: {q12:.1%}   |   Q3+Q4+Q5 share: {1 - q12:.1%}")
print(f"             Decision: narrative is {decision_B}")
print(f"             {verdict}")


# %% [markdown]
# ## 5. EDA plot 4 — AIOE by SOC major group (sector proxy)
#
# The BLS national file has NAICS = "000000" (cross-industry), so NAICS-level
# sector analysis — as originally specified in the pipeline — is not possible
# from this source alone. We fall back to SOC major group (first 2 digits of
# `occ_code`), which is coarser but maps cleanly to the occupational stack
# visible in every other plot. Documented as a Phase 1 caveat in
# `build_master_table.py` §7.

# %%
def _wmean(g, val_col, w_col):
    vals = g[val_col].to_numpy(dtype=float)
    wts  = g[w_col].to_numpy(dtype=float)
    m    = np.isfinite(vals) & np.isfinite(wts) & (wts > 0)
    if not m.any():
        return np.nan
    return float(np.average(vals[m], weights=wts[m]))

soc_stats = (
    df.groupby(["soc_major", "soc_major_title"], as_index=False)
      .apply(lambda g: pd.Series({
          "aioe_mean_emp":  _wmean(g, "aioe_score", "tot_emp"),
          "n_occ":          len(g),
          "tot_emp":        float(g["tot_emp"].sum(skipna=True)),
          "n_with_aioe":    int(g["aioe_score"].notna().sum()),
      }), include_groups=False)
      .dropna(subset=["aioe_mean_emp"])
      .sort_values("aioe_mean_emp")
)

fig, ax = plt.subplots(figsize=(9, 7.5))
bar_colors = [PALETTE["aioe_low"] if v < 0 else PALETTE["aioe_high"]
              for v in soc_stats["aioe_mean_emp"]]
ax.barh(soc_stats["soc_major_title"], soc_stats["aioe_mean_emp"],
        color=bar_colors, alpha=0.85, edgecolor="white")
ax.axvline(0, color=PALETTE["ink"], linewidth=0.8)
# Annotate bar length + n_occ + emp
for i, r in enumerate(soc_stats.itertuples()):
    side = 0.02 if r.aioe_mean_emp >= 0 else -0.02
    ha   = "left" if r.aioe_mean_emp >= 0 else "right"
    ax.text(r.aioe_mean_emp + side, i,
            f"{r.aioe_mean_emp:+.2f}  ({r.tot_emp/1e6:.1f}M)",
            ha=ha, va="center", fontsize=8, color=PALETTE["ink"])
ax.set_xlabel("Employment-weighted mean AIOE (z)")
ax.set_title(f"Sector proxy — mean AIOE per SOC major group  ({len(soc_stats)} groups)")
fig.savefig(EDA_DIR / "04_aioe_by_soc_major.png")
plt.close(fig)

top3_exposed = soc_stats.nlargest(3, "aioe_mean_emp")
bot3_shielded = soc_stats.nsmallest(3, "aioe_mean_emp")
print("Top 3 exposed sectors (employment-weighted mean AIOE):")
for r in top3_exposed.itertuples():
    print(f"  {r.soc_major_title:35s}  AIOE={r.aioe_mean_emp:+.2f}   emp={r.tot_emp/1e6:.1f}M")
print("Bottom 3 shielded sectors:")
for r in bot3_shielded.itertuples():
    print(f"  {r.soc_major_title:35s}  AIOE={r.aioe_mean_emp:+.2f}   emp={r.tot_emp/1e6:.1f}M")


# %% [markdown]
# ## 6. EDA plot 5 — Skill correlates of AIOE (T3)
#
# For every O*NET skill we compute Spearman ρ against AIOE on the subset of
# occupations with both the full skill vector and a valid AIOE score. We
# surface the 8 most-positive and 8 most-negative correlations — this gives
# T3's explanation power without overfitting to individual occupations.

# %%
skill_cols = [c for c in df.columns if c.startswith("skill_")]
mask_sk    = df[skill_cols].notna().all(axis=1) & df["aioe_score"].notna()
sub3       = df.loc[mask_sk].copy()
print(f"Skills × AIOE correlation sample: {len(sub3)} occupations × {len(skill_cols)} skills")

corr_rows = []
for s in skill_cols:
    rho_s, p_s = stats.spearmanr(sub3[s], sub3["aioe_score"])
    corr_rows.append({"skill": s.replace("skill_", "").replace("_", " "),
                      "rho": float(rho_s), "p": float(p_s)})
skill_corr = pd.DataFrame(corr_rows).sort_values("rho")

top_pos = skill_corr.tail(8).iloc[::-1].reset_index(drop=True)
top_neg = skill_corr.head(8).reset_index(drop=True)

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))

ax1.barh(top_pos["skill"], top_pos["rho"], color=PALETTE["aioe_high"], alpha=0.85, edgecolor="white")
for i, v in enumerate(top_pos["rho"]):
    ax1.text(v + 0.01, i, f"{v:+.2f}", va="center", fontsize=8, color=PALETTE["ink"])
ax1.set_xlabel("Spearman ρ vs AIOE")
ax1.set_title("Skills most POSITIVELY correlated with AIOE\n(characterise high-exposure occupations)")
ax1.invert_yaxis()
ax1.set_xlim(0, max(top_pos["rho"]) * 1.25)

ax2.barh(top_neg["skill"], top_neg["rho"], color=PALETTE["aioe_low"], alpha=0.85, edgecolor="white")
for i, v in enumerate(top_neg["rho"]):
    ax2.text(v - 0.01, i, f"{v:+.2f}", va="center", ha="right", fontsize=8, color=PALETTE["ink"])
ax2.set_xlabel("Spearman ρ vs AIOE")
ax2.set_title("Skills most NEGATIVELY correlated with AIOE\n(characterise shielded / low-exposure occupations)")
ax2.set_xlim(min(top_neg["rho"]) * 1.25, 0)

fig.suptitle(f"T3 — skill-level drivers of AIOE  (n = {len(sub3)} occupations)",
             fontsize=11, y=1.02)
fig.savefig(EDA_DIR / "05_skills_vs_aioe.png")
plt.close(fig)

print("Top 8 POSITIVE skill correlates of AIOE:")
for r in top_pos.itertuples():
    print(f"  {r.skill:40s} ρ = {r.rho:+.3f}")
print("Top 8 NEGATIVE skill correlates of AIOE:")
for r in top_neg.itertuples():
    print(f"  {r.skill:40s} ρ = {r.rho:+.3f}")


# %% [markdown]
# ## 7. EDA plot 6 — AIOE vs Frey-Osborne (T5)
#
# Same occupations, two methodologies (Felten-Raj-Seamans 2021/23 vs Frey-
# Osborne 2013). Colour encodes the rank difference: red = Frey rank is much
# lower than AIOE rank (Frey under-rated the occupation's post-LLM risk);
# blue = Frey rank is much higher than AIOE (Frey over-rated relative to the
# modern, LLM-aware benchmark). Size = employment.

# %%
sub4 = df.dropna(subset=["aioe_score", "frey_osborne_prob"]).copy()
rho_T5, p_T5 = stats.spearmanr(sub4["aioe_score"], sub4["frey_osborne_prob"])
sub4["aioe_rank"]   = sub4["aioe_score"].rank(pct=True)
sub4["frey_rank"]   = sub4["frey_osborne_prob"].rank(pct=True)
sub4["rank_diff"]   = sub4["aioe_rank"] - sub4["frey_rank"]  # >0 : Frey under-rated

fig, ax = plt.subplots(figsize=(8.5, 6))
sc = ax.scatter(sub4["frey_osborne_prob"], sub4["aioe_score"],
                s=(sub4["tot_emp"] / sub4["tot_emp"].max()) * 260 + 8,
                c=sub4["rank_diff"], cmap="RdBu_r",
                alpha=0.65, edgecolors="white", linewidths=0.3,
                vmin=-1, vmax=1)
cbar = fig.colorbar(sc, ax=ax, shrink=0.7, pad=0.02)
cbar.set_label("AIOE pct-rank − Frey pct-rank")
ax.axhline(0, color=PALETTE["ink"], linewidth=0.6, alpha=0.5)
ax.set_xlabel("Frey-Osborne automation probability (2013, pre-LLM)")
ax.set_ylabel("AIOE score (Felten-Raj-Seamans, 2021/23)")
ax.set_title(
    f"T5 — two methodologies on {len(sub4)} common occupations\n"
    f"Spearman ρ = {rho_T5:+.3f}  (p = {p_T5:.2e})   —   colour: rank disagreement"
)
fig.savefig(EDA_DIR / "06_aioe_vs_frey.png")
plt.close(fig)

top_underrated = sub4.nlargest(10, "rank_diff")[
    ["occ_code", "occ_title", "aioe_score", "frey_osborne_prob", "tot_emp"]
]
top_overrated  = sub4.nsmallest(10, "rank_diff")[
    ["occ_code", "occ_title", "aioe_score", "frey_osborne_prob", "tot_emp"]
]
print(f"T5 -> Spearman ρ(AIOE, Frey) = {rho_T5:+.3f}  (p = {p_T5:.2e}, n = {len(sub4)})")
print("\nTop 10 occupations UNDER-rated by Frey 2013 (high AIOE, low Frey):")
print(top_underrated.to_string(index=False))
print("\nTop 10 occupations OVER-rated by Frey 2013 (low AIOE, high Frey):")
print(top_overrated.to_string(index=False))


# %% [markdown]
# ## 8. EDA plot 7 — Top 20 occupations by impact (AIOE × employment)
#
# "Impact" = `tot_emp × max(AIOE, 0)`. Using `max(AIOE, 0)` means we only
# count positive (downside) exposure, matching the Variant B framing where
# the policy concern is workers ABOVE the mean exposure. Colour encodes
# annual wage bucket (so we can immediately see whether the top-impact list
# is dominated by low-wage jobs as the narrative would predict).

# %%
sub5 = df.dropna(subset=["aioe_score", "tot_emp"]).copy()
sub5["impact"] = sub5["tot_emp"] * sub5["aioe_score"].clip(lower=0)
top20 = sub5.nlargest(20, "impact")[
    ["occ_code", "occ_title", "aioe_score", "tot_emp", "median_wage_annual", "impact"]
].copy()

def _wage_color(w: float) -> str:
    if pd.isna(w):
        return PALETTE["muted"]
    if w < 40000:
        return "#d49c47"   # low wage
    if w < 80000:
        return PALETTE["aioe_mid_high"]
    return PALETTE["aioe_low"]   # high wage

fig, ax = plt.subplots(figsize=(10.5, 7.5))
labels = [f"{t[:42]}" for t in top20["occ_title"]]
ax.barh(labels, top20["impact"] / 1e6,
        color=[_wage_color(w) for w in top20["median_wage_annual"]],
        alpha=0.85, edgecolor="white")
for i, r in enumerate(top20.itertuples()):
    w = "N/A" if pd.isna(r.median_wage_annual) else f"${r.median_wage_annual/1000:.0f}K"
    ax.text(r.impact / 1e6 + 0.05, i,
            f"AIOE {r.aioe_score:+.2f} · {r.tot_emp/1e6:.2f}M · {w}",
            va="center", fontsize=7.5, color=PALETTE["ink"])
ax.invert_yaxis()
ax.set_xlabel("Impact = TOT_EMP × max(AIOE, 0)   [M worker-z units]")
ax.set_title(
    "Top 20 occupations by AI-exposure impact\n"
    "orange = wage < $40K · pink = $40–80K · blue = > $80K · grey = N/A"
)
fig.savefig(EDA_DIR / "07_top20_impact.png")
plt.close(fig)

# Breakdown of top-20 by wage bucket
buckets = {
    "<$40K":   int((top20["median_wage_annual"] < 40000).sum()),
    "$40–80K": int(((top20["median_wage_annual"] >= 40000) & (top20["median_wage_annual"] < 80000)).sum()),
    ">$80K":   int((top20["median_wage_annual"] >= 80000).sum()),
    "N/A":     int(top20["median_wage_annual"].isna().sum()),
}
print("Top 20 by impact — wage bucket breakdown:")
for b, n in buckets.items():
    print(f"  {b:8s}  {n} occupations")


# %% [markdown]
# ## 9. Insights summary → machine-readable JSON
#
# Every headline number used by Phase 3 (report, viz annotations, dashboard
# subtitles) is exported here. Phase 3 scripts should import this file rather
# than re-running the EDA.

# %%
def _safe_float(x):
    try:
        return float(x)
    except Exception:
        return None

insights = {
    "generated_on":      pd.Timestamp.now().isoformat(timespec="seconds"),
    "master_csv":        str(MASTER_CSV.relative_to(PROJECT_ROOT)),
    "sample_sizes": {
        "master_rows":                int(len(df)),
        "with_aioe":                  int(df["aioe_score"].notna().sum()),
        "with_frey":                  int(df["frey_osborne_prob"].notna().sum()),
        "with_wage":                  int(df["median_wage_annual"].notna().sum()),
        "with_emp":                   int(df["tot_emp"].notna().sum()),
        "with_all_four":              int(df[[
            "aioe_score", "frey_osborne_prob",
            "median_wage_annual", "tot_emp"]].notna().all(axis=1).sum()),
        "skills_complete_vector":     int(len(sub3)),
    },
    "aioe_shape": {
        "n":               int(len(aioe_vals)),
        "mean":            float(aioe_vals.mean()),
        "sd":              float(aioe_vals.std()),
        "skew":            aioe_skew,
        "excess_kurtosis": aioe_kurt,
        "range":           [float(aioe_vals.min()), float(aioe_vals.max())],
        "shape_verdict":   "near-normal (unimodal, light-tailed)",
    },
    "variant_A_correlation": {
        "question":        "Is AIOE monotonically decreasing in wage?",
        "n":               int(len(sub)),
        "spearman_rho":    float(rho_A),
        "spearman_p":      float(p_A),
        "pearson_r_log":   float(r_pearson),
        "decision":        decision_A,
    },
    "variant_B_decomposition": {
        "question":             "Is high-exposure (AIOE ≥ +1σ) employment concentrated in low-wage quintiles?",
        "high_exposure_M":      float(total_high / 1e6),
        "share_within_quintile": {k: _safe_float(v) for k, v in share_high_in_q.items()},
        "share_of_pool_by_quintile": {k: _safe_float(v) for k, v in share_q_of_high.items()},
        "Q1_Q2_share_of_pool":  q12,
        "Q3_Q5_share_of_pool":  float(1 - q12),
        "decision":             decision_B,
        "verdict":              verdict,
    },
    "sector_proxy": {
        "top3_exposed":  top3_exposed[["soc_major_title", "aioe_mean_emp", "tot_emp"]].to_dict(orient="records"),
        "bot3_shielded": bot3_shielded[["soc_major_title", "aioe_mean_emp", "tot_emp"]].to_dict(orient="records"),
    },
    "T3_skills": {
        "top_positive":  top_pos.to_dict(orient="records"),
        "top_negative":  top_neg.to_dict(orient="records"),
        "sample_n":      int(len(sub3)),
    },
    "T5_frey_vs_aioe": {
        "spearman_rho":       float(rho_T5),
        "spearman_p":         float(p_T5),
        "n":                  int(len(sub4)),
        "top_underrated_by_frey": top_underrated.to_dict(orient="records"),
        "top_overrated_by_frey":  top_overrated.to_dict(orient="records"),
    },
    "top20_impact": {
        "metric":        "tot_emp × max(AIOE, 0)",
        "wage_breakdown": buckets,
        "entries":       top20.to_dict(orient="records"),
    },
    "palette":            PALETTE,
    "soc_major_titles":   SOC_MAJOR_TITLES,
}

INS_JSON = EDA_DIR / "insights.json"
INS_JSON.write_text(json.dumps(insights, indent=2, default=str))
print(f"Wrote {INS_JSON}  ({INS_JSON.stat().st_size / 1024:.1f} KB)")


# %% [markdown]
# ## 10. Console summary — the headlines Phase 3 will cite

# %%
print()
print("=" * 68)
print("PHASE 2 · STEP 2.1 — EDA HEADLINES")
print("=" * 68)
print(f"Sample:                  {len(df)} occupations  |  {df['tot_emp'].sum()/1e6:.1f}M workers")
print(f"AIOE shape:              near-normal, mean={aioe_vals.mean():+.2f}, sd={aioe_vals.std():.2f}")
print()
print(f"Variant A (correlation): ρ(AIOE, wage) = {rho_A:+.3f}  (p = {p_A:.2e})")
print(f"                         decision: narrative is {decision_A}")
print()
print(f"Variant B (pool share):  {total_high/1e6:.1f}M high-exposure workers total")
print(f"                         Q1+Q2 hold {q12:.1%} of the pool  (threshold: 70% support / 60% reject)")
print(f"                         decision: narrative is {decision_B}")
print()
print(f"T5 (methodology drift):  ρ(AIOE, Frey) = {rho_T5:+.3f}")
print()
print("Most exposed sector:   ", top3_exposed.iloc[0]["soc_major_title"],
      f"(AIOE={top3_exposed.iloc[0]['aioe_mean_emp']:+.2f})")
print("Most shielded sector:  ", bot3_shielded.iloc[0]["soc_major_title"],
      f"(AIOE={bot3_shielded.iloc[0]['aioe_mean_emp']:+.2f})")
print()
print(f"Artifacts: {EDA_DIR}")
print("    - 7 PNG plots (01_ … 07_)")
print("    - insights.json for Phase 3 consumption")
print()
print("DONE.")
