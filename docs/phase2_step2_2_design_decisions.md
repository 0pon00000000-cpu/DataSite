# Phase 2 · Step 2.2 — Design Decisions

**Inputs:** `phase2_step2_1_eda_insights.md`, `data_out/eda/insights.json`, course pipeline (`pipeline_dataviz_2026.pdf`).
**Outputs:** unified palette, per-chart encoding spec aligned with the pipeline's V1–V7 + JS chart budget, Shneiderman task mapping, rejected-alternatives log. This document freezes the design choices that Phase 3 will implement.

The chart budget below follows the pipeline brief verbatim: 6 white-hat visualisations (V1–V6) + 1 black-hat (V7) across the three required ecosystems (Python · Tableau · JavaScript/D3) + a separately graded JS component (10% of the final mark).

---

## 1 · Palette (shared across Python, Tableau, D3)

The palette is defined once in `scripts/build_eda.py` §0 and re-used verbatim across all three ecosystems. Three reasons to freeze it now: (i) visual consistency between the static PNGs in the report, the Tableau dashboard embed, and the D3 component on the WordPress page; (ii) the black-hat (V7) must use a *visibly different* alarmist palette so the manipulation is legible as manipulation; (iii) the audience reading the report on WordPress will see all three surfaces back-to-back — a palette mismatch would read as a bug.

| Token          | Hex       | Role                                         |
|----------------|-----------|----------------------------------------------|
| `aioe_low`     | `#2166AC` | AIOE ≤ −1σ (shielded — deep blue)            |
| `aioe_mid_low` | `#92C5DE` | −1σ < AIOE ≤ 0 (mildly shielded — pale blue) |
| `aioe_mid_high`| `#F4A582` | 0 < AIOE ≤ +1σ (mildly exposed — pale red)   |
| `aioe_high`    | `#B2182B` | AIOE > +1σ (exposed — deep red)              |
| `neutral_mid`  | `#F7F7F7` | zero / background gradient midpoint           |
| `ink`          | `#1A1A1A` | text, axes, annotations                       |
| `grid`         | `#E5E5E5` | gridlines, reference lines                    |
| `accent`       | `#FFB000` | highlights, threshold lines, call-outs        |
| `muted`        | `#888888` | NaN / missing / "other" category              |

Diverging red-blue (ColorBrewer RdBu 4-class, with a neutral off-white midpoint) is chosen because AIOE is a signed z-score centred at 0: red = above the mean (more exposed), blue = below (less exposed). The palette is colour-blind safe for deuteranopia and protanopia.

**Black-hat (V7) override.** V7 uses `#D62728` / `#FF7F0E` / `#FFBB78` — an alarmist red-orange gradient with no blue counter-pole — on top of Frey-Osborne probabilities. The palette swap is *part of the lie*; the report section on V7 explicitly shows the side-by-side with the honest palette as the teaching moment.

## 2 · Chart budget (pipeline V1–V7 + JS)

| #  | Surface           | Title (working)                                      | Type        | Task          | Tool         |
|----|-------------------|------------------------------------------------------|-------------|---------------|--------------|
| V1 | Tableau           | AIOE × wage scatter (bubble = employment, colour = sector) | Interactive linked | T2 | Tableau     |
| V2 | Tableau           | Heatmap — SOC major group × skill category (cog/man/soc)   | Interactive linked | T3 | Tableau     |
| V3 | Tableau           | Treemap — employment by sector, colour = AIOE              | Interactive linked | T1 + T4 | Tableau |
| V4 | Python (Plotly)   | Explanatory view — 3 occupational archetypes annotated     | Interactive (light) | T2 + T4 (non-expert) | Python Plotly |
| V5 | Python (Matplotlib) | Creative viz — Occupation Risk Landscape with diagonal gradient | Static (creative)   | T2 | Python Matplotlib |
| V6 | Python (Matplotlib) | White hat — AI-exposure share by wage decile, honest scale | Static       | T4            | Python Matplotlib |
| V7 | Python (Matplotlib) | Black hat — same scatter, axis truncated, alarmist palette | Static       | didactic      | Python Matplotlib |
| JS | D3 + vanilla JS   | **Career Risk Explorer** — dropdown + D3 bar + key metrics  | Interactive (10% separately graded) | T1 details-on-demand | D3.js + vanilla JS |

The pipeline is explicit on the V1↔V2↔V3 cross-filter linking, on V5 being Python (not JS/D3), and on the JS component being a Career Risk Explorer separate from V5. We follow that mapping verbatim. V5 lives in Python Matplotlib because the pipeline §3.1 mandates "V5 Creative viz: Matplotlib scatter con sfondo gradiente diagonale (o Plotly per interattività leggera)" — a JS implementation would mis-classify the deliverable.

## 3 · Per-chart encoding specification

### V1 — AIOE × wage scatter (Tableau)

X = AIOE (linear, −3 to +3, reference line at 0). Y = median annual wage (log₁₀, ticks at 20K, 40K, 80K, 160K; top-code at $239K shown as a grey reference line with a footnote). Bubble area ∝ `tot_emp` (Tableau "Size" encoding, legend-visible). **Colour = SOC major group** (categorical, ~22 sectors, colour palette assigned to discriminate; on hover the AIOE tier shows in the tooltip). Tooltip: occupation title, SOC code, AIOE, median wage, employment, sector. Overlay: Spearman ρ = +0.547, n = 764, p ≈ 10⁻⁶⁰.

**Cross-filter source.** Click on a bubble (or rubber-band a region) → triggers Dashboard Action "Filter" → filters V2 to that occupation's sector and V3 to that sector's tile.

### V2 — Heatmap SOC major × skill category (Tableau)

Y = SOC major group (22 rows, sorted by employment). X = skill category (3 columns: **cognitive** / **manual** / **social**). Cell value = mean of the standardised O\*NET skill scores within that category (each category is a fixed bucket of O\*NET skills: cognitive = Reading Comprehension, Writing, Speaking, Active Listening, Active Learning, Critical Thinking, Complex Problem Solving, Judgment & Decision Making, Mathematics, Science, Programming, Systems Analysis, Systems Evaluation, Operations Analysis, Quality Control Analysis, Technology Design, Learning Strategies, Time Management; manual = Operation and Control, Equipment Maintenance, Repairing, Installation, Troubleshooting, Operations Monitoring, Equipment Selection, Monitoring; social = Service Orientation, Social Perceptiveness, Negotiation, Persuasion, Instructing, Coordination, Management of Personnel/Material/Financial Resources). Colour = continuous diverging RdBu (low intensity → high intensity). Hover tooltip: sector, skill category, mean score, employment-weighted mean AIOE for sector.

**Cross-filter target.** Filtered automatically by V1's Dashboard Action.

### V3 — Treemap employment by sector × AIOE (Tableau)

Each tile = SOC major group. Tile **area** ∝ employment. Tile **colour** ∝ employment-weighted mean AIOE (diverging RdBu, midpoint at 0 — same scheme as V1). Tile label: SOC major name + employment in millions. Hover tooltip: sector, employment, mean AIOE, share of total workforce. **Bidirectional cross-filter with V1**: clicking a tile filters V1 to that sector; clicking a V1 bubble highlights the corresponding tile.

### V4 — Explanatory view, 3 occupational archetypes (Python Plotly)

Three occupational profiles selected to span the AIOE × wage space, presented in plain language for a non-expert reader:

1. **High-AIOE, high-wage cognitive worker** — e.g. Software Developers (AIOE = +1.24, wage = $133K, employment = 1.65M).
2. **Low-AIOE, low-wage manual worker** — e.g. Home Health and Personal Care Aides (AIOE = −0.61, wage = $34.9K, employment = 3.99M).
3. **Mid-AIOE, mid-wage interpersonal worker** — e.g. Registered Nurses (AIOE = +0.23, wage = $93.6K, employment = 3.28M).

Each archetype is a small panel with: occupation name, headline metrics (AIOE, wage, employment), a short prose annotation explaining *why* the AIOE is high/low/mid in plain language tied to the skill drivers (T3 mechanism), and a comparison to the sector mean. Plotly because it gives light interactivity (hover for details) without needing a full D3 build, and the pipeline §3.1 explicitly accepts Plotly for V4.

### V5 — Occupation Risk Landscape (Python Matplotlib, creative viz · CRITICA)

Two-axis scatter, one dot per U.S. occupation. X = AIOE (z-score, −3 to +3). Y = median annual wage (log scale, $20K to $240K). Dot area ∝ `tot_emp`. Dot colour by AIOE tier (4-class diverging palette).

The creative move: **diagonal-gradient background** that encodes the joint exposure-wage space itself. Bottom-left corner (low AIOE, low wage) fades to `aioe_low` deep blue ("shielded floor"). Top-right corner (high AIOE, high wage) fades to `aioe_high` deep red ("exposure zone"). The off-diagonal corners — top-left ("privileged shelter") and bottom-right ("vulnerability zone") — stay neutral. The dots overlay the gradient, coloured independently by tier.

The argument the gradient makes is geometric, not editorial: dots cluster on the *diagonal*, which is exactly the +0.547 Spearman correlation made visible. The off-diagonal "vulnerability zone" — the place the public narrative would predict density — is empty.

**Implementation.** Pure Matplotlib (no Plotly, no D3). The gradient is rendered via `imshow` with a 2-D colour grid in the plot's data coordinates, layered under the scatter. Static PNG output.

### V6 — White hat (Python Matplotlib, static)

X = wage decile (1 to 10, employment-weighted). Y = % of workers in that decile with high AIOE exposure (≥ +1σ). Vertical bars, coloured with a neutral grey (no editorial colour bias on a white-hat chart). Reference line at the 60% pre-registered "reject threshold" so the reader sees the threshold and the observed values together. Title: descriptive, neutral. Methodological note inline: data source, sample size, definition of "high exposure". This is the chart that supports the report's "honest" presentation of Variant B.

### V7 — Black hat (Python Matplotlib, static, didactic)

Same underlying data as V1/V5 but with seven deliberate manipulations: source swap (Frey-Osborne 2013 substituted for AIOE, relabelled "AI risk score"); Y-axis truncation to $25K–$80K; alarmist red-orange palette with no blue counter-pole; editorial title ("AI targets the working class — who's next?"); dropped methodology (no n, no ρ, no source); cherry-picked annotations (only low-wage, high-Frey occupations labelled). The full manipulation log is exported to `data_out/blackhat/v7_manipulations.json` so the report can cite it line-by-line.

### JS — Career Risk Explorer (D3 + vanilla JS, 10% graded separately)

The interactive explorer the pipeline mandates as a separate JS deliverable. Single self-contained HTML page embedded into WordPress via Custom HTML block.

- **Dropdown** with autocomplete search over the 831 U.S. occupation titles (vanilla JS, no UI library).
- On selection: **D3 horizontal bar** placing the chosen occupation on the AIOE continuum *of its own SOC major group* (so the comparison is sector-relative, not absolute). The bar shows minimum, mean, and maximum AIOE in the sector, with the chosen occupation's marker overlaid.
- **Key metrics panel** to the right: AIOE z-score, median annual wage, employment, comparison to sector mean (e.g. "+0.4σ above sector average").
- D3 v7 used only for the SVG bar — the rest is vanilla JS/HTML/CSS to keep complexity bounded (the pipeline explicitly warns against over-engineering with force graphs).

## 4 · Shneiderman task mapping

| Task | Description                                              | Covered by    |
|------|----------------------------------------------------------|---------------|
| T1   | Explore risk by occupation (overview)                    | V3, JS        |
| T2   | Compare AI exposure vs wage                              | V1, V4, V5    |
| T3   | Identify protective skills                               | V2            |
| T4   | Assess impact (number of workers)                        | V3, V6        |
| T5   | Compare historical indices (Frey 2013 vs AIOE)           | V7 (didactic) |

## 5 · Interaction design (Tableau dashboard)

The Tableau dashboard combines V1, V2, V3 on a single page with **Dashboard Actions** wiring the cross-filter:

- **V1 → V2 + V3** (one direction): clicking a bubble in V1 (or rubber-banding a region) filters V2 to the corresponding occupations' SOC major group and filters V3 to highlight the corresponding tile.
- **V1 ↔ V3** (bidirectional): clicking a tile in V3 also filters V1 to that sector's occupations.
- V2 is a target only (it does not filter back into V1 or V3) because skill-category aggregates do not have a single occupation to push back.

This wiring is set up via Tableau's **Dashboard → Actions → Add Action → Filter** with Source = V1, Target = V2 and V3 (run on Select). A second action with Source = V3, Target = V1 implements the reverse leg.

## 6 · Rejected alternatives (documented for the report)

**U.S. state-level choropleth.** Considered — states with high concentrations of a given occupation would look striking on a map. Rejected because the national OEWS file we use has no geography column; the state-level OEWS exists but carries different top-coding and suppression rules, and integrating it would push the Phase 1 pipeline from "one file + three crosswalks" to "two files + four crosswalks" with no real gain on the research question (which is occupational, not geographic).

**Sankey diagram Frey → AIOE.** Tempting because the −0.363 rank correlation between Frey 2013 and AIOE produces dramatic crossing ribbons. Rejected because the pipeline §2.3 explicitly describes Sankey as "Opzione B (audace)" with the caveat that "il Sankey richiede dati ben allineati, lo scatter è più robusto", and because Sankey requires both axes to be binned into discrete categories — destroying the continuity of AIOE that the V5 creative viz argument depends on. The −0.363 disagreement is communicated instead through V7 (which uses Frey to fabricate the opposite story) and the report's prose with point-level callouts.

## 7 · Honest-by-construction checklist

Every white-hat chart (V1–V6) must pass all five before it leaves Phase 3. Violations on any chart are a hard block on delivery.

1. Axis origin: no truncated X/Y unless the full range is shown as an inset or explicit break.
2. Base consistency: if a chart compares quantities, the unit (workers, % of pool, % within group) is written in the axis label, not only in the title.
3. No composite "risk" score: AIOE and Frey are never blended; V7 is the only chart where Frey appears alone.
4. Sample size visible: n, the coverage rate, and any NaN-drop count appear on the chart or in its tooltip.
5. Palette consistency with §1; any deviation (V7 alarmist palette) is labelled as black-hat in the report.

These five are the operational translation of the five pre-committed anti-cherry-pick rules in `phase1_step1_4_limitations.md` §methodological-cherry-picking-bias.

---

## Outcome

With §1 (palette), §2 (chart budget aligned to pipeline V1–V7 + JS), §3 (per-chart spec), §4–§6 (tasks, interaction, rejections), and §7 (checklist) frozen, Phase 3 implementation is reduced to engineering. The creative-viz decision (Option A confirmed for V5) is in the companion document `phase2_step2_3_creative_viz.md`.
