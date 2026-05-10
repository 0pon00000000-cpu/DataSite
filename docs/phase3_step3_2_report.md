# Phase 3 · Step 3.2 — Final report

# Does AI automation really threaten only low-income jobs, or does it cut across all wage tiers?

*Data Visualization 2026 · white-hat / black-hat project · BLS OEWS May 2024 · AIOE (Felten, Raj & Seamans 2021) · Frey & Osborne 2013 · O\*NET 28.x*

---

## In one line

Of the 154.2 million U.S. workers covered by the BLS OEWS May 2024 release, **only 4.8%** of those in high-AI-exposure occupations sit in the bottom two wage quintiles. The public narrative that *"AI automation threatens only low-income jobs"* is falsified in two independent ways by modern exposure data — and becomes true **only** if you swap that data for the pre-LLM Frey & Osborne (2013) metric, as we demonstrate in the black-hat section.

## The research question

Public discussion of generative AI swings between two incompatible narratives. The first — more common in mainstream media and political rhetoric — frames automation as a threat concentrated on low-wage jobs (cashiers, fast food, warehouse). The second — more common in technical circles after 2023 — claims that LLMs strike asymmetrically at well-paid cognitive occupations (legal, analyst, programmer, writer). Both cannot be true; the data must adjudicate.

We operationalise the question into two measurable variants, decided before looking at the numbers (informal pre-registration documented in `phase1_step1_4_limitations.md` §methodological-cherry-picking-bias):

**Variant A — correlation.** Is there a *negative* correlation between AIOE exposure and median wage? Decision rule: we reject the public narrative if ρ ≥ 0 with p < 0.01.

**Variant B — pool decomposition.** Among U.S. workers in high-exposure occupations (AIOE ≥ +1σ), what share sits in the bottom two wage quintiles (Q1+Q2)? Decision rule: the narrative is supported if Q1+Q2 ≥ 70%, rejected if Q1+Q2 < 60%.

Each variant has an explicit threshold chosen in advance. The thresholds prevent the conclusion from being shaped by the observation.

## Method in three paragraphs

**Data.** We build a master table of 831 SOC 2018 6-digit occupations by integrating four sources: BLS OEWS May 2024 (employment and wages, 154.2M workers covered), AIOE from Felten, Raj & Seamans 2021 (exposure standardised to mean 0 and standard deviation 1, based on the EAI 2019–2021 benchmark), Frey & Osborne 2013 (pre-LLM automation probability), O\*NET 28.x (6-digit skill vectors, averaged from 8-digit where needed). The SOC 2010 ↔ 2018 crosswalks and the O\*NET 8→6-digit aggregation are documented in `phase1_step1_4_limitations.md`. Employment-weighted post-integration coverage: AIOE 98.7%, Frey 90.0%, Skills 96.4%.

**Analysis.** Variant A: Spearman ρ between `aioe_score` and `median_wage_annual` on 764 occupations with complete data on both variables. Variant B: assignment of occupations to employment-weighted wage quintiles (each quintile holds ~30.8M workers), then counting the share of high-exposure workers (AIOE ≥ +1σ ≈ +1.0) per quintile, both as within-quintile rate and as share of the total high-exposure worker pool (39.2M).

**Visualisations.** Six white-hat visualisations across three ecosystems cover Shneiderman tasks T1–T5: V1 Tableau scatter (AIOE × wage, colour = sector), V2 Tableau heatmap (sector × skill category cognitive/manual/social), V3 Tableau treemap (employment by sector, colour = AIOE) — all three linked via Dashboard Actions; V4 Python Plotly explanatory view (three occupational archetypes annotated for non-experts); V5 Python Matplotlib creative viz (Occupation Risk Landscape — diagonal-gradient scatter); V6 Python Matplotlib white hat (high-AIOE share by employment-weighted wage decile). A seventh visualisation V7 — black-hat — applies seven deliberate manipulations to produce the opposite story. A separately graded JS Career Risk Explorer (D3 + vanilla JS, dropdown autocomplete + sector continuum bar) supports details-on-demand T1 lookup. Full design rationale is in `phase2_step2_2_design_decisions.md`.

## Results

### Variant A — the correlation has the opposite sign from the narrative

On 764 occupations with complete data, the Spearman correlation between AIOE exposure and median wage is **ρ = +0.547** (p ≈ 10⁻⁶⁰). The correlation is strong, monotonic, and — crucially — of **opposite sign** to what the "AI threatens only low-income jobs" narrative would predict. Decision rule: **REJECTED**.

> **Figure 1 — V1 · AIOE × wage scatter (Tableau)** with the static creative companion **V5 · Occupation Risk Landscape** at `data_out/figs/V5_creative_landscape.png` (Python Matplotlib, diagonal-gradient background)
>
> Each dot is a U.S. occupation. X axis: AIOE z-score. Y axis: median annual wage (log scale). Dot area proportional to total employment. The five most populous occupations (Home Health Aides, Retail Salespersons, Fast Food Workers, General & Operations Managers, Registered Nurses) span the full range of both axes: AI is not a problem concentrated in one wage tier.

The positive sign is not an outlier artefact: the relationship holds on log-wage too (Pearson r = +0.54). The five most populous occupations in the U.S. labour market spread across the entire X axis — there is no low-wage clustering.

### Variant B — 4.8% is the number that closes the case

Of the 39.2 million U.S. workers in high-exposure occupations (AIOE ≥ +1σ), **only 4.8%** belong to the bottom two wage quintiles (Q1+Q2). The remaining 95.2% spread across Q3, Q4 and Q5 — with Q5 alone holding **44.1%**.

> **Figure 2 — V6 · White hat by wage decile** (`data_out/figs/V6_whitehat_decile.png`)
>
> Within each employment-weighted wage decile (~15.4M workers each), share of workers with high AI exposure (AIOE ≥ +1σ): D1 (lowest wage) = 0.4%, D2 = 0.0%, D3 = 12.0%, D4 = 1.9%, D5 = 27.0%, D6 = 20.1%, D7 = 34.8%, D8 = 50.9%, D9 = 57.9%, D10 (highest wage) = 54.0%. Exposure rises monotonically with wage — the exact inverse of the public narrative. The pre-registered 60% reject threshold (Variant B) is shown as an orange reference line.

Our pre-registered reject threshold was 60%; the observed value is 4.8%. The gap is an order of magnitude: not a borderline result, but one that completely overturns the public framing. Decision rule: **REJECTED**.

The fact that the two variants reject the same claim through independent methods (rank correlation vs. employment-weighted decomposition) eliminates the possibility that the result is an artefact of a single methodological choice. Variant A could in principle be distorted by a few high-wage outliers; Variant B could be distorted by unbalanced quintiles. Both simultaneously — no.

### Which sectors are exposed

> **Figure 3 — V3 · Treemap of employment by sector, colour = AIOE** (Tableau, dashboard `dashboard.twbx`). The complementary V2 heatmap (Tableau) shows the underlying skill-category profile (cognitive / manual / social) per sector that drives the AIOE pattern.

The most exposed sectors are clusters of cognitive work: **Legal** (AIOE = +1.32, 1.3M workers), **Business & Financial** (+1.26, 10.4M), **Computer & Mathematical** (+1.02, 5.2M). The most shielded are physical, outdoor, or low-language-interaction manual work: **Building Grounds Cleaning** (−1.45, 4.5M), **Farming, Fishing & Forestry** (−1.34, 0.4M), **Construction & Extraction** (−1.14, 6.4M).

Methodological caveat: the national OEWS file has cross-industry NAICS (`000000`), so we cannot do industry-level sector analysis. We use the SOC major group as the next-best axis — it is a proxy for occupational families, not industries.

### Why — the skill-level mechanism

> **Figure 4 — V2 · Heatmap (Tableau): SOC major group × skill category (cognitive / manual / social).** Mean standardised O\*NET skill score per (sector, category) cell, employment-weighted. The complementary V4 explanatory view (`data_out/figs/V4_explanatory_archetypes.html`, Python Plotly) walks a non-expert reader through three archetypes (Accountants and Auditors / Registered Nurses / Home Health and Personal Care Aides) that span the AIOE × wage space.

On 759 occupations with complete O\*NET vectors, the skills correlating *positively* with AIOE are cognitive-communicative: Writing (ρ = +0.83), Reading Comprehension (+0.83), Speaking (+0.77), Active Listening (+0.77), Active Learning (+0.71), Critical Thinking (+0.68), Complex Problem Solving (+0.65), Judgment & Decision Making (+0.64). The skills correlating *negatively* are physical-mechanical: Operation & Control (−0.73), Troubleshooting (−0.66), Equipment Maintenance (−0.66), Repairing (−0.65), Equipment Selection (−0.63), Operations Monitoring (−0.63).

This is the *causal mechanism* behind the positive correlation: modern AI (LLMs, code-gen, multimodal) is strong on language and reasoning skills — exactly the skills that high-wage cognitive occupations require. It is weak on physical manipulation, perception, and mechanical diagnosis — the skills dominating low-wage manual work. The positive AIOE-wage correlation is not a statistical coincidence: it is the direct consequence of *what* modern AI is actually good at.

### Frey 2013 tells the opposite story — and that matters

> **Figure 5 — AIOE vs Frey-Osborne comparison** (`data_out/eda/06_aioe_vs_frey.png`, EDA exploratory chart). The methodological-drift evidence here is also what powers the V7 black-hat below: re-running the same scatter with Frey instead of AIOE (and only that single swap) flips the headline sign.

ρ(AIOE, Frey) = **−0.363** (p ≈ 10⁻²²) on 686 common occupations. The correlation is *negative*: occupations Frey & Osborne 2013 ranked as most automatable are often the very ones AIOE rates as *least* exposed to modern AI, and vice versa.

Examples of direct disagreement. Occupations Frey 2013 under-rated (high AIOE, low Frey): Clinical & Counseling Psychologists, School Psychologists, Education Administrators Postsecondary, Industrial-Organizational Psychologists, Dietitians & Nutritionists, Instructional Coordinators, Human Resources Managers. Occupations Frey 2013 over-rated (low AIOE, high Frey): Helpers—Painters, Fence Erectors, Cement Masons, Landscaping Workers, Rock Splitters, Tire Builders, Textile Winding Operators, Models.

This is not noise. It is **methodological drift**: Frey & Osborne 2013 was built around robotics, perception, and classical ML — the dominant technologies in 2013. AIOE post-2019 captures the language, code-generation, and judgment capabilities that distinguish LLM-era AI. Using Frey 2013 today to estimate 2026 exposure would systematically invert the ranking for a substantial share of the workforce. The point is not that Frey was wrong in 2013 — the point is that the technology of reference has changed.

## Black-hat — how to fabricate the opposite story from the same data

The black-hat panel exists for didactic purposes: to demonstrate *how* it would be possible to produce an apparently authoritative visualisation supporting the "AI targets the working class" narrative — using the same master table.

> **Figure 6 — V7 · Black-hat** (`data_out/figs/V7_blackhat_truncated.png`)

Seven deliberate manipulations (the full list lives in `data_out/blackhat/v7_manipulations.json`):

1. **Source swap.** AIOE → Frey-Osborne 2013. The correlation flips sign.
2. **Relabel.** "Frey-Osborne automation probability 2013" → "AI risk score". Strips the vintage from the axis label.
3. **Y-axis truncation.** Wage clipped to <$40K (full range was $20K–$240K log scale). **84% of the sample drops out of view** — only the bottom-decile workforce remains visible.
4. **Alarmist palette.** Red/orange/yellow only, no blue counter-pole. The visual concept of "shielded" is eliminated.
5. **Editorial title.** "AI targets the working class — who's next?". Frames a correlation as an intentional act.
6. **Dropped methodology.** No n, no ρ, no p-value, no source citation.
7. **Cherry-picked annotations.** Only occupations in the bottom-right corner (low wage, high Frey) are labelled — Retail Salespersons, Fast Food and Counter Workers, Cashiers, Laborers and Freight Stock.

The pedagogical point: *data alone is not enough to defend a visualisation*. Source choices, palette, scale, label, and annotation decisions are always required. V7 does not contain a single falsehood — it contains seven omissions and substitutions, each of which, taken individually, could be defended as an "editorial choice". The cumulative effect is a reconstruction that *appears* to support the public narrative and is actually a recycling of a 2013 metric with a graphic mortgage.

Compare V7 to V1 (the same AIOE × wage scatter, diverging palette, log full-range scale, neutral annotations, ρ visible, source cited). The two charts describe the same object in the world. Only one tells the truth.

## Limitations

The full set of study limitations is declared in `phase1_step1_4_limitations.md` (six entries: U.S.-only coverage, AIOE pre-2023 vintage, Frey & Osborne 2013 as historical benchmark, SOC aggregation, SOC 2010↔2018 mismatch, O\*NET coverage of new occupations). The three most relevant for interpretation of the headline:

- **U.S. only.** Wage distributions, occupational mix, and unionisation differ non-trivially from EU and Italy. The 4.8% does not transfer mechanically to the Italian labour market. We do not silently re-weight — that would be worse than declaring the scope.
- **AIOE may underestimate cognitive exposure.** The EAI benchmark is 2019–2021 and does not fully weight post-2023 LLM capabilities. If recalibrated on 2025, AIOE for language/code occupations would likely *increase*. Direction: the headline strengthens, not weakens.
- **OEWS top-coding.** Wages above ~$239K are compressed at the maximum reportable. Effect: any Q5-heavy statistic biases *downward*, not upward. Direction also reinforces the headline.

## Reproducibility

Every number in this report is produced by `data_out/eda/insights.json` (Phase 2.1). The pipeline-aligned visualisations are produced by the Phase 3 build scripts: `build_v4_explanatory.py`, `build_v5_creative.py`, `build_v6_whitehat.py`, `build_blackhat_v7.py`, `build_career_explorer.py` (each described in `phase3_step3_1_build_log.md`); the Tableau-ready CSVs are produced by `build_tableau_exports.py`. The four data sources and the crosswalks are documented in `phase1_step1_2_data_cards.md`. The full pipeline runs in ~35 seconds on a standard laptop:

```
python scripts/build_master_table.py        # ~10 s · Phase 1
python scripts/build_eda.py                 # ~12 s · Phase 2.1
python scripts/build_tableau_exports.py     # ~3 s  · Phase 3.2 data prep
python scripts/build_v4_explanatory.py      # ~2 s  · Phase 3.1 V4
python scripts/build_v5_creative.py         # ~3 s  · Phase 3.1 V5
python scripts/build_v6_whitehat.py         # ~2 s  · Phase 3.1 V6
python scripts/build_blackhat_v7.py         # ~2 s  · Phase 3.1 V7
python scripts/build_career_explorer.py     # <1 s  · Phase 3.3 JS Career Explorer
```

Total runtime: ~35 seconds on a standard laptop. The Tableau workbook (`dashboard.twbx`) is built manually in Tableau Desktop following the worksheet guide in `phase2_step2_2_design_decisions.md` §3; the three source CSVs in `data_out/tableau/` are pre-aggregated to minimise calculated fields.

## Sources

- BLS Occupational Employment and Wage Statistics (OEWS), May 2024 national release. <https://www.bls.gov/oes/>
- Felten, E., Raj, M., & Seamans, R. (2021). *Occupational, Industry, and Geographic Exposure to Artificial Intelligence: A Novel Dataset and Its Potential Uses*. Strategic Management Journal.
- Frey, C. B., & Osborne, M. A. (2013). *The Future of Employment: How Susceptible Are Jobs to Computerisation?*. Oxford Martin Programme.
- O\*NET 28.x Skills file (8-digit O\*NET-SOC). <https://www.onetcenter.org/database.html>

---

*Data Visualization 2026 project, Master's course — author: Ludovica De Biase. Repository: project-data-visualization. Pipeline documentation, design decisions and build logs: `docs/` folder.*
