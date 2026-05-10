# Phase 3 · Step 3.1–3.4 — Build log (pipeline-aligned)

**Inputs:** `data_out/occupations_master.csv` (Phase 1) · `data_out/eda/insights.json` (Phase 2.1) · design specs in `phase2_step2_2_design_decisions.md` and `phase2_step2_3_creative_viz.md` · course pipeline (`pipeline_dataviz_2026.pdf`).
**Outputs:** four Python figures (V4, V5, V6, V7), four Tableau-ready CSVs, one self-contained JS Career Risk Explorer, one black-hat manipulations log.

This document is the engineering record of Phase 3, restructured around the pipeline's V1–V7 + JS chart budget (see `phase2_step2_2_design_decisions.md` §2 for the full mapping). It does not re-argue design choices (those are frozen in 2.2 / 2.3); it records *what was built, where it lives, and how to regenerate it deterministically*.

---

## 1 · Pipeline mapping vs. files in repo

| # | Pipeline spec | Tool         | File                                                       | Status |
|---|---------------|--------------|------------------------------------------------------------|--------|
| V1 | Tableau Scatter — AIOE × wage, color = sector            | Tableau   | `data_out/tableau/v1_v3_occupations.csv` + workbook  | Data ready · workbook manual |
| V2 | Tableau Heatmap — sector × skill category                | Tableau   | `data_out/tableau/v2_heatmap_skill_category.csv` + workbook | Data ready · workbook manual |
| V3 | Tableau Treemap — employment by sector, color = AIOE     | Tableau   | `data_out/tableau/v3_sector_ranking.csv` + workbook  | Data ready · workbook manual |
| V4 | Python Plotly Explanatory — 3 occupational archetypes    | Python    | `data_out/figs/V4_explanatory_archetypes.html`        | ✓ Built |
| V5 | Python Matplotlib Creative — diagonal-gradient landscape | Python    | `data_out/figs/V5_creative_landscape.png`             | ✓ Built |
| V6 | Python Matplotlib White hat — risk by wage decile        | Python    | `data_out/figs/V6_whitehat_decile.png`                | ✓ Built |
| V7 | Python Matplotlib Black hat — wages <$40K, alarmist      | Python    | `data_out/figs/V7_blackhat_truncated.png` + `data_out/blackhat/v7_manipulations.json` | ✓ Built |
| JS | D3 + vanilla JS Career Risk Explorer — autocomplete + bar | JS       | `data_out/web/career_explorer.html`                   | ✓ Built (10% graded separately) |

## 2 · Phase 3.1 Python visualizations

Four scripts, four figures. Each script is independently runnable from project root.

### V4 — Explanatory view (Plotly)
`scripts/build_v4_explanatory.py` → `data_out/figs/V4_explanatory_archetypes.html` (~69 KB)
Three occupational archetypes selected to span the AIOE × wage space, on top of a faded scatter of all 764 occupations:
- **Accountants and Auditors** (high AIOE, mid-high wage) — high-skill cognitive worker exposed to AI.
- **Registered Nurses** (mid AIOE, high wage) — interpersonal healthcare worker, partial exposure.
- **Home Health and Personal Care Aides** (low AIOE, low wage) — physical care worker shielded from AI.

Each archetype has a Plotly annotation panel with: occupation title, headline metrics, comparison to sector mean, plain-language explanation of *why* the AIOE is high/mid/low. Plotly chosen for hover interactivity without requiring a full D3 build (pipeline §3.1 explicitly accepts Plotly for V4).

### V5 — Creative viz Occupation Risk Landscape (Matplotlib)
`scripts/build_v5_creative.py` → `data_out/figs/V5_creative_landscape.png` (~530 KB at 150 dpi)
The diagonal-gradient scatter that is the project's creative viz. Background gradient rendered via `imshow` with bilinear interpolation between corner colours: BL = `aioe_low` (deep blue), TR = `aioe_high` (deep red), TL/BR = neutral mid. The dots overlay this gradient, coloured independently by AIOE tier. Top-5 employment occupations annotated; ρ = +0.547 corner stat displayed; BLS top-code ($239K) reference line visible. Off-diagonal labels (privileged shelter / vulnerability zone) sit in the empty quadrants where the public narrative would predict density.

### V6 — White hat by wage decile (Matplotlib)
`scripts/build_v6_whitehat.py` → `data_out/figs/V6_whitehat_decile.png` (~195 KB)
Ten vertical bars, one per employment-weighted wage decile (~15.4M U.S. workers each). Bar height = % of workers in that decile with high AIOE exposure (≥ +1σ). Reference line at 60% (the pre-registered Variant B reject threshold). Outlier callout names high-wage occupations that nevertheless have high AIOE (e.g. Actuaries +1.52, $120K). Methodological annotation inline. Pipeline §3.4 white-hat checklist compliant: honest scale, descriptive title, methodology visible, high-wage outliers shown.

### V7 — Black hat truncated (Matplotlib)
`scripts/build_blackhat_v7.py` → `data_out/blackhat/v7_blackhat_scatter.png` + `data_out/figs/V7_blackhat_truncated.png` (~280 KB)
Pipeline-compliant: wages truncated to <$40K (drops 84% of the sample), alarmist red/orange palette, editorial title "AI targets the working class — who's next?", source swap to Frey-Osborne 2013 relabelled "AI risk score", no methodology, cherry-picked annotations. Seven manipulations enumerated in `data_out/blackhat/v7_manipulations.json` for didactic citation in the report.

## 3 · Phase 3.2 Tableau exports

`scripts/build_tableau_exports.py` writes three CSVs under `data_out/tableau/`. Tableau Desktop sources from these directly; the workbook reduces to pure visual encoding (no calculated fields beyond axis formatting).

| File                                | Rows | Powers      |
|-------------------------------------|------|-------------|
| `v1_v3_occupations.csv`             | 831  | V1 scatter (and alternative source for V3) |
| `v2_heatmap_skill_category.csv`     | 66   | V2 heatmap (22 sectors × 3 skill categories) |
| `v3_sector_ranking.csv`             | 22   | V3 treemap (sector × employment × AIOE)    |

The pipeline V1–V3 bundle is built manually in Tableau Desktop following the worksheet guide in `phase2_step2_2_design_decisions.md` §3, with cross-filter Dashboard Actions wired per §5. The `dashboard.twbx` file is produced by Tableau Desktop, not by this script.

## 4 · Phase 3.3 JS Career Risk Explorer

`scripts/build_career_explorer.py` → `data_out/web/career_explorer.html` (~123 KB self-contained).

Embeds the data, a vanilla-JS autocomplete dropdown over 764 occupation titles, a metrics panel (AIOE z-score with tier colour, median wage, employment, comparison vs sector mean), and a D3 v7 horizontal bar that places the chosen occupation on its sector's AIOE continuum (gradient blue→red, sector employment-weighted mean as dashed tick, occupation as filled circle marker). D3 used only for the SVG bar — the rest is vanilla JS/HTML/CSS to keep complexity bounded (pipeline §3.3 explicitly warns against over-engineering).

Pipeline §3.3 requirements satisfied: occupation dropdown with autocomplete ✓ · dynamic output (AIOE, wage, employment, sector comparison) ✓ · D3 horizontal bar in sector continuum ✓ · D3 v7 only for SVG, vanilla elsewhere ✓ · originality with real processed data ✓.

## 5 · Phase 3.4 white-hat / black-hat finals

V6 and V7 covered above. The didactic side-by-side comparison goes into the report (`phase3_step3_2_report.md` §"Black-hat — how to fabricate the opposite story"), citing each of the seven manipulations from `v7_manipulations.json` line by line.

## 6 · Honest-by-construction checklist verification

Per `phase2_step2_2_design_decisions.md` §7, every white-hat chart (V1–V6) must pass these five before delivery:

1. **No truncated axes on white-hat charts.** ✓ V1 wage axis log-full-range, V2 categorical, V3 categorical, V4 wage log-full-range, V5 wage log-full-range, V6 0–70% on Y. (V7 truncates intentionally — that's the black-hat point.)
2. **Base consistency.** ✓ All bar/scatter charts have unit-labelled axes; V6 explicitly says "Share of workers in decile with high AI exposure (AIOE ≥ +1σ)".
3. **No composite risk score.** ✓ AIOE and Frey are never blended; V7 is the only chart where Frey appears (alone, relabelled — by design, didactic).
4. **Sample size visible.** ✓ V4 caption: n = 764. V5 caption: n = 764. V6 caption: ~15.4M per decile. V1 dashboard caption (Tableau): ρ + n.
5. **Palette consistency.** ✓ All white-hat charts use the diverging RdBu defined in `build_eda.py` §0. V7 alarmist palette is labelled black-hat.

## 7 · Reproducibility

```
python scripts/build_master_table.py         # ~10 s · Phase 1
python scripts/build_eda.py                  # ~12 s · Phase 2.1
python scripts/build_tableau_exports.py      # ~3 s  · Phase 3.2 data prep
python scripts/build_v4_explanatory.py       # ~2 s  · Phase 3.1 V4
python scripts/build_v5_creative.py          # ~3 s  · Phase 3.1 V5
python scripts/build_v6_whitehat.py          # ~2 s  · Phase 3.1 V6
python scripts/build_blackhat_v7.py          # ~2 s  · Phase 3.1 V7
python scripts/build_career_explorer.py      # <1 s  · Phase 3.3 JS Career Explorer
```

Total pipeline runtime: ~35 seconds on a standard laptop. The Tableau workbook (`dashboard.twbx`) is built manually in Tableau Desktop following the §3 worksheet guide.

## 8 · Cleanup status

Earlier exploratory iterations produced files that are no longer referenced. The cleanup is complete except for a single residual file:

- `scripts/build_v5_d3_component.py` — deleted ✓
- `data_out/web/v5_aioe_wage_scatter.html` — deleted ✓
- `data_out/tableau/v2_quintile_decomposition.csv` — deleted ✓
- `data_out/tableau/v4_skill_correlates.csv` — deleted ✓
- `data_out/web/occupations.json` — **still on disk; delete from File Explorer before submission packaging** (was the slim payload for the old D3 V5; the Career Explorer embeds its own data inline now).

## 9 · Open follow-ups (not blocking)

- Add explicit `<label>` elements on the Career Explorer search input for screen readers.
- Add keyboard navigation in the Career Explorer (Tab cycles through occupations by employment desc).
- Build `dashboard.twbx` manually in Tableau Desktop following §3 of `phase2_step2_2_design_decisions.md`; export a static PNG of the dashboard for inclusion in the report alongside the live Tableau Public embed.

These items are tracked here so they are not lost in the Phase 4 submission rush.
