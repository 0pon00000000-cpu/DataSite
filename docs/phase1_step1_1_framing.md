# Phase 1 · Step 1.1 — Framing Document

**Course:** Data Visualizations 2026 · **Team size:** 3 · **Deadline:** 2026-05-10
**Original research question:** *Does AI automation really threaten only low-income jobs, or does it cut across all wage brackets?*

---

## a) Falsifiable reformulation — two variants

**Variant A (correlational, preferred for the honest/white-hat viz)**
> Across U.S. detailed SOC occupations (BLS OEWS May 2024), the Felten–Raj–Seamans AI Occupational Exposure (AIOE) score is **not monotonically decreasing** in annual median wage: the Spearman rank correlation ρ(AIOE, median_wage) is not significantly negative (|ρ| < 0.2, p > 0.05), and at least one of the top two wage quintiles contains a share of "high-exposure" occupations (AIOE ≥ +1 s.d.) greater than 15%.
>
> **Decision rule.** The public narrative "AI threatens only low-wage jobs" is **not supported** if either (i) ρ is near zero / positive, or (ii) high-wage quintiles host a non-trivial share of high-AIOE occupations. It **is supported** only if ρ is strongly negative *and* high-AIOE occupations cluster in the bottom wage quintiles.

**Variant B (distributional, sharper for the dashboard headline)**
> Let *H* = share of total U.S. employment in occupations with AIOE ≥ +1 s.d. The claim "AI threatens only low-income jobs" predicts that *H* is concentrated in the bottom two wage quintiles (Q1+Q2 share of *H* ≥ 70%). We reject the claim if Q1+Q2 account for **less than 60%** of *H*, i.e. if at least 40% of high-exposure employment sits in Q3–Q5.

**Recommendation:** use **Variant B** as the headline claim tested by the Tableau dashboard (easy to communicate, employment-weighted, decision rule is a single number), and **Variant A** as the supporting statistical test reported in the Python EDA.

---

## b) Target audience

**Chosen audience: data-driven journalists.**

Justification (3 lines):
1. The research question is framed as a public-discourse claim ("AI threatens only low-income jobs") that journalists routinely repeat without empirical grounding — our deliverable directly serves their fact-checking workflow.
2. Journalists need artefacts that are *publishable*: an interactive dashboard for drill-down, a single embeddable D3 component for an article, and static charts for print — matching exactly the three-ecosystem stack required by the course.
3. This audience tolerates methodological nuance (Frey-Osborne vs AIOE, US-centricity) when surfaced as tooltips/footnotes, but expects a clear headline finding; it is the best fit between "policy maker" (needs causal claims we cannot deliver) and "student" (too generic).

---

## c) Task analysis T1–T5 (Shneiderman mantra: overview → zoom/filter → details-on-demand)

| ID | Type | Statement | User goal | Supporting viz | Shneiderman level |
|----|------|-----------|-----------|----------------|-------------------|
| **T1** | Exploratory | *Locate a specific occupation and read its AI-exposure profile.* | A journalist typing "radiologist" or "cashier" wants AIOE, wage, employment, sector continuum on one screen. | **JS Career Risk Explorer** (D3 + vanilla JS, embedded in WordPress) with autocomplete on `occ_title`; D3 horizontal bar showing position in sector continuum. | Details-on-demand |
| **T2** | Comparative | *Compare AI exposure against annual median wage across all occupations and inspect the shape of the relationship.* | Test Variant A: is ρ(AIOE, wage) negative, flat, or heterogeneous? | **V1 Tableau scatter** (AIOE × wage, bubble = employment, colour = sector, click filters V2 + V3); **V5 Python Matplotlib creative landscape** (same scatter, diagonal-gradient background); **V4 Python Plotly explanatory view** (3 archetypes annotated for non-experts). | Overview + zoom |
| **T3** | Explanatory | *Explain which O\*NET skills drive high vs low AIOE at a given wage level.* | Understand *why* some high-wage occupations are exposed (cognitive/communicative skills) while some low-wage ones are shielded (manual/mechanical skills). | **V2 Tableau heatmap** (sector × skill category cognitive/manual/social), filtered by V1 selection. | Zoom |
| **T4** | Impact | *Quantify how many U.S. workers sit in each (wage-decile × AIOE) cell.* | Test Variant B: is employment-weighted high exposure really concentrated in low wages? Answer in absolute headcount, not just occupation counts. | **V3 Tableau treemap** (sector × employment, colour = AIOE, bidirectional filter with V1); **V6 Python white-hat decile distribution** (high-AIOE share by wage decile, honest scale, 60% reject threshold reference line). | Overview |
| **T5** | Historical / methodological | *Contrast the 2013 Frey–Osborne automation probability with the 2023 AIOE on the same occupations, and expose where the two disagree.* | Show that the "only low-wage" narrative is partly an artefact of a pre-LLM methodology; motivates the limitations section and the black-hat viz. | **V7 Python black-hat scatter** (re-runs the same chart with Frey instead of AIOE — the source swap alone flips the headline sign); supplemented by EDA exploratory chart `06_aioe_vs_frey.png`. | Zoom + details-on-demand |

**Coverage check vs guidelines:** 5 tasks (max allowed), spanning all three Shneiderman levels, mapped to all three tech ecosystems per the pipeline (Tableau: V1+V2+V3 interactive linked; Python: V4 Plotly explanatory + V5 Matplotlib creative + V6 white hat + V7 black hat; JS: Career Risk Explorer for T1 details-on-demand). Tasks T2 and T4 jointly operationalise the falsifiable claim (Variants A and B).
