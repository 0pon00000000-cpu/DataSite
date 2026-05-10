# Phase 2 · Step 2.3 — Creative Visualisation Decision

**Brief.** The pipeline (§2.3 of `pipeline_dataviz_2026.pdf`) requires one critical "creative viz" that goes beyond the standard Tableau encodings — a chart that is both *distinctive* (reader will remember it) and *honest* (encoding tracks the data's actual shape). The pipeline explicitly proposes two candidates and asks for a decision after EDA. Both are evaluated below. The chart is **V5 — Occupation Risk Landscape** in the chart budget, implemented in **Python Matplotlib** (per pipeline §3.1).

---

## Decision: Option A — AIOE × wage scatter with diagonal-gradient vulnerability field

Option A is adopted as **V5**, implemented as a static Python Matplotlib figure. Option B (Sankey Frey → AIOE) is rejected; rationale in §3.

## 1 · What Option A looks like

Two-axis scatter, one dot per U.S. occupation (n = 764 with complete AIOE × wage data of 831 in the master). X = AIOE z-score (−3 to +3). Y = median annual wage on a log scale ($20K to $240K, with the BLS top-code shown). Dot area ∝ `tot_emp`. Dot colour by AIOE tier (4-class diverging palette: deep blue / pale blue / pale red / deep red).

The creative move: the **plotting-area background** is a diagonal gradient that encodes the joint AIOE × wage space itself. The bottom-left corner (low AIOE, low wage) fades to `aioe_low` deep blue ("shielded floor"). The top-right corner (high AIOE, high wage) fades to `aioe_high` deep red ("exposure zone"). The off-diagonal corners — top-left ("privileged shelter": low AIOE, high wage) and bottom-right ("vulnerability zone": high AIOE, low wage) — stay neutral. The dots overlay the gradient, coloured independently by their own AIOE tier so that a dot's colour can disagree with its background (which is itself the visual point — see §2.3).

The chart title is descriptive, not editorial: "Occupation Risk Landscape — U.S. occupations, May 2024". A small inset corner shows the headline statistic ρ = +0.547, n = 764, and a methodology note line beneath the figure cites the data sources.

## 2 · Why Option A is the right creative move for this research question

Three reasons, each tied back to a finding in `phase2_step2_1_eda_insights.md`.

**First, the encoding matches the shape of the data.** The AIOE distribution is near-normal and unimodal (skew = −0.11, kurt = −1.25). It is *not* bimodal. A continuous gradient communicates "exposure is a continuous dimension, not a binary safe/unsafe status" — the honest reading of the data. A Sankey or two-state heatmap would impose discrete buckets the data does not contain; that is precisely the manipulation pattern the black-hat V7 will use.

**Second, the gradient turns the main finding into geometry.** The +0.547 correlation is an abstract number. The diagonal density of dots over a diagonal background gradient turns it into a visible alignment: readers who cannot parse "ρ = +0.547, p ≈ 10⁻⁶⁰" can still see that the cloud tilts with the colour field. Redundant encoding (shape echoes colour echoes argument) is what distinguishes memorable charts from forgettable ones.

**Third, the off-diagonal emptiness is the falsification in one picture.** If the public narrative were right, the bottom-right quadrant (high AIOE, low wage) would be densely populated with the alleged "threatened working class". The EDA already tells us that 4.8% of the high-exposure pool sits in Q1+Q2 — i.e. the bottom-right is nearly empty. A reader comparing the *expected* bottom-right crowd against the *observed* empty bottom-right sees Variant B with no numbers at all. A Sankey cannot do this: Sankey shows flow magnitudes, not the negative space where flows are absent.

## 3 · Why Option B (Sankey Frey → AIOE) is rejected

Option B would draw a Sankey from Frey-Osborne probability bins (low/medium/high) on the left to AIOE tiers (low/mid-low/mid-high/high) on the right, with ribbon thickness ∝ employment. The −0.363 rank correlation would show up as a tangle of crossing ribbons — visually striking, and it would make the methodological drift story landscape-level obvious.

Three reasons for rejection.

**First, Sankey requires categorical bins on both axes**, and the primary axis in our research question (AIOE) is continuous. Any binning is an editorial choice about where to place boundaries; different bin schemes produce visibly different Sankeys, and the choice is effectively a degree of freedom we would have to defend. The scatter has no such degree of freedom.

**Second, the finding Sankey emphasises is the methodological drift, not the core claim.** The research question is whether modern AI exposure tracks wages, not whether Frey 2013 and AIOE agree. The Frey-vs-AIOE disagreement is the secondary argument that we use to set up the black-hat V7; promoting it to the creative viz would privilege methodology over substance.

**Third, Sankey is a canonical shape.** Readers of data journalism have seen hundreds of Sankeys. The diagonal-gradient scatter is less familiar and more tied to this specific problem; it earns its "creative" label in the pipeline's grading rubric (creative viz = "deve deviare concettualmente dalle tecniche standard").

The Sankey idea is preserved as a *documented rejected alternative* in the report, listed in `phase2_step2_2_design_decisions.md` §6 alongside the rejected state choropleth.

## 4 · Wireframe (text description)

```
+---------------------------------------------------------------+
|  Occupation Risk Landscape — U.S. occupations, May 2024       |
|                                                               |
|         [high wage]                                           |
|  240K--+-----+-----+-----+-----+-----+-----+-----+            |
|        |     :     :     :     .     .   * .  *  |            |
|        |  .  :  .  :     :  .  .  *  *  * * *    |            |
|        |     :     :  .  :  .  . * * * **  *     | <- RN etc. |
|        |  ← privileged shelter →          * * *  |            |
|   80K--+-----+-----+-----+-----+-----+---*-+-----+            |
|        |  .  :  .  :  .  : .   .  . * *            |          |
|        |  .  :  .  :  .  . .   .                 |            |
|        |  .  :  .  .  :  .                       |            |
|        |  *  *  .  .  :  .   ← vulnerability zone|            |
|        |  *  *  *  .  .                          |            |
|   20K--+-----+-----+-----+-----+-----+-----+-----+            |
|       -3    -2    -1     0    +1    +2    +3                  |
|                         AIOE →                                |
|                                                               |
|  Diagonal gradient: deep blue (BL corner) → deep red (TR)     |
|  Dots: red/pale-red/pale-blue/blue by AIOE tier               |
|  Dot size: employment (legend: 50K, 500K, 2M)                 |
|  Top-right annotation: ρ = +0.547, n = 764                    |
|  Source line beneath: BLS OEWS May 2024 + AIOE 2021           |
+---------------------------------------------------------------+
```

Recommended figure size: 12 × 7 inches at 150 dpi (matches the EDA figures' rendering style).

## 5 · What the gradient is *not* saying

Two clarifications that must appear in the chart's methodology caption, so the gradient reads as honest rather than editorialising.

The gradient does **not** encode a risk score. It encodes the two axes' joint space: low-low = blue, high-high = red, off-diagonal = neutral. A reader who thinks "the red zone is dangerous" is importing a value judgement the chart does not assert — the methodology caption explicitly disavows this reading.

The gradient does **not** imply causation. The fact that dots cluster on the diagonal is the correlation, full stop. The causal story (cognitive skills drive AIOE, and cognitive skills are paid more) is shown separately in V2 (heatmap) and the report's prose connects the two — the gradient chart carries only the correlational observation.

## 6 · Implementation notes for Phase 3 (Python Matplotlib)

- Source: `data_out/occupations_master.csv` (831 rows · 49 columns).
- Library: `matplotlib` only (no seaborn — banned by pipeline §3.1; no Plotly — Plotly is reserved for V4).
- Gradient: rendered with `plt.imshow` over a 2-D NumPy array of size 200×200, with the four corner colours interpolated. Layered under the scatter via `zorder`.
- Scatter: `plt.scatter` with `c = aioe_tier` mapped to the palette, `s = sqrt(tot_emp)` scaled to readable range, `alpha = 0.75`, `edgecolor = ink` thin.
- Annotations: the five top-employment occupations labelled with `ax.annotate`, positioned to avoid overlap with quadrant labels.
- Output: PNG at 150 dpi, saved to `data_out/eda/05_creative_v5_landscape.png`.
- Cite source on the chart: "BLS OEWS May 2024 · AIOE (Felten, Raj & Seamans 2021) · n = 764 of 831 occupations with complete data".

## 7 · Outcome

Option A is locked in as the creative viz V5, implemented in Python Matplotlib in Phase 3 step 3.1. Phase 3 can begin once V4 (explanatory archetypes), V5 (this), V6 (white hat by decile), V7 (black hat) are queued in the Python build, the Tableau heatmap (V2) and treemap (V3) are added to the dashboard, and the JS Career Risk Explorer is built as a separate component.
