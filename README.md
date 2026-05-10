# Does AI automation really threaten only low-income jobs?

**Data Visualization 2026 — Master's project · BLS OEWS May 2024 · AIOE (Felten, Raj & Seamans 2021) · Frey & Osborne 2013 · O\*NET 28.x**

Author: Ludovica De Biase · Deadline: 10 May 2026 · Stack: Python + Tableau + JavaScript/D3

---

## What is this project?

A multi-source visual analysis of AI exposure across U.S. occupations, designed around two pre-registered falsification tests:

- **Variant A — correlation.** Spearman ρ between AIOE and median wage across 764 occupations. Headline: ρ = +0.547 (p ≈ 10⁻⁶⁰). The correlation is positive, *opposite* to the public narrative. Decision rule: **REJECTED**.
- **Variant B — pool decomposition.** Of 39.2M U.S. workers in high-exposure occupations (AIOE ≥ +1σ), only **4.8%** sit in the bottom two wage quintiles. The 60% pre-registered reject threshold is exceeded by a factor of 12. Decision rule: **REJECTED**.

A black-hat counter-example (V7) demonstrates how a single source swap (AIOE → Frey-Osborne 2013) plus six small editorial tricks can fabricate the opposite story from the same dataset — the didactic centrepiece of the project.

## WordPress page

URL: *(insert WordPress page URL here once published)*

---

## Quick start

If everything is already generated and you just want to inspect the outputs:

- **Live D3 component:** open `data_out/web/career_explorer.html` in any modern browser.
- **Tableau dashboard:** open `dashboard.twbx` in Tableau Desktop or Tableau Public.
- **Python static figures (V4–V7):** open the PNG / HTML files in `data_out/figs/`.
- **Final report:** read `docs/phase3_step3_2_report.md` (or render to PDF for submission).

To regenerate everything from raw data, follow the step-by-step guide below.

---

## Repository structure

```
project-data-visualization/
├── README.md                              ← this file
├── dashboard.twbx                          ← Tableau Public packaged workbook (V1 + V2 + V3 + Overview dashboard)
├── scripts/                                ← 8 Python build scripts (Phase 1 + 2 + 3)
├── data_out/                               ← all generated artifacts
│   ├── occupations_master.csv              ← Phase 1.3 master table (831 occupations × 49 columns)
│   ├── eda/                                ← Phase 2.1 exploratory PNGs + insights.json
│   ├── tableau/                            ← Phase 3.2 Tableau-ready CSVs
│   ├── figs/                               ← Phase 3.1 V4 (HTML) + V5 / V6 / V7 (PNG)
│   ├── web/                                ← Phase 3.3 JS Career Explorer (HTML)
│   └── blackhat/                           ← Phase 3.1 V7 PNG + manipulations.json
└── docs/                                   ← 8 markdown documents covering Phases 1, 2, 3
    ├── phase1_step1_1_framing.md
    ├── phase1_step1_2_data_cards.md
    ├── phase1_step1_4_limitations.md
    ├── phase2_step2_1_eda_insights.md
    ├── phase2_step2_2_design_decisions.md
    ├── phase2_step2_3_creative_viz.md
    ├── phase3_step3_1_build_log.md
    └── phase3_step3_2_report.md            ← the 5-page report (renders to PDF for submission)
```

---

## Requirements

- **Python 3.10 or newer** (tested on 3.10).
- **Python packages:** `pandas`, `numpy`, `matplotlib`, `scipy`, `plotly`. Install with:
  ```bash
  pip install pandas numpy matplotlib scipy plotly
  ```
- **Tableau Desktop or Tableau Public** — to open `dashboard.twbx`. Free download at <https://www.tableau.com/products/public/download>.
- **Modern browser** (Chrome / Edge / Firefox / Safari) — to open the JS Career Explorer (uses D3 v7 from CDN).

---

## How to run the pipeline (step-by-step)

The Python pipeline is fully automated and runs end-to-end in **~35 seconds** on a standard laptop. Each script is independently runnable from the project root.

### Step 1 · Build the master table (Phase 1.3)

```bash
python scripts/build_master_table.py
```

**Purpose:** integrates the four raw data sources (BLS OEWS May 2024, AIOE, Frey-Osborne 2013, O\*NET 28.x Skills) via the SOC 2010 ↔ 2018 crosswalk and the O\*NET 8-digit → 6-digit aggregation.

**Runtime:** ~10 seconds.

**Outputs produced:**
- `data_out/occupations_master.csv` — 831 occupations × 49 columns (employment, wages, AIOE, Frey, 35 O\*NET skills)
- `data_out/occupations_master.parquet` — same data in Parquet format

**Coverage achieved (employment-weighted):** AIOE 98.7%, Frey 90.0%, O\*NET Skills 96.4%.

---

### Step 2 · Generate the EDA findings (Phase 2.1)

```bash
python scripts/build_eda.py
```

**Purpose:** runs the 7 exploratory analyses required by the pipeline §2.1 (univariate distributions, AIOE × wage scatter, quintile decomposition, sector aggregation, skill drivers, AIOE vs Frey, top-20 impact). Computes Variant A and Variant B headline numbers.

**Runtime:** ~12 seconds.

**Outputs produced:**
- `data_out/eda/01_univariate_distributions.png`
- `data_out/eda/02_aioe_vs_wage_scatter.png`
- `data_out/eda/03_high_exposure_by_quintile.png`
- `data_out/eda/04_aioe_by_soc_major.png`
- `data_out/eda/05_skills_vs_aioe.png`
- `data_out/eda/06_aioe_vs_frey.png`
- `data_out/eda/07_top20_impact.png`
- `data_out/eda/insights.json` — machine-readable summary of every numeric claim in the report

---

### Step 3 · Prepare Tableau data (Phase 3.2 data prep)

```bash
python scripts/build_tableau_exports.py
```

**Purpose:** writes three pre-aggregated CSVs that the Tableau workbook sources directly. Pre-aggregation in pandas keeps the Tableau workbook free of complex calculated fields.

**Runtime:** ~3 seconds.

**Outputs produced:**
- `data_out/tableau/v1_v3_occupations.csv` — 831 rows · powers V1 scatter
- `data_out/tableau/v2_heatmap_skill_category.csv` — 66 rows (22 sectors × 3 skill categories) · powers V2 heatmap
- `data_out/tableau/v3_sector_ranking.csv` — 22 rows (one per SOC major) · powers V3 treemap

---

### Step 4 · Build the Python figures (Phase 3.1)

The four V4–V7 deliverables are produced by four separate scripts. Run all four in any order:

```bash
python scripts/build_v4_explanatory.py    # ~2 s · V4 Plotly explanatory view (3 archetypes)
python scripts/build_v5_creative.py       # ~3 s · V5 Matplotlib creative landscape (diagonal gradient)
python scripts/build_v6_whitehat.py       # ~2 s · V6 Matplotlib white hat (decile distribution)
python scripts/build_blackhat_v7.py       # ~2 s · V7 Matplotlib black hat (wages <$40K, alarmist)
```

**Outputs produced:**
- `data_out/figs/V4_explanatory_archetypes.html` (~69 KB) — interactive Plotly figure: 3 occupational archetypes (Accountants & Auditors / Registered Nurses / Home Health and Personal Care Aides) annotated with plain-language explanation of why each AIOE level
- `data_out/figs/V5_creative_landscape.png` (~530 KB at 150 dpi) — static Matplotlib scatter with diagonal-gradient background encoding the joint AIOE × wage space
- `data_out/figs/V6_whitehat_decile.png` (~195 KB) — bar chart: high-AIOE share by employment-weighted wage decile, honest scale, 60% pre-registered reject threshold reference line, methodology annotation
- `data_out/figs/V7_blackhat_truncated.png` (~280 KB) — black-hat scatter with seven deliberate manipulations (source swap to Frey, wage truncated to <$40K, alarmist palette, editorial title, no methodology, cherry-picked annotations, dropped sample size)
- `data_out/blackhat/v7_blackhat_scatter.png` — same as above, kept as a duplicate for the report
- `data_out/blackhat/v7_manipulations.json` — machine-readable enumeration of the seven manipulations with `honest` vs `blackhat` payload pairs (cited line-by-line in the report's didactic section)

---

### Step 5 · Build the JS Career Risk Explorer (Phase 3.3 — 10% graded separately)

```bash
python scripts/build_career_explorer.py
```

**Purpose:** generates a single self-contained HTML page that embeds the data, a vanilla-JS autocomplete dropdown over 764 occupations, a metrics panel, and a D3 v7 horizontal bar showing where the chosen occupation sits on its sector's AIOE continuum.

**Runtime:** less than 1 second.

**Output produced:**
- `data_out/web/career_explorer.html` (~123 KB self-contained, only D3 v7 fetched from CDN) — open in any browser to interact

**Pipeline §3.3 requirements satisfied:** dropdown autocomplete · dynamic metrics output (AIOE, wage, employment, sector comparison) · D3 horizontal bar in sector continuum · D3 v7 only for SVG, vanilla JS for the rest.

---

### Step 6 · (Manual) Build the Tableau workbook

The Tableau workbook `dashboard.twbx` is the only deliverable that is **not** produced by a Python script — it is built manually in Tableau Desktop or Tableau Public following the worksheet guide in `docs/phase2_step2_2_design_decisions.md` §3.

**Sources used (already prepared in Step 3):** `data_out/tableau/v1_v3_occupations.csv`, `data_out/tableau/v2_heatmap_skill_category.csv`, `data_out/tableau/v3_sector_ranking.csv`.

**Worksheets in the workbook:** V1 (AIOE × wage scatter), V2 (sector × skill heatmap), V3 (sector treemap), plus the "Overview" dashboard combining V1+V2+V3 with bidirectional cross-filter Dashboard Actions.

---

## All deliverables in one table (Pipeline V1–V7 + JS)

| # | Tool | Description | File |
|---|------|-------------|------|
| V1 | Tableau | AIOE × wage scatter · bubble = employment · colour = sector · click filters V2 + V3 | `dashboard.twbx` worksheet "V1" |
| V2 | Tableau | Heatmap — sector × skill category (cognitive/manual/social) · linked to V1 | `dashboard.twbx` worksheet "V2" |
| V3 | Tableau | Treemap — employment by sector · colour = AIOE · bidirectional cross-filter with V1 | `dashboard.twbx` worksheet "V3" |
| V4 | Python Plotly | Explanatory view — 3 occupational archetypes annotated for non-experts | `data_out/figs/V4_explanatory_archetypes.html` |
| V5 | Python Matplotlib | Creative viz — Occupation Risk Landscape (diagonal-gradient scatter) | `data_out/figs/V5_creative_landscape.png` |
| V6 | Python Matplotlib | White hat — high-AIOE share by employment-weighted wage decile · honest scale | `data_out/figs/V6_whitehat_decile.png` |
| V7 | Python Matplotlib | Black hat — wages <$40K filter, alarmist palette · seven deliberate manipulations | `data_out/figs/V7_blackhat_truncated.png` + `data_out/blackhat/v7_manipulations.json` |
| JS | D3 + vanilla JS | Career Risk Explorer — autocomplete dropdown + sector continuum bar (10% graded separately) | `data_out/web/career_explorer.html` |

---

## Verifying the outputs

After running the full pipeline (Steps 1–5), you should have:

```
data_out/occupations_master.csv          # ~270 KB · 831 rows
data_out/occupations_master.parquet      # ~250 KB
data_out/eda/                            # 7 PNGs + insights.json
data_out/tableau/                        # 3 CSVs (v1_v3, v2_heatmap, v3_sector)
data_out/figs/                           # V4 HTML + V5/V6/V7 PNGs
data_out/web/career_explorer.html        # JS Career Explorer (~123 KB)
data_out/blackhat/                       # V7 duplicate PNG + manipulations.json
```

Quick sanity check that the headline numbers are correct: open `data_out/eda/insights.json` and verify:
- `variant_A_correlation.spearman_rho` ≈ 0.5466
- `variant_A_correlation.n` = 764
- `variant_B_decomposition.Q1_Q2_share_of_pool` ≈ 0.0484
- `variant_B_decomposition.high_exposure_M` ≈ 39.16
- `T5_frey_vs_aioe.spearman_rho` ≈ -0.3625

---

## Project documentation index

For depth on each Phase, read the corresponding markdown documents in `docs/`:

| Phase | Document | Topic |
|-------|----------|-------|
| 1.1 | `phase1_step1_1_framing.md` | Research question, audience (data-driven journalists), T1–T5 task analysis |
| 1.2 | `phase1_step1_2_data_cards.md` | Four data sources documented (BLS, AIOE, Frey, O\*NET), crosswalk, AIOE-replaces-Pew rationale |
| 1.4 | `phase1_step1_4_limitations.md` | Bias declarations: U.S.-only scope, AIOE pre-2023 vintage, Frey 2013 historical, SOC aggregation, anti-cherry-picking pre-commitment |
| 2.1 | `phase2_step2_1_eda_insights.md` | EDA findings with all numbers from `insights.json` (Variant A/B, sectors, skills, Frey drift) |
| 2.2 | `phase2_step2_2_design_decisions.md` | Chart budget V1–V7 + JS, palette, per-chart encoding spec, Shneiderman task mapping, rejected alternatives, honest-by-construction checklist |
| 2.3 | `phase2_step2_3_creative_viz.md` | V5 Option A diagonal-gradient scatter — decision rationale |
| 3.1 | `phase3_step3_1_build_log.md` | Engineering record of Phase 3, scripts → file mapping, reproducibility commands |
| 3.2 | `phase3_step3_2_report.md` | Final 5-page report (renders to PDF for submission) |

---

## Sources

- BLS Occupational Employment and Wage Statistics (OEWS), May 2024 national release. <https://www.bls.gov/oes/>
- Felten, E., Raj, M., & Seamans, R. (2021). *Occupational, Industry, and Geographic Exposure to Artificial Intelligence: A Novel Dataset and Its Potential Uses*. Strategic Management Journal.
- Frey, C. B., & Osborne, M. A. (2013). *The Future of Employment: How Susceptible Are Jobs to Computerisation?*. Oxford Martin Programme.
- O\*NET 28.x Skills file (8-digit O\*NET-SOC). <https://www.onetcenter.org/database.html>
