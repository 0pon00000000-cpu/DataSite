# %% [markdown]
# # Phase 3 · Step 3.3 — JS Career Risk Explorer (10% graded separately)
#
# Builds a single self-contained HTML file embedding the data, a vanilla-JS
# autocomplete dropdown, a metrics panel, and a D3 v7 horizontal bar that
# places the chosen occupation in the AIOE continuum of its SOC major group.
#
# Pipeline §3.3 spec (verbatim):
#   - Dropdown con ricerca testuale (autocomplete) per selezionare occupazione
#   - Output dinamico: score AI, salario mediano, n lavoratori, confronto vs media settore
#   - Barra orizzontale D3 che posiziona l'occupazione nel continuum di rischio del suo settore
#   - Usare D3 v7 solo per la barra SVG — il resto in vanilla JS/HTML
#
# Output:  data_out/web/career_explorer.html

# %%
import json
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
MASTER = ROOT / "data_out" / "occupations_master.csv"
OUT = ROOT / "data_out" / "web" / "career_explorer.html"
OUT.parent.mkdir(parents=True, exist_ok=True)

SOC_MAJOR_TITLES = {
    "11": "Management", "13": "Business & Financial",
    "15": "Computer & Mathematical", "17": "Architecture & Engineering",
    "19": "Life, Physical & Social Science", "21": "Community & Social Service",
    "23": "Legal", "25": "Education", "27": "Arts & Entertainment",
    "29": "Healthcare Practitioners", "31": "Healthcare Support",
    "33": "Protective Service", "35": "Food Preparation & Serving",
    "37": "Building Grounds Cleaning", "39": "Personal Care & Service",
    "41": "Sales", "43": "Office & Administrative",
    "45": "Farming, Fishing, Forestry", "47": "Construction & Extraction",
    "49": "Installation, Maintenance & Repair", "51": "Production",
    "53": "Transportation & Material Moving",
}

# %%
m = pd.read_csv(MASTER)
sub = m.dropna(subset=["aioe_score", "median_wage_annual", "tot_emp"]).copy()
sub["soc_major"] = sub["occ_code"].astype(str).str[:2]
sub["soc_major_title"] = sub["soc_major"].map(SOC_MAJOR_TITLES)
print(f"Embedding {len(sub)} occupations into Career Explorer")

# Build the JSON payload — minimal subset per pipeline spec:
# occ_code, occ_title, sector, mean_wage, ai_exposure, tot_employment
records = [
    {
        "code":  r["occ_code"],
        "title": r["occ_title"],
        "soc":   r["soc_major"],
        "sector": r["soc_major_title"],
        "aioe":  round(float(r["aioe_score"]), 4),
        "wage":  int(r["median_wage_annual"]),
        "emp":   int(r["tot_emp"]),
    }
    for _, r in sub.iterrows()
]
records.sort(key=lambda d: d["title"].lower())

payload = {
    "meta": {
        "n": len(records),
        "source": "BLS OEWS May 2024 + AIOE (Felten, Raj & Seamans 2021)",
        "generated_for": "Phase 3.3 Career Risk Explorer (10% graded)",
    },
    "occupations": records,
}

# %% HTML template — single file, D3 v7 from CDN, vanilla JS for the rest
HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Career Risk Explorer — U.S. occupations</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
  :root {
    --aioe-low:      #2166AC;
    --aioe-mid-low:  #92C5DE;
    --aioe-mid-high: #F4A582;
    --aioe-high:     #B2182B;
    --neutral-mid:   #F7F7F7;
    --ink:           #1A1A1A;
    --grid:          #E5E5E5;
    --accent:        #FFB000;
    --muted:         #888888;
    --bg-soft:       #FAFAFA;
  }
  * { box-sizing: border-box; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", system-ui, sans-serif;
    margin: 0; padding: 1.5rem;
    color: var(--ink); background: var(--bg-soft);
    max-width: 980px; margin-inline: auto;
  }
  header h1 { margin: 0 0 .25rem 0; font-size: 1.5rem; font-weight: 600; }
  header p  { margin: 0 0 1rem 0; color: #555; font-size: .92rem; }

  .search-wrap {
    background: white; border: 1px solid var(--grid); border-radius: 6px;
    padding: 1rem; margin-bottom: 1rem;
  }
  .search-wrap label {
    display: block; font-size: .85rem; color: #555; margin-bottom: .35rem;
    font-weight: 500;
  }
  .search-wrap input[type="search"] {
    width: 100%; padding: .65rem .75rem; font-size: 1rem;
    border: 1px solid var(--grid); border-radius: 4px;
    font-family: inherit;
  }
  .search-wrap input[type="search"]:focus {
    outline: 2px solid var(--accent); outline-offset: 1px;
  }
  .hint { font-size: .8rem; color: #777; margin-top: .35rem; }

  .panel {
    display: grid; grid-template-columns: 1fr 1fr; gap: 1rem;
    background: white; border: 1px solid var(--grid); border-radius: 6px;
    padding: 1.25rem; margin-bottom: 1rem;
  }
  .panel.empty { display: block; color: #999; font-style: italic; padding: 2rem; text-align: center; }
  .occ-header {
    grid-column: 1 / -1;
    border-bottom: 1px solid var(--grid); padding-bottom: .65rem; margin-bottom: .5rem;
  }
  .occ-title { font-size: 1.2rem; font-weight: 600; margin: 0 0 .15rem 0; }
  .occ-soc   { font-size: .9rem; color: #666; margin: 0; }

  .metric { padding: .3rem 0; }
  .metric .label { font-size: .82rem; color: #777; text-transform: uppercase; letter-spacing: .04em; }
  .metric .value { font-size: 1.35rem; font-weight: 600; margin-top: .15rem; }
  .metric .sub   { font-size: .85rem; color: #555; margin-top: .15rem; }

  .aioe-low      { color: var(--aioe-low); }
  .aioe-mid-low  { color: #4393C3; }
  .aioe-mid-high { color: #D6604D; }
  .aioe-high     { color: var(--aioe-high); }

  .sector-bar {
    grid-column: 1 / -1;
    margin-top: .9rem; padding-top: 1rem;
    border-top: 1px solid var(--grid);
  }
  .sector-bar h3 { margin: 0 0 .6rem 0; font-size: .98rem; font-weight: 500; color: #333; }
  .sector-bar svg { display: block; }
  .legend-row { display: flex; gap: 1rem; font-size: .82rem; color: #555; margin-top: .55rem; flex-wrap: wrap; }
  .legend-row span { display: inline-flex; align-items: center; gap: .35rem; }
  .legend-row .swatch { width: 12px; height: 12px; border-radius: 50%; display: inline-block; }

  footer {
    margin-top: 1rem; font-size: .8rem; color: #666; line-height: 1.45;
  }
  footer a { color: #444; }
  @media (max-width: 720px) {
    body { padding: 1rem; }
    .panel { grid-template-columns: 1fr; }
  }
</style>
</head>
<body>

<header>
  <h1>Career Risk Explorer</h1>
  <p>Search any U.S. occupation and see its AI exposure, wage, employment, and where it sits on the
  AI-exposure continuum of its own sector. Data: BLS OEWS May 2024 + AIOE (Felten, Raj &amp; Seamans 2021),
  __N__ occupations.</p>
</header>

<div class="search-wrap">
  <label for="occ-search">Occupation</label>
  <input id="occ-search" type="search" list="occ-list"
         placeholder="Type to search (e.g. Software, Nurse, Driver)…" autocomplete="off">
  <datalist id="occ-list"></datalist>
  <div class="hint" id="search-hint">Type at least 2 characters; pick a suggestion or press Enter.</div>
</div>

<div id="result" class="panel empty">
  Select an occupation above to see its AI exposure, wage, and sector position.
</div>

<footer>
  Sources: <a href="https://www.bls.gov/oes/" rel="noopener">BLS OEWS May 2024</a> ·
  AIOE: Felten, Raj &amp; Seamans (2021), <em>Occupational, industry, and geographic exposure to AI</em> ·
  Phase 3.3 deliverable, <em>Does AI automation really threaten only low-income jobs?</em> data-viz project, 2026.
</footer>

<script src="https://cdn.jsdelivr.net/npm/d3@7"></script>
<script>
const PAYLOAD = __PAYLOAD__;
const OCCS = PAYLOAD.occupations;

// Pre-compute sector stats: min, mean, max AIOE per soc_major
const SECTOR_STATS = (() => {
  const groups = {};
  for (const o of OCCS) {
    if (!groups[o.soc]) groups[o.soc] = [];
    groups[o.soc].push(o);
  }
  const stats = {};
  for (const [soc, list] of Object.entries(groups)) {
    const aioes = list.map(o => o.aioe);
    const sum = aioes.reduce((a,b) => a+b, 0);
    const empWeightSum = list.reduce((a,b) => a + b.emp, 0);
    const empWeightedMean = list.reduce((a,b) => a + b.aioe * b.emp, 0) / empWeightSum;
    stats[soc] = {
      sector: list[0].sector,
      n: list.length,
      min: Math.min(...aioes),
      max: Math.max(...aioes),
      mean: empWeightedMean,
      simple_mean: sum / aioes.length,
    };
  }
  return stats;
})();

// --- Vanilla JS: populate the datalist for autocomplete ---
const datalist = document.getElementById("occ-list");
const fragment = document.createDocumentFragment();
for (const o of OCCS) {
  const opt = document.createElement("option");
  opt.value = o.title;
  opt.dataset.code = o.code;
  fragment.appendChild(opt);
}
datalist.appendChild(fragment);

// Index occupations by title for O(1) lookup
const TITLE_INDEX = {};
for (const o of OCCS) TITLE_INDEX[o.title.toLowerCase()] = o;

// Helpers
const fmtWage = (n) => "$" + n.toLocaleString("en-US");
const fmtEmp = (n) => n.toLocaleString("en-US");
const fmtSign = (n) => (n >= 0 ? "+" : "") + n.toFixed(2);
const tierClass = (a) => {
  if (a >  1.0) return "aioe-high";
  if (a >  0.0) return "aioe-mid-high";
  if (a > -1.0) return "aioe-mid-low";
  return "aioe-low";
};
const tierColor = (a) => {
  if (a >  1.0) return "#B2182B";
  if (a >  0.0) return "#F4A582";
  if (a > -1.0) return "#92C5DE";
  return "#2166AC";
};

// --- D3 sector continuum bar ---
const BAR_W = 560, BAR_H = 130;
const BAR_M = { left: 40, right: 40, top: 36, bottom: 32 };
function drawSectorBar(occ, stats) {
  const target = d3.select("#sector-bar-svg");
  target.selectAll("*").remove();

  const innerW = BAR_W - BAR_M.left - BAR_M.right;
  const innerH = BAR_H - BAR_M.top  - BAR_M.bottom;

  const svg = target.attr("width", BAR_W).attr("height", BAR_H);
  const g = svg.append("g").attr("transform", `translate(${BAR_M.left},${BAR_M.top})`);

  // Domain: pad sector range slightly for readability
  const padding = Math.max(0.1, (stats.max - stats.min) * 0.12);
  const domain = [stats.min - padding, stats.max + padding];
  const x = d3.scaleLinear().domain(domain).range([0, innerW]);

  // Background gradient bar (low → high AIOE = blue → red)
  const defs = svg.append("defs");
  const gradId = "barGrad-" + occ.code.replace(/[^A-Za-z0-9]/g, "");
  const grad = defs.append("linearGradient")
    .attr("id", gradId).attr("x1", "0%").attr("x2", "100%");
  grad.append("stop").attr("offset", "0%").attr("stop-color", "#2166AC");
  grad.append("stop").attr("offset", "33%").attr("stop-color", "#92C5DE");
  grad.append("stop").attr("offset", "50%").attr("stop-color", "#F7F7F7");
  grad.append("stop").attr("offset", "67%").attr("stop-color", "#F4A582");
  grad.append("stop").attr("offset", "100%").attr("stop-color", "#B2182B");

  g.append("rect")
    .attr("x", 0).attr("y", 8)
    .attr("width", innerW).attr("height", 16)
    .attr("fill", `url(#${gradId})`)
    .attr("stroke", "#1A1A1A").attr("stroke-width", 0.4)
    .attr("rx", 3);

  // X axis
  const axis = d3.axisBottom(x).ticks(5).tickFormat(d => d.toFixed(1));
  g.append("g")
    .attr("transform", `translate(0,${innerH - 4})`)
    .call(axis)
    .call(s => s.selectAll("text").attr("fill", "#444").attr("font-size", "11px"))
    .call(s => s.selectAll("path,line").attr("stroke", "#bbb"));

  // Sector mean tick (employment-weighted) — label ABOVE the bar at y=-18
  g.append("line")
    .attr("x1", x(stats.mean)).attr("x2", x(stats.mean))
    .attr("y1", -12).attr("y2", 28)
    .attr("stroke", "#1A1A1A").attr("stroke-width", 1.4)
    .attr("stroke-dasharray", "3 3");
  g.append("text")
    .attr("x", x(stats.mean)).attr("y", -18)
    .attr("text-anchor", "middle").attr("font-size", 10).attr("fill", "#444")
    .text("sector mean");

  // Selected occupation marker
  g.append("circle")
    .attr("cx", x(occ.aioe)).attr("cy", 16)
    .attr("r", 8)
    .attr("fill", tierColor(occ.aioe))
    .attr("stroke", "#1A1A1A").attr("stroke-width", 1.4);

  // Occupation label — placed BELOW the bar at y=44 so it never overlaps
  // the sector-mean label above the bar, even when AIOE values are close.
  g.append("text")
    .attr("x", x(occ.aioe)).attr("y", 46)
    .attr("text-anchor", "middle").attr("font-size", 10.5)
    .attr("fill", tierColor(occ.aioe)).attr("font-weight", 600)
    .text(occ.title.length > 38 ? occ.title.slice(0, 38) + "…" : occ.title);
  // Connector line from occupation label up to the marker
  g.append("line")
    .attr("x1", x(occ.aioe)).attr("x2", x(occ.aioe))
    .attr("y1", 24).attr("y2", 36)
    .attr("stroke", tierColor(occ.aioe)).attr("stroke-width", 1.0);
}

// --- Vanilla JS: render the metrics panel + invoke D3 bar ---
function renderResult(title) {
  const occ = TITLE_INDEX[title.toLowerCase()];
  const result = document.getElementById("result");

  if (!occ) {
    result.classList.add("empty");
    result.innerHTML = "Select an occupation above to see its AI exposure, wage, and sector position.";
    return;
  }

  const stats = SECTOR_STATS[occ.soc];
  const diffMean = occ.aioe - stats.mean;
  const diffSign = diffMean >= 0 ? "+" : "";
  const diffStr  = `${diffSign}${diffMean.toFixed(2)}σ ${diffMean >= 0 ? "above" : "below"} sector mean`;

  result.classList.remove("empty");
  result.innerHTML = `
    <div class="occ-header">
      <p class="occ-title">${occ.title}</p>
      <p class="occ-soc">SOC ${occ.code} · ${occ.sector}</p>
    </div>
    <div class="metric">
      <div class="label">AIOE z-score</div>
      <div class="value ${tierClass(occ.aioe)}">${fmtSign(occ.aioe)}</div>
      <div class="sub">${diffStr}</div>
    </div>
    <div class="metric">
      <div class="label">Median annual wage</div>
      <div class="value">${fmtWage(occ.wage)}</div>
      <div class="sub">U.S. median across all occupations: $48K</div>
    </div>
    <div class="metric">
      <div class="label">Total U.S. employment</div>
      <div class="value">${fmtEmp(occ.emp)}</div>
      <div class="sub">workers in this occupation, May 2024</div>
    </div>
    <div class="metric">
      <div class="label">Sector size</div>
      <div class="value">${stats.n} occupations</div>
      <div class="sub">in ${occ.sector}</div>
    </div>
    <div class="sector-bar">
      <h3>Position in <em>${occ.sector}</em> — AIOE continuum (n = ${stats.n})</h3>
      <svg id="sector-bar-svg" role="img" aria-label="Position of ${occ.title} on the AIOE continuum of ${occ.sector}"></svg>
      <div class="legend-row">
        <span><span class="swatch" style="background:${tierColor(occ.aioe)}"></span> selected occupation</span>
        <span>– – – sector mean (employment-weighted)</span>
        <span>blue → red gradient = low → high AIOE</span>
      </div>
    </div>
  `;
  drawSectorBar(occ, stats);
}

// --- Wire input ---
const input = document.getElementById("occ-search");
const hint  = document.getElementById("search-hint");

input.addEventListener("change", () => {
  renderResult(input.value);
});
input.addEventListener("input", () => {
  // Render only when user types a complete value matching an option
  if (TITLE_INDEX[input.value.toLowerCase()]) {
    renderResult(input.value);
  }
  if (input.value.length >= 2) {
    const matches = OCCS.filter(o => o.title.toLowerCase().includes(input.value.toLowerCase()));
    hint.textContent = matches.length === 0
      ? "No occupations match this search."
      : `${matches.length} occupation${matches.length === 1 ? "" : "s"} match — select one from the dropdown.`;
  } else {
    hint.textContent = "Type at least 2 characters; pick a suggestion or press Enter.";
  }
});
</script>
</body>
</html>
"""

html_out = (
    HTML
    .replace("__PAYLOAD__", json.dumps(payload, separators=(",", ":")))
    .replace("__N__",      str(len(records)))
)
OUT.write_text(html_out, encoding="utf-8")
print(f"Wrote {OUT}  ({OUT.stat().st_size / 1024:.1f} KB)")
