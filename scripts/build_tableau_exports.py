# %% [markdown]
# # Phase 3 · Step 3.1 — Tableau Exports
#
# Builds the four CSVs the Tableau workbook will source. Tableau can connect to
# `occupations_master.csv` directly, but V2 (quintile decomposition) and V4
# (skill correlates) need pre-aggregation that is easier in pandas than in
# Tableau LOD expressions. We export everything pre-computed so the workbook
# is purely visual — no calculated fields beyond axis formatting.

# %%
from __future__ import annotations
import pandas as pd
import numpy as np
from pathlib import Path
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[1]
MASTER = ROOT / "data_out" / "occupations_master.csv"
OUT = ROOT / "data_out" / "tableau"
OUT.mkdir(parents=True, exist_ok=True)

# %% SOC major → title (must match build_eda.py §0)
SOC_MAJOR_TITLES = {
    "11": "Management",
    "13": "Business & Financial",
    "15": "Computer & Mathematical",
    "17": "Architecture & Engineering",
    "19": "Life, Physical & Social Science",
    "21": "Community & Social Service",
    "23": "Legal",
    "25": "Education",
    "27": "Arts & Entertainment",
    "29": "Healthcare Practitioners",
    "31": "Healthcare Support",
    "33": "Protective Service",
    "35": "Food Preparation & Serving",
    "37": "Building Grounds Cleaning",
    "39": "Personal Care & Service",
    "41": "Sales",
    "43": "Office & Administrative",
    "45": "Farming, Fishing, Forestry",
    "47": "Construction & Extraction",
    "49": "Installation, Maintenance & Repair",
    "51": "Production",
    "53": "Transportation & Material Moving",
}

# %%
m = pd.read_csv(MASTER)
print(f"Loaded master: {len(m)} occupations × {m.shape[1]} columns")

# Derived columns — replicate the EDA logic so the Tableau extracts are
# self-contained (no cross-script dependency on build_eda.py).
m["soc_major"] = m["occ_code"].astype(str).str[:2]
m["soc_major_title"] = m["soc_major"].map(SOC_MAJOR_TITLES)
m["log_median_wage"] = np.log10(m["median_wage_annual"])

# Employment-weighted wage quintiles — replicate build_eda.py §1 exactly
# so the Tableau exports and the EDA insights agree to the digit.
QUINT_LABELS = ["Q1_low", "Q2", "Q3", "Q4", "Q5_high"]
sub_wq = (m.dropna(subset=["median_wage_annual", "tot_emp"])
            .sort_values("median_wage_annual").copy())
sub_wq["emp_cumshare"] = sub_wq["tot_emp"].cumsum() / sub_wq["tot_emp"].sum()
sub_wq["wage_q_emp"] = pd.cut(
    sub_wq["emp_cumshare"],
    bins=[0.0, 0.2, 0.4, 0.6, 0.8, 1.000001],
    labels=QUINT_LABELS,
    include_lowest=True,
)
m = m.merge(sub_wq[["occ_code", "wage_q_emp"]], on="occ_code", how="left")

# AIOE tier (z-score thresholds at -1, 0, +1)
def tier(x: float) -> str:
    if pd.isna(x): return "NA"
    if x <= -1.0: return "low"
    if x <=  0.0: return "mid_low"
    if x <= +1.0: return "mid_high"
    return "high"

m["aioe_tier"] = m["aioe_score"].apply(tier)
m["aioe_high_flag"] = (m["aioe_score"] >= 1.0).astype(int)

# %% Export 1 — V1 (scatter) + V3 (sector ranking) source
v1 = m[[
    "occ_code", "occ_title", "soc_major", "soc_major_title",
    "tot_emp", "median_wage_annual", "log_median_wage",
    "aioe_score", "aioe_tier", "aioe_high_flag",
    "frey_osborne_prob", "wage_q_emp",
]].copy()
v1.to_csv(OUT / "v1_v3_occupations.csv", index=False)
print(f"v1_v3_occupations.csv  →  {len(v1)} rows")

# Pipeline-aligned exports only: V1 + V3 (sector aggregation) + V2 (heatmap).
# The previous v2_quintile_decomposition.csv and v4_skill_correlates.csv
# exports were retired when Phase 2.2 was re-aligned to the course pipeline
# (V2 = Tableau heatmap, V3 = Tableau treemap; Variant B reasoning lives in
# data_out/eda/insights.json and the V6 white-hat Python figure).

# %% Export 4 — V3 sector aggregation (employment-weighted mean AIOE per SOC major)
sect = (
    m.dropna(subset=["aioe_score", "tot_emp"])
     .groupby(["soc_major", "soc_major_title"], dropna=False)
     .apply(lambda d: pd.Series({
         "aioe_mean_emp": np.average(d["aioe_score"], weights=d["tot_emp"]),
         "tot_emp": d["tot_emp"].sum(),
         "n_occ": len(d),
     }), include_groups=False)
     .reset_index()
     .sort_values("aioe_mean_emp", ascending=False)
)
sect.to_csv(OUT / "v3_sector_ranking.csv", index=False)
print(f"v3_sector_ranking.csv  →  {len(sect)} rows")

# %% Export 5 — V2 heatmap (SOC major × skill category) — pipeline-aligned
# Three skill categories per the pipeline §V2 spec:
#   cognitive · manual · social
# For each (sector, category) we compute the employment-weighted mean of the
# standardised skill scores belonging to that category.
SKILL_CATEGORIES = {
    "cognitive": [
        "skill_reading_comprehension", "skill_writing", "skill_speaking",
        "skill_active_listening", "skill_active_learning",
        "skill_critical_thinking", "skill_complex_problem_solving",
        "skill_judgment_and_decision_making", "skill_mathematics",
        "skill_science", "skill_programming", "skill_systems_analysis",
        "skill_systems_evaluation", "skill_operations_analysis",
        "skill_quality_control_analysis", "skill_technology_design",
        "skill_learning_strategies", "skill_time_management",
    ],
    "manual": [
        "skill_operation_and_control", "skill_equipment_maintenance",
        "skill_repairing", "skill_installation", "skill_troubleshooting",
        "skill_operations_monitoring", "skill_equipment_selection",
        "skill_monitoring",
    ],
    "social": [
        "skill_service_orientation", "skill_social_perceptiveness",
        "skill_negotiation", "skill_persuasion", "skill_instructing",
        "skill_coordination",
        "skill_management_of_personnel_resources",
        "skill_management_of_material_resources",
        "skill_management_of_financial_resources",
    ],
}

m_z = m.copy()
for cat_skills in SKILL_CATEGORIES.values():
    for col in cat_skills:
        if col in m_z.columns:
            mu = m_z[col].mean()
            sd = m_z[col].std()
            if sd and sd > 0:
                m_z[col] = (m_z[col] - mu) / sd

for cat, cols in SKILL_CATEGORIES.items():
    cols_present = [c for c in cols if c in m_z.columns]
    if cols_present:
        m_z[f"_cat_{cat}"] = m_z[cols_present].mean(axis=1, skipna=True)

heatmap_rows = []
for soc_major, group in m_z.groupby("soc_major"):
    title = SOC_MAJOR_TITLES.get(soc_major, soc_major)
    for cat in SKILL_CATEGORIES:
        col = f"_cat_{cat}"
        valid = group.dropna(subset=[col])
        if len(valid) == 0:
            continue
        w = valid["tot_emp"].fillna(0)
        if w.sum() == 0:
            continue
        score = float(np.average(valid[col], weights=w))
        heatmap_rows.append({
            "soc_major": soc_major,
            "soc_major_title": title,
            "skill_category": cat,
            "mean_z_score": score,
            "tot_emp": float(group["tot_emp"].sum()),
        })

v2_heatmap = pd.DataFrame(heatmap_rows)
v2_heatmap.to_csv(OUT / "v2_heatmap_skill_category.csv", index=False)
print(f"v2_heatmap_skill_category.csv  ->  {len(v2_heatmap)} rows  "
      f"({v2_heatmap['soc_major'].nunique()} sectors x {v2_heatmap['skill_category'].nunique()} categories)")

# %% Done
print("\nAll Tableau exports written to:", OUT)
for p in sorted(OUT.glob("*.csv")):
    print(f"  - {p.name}  ({p.stat().st_size/1024:.1f} KB)")
