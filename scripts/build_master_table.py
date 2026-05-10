"""
Phase 1 · Step 1.3 — Build the master occupations table.

This file is structured with `# %%` cell markers: it runs top-to-bottom as a
plain Python script, and opens cell-by-cell in VSCode / PyCharm / Jupytext /
the Jupyter "Python Interactive" panel (File > New Jupyter Notebook from this
.py, or just click "Run Cell" above each `# %%`).

Goal
----
Produce `data_out/occupations_master.parquet` and `.csv`, one row per BLS
6-digit detailed SOC occupation, with:
    - BLS wage + employment fields
    - Felten-Raj-Seamans AIOE (AI Occupational Exposure) score
    - Frey & Osborne 2013 automation probability
    - 35 O*NET skill importance columns (aggregated 8-digit -> 6-digit)
Plus a cross-check against AIOE Appendix B (NAICS industry exposure), a
diagnostics report, and explicit match-rate printouts at every join.

Run
---
    cd project-data-visualization
    python build_master_table.py

Dependencies: pandas, numpy, openpyxl, pyarrow (for parquet).
"""

# %% [markdown]
# ## 0. Imports and paths
#
# We keep paths explicit and relative to the project root, so the notebook
# runs identically on Windows and macOS/Linux. 
# %%
from __future__ import annotations

import csv
import io
import re
from pathlib import Path

import numpy as np
import pandas as pd

# Project root = parent of this script's folder. Works whether launched as
# `python scripts/build_master_table.py` from the project root or as an
# interactive cell (where __file__ is not defined).
try:
    PROJECT_ROOT = Path(__file__).resolve().parent.parent
except NameError:
    # __file__ is not defined when executing cells interactively; fall back to cwd.
    PROJECT_ROOT = Path.cwd()

DATA_DIR = PROJECT_ROOT
OUT_DIR  = PROJECT_ROOT / "data_out"
OUT_DIR.mkdir(exist_ok=True)

BLS_FILE       = DATA_DIR / "Copy_of_national_M2024_dl.xlsx"
AIOE_FILE      = DATA_DIR / "AIOE_DataAppendix.xlsx"
FREY_FILE      = DATA_DIR / "job-automation-probability.csv"
TAXO_FILE      = DATA_DIR / "Taxonomy2019_AppA.xlsx"
SKILL_FILE     = DATA_DIR / "Skills.xlsx"
CROSSWALK_FILE = DATA_DIR / "soc_2010_to_2018_crosswalk.xlsx"

# Sanity check: all five source files must exist before we start.
for p in [BLS_FILE, AIOE_FILE, FREY_FILE, TAXO_FILE, SKILL_FILE]:
    assert p.exists(), f"Missing source file: {p}"
print("All 5 source files found.")

if CROSSWALK_FILE.exists():
    print(f"SOC crosswalk found: {CROSSWALK_FILE.name}")
else:
    print(f"SOC crosswalk NOT found at {CROSSWALK_FILE.name} — vintage harmonisation will be skipped.")
    print("Download from: https://www.bls.gov/soc/2018/soc_2010_to_2018_crosswalk.xlsx")


# %% [markdown]
# ## 1. Load BLS OEWS (May 2024) — master table
#
# SOC vintage: BLS OEWS May 2024 -> SOC 2018 (6-digit, e.g. 15-1211)
#
# The national file mixes aggregation levels in `O_GROUP`: total / major /
# minor / broad / detailed. We want *detailed* (6-digit SOC) for one-row-per-
# occupation analysis.
#
# Wage columns can contain non-numeric suppression codes ("*", "#", "**"):
# we coerce to NaN. For the national file filtered to O_GROUP=="detailed",
# OCC_CODE is unique (one cross-industry row per occupation); we assert this
# rather than silently deduplicating.

# %%
bls_raw = pd.read_excel(BLS_FILE, sheet_name="national_M2024_dl")
print(f"BLS raw shape: {bls_raw.shape}")
print("O_GROUP value counts:")
print(bls_raw["O_GROUP"].value_counts(dropna=False))

# Filter to detailed 6-digit occupations.
bls = bls_raw.loc[bls_raw["O_GROUP"].str.lower() == "detailed"].copy()
print(f"BLS detailed rows: {len(bls)}  |  unique OCC_CODE: {bls['OCC_CODE'].nunique()}")

# Columns to retain. NAICS / NAICS_TITLE kept for the cross-check in §7.
bls_cols = [
    "OCC_CODE", "OCC_TITLE", "NAICS", "NAICS_TITLE",
    "TOT_EMP", "A_MEAN", "A_MEDIAN", "A_PCT10", "A_PCT25", "A_PCT75", "A_PCT90",
]
bls = bls[bls_cols].copy()

# Coerce wage + employment columns to numeric (suppression codes -> NaN).
num_cols = ["TOT_EMP", "A_MEAN", "A_MEDIAN", "A_PCT10", "A_PCT25", "A_PCT75", "A_PCT90"]
for c in num_cols:
    bls[c] = pd.to_numeric(bls[c], errors="coerce")

bls["OCC_CODE"] = bls["OCC_CODE"].astype(str).str.strip()

# The national file filtered to O_GROUP=="detailed" has one row per OCC_CODE.
assert bls["OCC_CODE"].is_unique, (
    f"OCC_CODE non univoco: {bls['OCC_CODE'].duplicated().sum()} duplicati"
)
print(f"BLS detailed rows (unique OCC_CODE confirmed): {len(bls)}")

# Rename to project-wide conventions for the final schema.
bls = bls.rename(columns={
    "OCC_CODE":    "occ_code",
    "OCC_TITLE":   "occ_title",
    "NAICS":       "naics",
    "NAICS_TITLE": "naics_title",
    "TOT_EMP":     "tot_emp",
    "A_MEAN":      "mean_wage_annual",
    "A_MEDIAN":    "median_wage_annual",
    "A_PCT10":     "wage_p10",
    "A_PCT25":     "wage_p25",
    "A_PCT75":     "wage_p75",
    "A_PCT90":     "wage_p90",
})
print(bls.head(3))


# %% [markdown]
# ## 2. Load AIOE Appendix A — AI Occupational Exposure per SOC
#
# SOC vintage: AIOE Appendix A -> SOC 2010 (6-digit, e.g. 15-1121)
#
# Appendix A is the per-occupation z-score. The sheet has a 1-row title
# header; we probe the header position defensively before loading.

# %%
# Peek at the first few rows to locate the real header row.
aioe_probe = pd.read_excel(AIOE_FILE, sheet_name="Appendix A", header=None, nrows=10)
print("AIOE Appendix A probe (first 10 rows, no header):")
print(aioe_probe)

# Find the row that contains "SOC" and use it as the header. Falls back to 0.
header_row_a = 0
for i, row in aioe_probe.iterrows():
    if row.astype(str).str.contains("SOC", case=False, na=False).any():
        header_row_a = i
        break
print(f"Detected AIOE App. A header at row index {header_row_a}")

aioe = pd.read_excel(AIOE_FILE, sheet_name="Appendix A", header=header_row_a)
# Standardise column names (the published file uses 'SOC Code' and 'AIOE' but
# exact spelling varies across versions).
aioe.columns = [str(c).strip() for c in aioe.columns]
print("AIOE columns:", list(aioe.columns))

# Heuristic rename: find the SOC code column and the AIOE score column.
# Prefer an exact "AIOE" match so we don't accidentally grab "AIOE_rank" or
# similar auxiliary columns if the sheet has them.
soc_col  = next(c for c in aioe.columns if re.search(r"soc", c, re.I))
_exact   = [c for c in aioe.columns if c.strip().upper() == "AIOE"]
aioe_col = _exact[0] if _exact else next(c for c in aioe.columns if "AIOE" in c.upper())
aioe = aioe[[soc_col, aioe_col]].rename(columns={soc_col: "occ_code", aioe_col: "aioe_score"})
aioe["occ_code"]   = aioe["occ_code"].astype(str).str.strip()
aioe["aioe_score"] = pd.to_numeric(aioe["aioe_score"], errors="coerce")
aioe = aioe.dropna(subset=["occ_code", "aioe_score"]).drop_duplicates("occ_code")
print(f"AIOE rows: {len(aioe)}  |  z-score mean={aioe['aioe_score'].mean():.3f}, sd={aioe['aioe_score'].std():.3f}")


# %% [markdown]
# ## 3. Clean Frey & Osborne CSV (malformed `_ - rank` column)
#
# SOC vintage: Frey & Osborne 2013 -> SOC 2010 (6-digit, e.g. 15-1121)
#
# The first column concatenates rank/code/probability/wage/education into a
# quoted string on a subset of rows. Strategy:
#   1. Read the raw file with the default parser.
#   2. Diagnose: how many rows have a usable numeric `probability` column vs
#      how many have NaN in it and need reconstruction.
#   3. For "broken" rows, split the concatenated string on commas and
#      re-map positional fields.
#
# We also recover the occupation title (present as a text field for clean rows
# and reconstructed from token position for broken rows), stored as
# `frey_occ_title` for cross-validation against BLS titles in T5.
#
# We do NOT hard-code the recovered schema blindly: we print the first
# broken row so the human can sanity-check the positional reconstruction.

# %%
# Encoding fallback: Windows-exported CSVs are often cp1252, not utf-8.
try:
    frey_raw = pd.read_csv(FREY_FILE, dtype=str, keep_default_na=False,
                           na_values=[""], encoding="utf-8")
except UnicodeDecodeError:
    frey_raw = pd.read_csv(FREY_FILE, dtype=str, keep_default_na=False,
                           na_values=[""], encoding="cp1252")
print(f"Frey raw shape: {frey_raw.shape}")
print("Frey raw columns:", list(frey_raw.columns))
print("Frey raw head:")
print(frey_raw.head(3).to_string())

# Try to find the existing columns (names vary across reshuffles of this file).
def _pick(cands, cols):
    for c in cols:
        for pat in cands:
            if re.search(pat, c, re.I):
                return c
    return None

col_code = _pick([r"^code$", r"\bcode\b", r"soc"], frey_raw.columns)
col_prob = _pick([r"prob"], frey_raw.columns)
col_occ  = _pick([r"occup"], frey_raw.columns)
col_wage = _pick([r"wage"], frey_raw.columns)
col_emp  = _pick([r"employ"], frey_raw.columns)
col_edu  = _pick([r"educ"], frey_raw.columns)
print({"code": col_code, "prob": col_prob, "occ": col_occ,
       "wage": col_wage, "emp": col_emp, "edu": col_edu})

# Mark broken rows: those where `probability` cannot be parsed as a float in [0, 1].
def _to_prob(x):
    try:
        v = float(str(x).strip())
        return v if 0.0 <= v <= 1.0 else np.nan
    except Exception:
        return np.nan

frey = frey_raw.copy()
if col_prob is not None:
    frey["_prob_parsed"] = frey[col_prob].map(_to_prob)
    broken_mask = frey["_prob_parsed"].isna()
else:
    broken_mask = pd.Series(True, index=frey.index)

n_broken = int(broken_mask.sum())
n_clean  = int(len(frey) - n_broken)
print(f"Frey diagnostic: {n_clean} clean rows, {n_broken} broken rows (need reconstruction)")
if n_broken > 0:
    print("First broken row (raw):")
    print(frey.loc[broken_mask].iloc[0].to_dict())

# Reconstruction: broken rows are wrapped in outer quotes in the raw CSV, with
# ""..."" escaping inner quoted fields (occupation + short occupation). After
# pandas consumes the outer quotes, cell 0 still contains the inner "..."
# quotes as literals, so we can re-parse that cell with csv.reader to recover
# the true field boundaries — including occupation titles that contain commas.
# Layout after parsing: rank, code, prob, wage, education, occupation,
# short_occupation, len, probability_dup, numEmployed, median_wage, ...
SOC_RE = re.compile(r"\b(\d{2}-\d{4})\b")

_EDUCATION_LEVELS = {
    "High school diploma or equivalent",
    "Bachelor's degree",
    "Associate's degree",
    "Master's degree",
    "Doctoral or professional degree",
    "Some college, no degree",
    "No formal educational credential",
    "Postsecondary nondegree award",
}

def _reconstruct(row_vals):
    """Parse a concatenated Frey-Osborne row: extract SOC code, prob, and occupation title.

    Broken rows come as a single CSV-formatted string in cell 0 (plus NaN-padded
    trailing cells). Feeding that joined string back through csv.reader
    respects the preserved inner quotes so occupation names like
    "Grinding, Lapping, Polishing..." survive as a single field.
    """
    joined = ",".join("" if pd.isna(v) else str(v) for v in row_vals)
    try:
        fields = next(csv.reader(io.StringIO(joined)))
    except StopIteration:
        fields = [joined]

    code = None
    prob = None
    title = None
    post_prob_seen = 0
    for f in fields:
        t = f.strip().strip('"').strip("'")
        if not t:
            continue
        if code is None:
            m = SOC_RE.search(t)
            if m:
                code = m.group(1)
            continue
        if prob is None:
            try:
                v = float(t)
                if 0.0 <= v <= 1.0:
                    prob = v
            except ValueError:
                pass
            continue
        # Post-prob: the title is the first string field that is neither a
        # known education level nor numeric. Stop after ~10 fields or upon
        # hitting a second SOC code, to avoid drifting into short_occupation.
        if title is not None:
            continue
        post_prob_seen += 1
        if post_prob_seen > 10:
            break
        if t in _EDUCATION_LEVELS:
            continue
        try:
            float(t)
            continue  # numeric (wage, employment, prob dup) — skip
        except ValueError:
            pass
        if SOC_RE.fullmatch(t):
            break
        title = t
    return pd.Series({"code_rec": code, "prob_rec": prob, "title_rec": title})

if n_broken > 0:
    rec = frey.loc[broken_mask].apply(_reconstruct, axis=1)
    frey.loc[broken_mask, "_code_rec"]  = rec["code_rec"].values
    frey.loc[broken_mask, "_prob_rec"]  = rec["prob_rec"].values
    frey.loc[broken_mask, "_title_rec"] = rec["title_rec"].values

# Consolidated output frame (one row per occupation).
out_code  = frey[col_code] if col_code else pd.Series([None] * len(frey))
out_prob  = frey.get("_prob_parsed", pd.Series([None] * len(frey)))
out_title = frey[col_occ].copy() if col_occ else pd.Series([None] * len(frey), dtype=object)
if n_broken > 0:
    out_code  = out_code.where(~broken_mask, frey.get("_code_rec"))
    out_prob  = out_prob.where(~broken_mask, frey.get("_prob_rec"))
    out_title = out_title.where(~broken_mask, frey.get("_title_rec"))

frey_clean = pd.DataFrame({
    "occ_code":          out_code.astype(str).str.strip(),
    "frey_osborne_prob": pd.to_numeric(out_prob, errors="coerce"),
    "frey_occ_title":    out_title,
}).dropna(subset=["occ_code", "frey_osborne_prob"])

# Validate SOC format; drop rows that don't match the pattern.
valid_soc = frey_clean["occ_code"].str.match(r"^\d{2}-\d{4}$")
print(f"Frey rows with valid SOC format: {valid_soc.sum()} / {len(frey_clean)}")
frey_clean = frey_clean.loc[valid_soc].drop_duplicates("occ_code").reset_index(drop=True)
print(f"Frey final clean shape: {frey_clean.shape}")
print(frey_clean.head(3))


# %% [markdown]
# ## 4. Load O*NET-SOC 2019 taxonomy crosswalk
#
# SOC vintage: O*NET-SOC 2019 taxonomy -> O*NET-SOC 2019 8-digit (e.g. 11-1011.00);
# first 7 characters truncate to 6-digit SOC 2019 ≈ SOC 2018 for most codes.
#
# Used as a sanity-check lookup at the end of §5: every 8-digit code that
# appears in the Skills file must be listed in the official 2019 taxonomy,
# otherwise Skills has drifted against a newer O*NET release and the 8-digit
# -> 6-digit truncation might silently lose occupations. The 8-digit -> 6-digit
# mapping itself is a string truncation (first 7 chars of `11-1011.00` =
# `11-1011`), so the taxonomy is validation-only, not the join key.

# %%
taxo = pd.read_excel(TAXO_FILE, sheet_name="Appendix A", skiprows=2)
taxo.columns = [str(c).strip() for c in taxo.columns]
print("Taxonomy columns:", list(taxo.columns))
taxo_code_col  = next(c for c in taxo.columns if re.search(r"O.?NET.?SOC.*Code", c, re.I))
taxo_title_col = next(c for c in taxo.columns if re.search(r"O.?NET.?SOC.*Title", c, re.I))
taxo = taxo[[taxo_code_col, taxo_title_col]].rename(
    columns={taxo_code_col: "onet_soc_code", taxo_title_col: "onet_soc_title"}
)
taxo["onet_soc_code"] = taxo["onet_soc_code"].astype(str).str.strip()
taxo["occ_code"]      = taxo["onet_soc_code"].str.slice(0, 7)  # "11-1011.00" -> "11-1011"
print(f"Taxonomy rows: {len(taxo)}  |  unique 6-digit SOC: {taxo['occ_code'].nunique()}")


# %% [markdown]
# ## 5. Load O*NET Skills, aggregate 8-digit -> 6-digit, pivot to 35 columns
#
# SOC vintage: O*NET Skills -> O*NET-SOC 2019 8-digit codes (e.g. 11-1011.00);
# aggregated to 6-digit for join with BLS/AIOE/Frey. Occupations created or
# redefined in the SOC 2018 revision (e.g. 31-1120 Home Health and Personal
# Care Aides) may not yet have O*NET skill vectors and will appear as NaN.
#
# We keep only `Scale ID == "IM"` (Importance, 1–5) for comparability across
# skills. Aggregation from 8-digit to 6-digit uses a simple mean; this loses
# specialty-level detail but is acceptable because the downstream analysis
# lives at the 6-digit SOC level (BLS / AIOE / AIOE granularity).

# %%
skills_raw = pd.read_excel(SKILL_FILE, sheet_name="Skills")
print(f"Skills raw shape: {skills_raw.shape}")
print("Skills columns:", list(skills_raw.columns))

# Keep only Importance scale.
skills_im = skills_raw.loc[skills_raw["Scale ID"].astype(str).str.upper() == "IM"].copy()
print(f"Rows with Scale ID == 'IM': {len(skills_im)}")
print(f"Unique skills (Element Name): {skills_im['Element Name'].nunique()}")

# Truncate 8-digit to 6-digit SOC.
skills_im["occ_code"] = skills_im["O*NET-SOC Code"].astype(str).str.strip().str.slice(0, 7)

# Aggregate: mean Importance value per (6-digit SOC, skill).
skills_long = (
    skills_im.groupby(["occ_code", "Element Name"], as_index=False)["Data Value"]
             .mean()
)
print(f"Long-form aggregated rows: {len(skills_long)}")

# Pivot to wide: one column per skill. Prefix to avoid collision with other
# fields, replace spaces/punctuation for safer downstream use.
skills_wide = skills_long.pivot(index="occ_code", columns="Element Name", values="Data Value")
skills_wide.columns = [
    "skill_" + re.sub(r"[^a-z0-9]+", "_", c.lower()).strip("_")
    for c in skills_wide.columns
]
skills_wide = skills_wide.reset_index()
print(f"Skills wide shape: {skills_wide.shape}  (expect {skills_long['occ_code'].nunique()} rows x 36 cols)")
print(skills_wide.iloc[:3, :6])

# Sanity check against the O*NET-SOC 2019 taxonomy loaded in §4: every 8-digit
# code appearing in Skills must be listed in the taxonomy. Catches silent
# drift when O*NET publishes new occupations that lag the taxonomy release.
skills_onet_codes = set(skills_raw["O*NET-SOC Code"].astype(str).str.strip())
taxo_onet_codes   = set(taxo["onet_soc_code"].astype(str).str.strip())
missing_in_taxo   = skills_onet_codes - taxo_onet_codes
if missing_in_taxo:
    print(f"Taxonomy check: {len(missing_in_taxo)} Skills 8-digit codes NOT in 2019 taxonomy "
          f"(first 5): {sorted(missing_in_taxo)[:5]}")
else:
    print(f"Taxonomy check: all {len(skills_onet_codes)} Skills 8-digit codes present in 2019 taxonomy.")


# %% [markdown]
# ## 5.5. SOC vintage harmonisation — crosswalk SOC 2010 -> SOC 2018
#
# BLS OEWS May 2024 uses SOC 2018 codes; AIOE and Frey & Osborne use SOC 2010.
# Without harmonisation, 158 AIOE occupations (≈20.5% of employment) and 226
# Frey occupations (≈25.9% of employment) are lost — including Software
# Developers (15-1252), Home Health Aides (31-1120), and Fast Food Workers
# (35-3023), which are critical to the research question.
#
# We apply the official BLS crosswalk in inverted form: for each SOC 2018 code
# that lacks a direct match in AIOE/Frey, we look up the corresponding SOC
# 2010 codes and average their values. Simple (not employment-weighted) mean
# is used because 2024 BLS employment is not comparable to 2010/2013 figures.

# %%
bls_emp    = bls.set_index("occ_code")["tot_emp"]
emp_total  = float(bls_emp.sum())
n_bls      = len(bls_emp)
bls_codes  = set(bls["occ_code"])
bls_titles = bls.set_index("occ_code")["occ_title"]

# Coverage before crosswalk (both occupation-count and employment-weighted).
aioe_pre_mask = bls_emp.index.isin(aioe["occ_code"])
n_aioe_pre    = int(aioe_pre_mask.sum())
emp_aioe_pre  = float(bls_emp[aioe_pre_mask].sum())

frey_pre_mask = bls_emp.index.isin(frey_clean["occ_code"])
n_frey_pre    = int(frey_pre_mask.sum())
emp_frey_pre  = float(bls_emp[frey_pre_mask].sum())

print(f"AIOE coverage PRE-crosswalk:  {n_aioe_pre}/{n_bls} occ ({n_aioe_pre/n_bls:.1%}) | "
      f"{emp_aioe_pre/1e6:.1f}M / {emp_total/1e6:.1f}M workers ({emp_aioe_pre/emp_total:.1%})")
print(f"Frey coverage PRE-crosswalk:  {n_frey_pre}/{n_bls} occ ({n_frey_pre/n_bls:.1%}) | "
      f"{emp_frey_pre/1e6:.1f}M / {emp_total/1e6:.1f}M workers ({emp_frey_pre/emp_total:.1%})")

# Initialised outside the `if` so §5.6 can derive AGGREGATE_CODES from it even
# when the crosswalk step is skipped (empty list => no aggregate recovery).
agg_added = []

if CROSSWALK_FILE.exists():
    # Probe for the actual header row (the file has a multi-row BLS preamble).
    xwalk_probe = pd.read_excel(CROSSWALK_FILE, header=None, nrows=15, dtype=str)
    header_row_xw = 0
    for i, row in xwalk_probe.iterrows():
        if row.astype(str).str.contains("2010", na=False).any() and \
           row.astype(str).str.contains("2018", na=False).any():
            header_row_xw = i
            break
    xwalk_raw = pd.read_excel(CROSSWALK_FILE, header=header_row_xw, dtype=str)
    xwalk_raw.columns = [str(c).strip() for c in xwalk_raw.columns]
    print("Crosswalk columns:", list(xwalk_raw.columns))

    col_2010 = next(c for c in xwalk_raw.columns if "2010" in c and "code" in c.lower())
    col_2018 = next(c for c in xwalk_raw.columns if "2018" in c and "code" in c.lower())
    xwalk = (
        xwalk_raw[[col_2010, col_2018]]
        .rename(columns={col_2010: "soc2010", col_2018: "soc2018"})
        .dropna(subset=["soc2010", "soc2018"])
        .copy()
    )
    xwalk["soc2010"] = xwalk["soc2010"].str.strip()
    xwalk["soc2018"] = xwalk["soc2018"].str.strip()

    # Invert direction: SOC 2018 -> list of SOC 2010 codes.
    # The BLS file is published 2010->2018; we group by 2018 to look up 2010 equivalents.
    xwalk_inv = xwalk.groupby("soc2018")["soc2010"].apply(list).to_dict()
    print(f"Crosswalk: {len(xwalk)} rows, {len(xwalk_inv)} unique SOC 2018 codes mapped")

    # Some BLS 2018 "detailed" codes are aggregate categories not listed directly in
    # the crosswalk (e.g. 31-1120 "Home Health and Personal Care Aides" aggregates
    # 31-1121 and 31-1122). For these, collect 2010 codes from sub-codes that share
    # the same 6-character prefix (e.g. "31-112"), which prevents accidentally
    # pulling in unrelated sub-groups (31-1131, 31-1132, etc.).
    for code_2018 in sorted(bls_codes):
        if code_2018 not in xwalk_inv:
            prefix6 = code_2018[:6]
            sub_codes = [c for c in xwalk_inv if c.startswith(prefix6) and c != code_2018]
            if sub_codes:
                agg_2010 = list({c2010 for sub in sub_codes for c2010 in xwalk_inv[sub]})
                xwalk_inv[code_2018] = agg_2010
                agg_added.append((code_2018, sub_codes, agg_2010))
    if agg_added:
        print(f"Aggregate crosswalk entries added for {len(agg_added)} BLS codes:")
        for code, subs, mapped in agg_added:
            print(f"  {code} <- {subs} -> SOC2010: {mapped}")

    # --- Augment AIOE ---
    aioe_codes     = set(aioe["occ_code"])
    recovered_aioe = []
    for code_2018, codes_2010 in xwalk_inv.items():
        if code_2018 in aioe_codes or code_2018 not in bls_codes:
            continue
        vals = aioe.loc[aioe["occ_code"].isin(codes_2010), "aioe_score"].dropna()
        if len(vals) > 0:
            recovered_aioe.append({"occ_code": code_2018, "aioe_score": float(vals.mean())})
    if recovered_aioe:
        aioe = pd.concat([aioe, pd.DataFrame(recovered_aioe)], ignore_index=True)
        print(f"\nAIOE: {len(recovered_aioe)} occupations recovered via crosswalk:")
        for r in recovered_aioe[:20]:
            print(f"  {r['occ_code']}  {bls_titles.get(r['occ_code'], '?')}")
        if len(recovered_aioe) > 20:
            print(f"  ... and {len(recovered_aioe) - 20} more")
    else:
        print("AIOE: no additional occupations recovered via crosswalk")

    # --- Augment Frey ---
    frey_codes     = set(frey_clean["occ_code"])
    recovered_frey = []
    for code_2018, codes_2010 in xwalk_inv.items():
        if code_2018 in frey_codes or code_2018 not in bls_codes:
            continue
        subset = frey_clean.loc[frey_clean["occ_code"].isin(codes_2010)]
        vals   = subset["frey_osborne_prob"].dropna()
        if len(vals) > 0:
            titles = subset["frey_occ_title"].dropna().tolist()
            recovered_frey.append({
                "occ_code":          code_2018,
                "frey_osborne_prob": float(vals.mean()),
                "frey_occ_title":    " / ".join(str(t) for t in titles) if titles else None,
            })
    if recovered_frey:
        frey_clean = pd.concat([frey_clean, pd.DataFrame(recovered_frey)], ignore_index=True)
        print(f"\nFrey: {len(recovered_frey)} occupations recovered via crosswalk:")
        for r in recovered_frey[:20]:
            print(f"  {r['occ_code']}  {bls_titles.get(r['occ_code'], '?')}")
        if len(recovered_frey) > 20:
            print(f"  ... and {len(recovered_frey) - 20} more")
    else:
        print("Frey: no additional occupations recovered via crosswalk")

    # Coverage after crosswalk.
    aioe_post_mask = bls_emp.index.isin(aioe["occ_code"])
    n_aioe_post    = int(aioe_post_mask.sum())
    emp_aioe_post  = float(bls_emp[aioe_post_mask].sum())

    frey_post_mask = bls_emp.index.isin(frey_clean["occ_code"])
    n_frey_post    = int(frey_post_mask.sum())
    emp_frey_post  = float(bls_emp[frey_post_mask].sum())

    print(f"\nAIOE coverage:  {emp_aioe_pre/emp_total:.1%} -> {emp_aioe_post/emp_total:.1%} "
          f"(+{n_aioe_post - n_aioe_pre} occupations, "
          f"+{(emp_aioe_post - emp_aioe_pre)/1e6:.1f} M workers)")
    print(f"Frey coverage:  {emp_frey_pre/emp_total:.1%} -> {emp_frey_post/emp_total:.1%} "
          f"(+{n_frey_post - n_frey_pre} occupations, "
          f"+{(emp_frey_post - emp_frey_pre)/1e6:.1f} M workers)")
else:
    print("Crosswalk file not found — SOC vintage harmonisation skipped.")


# %% [markdown]
# ## 5.6. Skills recovery for BLS 2018 aggregate codes
#
# The crosswalk-based recovery in §5.5 augments AIOE and Frey but leaves the
# O*NET Skills table untouched. The BLS 2018 "detailed" codes flagged as
# aggregates in `agg_added` (§5.5) have no direct O*NET match — typically
# including 31-1120 Home Health and Personal Care Aides (~4.0M workers),
# 25-9045 Teaching Assistants (~1.4M), 51-2090 Miscellaneous Assemblers
# (~1.5M).
#
# Recovery strategy: for each aggregate code, take the O*NET Skills rows whose
# 6-digit SOC shares the same 6-char prefix (e.g. 31-112 -> 31-1121, 31-1122)
# and average each skill column. Unweighted mean, consistent with §5.5.
#
# The list of aggregate codes is derived programmatically from `agg_added`
# (single source of truth with §5.5), so a future BLS release that introduces
# new aggregates will flow through automatically without editing this cell.
#
# Note on 25-2052 (Special Education Teachers, Kindergarten and Elementary):
# it is a genuinely detailed code in SOC 2018 but its 2010 siblings (25-2051
# Preschool, 25-2057-59 Middle/Secondary/Other) are conceptually distinct
# specialties. Included here for completeness — its skill vector becomes a
# cross-level Special Ed average rather than a pure K-E profile. Documented
# in `docs/phase1_step1_4_limitations.md`.

# %%
# Derive the aggregate BLS 2018 codes from §5.5's `agg_added` list (one source
# of truth: if the crosswalk step discovers new aggregates in a future BLS
# release, this block automatically recovers Skills for them too). Each entry
# is (code_2018, sub_codes_2018, agg_2010); we need (code_2018 -> 6-char
# prefix) for the sub-code lookup in the O*NET Skills table.
# If the crosswalk was skipped, `agg_added` is [] and AGGREGATE_CODES is empty.
AGGREGATE_CODES = {code_2018: code_2018[:6] for code_2018, _subs, _agg in agg_added}
_skill_cols_wide = [c for c in skills_wide.columns if c.startswith("skill_")]
recovered_skills = []
for agg_code, prefix6 in AGGREGATE_CODES.items():
    if agg_code in skills_wide["occ_code"].values:
        continue  # defensive: already present, nothing to do
    subs = skills_wide[
        skills_wide["occ_code"].str.startswith(prefix6)
        & (skills_wide["occ_code"] != agg_code)
    ]
    if subs.empty:
        print(f"  Skills recovery WARNING: no sub-codes found for {agg_code}")
        continue
    means = subs[_skill_cols_wide].mean(numeric_only=True)
    row = {"occ_code": agg_code, **means.to_dict()}
    recovered_skills.append(row)
    print(f"  Skills recovered {agg_code} <- {subs['occ_code'].tolist()}")
if recovered_skills:
    skills_wide = pd.concat(
        [skills_wide, pd.DataFrame(recovered_skills)],
        ignore_index=True,
    )
    print(f"Skills: {len(recovered_skills)} aggregate codes recovered from sub-code means")
else:
    print("Skills: no aggregate recovery applied")


# %% [markdown]
# ## 6. Progressive LEFT JOIN on the BLS master table
#
# We print `n_matched` and `n_missing` at every step, both as occupation counts
# and as employment-weighted shares, so the loss is traceable for Variant B.

# %%
master = bls.copy()
print(f"[0] BLS master: {len(master)} rows")

emp_total_m = float(master["tot_emp"].sum())

# --- Join AIOE --------------------------------------------------------------
master   = master.merge(aioe, how="left", on="occ_code")
n_aioe   = int(master["aioe_score"].notna().sum())
emp_aioe = float(master.loc[master["aioe_score"].notna(), "tot_emp"].sum())
print(f"[1] + AIOE:   matched {n_aioe}/{len(master)} occupations ({n_aioe/len(master):.1%})  |  "
      f"{emp_aioe/1e6:.1f}M / {emp_total_m/1e6:.1f}M employment ({emp_aioe/emp_total_m:.1%})")

# --- Join Frey-Osborne ------------------------------------------------------
master   = master.merge(frey_clean, how="left", on="occ_code")
n_frey   = int(master["frey_osborne_prob"].notna().sum())
emp_frey = float(master.loc[master["frey_osborne_prob"].notna(), "tot_emp"].sum())
print(f"[2] + Frey:   matched {n_frey}/{len(master)} occupations ({n_frey/len(master):.1%})  |  "
      f"{emp_frey/1e6:.1f}M / {emp_total_m/1e6:.1f}M employment ({emp_frey/emp_total_m:.1%})")

# --- Join aggregated Skills -------------------------------------------------
master     = master.merge(skills_wide, how="left", on="occ_code")
skill_cols = [c for c in master.columns if c.startswith("skill_")]
n_skills   = int(master[skill_cols].notna().any(axis=1).sum())
emp_skills = float(master.loc[master[skill_cols].notna().any(axis=1), "tot_emp"].sum())
print(f"[3] + Skills: matched {n_skills}/{len(master)} occupations ({n_skills/len(master):.1%})  |  "
      f"{emp_skills/1e6:.1f}M / {emp_total_m/1e6:.1f}M employment ({emp_skills/emp_total_m:.1%})  |  "
      f"{len(skill_cols)} skill columns")

print(f"Final master shape: {master.shape}")


# %% [markdown]
# ## 7. Cross-check vs AIOE Appendix B (NAICS industry exposure)
#
# Appendix B publishes AIIE per 4-digit NAICS. We compute an
# employment-weighted mean AIOE per NAICS from the master table and
# correlate it with AIIE. High correlation (Pearson > 0.7) validates our
# occupation-level aggregation.
#
# IMPORTANT CAVEAT: the BLS *national* file typically sets `NAICS` to
# `000000` (cross-industry). If that's the case here, this cross-check
# cannot run against this file alone and would require the OEWS
# *industry* file. The code below detects this and skips gracefully.

# %%
aioe_b_probe = pd.read_excel(AIOE_FILE, sheet_name="Appendix B", header=None, nrows=10)
header_row_b = 0
for i, row in aioe_b_probe.iterrows():
    if row.astype(str).str.contains("NAICS", case=False, na=False).any():
        header_row_b = i
        break
aiie = pd.read_excel(AIOE_FILE, sheet_name="Appendix B", header=header_row_b)
aiie.columns = [str(c).strip() for c in aiie.columns]
print("AIOE App. B columns:", list(aiie.columns))

naics_col = next((c for c in aiie.columns if re.search(r"naics", c, re.I)), None)
aiie_col  = next((c for c in aiie.columns if re.search(r"aiie|exposure", c, re.I)), None)
if naics_col is None or aiie_col is None:
    print("Could not identify NAICS/AIIE columns in Appendix B — skipping cross-check.")
else:
    aiie = aiie[[naics_col, aiie_col]].rename(columns={naics_col: "naics", aiie_col: "aiie"})
    aiie["naics"] = aiie["naics"].astype(str).str.strip()
    aiie["aiie"]  = pd.to_numeric(aiie["aiie"], errors="coerce")
    aiie = aiie.dropna().drop_duplicates("naics")

    master_naics = master["naics"].astype(str).str.strip()
    unique_naics = master_naics.nunique()
    print(f"Unique NAICS codes in master: {unique_naics}")

    if unique_naics <= 2:
        print("Master table is cross-industry (national file): "
              "NAICS column is constant, cross-check requires the OEWS industry file. "
              "Step 7 is SKIPPED; documented as a known caveat.")
    else:
        # Employment-weighted mean AIOE per NAICS, using 4-digit truncation.
        tmp = master.loc[master["aioe_score"].notna() & master["tot_emp"].notna()].copy()
        tmp["naics4"] = tmp["naics"].astype(str).str.slice(0, 4)
        def _weighted_mean(g):
            w = g["tot_emp"].to_numpy(dtype=float)
            x = g["aioe_score"].to_numpy(dtype=float)
            total_w = np.nansum(w)
            if not np.isfinite(total_w) or total_w == 0:
                return np.nan
            return np.nansum(x * w) / total_w

        agg = (
            tmp.groupby("naics4")
               .apply(_weighted_mean)
               .rename("aioe_weighted")
               .reset_index()
               .dropna(subset=["aioe_weighted"])
        )
        # Same 4-digit truncation on AIIE side to align granularities.
        aiie["naics4"] = aiie["naics"].str.slice(0, 4)
        aiie4 = aiie.groupby("naics4", as_index=False)["aiie"].mean()

        check = agg.merge(aiie4, on="naics4", how="inner")
        if len(check) < 5:
            print(f"Only {len(check)} NAICS4 pairs matched — correlation not meaningful.")
        else:
            r = check[["aioe_weighted", "aiie"]].corr().iloc[0, 1]
            print(f"Cross-check: Pearson r(weighted AIOE, AIIE) = {r:.3f}  on {len(check)} industries")
            check["resid"] = check["aioe_weighted"] - check["aiie"]
            outliers = check.reindex(check["resid"].abs().sort_values(ascending=False).index).head(10)
            print("Top 10 outlier industries (|residual|):")
            print(outliers.to_string(index=False))


# %% [markdown]
# ## 8. Diagnostics report
#
# Summarises matches and losses with both occupation-count and
# employment-weighted rates. "Top 10 missing by employment" is the
# most policy-relevant view: it shows which high-headcount occupations
# the downstream analysis will be unable to score.

# %%
n_total     = len(master)
emp_total_d = float(master["tot_emp"].sum())

aioe_rate_occ    = master["aioe_score"].notna().mean()
frey_rate_occ    = master["frey_osborne_prob"].notna().mean()
skills_rate_occ  = master[skill_cols].notna().any(axis=1).mean()

aioe_rate_emp    = master.loc[master["aioe_score"].notna(), "tot_emp"].sum() / emp_total_d
frey_rate_emp    = master.loc[master["frey_osborne_prob"].notna(), "tot_emp"].sum() / emp_total_d
skills_rate_emp  = master.loc[master[skill_cols].notna().any(axis=1), "tot_emp"].sum() / emp_total_d

print("=" * 60)
print("DIAGNOSTICS REPORT")
print("=" * 60)
print(f"BLS detailed occupations: {n_total}")
print(f"AIOE match rate:          {aioe_rate_occ:.1%} occupations | {aioe_rate_emp:.1%} employment-weighted")
print(f"Frey-Osborne match rate:  {frey_rate_occ:.1%} occupations | {frey_rate_emp:.1%} employment-weighted")
print(f"Skills match rate:        {skills_rate_occ:.1%} occupations | {skills_rate_emp:.1%} employment-weighted")
print(f"Wage (median) coverage:   {master['median_wage_annual'].notna().mean():.1%}")

print("\nTop 10 BLS occupations by employment WITHOUT AIOE match:")
missing_aioe = (
    master.loc[master["aioe_score"].isna(), ["occ_code", "occ_title", "tot_emp"]]
          .sort_values("tot_emp", ascending=False)
)
print(missing_aioe.head(10).to_string(index=False))

print("\nTop 10 BLS occupations by employment WITHOUT Frey-Osborne match:")
missing_frey = (
    master.loc[master["frey_osborne_prob"].isna(), ["occ_code", "occ_title", "tot_emp"]]
          .sort_values("tot_emp", ascending=False)
)
print(missing_frey.head(10).to_string(index=False))

print("\nTop 10 BLS occupations by employment WITHOUT Skills match:")
missing_skills = (
    master.loc[~master[skill_cols].notna().any(axis=1), ["occ_code", "occ_title", "tot_emp"]]
          .sort_values("tot_emp", ascending=False)
)
print(missing_skills.head(10).to_string(index=False))

print("\nRows with ALL three external signals (AIOE + Frey + Skills):")
all_three = master[
    master["aioe_score"].notna()
    & master["frey_osborne_prob"].notna()
    & master[skill_cols].notna().any(axis=1)
]
print(f"  {len(all_three)} / {n_total} ({len(all_three) / n_total:.1%})")

# Spot-check: critical occupations for the research question must have AIOE and Frey scores.
spot_check = {
    "15-1252": "Software Developers",
    "31-1120": "Home Health and Personal Care Aides",
    "35-3023": "Fast Food and Counter Workers",
    "15-1211": "Computer Systems Analysts",
    "13-1082": "Project Management Specialists",
}
print("\nSpot-check -- key occupations:")
for code, label in spot_check.items():
    row = master.loc[master["occ_code"] == code]
    if row.empty:
        print(f"  {code} {label}: NOT IN MASTER")
    else:
        aioe_v = row["aioe_score"].values[0]
        frey_v = row["frey_osborne_prob"].values[0]
        print(f"  {code} {label}: aioe={aioe_v if pd.notna(aioe_v) else 'NaN':>8}  "
              f"frey={frey_v if pd.notna(frey_v) else 'NaN':>6}")


# %% [markdown]
# ## 9. Save outputs
#
# Parquet for Python (typed, compact), CSV for Tableau / D3. Final schema
# matches the spec: occ_code, occ_title, naics, naics_title, tot_emp,
# mean/median wage, wage_p10/p25/p75/p90 (consecutive), aioe_score,
# frey_osborne_prob, frey_occ_title, + 35 skill_*.

# %%
final_cols = [
    "occ_code", "occ_title", "naics", "naics_title",
    "tot_emp",
    "mean_wage_annual", "median_wage_annual",
    "wage_p10", "wage_p25", "wage_p75", "wage_p90",
    "aioe_score", "frey_osborne_prob",
    "frey_occ_title",
] + skill_cols
final = master[final_cols].copy()

parquet_path = OUT_DIR / "occupations_master.parquet"
csv_path     = OUT_DIR / "occupations_master.csv"
try:
    final.to_parquet(parquet_path, index=False)
    print(f"Wrote {parquet_path}  ({parquet_path.stat().st_size / 1024:.1f} KB)")
except ImportError as e:
    print(f"Parquet write skipped ({e}). Install pyarrow to enable.")

final.to_csv(csv_path, index=False)
print(f"Wrote {csv_path}  ({csv_path.stat().st_size / 1024:.1f} KB)")

print("\nDONE. Master table shape:", final.shape)
print("Columns:", list(final.columns))
