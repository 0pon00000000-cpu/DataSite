# %% [markdown]
# # Phase 3 · Step 3.1 — V4 Explanatory view (Plotly)
#
# Three occupational archetypes annotated with metrics + plain-language
# explanation, on top of a faded scatter of all 764 occupations. Designed
# for non-expert readers (pipeline §3.1 V4 spec).
#
# Output:  data_out/figs/V4_explanatory_archetypes.html

# %%
import json
from pathlib import Path
import pandas as pd
import numpy as np
import plotly.graph_objects as go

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

# %%
m = pd.read_csv(MASTER)
sub = m.dropna(subset=["aioe_score", "median_wage_annual", "tot_emp"]).copy()
print(f"Sample: {len(sub)} occupations")

# Three archetypes, hand-picked to span the AIOE × wage space and to
# represent very different work logics. Each archetype gets a plain-language
# annotation explaining WHY its AIOE score is high / mid / low.
ARCHETYPES = [
    {
        "code":  "13-2011",
        "label": "Accountants and Auditors",
        "tier":  "high",
        "story": (
            "<b>High AI exposure (cognitive, white-collar)</b><br>"
            "Modern AI excels at the language and pattern-recognition tasks<br>"
            "that dominate this job: parsing financial statements, drafting<br>"
            "narratives, classifying transactions. High wage (~$82K) and<br>"
            "high exposure go together."
        ),
    },
    {
        "code":  "29-1141",
        "label": "Registered Nurses",
        "tier":  "mid_high",
        "story": (
            "<b>Mid AI exposure (interpersonal, healthcare)</b><br>"
            "Some clinical reasoning tasks AI can assist (charting, triage<br>"
            "summaries) but bedside care, physical assessment and patient<br>"
            "trust require a human. Wage above the median (~$93K), exposure<br>"
            "near the mean."
        ),
    },
    {
        "code":  "31-1120",
        "label": "Home Health and Personal Care Aides",
        "tier":  "low",
        "story": (
            "<b>Low AI exposure (physical care, low-wage)</b><br>"
            "Bathing, mobility assistance, monitoring vital signs in the<br>"
            "home — physical-presence work that current AI cannot perform.<br>"
            "Low wage (~$35K), low exposure: the public narrative would<br>"
            "predict high exposure here, but AI is silent on this kind of work."
        ),
    },
]

# Map each archetype to actual data rows
arch_rows = []
for a in ARCHETYPES:
    row = sub[sub["occ_code"] == a["code"]]
    if len(row) == 0:
        raise SystemExit(f"Archetype {a['code']} not found in master")
    r = row.iloc[0].to_dict()
    arch_rows.append({**a, **r})

# Sector-mean AIOE, for "compared to sector mean" annotation
soc_major_mean = (
    sub.assign(soc_major=sub["occ_code"].astype(str).str[:2])
       .groupby("soc_major")
       .apply(lambda d: np.average(d["aioe_score"], weights=d["tot_emp"]),
              include_groups=False)
)

def tier_color(t):
    return PALETTE[t]

# %% Build the figure
fig = go.Figure()

# Background scatter: all 764 occupations, faded
fig.add_trace(go.Scatter(
    x=sub["aioe_score"],
    y=sub["median_wage_annual"],
    mode="markers",
    marker=dict(
        size=np.sqrt(sub["tot_emp"]) / 70,
        color=PALETTE["muted"],
        opacity=0.18,
        line=dict(width=0),
    ),
    name="All 764 occupations",
    hovertemplate="%{customdata}<br>AIOE: %{x:.2f}<br>Wage: $%{y:,.0f}<extra></extra>",
    customdata=sub["occ_title"],
))

# Three archetype highlights
for r in arch_rows:
    soc_major = str(r["occ_code"])[:2]
    sec_mean = float(soc_major_mean.get(soc_major, np.nan))
    diff = r["aioe_score"] - sec_mean
    diff_str = f"{diff:+.2f}σ vs. sector mean"

    fig.add_trace(go.Scatter(
        x=[r["aioe_score"]],
        y=[r["median_wage_annual"]],
        mode="markers",
        marker=dict(
            size=max(np.sqrt(r["tot_emp"]) / 50, 18),
            color=tier_color(r["tier"]),
            opacity=0.92,
            line=dict(width=2.0, color=PALETTE["ink"]),
        ),
        name=r["label"],
        hovertemplate=(
            f"<b>{r['label']}</b><br>"
            f"SOC {r['occ_code']}<br>"
            f"AIOE: {r['aioe_score']:.2f} ({diff_str})<br>"
            f"Wage: ${r['median_wage_annual']:,.0f}<br>"
            f"Workers: {r['tot_emp']:,.0f}<extra></extra>"
        ),
    ))

# Annotation callouts for each archetype
ann_offsets = [
    {"ax": 90,  "ay": -90},   # high archetype: callout up-right
    {"ax": 110, "ay": 60},    # mid archetype: callout right-down
    {"ax": 110, "ay": -60},   # low archetype: callout right-up
]
for r, off in zip(arch_rows, ann_offsets):
    fig.add_annotation(
        x=r["aioe_score"],
        y=r["median_wage_annual"],
        ax=off["ax"], ay=off["ay"],
        xref="x", yref="y", axref="pixel", ayref="pixel",
        text=f"<b>{r['label']}</b><br><span style='font-size:11px'>{r['story']}</span>",
        showarrow=True, arrowhead=2, arrowsize=0.9, arrowwidth=1.3,
        arrowcolor=PALETTE["ink"],
        bgcolor="rgba(255,255,255,0.92)",
        bordercolor=tier_color(r["tier"]),
        borderwidth=1.5, borderpad=6,
        align="left", font=dict(size=12, color=PALETTE["ink"], family="-apple-system, Segoe UI, sans-serif"),
    )

# Reference line at AIOE = 0
fig.add_vline(x=0, line=dict(color=PALETTE["grid"], dash="dash", width=1))

# Layout
fig.update_layout(
    title=dict(
        text=("<b>Three U.S. occupational archetypes — does AI threaten only the working class?</b><br>"
              "<span style='font-size:13px;color:#555'>"
              "Each dot is one of 764 U.S. occupations · "
              "AIOE z-score on X · median annual wage on Y (log scale) · "
              "dot size = employment</span>"),
        x=0.02, xanchor="left",
    ),
    xaxis=dict(
        title="AIOE — AI Occupational Exposure (z-score)",
        range=[-3.2, 3.2], zeroline=False,
        gridcolor=PALETTE["grid"],
    ),
    yaxis=dict(
        title="Median annual wage (USD, log scale)",
        type="log", range=[np.log10(18000), np.log10(260000)],
        gridcolor=PALETTE["grid"],
    ),
    plot_bgcolor="white", paper_bgcolor="white",
    hovermode="closest",
    width=1100, height=680,
    margin=dict(l=70, r=30, t=110, b=70),
    showlegend=False,
    font=dict(family="-apple-system, Segoe UI, sans-serif", color=PALETTE["ink"]),
)

# Source citation
fig.add_annotation(
    text=("Sources: BLS OEWS May 2024 · AIOE (Felten, Raj &amp; Seamans 2021) · "
          "n = 764 occupations with complete AIOE × wage data"),
    xref="paper", yref="paper", x=0.02, y=-0.10,
    xanchor="left", yanchor="top",
    showarrow=False,
    font=dict(size=10, color="#666"),
)

# %%
out_html = OUT / "V4_explanatory_archetypes.html"
fig.write_html(out_html, include_plotlyjs="cdn", full_html=True)
print(f"Wrote {out_html}  ({out_html.stat().st_size / 1024:.1f} KB)")

# Also export PNG for the report (try-except so kaleido failure doesn't break the build)
try:
    out_png = OUT / "V4_explanatory_archetypes.png"
    fig.write_image(out_png, width=1100, height=680, scale=1.5)
    print(f"Wrote {out_png}  ({out_png.stat().st_size / 1024:.1f} KB)")
except Exception as e:
    print(f"PNG export skipped (kaleido not installed?): {e}")
