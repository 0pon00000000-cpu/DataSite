# Phase 2 · Step 2.1 — EDA Insights

**Source:** `scripts/build_eda.py`
**Data:** `data_out/occupations_master.csv` (831 occupations · 154.2M workers · BLS OEWS May 2024)
**Artifacts:** 7 PNG plots + `insights.json` in `data_out/eda/`

The findings below are consumed by Phase 2.2 (design decisions), Phase 2.3 (creative-viz choice), and Phase 3 (report / dashboard / JS component). Every numeric claim is reproducible from `insights.json` and the plot files.

---

## Headline — the narrative is falsified in two independent ways

The public claim under test — *"AI automation threatens only low-income jobs"* — fails **both** the correlation test (Variant A) and the distributional test (Variant B), and the two failures reinforce each other.

**Variant A (Spearman correlation).** On 764 occupations with valid AIOE and median wage, the rank correlation is ρ = **+0.547** (p ≈ 10⁻⁶⁰). The coefficient is not near zero and the sign is **opposite** to what the narrative predicts. Decision rule → **REJECTED**.

**Variant B (pool decomposition).** Of the 39.2M U.S. workers in high-exposure occupations (AIOE ≥ +1σ), only **4.8%** sit in the bottom two wage quintiles (Q1 + Q2). The remaining **95.2%** is distributed across Q3–Q5, with Q5 alone holding **44.1%**. Our 60% reject-threshold is cleared by more than an order of magnitude. Decision rule → **REJECTED**.

This is the cleanest possible outcome for the white-hat track: both the correlation and the employment-weighted decomposition reject the same claim, so we do not need to hedge between framings in the report.

---

## Section-by-section findings

### 1 · Univariate shapes (`01_univariate_distributions.png`)

AIOE is **near-normal, unimodal**: skew = −0.11, excess kurtosis = −1.25 (slightly platykurtic), mean = +0.02, sd = 0.99. There is **no bimodality** — occupations do not cluster into "safe" vs "exposed" groups; exposure is a continuous gradient. *Design implication:* a scatter with a diagonal gradient background (V5, Option A) is honest; a two-state presentation (e.g. a safe/unsafe heatmap) would fabricate structure that isn't in the data.

Frey-Osborne is **bimodal** by construction: the 2013 methodology concentrated occupations near 0.1 and near 0.9. Mean = 0.54, median = 0.64. This shape difference between AIOE and Frey already signals that the two methodologies capture different concepts (see T5).

Wage is right-skewed with a visible spike at the BLS top-code (~$239K). Log scale is mandatory for the headline scatter.

### 2 · T2 / Variant A — AIOE × wage scatter (`02_aioe_vs_wage_scatter.png`)

ρ(AIOE, wage) = **+0.547** (p ≈ 10⁻⁶⁰), Pearson r on log-wage = +0.54. The relationship is strong, monotonic, and **positive**. High-headcount annotations (General & Operations Managers, Registered Nurses, Retail Salespersons, Fast Food & Counter Workers, Home Health Aides) show the intuition: the five biggest U.S. occupations by employment span the full range of both axes — this is not a "low-wage problem".

### 3 · T4 / Variant B — quintile decomposition (`03_high_exposure_by_quintile.png`)

Panel A (within-quintile risk rate): **Q5_high = 55.8%** of workers are high-exposure, Q4 = 42.8%, Q3 = 23.3%, Q2 = 6.2%, Q1_low = **0.2%**. The rate monotonically increases by wage quintile — essentially the inverse of the public narrative.

Panel B (pool share): **Q5_high holds 44.1%** of the high-exposure pool, Q4 holds 32.8%, Q3 holds 18.2%. Q1 + Q2 combined = 4.8%. The 60% reject threshold (black dashed) is cleared by a factor of 12.

### 4 · Sector proxy — AIOE by SOC major group (`04_aioe_by_soc_major.png`)

The NAICS column in the national OEWS file is cross-industry (`000000`), so true sector analysis is not possible from this file (Phase 1 §7 caveat). We use SOC major group as the next-best axis.

*Top 3 most exposed (employment-weighted mean AIOE):*
1. **Legal** — AIOE = +1.32 (1.3M workers)
2. **Business & Financial** — AIOE = +1.26 (10.4M workers)
3. **Computer & Mathematical** — AIOE = +1.02 (5.2M workers)

*Top 3 most shielded:*
1. **Building Grounds Cleaning** — AIOE = −1.45 (4.5M workers)
2. **Farming, Fishing & Forestry** — AIOE = −1.34 (0.4M workers)
3. **Construction & Extraction** — AIOE = −1.14 (6.4M workers)

The most exposed sectors are knowledge-work clusters (legal analysis, finance, code); the most shielded are physical-presence / outdoor / low-interactivity manual work. This exactly reverses the Frey-Osborne story (next section).

### 5 · T3 — skill drivers of AIOE (`05_skills_vs_aioe.png`)

On 759 occupations with a complete O*NET skill vector + valid AIOE, the **positive** correlates are cognitive/communicative (Writing ρ=+0.83, Reading Comprehension +0.83, Speaking +0.77, Active Listening +0.77, Active Learning +0.71, Critical Thinking +0.68, Complex Problem Solving +0.65, Judgment & Decision Making +0.64). The **negative** correlates are physical/mechanical (Operation & Control ρ=−0.73, Troubleshooting −0.66, Equipment Maintenance −0.66, Repairing −0.65, Equipment Selection −0.63, Operations Monitoring −0.63).

This is the **causal explanation** for Variant A: modern LLM/code AI capabilities target exactly the skills that high-wage cognitive jobs emphasise, and are weak on the physical/spatial skills that dominate low-wage manual work. The T3 skill breakdown is therefore not just descriptive — it is the mechanism behind the positive wage-AIOE correlation.

### 6 · T5 — AIOE vs Frey-Osborne (`06_aioe_vs_frey.png`)

ρ(AIOE, Frey) = **−0.363** (p ≈ 10⁻²²) on 686 common occupations. The correlation is **negative**: the occupations Frey 2013 rated as most automatable are often exactly the ones AIOE rates as LEAST exposed to modern AI, and vice versa.

*Occupations Frey 2013 under-rated* (AIOE high, Frey low): Clinical & Counseling Psychologists, School Psychologists, Education Administrators Postsecondary, Industrial-Organizational Psychologists, Dietitians & Nutritionists, Instructional Coordinators, Human Resources Managers.

*Occupations Frey 2013 over-rated* (AIOE low, Frey high): Helpers—Painters/Paperhangers/Plasterers/Stucco Masons, Fence Erectors, Cement Masons & Concrete Finishers, Landscaping & Groundskeeping Workers, Rock Splitters/Quarry, Tire Builders, Textile Winding & Twisting Operators, Models.

This is methodological drift, not noise. Frey-Osborne is pre-LLM, built around robotics/perception/classical ML; AIOE post-2019 captures the language, code-generation, and judgment capabilities that distinguish modern AI. Using Frey 2013 alone to forecast 2026 exposure would **systematically invert the ranking** for a large share of the workforce — this is the punch line for the black-hat viz (V7): take Frey, call it "AI risk", and you recover a tidy "blue-collar apocalypse" story that the modern data disproves.

### 7 · Top 20 occupations by impact (`07_top20_impact.png`)

Impact metric = `tot_emp × max(AIOE, 0)`, so only positive exposure counts and employment amplifies it. Wage bucket breakdown of the top 20 impact occupations:
- Wage < $40K: **1** occupation
- Wage $40–80K: **12** occupations
- Wage > $80K: **7** occupations

Even restricted to the 20 occupations with the largest absolute AI-exposed headcount, the narrative is already broken: only 1 of 20 is a genuinely low-wage occupation.

---

## Implications for Phase 2.2 (design decisions) and Phase 2.3 (creative viz)

**Creative viz (2.3) — recommendation: Option A (diagonal-gradient scatter).** The AIOE distribution is near-normal and unimodal, so the "vulnerability zone" / "privilege zone" gradient is factually supported — it visualises a real continuous gradient rather than imposing fake clusters. Option B (Sankey Frey → AIOE) is also tempting given the strong rank disagreement at T5, but Sankey requires categorical bins and hides the underlying continuity; the scatter-with-gradient is both more honest AND more distinctive.

**Headline framing for the WordPress webpage and report.** Lead with Variant B's 4.8% figure: it is single-number, employment-weighted, and sits below the 60% reject threshold by a factor of ~12 — the most forceful number we can ethically report. Support it with Variant A's ρ = +0.547 in the methodology section.

**Black-hat (V7) prescription.** Start from Frey-Osborne probabilities instead of AIOE, truncate the wage axis at $40K, recolour to an alarmist palette, and title it "AI targets the working class". The data is the same; the inversion happens purely through axis and methodology choice. The disagreement statistics from T5 are the ammunition that makes V7 publishable as a didactic artefact.

**Resolutions in Phase 2.2 / 2.3** (see `phase2_step2_2_design_decisions.md`, `phase2_step2_3_creative_viz.md`), aligned to the course pipeline `pipeline_dataviz_2026.pdf` V1–V7 + JS chart budget:
- Palette: locked to the diverging RdBu defined in `build_eda.py` §0; reused verbatim across Python, Tableau and JS surfaces (2.2 §1).
- Chart budget: V1 Tableau scatter (AIOE × wage, colour = sector) + V2 Tableau heatmap (sector × skill category) + V3 Tableau treemap (employment by sector) — all three linked via Dashboard Actions; V4 Python Plotly explanatory view (3 occupational archetypes); V5 Python Matplotlib creative viz (diagonal-gradient scatter, Option A); V6 Python Matplotlib white hat (high-AIOE share by wage decile); V7 Python Matplotlib black hat (Frey-based, wages <$40K); JS Career Risk Explorer (D3 + vanilla, 10% graded separately).
- Rejected alternatives documented: U.S. state choropleth, Sankey Frey → AIOE (2.2 §6).
- Creative viz: Option A — diagonal-gradient scatter — adopted as V5 in Python Matplotlib (2.3 §1).