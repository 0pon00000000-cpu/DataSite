# Phase 1 · Step 1.2 — Data Cards

Five source files, already downloaded in the project root. Each card ≈ half page: source, year, granularity, size, primary key, caveats, role in master table.

---

## Card 1 — `AIOE_DataAppendix.xlsx`

- **Source.** Felten, Raj & Seamans (2021, updated appendix), *Occupational, industry, and geographic exposure to artificial intelligence*. Strategic Management Journal. Supplementary data appendix.
- **Collection period.** AI capability ratings collected via the Electronic Frontier Foundation AI Progress Measurement project (EAI benchmark), covering AI progress up to **2019–2021**; appendix distributed with updates through 2023.
- **Granularity.** One row per **6-digit SOC** occupation (Appendix A); one row per **4-digit NAICS** industry (Appendix B); one row per O*NET ability × occupation (Appendix E).
- **SOC vintage: 2010**
- **Size / key sheets.**
  - *Appendix A* — `SOC Code`, `Occupation Title`, `AIOE` (z-score, mean ≈ 0, sd ≈ 1). Row count to be confirmed by Step 1.3 load (file-version dependent).
  - *Appendix B* — `NAICS`, `AIIE` (AI Industry Exposure). Used for cross-check (Step 1.3 §7).
  - *Appendix E* — ability-level exposure, 52 O*NET abilities.
- **Primary key.** Appendix A: `SOC Code` (format `11-1011`, 6-digit).
- **Role.** Primary AI-exposure measure for the project (replaces the earlier "Pew AI Exposure" label).
- **Caveats.** (i) Index is **relative**, not a probability: z-score comparing occupations, not a headcount of jobs lost. (ii) Pre-generative-AI weighting: LLM-heavy capabilities under-represented (see Limitations §b). (iii) Methodology maps 10 AI capabilities onto 52 O*NET abilities via expert/crowd judgement — inherits O*NET ability-construct bias. (iv) Codici SOC 2010, NON SOC 2018: per il join con BLS OEWS May 2024 serve un crosswalk SOC 2010↔2018 (vedi Step 1.3).

---

## Card 2 — `Copy_of_national_M2024_dl.xlsx` (BLS OEWS)

- **Source.** U.S. Bureau of Labor Statistics, *Occupational Employment and Wage Statistics* (OEWS), national file, May 2024 release.
- **Collection period.** Rolling 6-panel survey ending May 2024; published spring 2025.
- **Granularity.** National totals by SOC occupation, cross-tabulated with NAICS industry and aggregation level (`O_GROUP` ∈ {major, minor, broad, detailed, total}).
- **SOC vintage: 2018**
- **Size.** 1 sheet `national_M2024_dl`, **1 403 rows**, **1 396 unique `OCC_CODE`** (a few duplicates from aggregation level collisions).
- **Primary key.** Composite: `OCC_CODE` × `NAICS` × `O_GROUP`. After filtering `O_GROUP == "detailed"` and the national/all-industries slice: **831 detailed SOC rows (verificato in Step 1.3)**.
- **Key fields retained.** `OCC_CODE`, `OCC_TITLE`, `NAICS`, `NAICS_TITLE`, `O_GROUP`, `TOT_EMP`, `A_MEAN`, `A_MEDIAN`, `A_PCT10`, `A_PCT25`, `A_PCT75`, `A_PCT90`.
- **Role.** Master table. All other sources LEFT JOIN onto BLS.
- **Caveats.** (i) Wage values are **top-coded** by BLS: occupations above a threshold are capped at the maximum reportable wage (current threshold documented by BLS — verify against the release notes for May 2024), which right-censors high-wage occupations and biases any Q5-heavy statistic downward (relevant for Variant B). (ii) Self-employed workers excluded. (iii) Some SOC buckets aggregate heterogeneous jobs (e.g. `29-1229 Physicians, All Other`) — Limitations §d. (iv) Suppression codes ("*", "#") in wage columns must be coerced to `NaN`.

---

## Card 3 — `jobautomationprobability.csv` (Frey & Osborne)

- **Source.** Frey, C.B. & Osborne, M.A. (2013, rev. 2017), *The Future of Employment: How susceptible are jobs to computerisation?* Oxford Martin School working paper; probability column later re-tabulated against BLS.
- **Collection period.** Expert workshop at Oxford in **2013**; wage/employment figures re-joined against BLS May 2016.
- **Granularity.** One row per SOC occupation.
- **SOC vintage: 2010**
- **Size.** **702 rows** in the CSV.
- **Primary key.** SOC `code` (format `11-1011` after cleaning).
- **Useful columns (after cleaning).** `code`, `occupation`, `probability` (0–1 automation susceptibility), `median_ann_wage`, `employed_may2016`, `education`.
- **Parsing caveat (blocking).** The first column `_ - rank` concatenates `rank, code, probability, wage, employment, education` inside a quoted string on a subset of rows — delimiter/quote mismatch in the source file. Step 1.3 §3 will diagnose broken vs clean rows and reconstruct fields via a comma-split fallback.
- **Role.** Historical benchmark only (T5), **not** a current AI-risk signal.
- **Caveats.** (i) Pre-LLM methodology: targets robotic/perception/classical-ML automation, blind to generative-AI exposure. (ii) Subjective expert labels on a small seed of occupations (the paper reports a hand-labelled subset used to train a Gaussian-process classifier; exact seed size to cite from the original paper, not from memory) — high uncertainty on off-support occupations. (iii) Employment snapshot is 2016, not comparable to BLS 2024 TOT_EMP — use only for comparison with AIOE, not for joint headcount reasoning. (iv) Codici SOC 2010, NON SOC 2018: per il join con BLS OEWS May 2024 serve un crosswalk SOC 2010↔2018 (vedi Step 1.3).

---

## Card 4 — `Taxonomy2019_AppA.xlsx` (O*NET–SOC 2019 crosswalk)

- **Source.** O*NET Resource Center, *O*NET-SOC 2019 Taxonomy*, Appendix A.
- **Collection year.** Taxonomy release **2019**, still the bridge used by O*NET 28.x / 29.x Skills data.
- **Granularity.** One row per O*NET-SOC code.
- **Size.** Single sheet `Appendix A` with **2 header rows to skip** (`skiprows=2`); real columns `O*NET-SOC 2019 Code` (format `11-1011.00`, 8-digit) and `O*NET-SOC 2019 Title`.
- **Primary key.** `O*NET-SOC 2019 Code` (8-digit).
- **Role.** Bridge between the **8-digit O*NET-SOC** codes used in Skills.xlsx and the **6-digit SOC** codes used by BLS / AIOE / Frey-Osborne.
- **Caveats.** (i) Several 8-digit codes map to the same 6-digit root (O*NET splits some SOC bins into specialties, e.g. `15-1252.00 Software Developers` vs sibling specialties) — aggregation from 8 → 6 digit requires a decision (simple vs employment-weighted mean; we use simple mean in 1.3 §5 and flag in Limitations). (ii) A small set of 8-digit codes have no O*NET data yet; they contribute no skill vector and will appear as NaN after the join.

---

## Card 5 — `Skills.xlsx` (O*NET Skills database)

- **Source.** O*NET Resource Center, *Skills* file (from the O*NET 28.x / 29.x database release, updated periodically).
- **Collection period.** Rolling incumbent/analyst surveys; current file reflects updates through **2023–2024**.
- **Granularity.** One row per (`O*NET-SOC Code` × `Element Name` × `Scale ID`).
- **Size.** **62 580 rows**, **894 unique occupations**, **35 unique skills**.
- **Columns retained.** `O*NET-SOC Code` (8-digit), `Title`, `Element Name`, `Scale ID` ∈ {`IM` Importance, `LV` Level}, `Data Value`, `N`, `Standard Error`.
- **Primary key.** `O*NET-SOC Code` × `Element Name` × `Scale ID`.
- **Role.** Feeds T3 (skills-driven explanation of AI exposure). We keep only `Scale ID == "IM"` (importance 1–5) to obtain a single comparable value per skill, aggregate to 6-digit SOC via simple mean, then pivot long → wide (35 skill columns).
- **SOC vintage: O*NET-SOC 2019 (8-digit)**
- **Caveats.** (i) Importance vs Level choice is a methodological decision: Importance (IM) is more stable across occupations and easier to interpret; Level (LV) captures proficiency ceiling. We use IM in the main pipeline, keep LV available for robustness check. (ii) O*NET skill constructs (e.g. "Active Listening") are abstract and self-/analyst-reported — correlations with AIOE must be read as descriptive, not causal. (iii) Aggregating 8-digit → 6-digit loses specialty-level granularity (same issue as Card 4). (iv) Le occupazioni create nella revisione SOC 2018 (es. `31-1120` Home Health and Personal Care Aides) non hanno ancora dati Skills in O*NET 28.x, quindi sono NaN nel master.

---

## Summary — join-key compatibility

| Source | Key format | Vintage SOC | 6-digit compatible? |
|---|---|---|---|
| BLS OEWS | `OCC_CODE` = `11-1011` | 2018 | ✓ native |
| AIOE App. A | `SOC Code` = `11-1011` | 2010 | ✓ after crosswalk (Step 1.3 §5.5) |
| Frey–Osborne | `code` = `11-1011` (after cleaning) | 2010 | ✓ after §3 cleanup + crosswalk |
| O*NET Skills | `O*NET-SOC Code` = `11-1011.00` | 2019 | ✗ → truncate to 7 chars, aggregate (mean) |
| Taxonomy 2019 | `O*NET-SOC 2019 Code` = `11-1011.00` | 2019 (8-digit) | bridge only |

All five files are ready to be loaded by the Step 1.3 notebook; no re-download required.
The official BLS SOC 2010↔2018 crosswalk (`soc_2010_to_2018_crosswalk.xlsx`) must also be present in the project root for vintage harmonisation.
