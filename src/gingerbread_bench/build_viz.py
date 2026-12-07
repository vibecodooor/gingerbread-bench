"""Build the interactive & animated Gingerbread Bench v0.2 HTML visualization.

Default view: Real 1:1 IMG_0777.jpg hand-rolled kitchen dough sheet (23.4 x 21.2 cm, 28 balanced cookies).
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def round_nested(obj, nd: int = 3):
    if isinstance(obj, float):
        return round(obj, nd)
    if isinstance(obj, list):
        return [round_nested(x, nd) for x in obj]
    if isinstance(obj, dict):
        return {k: round_nested(v, nd) for k, v in obj.items()}
    return obj


def build_visualization(
    results_path: Path | None = None,
    out_path: Path | None = None,
) -> Path:
    results_path = results_path or (ROOT / "results" / "benchmark_results.json")
    out_path = out_path or (ROOT / "viz" / "gingerbread_bench.html")
    out_path.parent.mkdir(parents=True, exist_ok=True)

    data = json.loads(results_path.read_text(encoding="utf-8"))
    clean = round_nested(data, 3)
    data_json = json.dumps(clean, ensure_ascii=False, separators=(",", ":"))

    n_opt = clean["full_sheet"]["n_pieces"]
    n_sq = clean["ablation_sheet"]["squircle"]["n_pieces"]
    n_ell = clean["ablation_sheet"]["ellipse"]["n_pieces"]
    n_naive = clean["naive_sheet"]["n_pieces"]
    rho_start = f"{clean['naive_sheet']['waste_pct']:.1f}".replace(".", ",")
    rho_end = f"{clean['full_sheet']['waste_pct']:.1f}".replace(".", ",")

    html = f"""<!doctype html>
<html lang="de">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Gingerbread Bench v0.2 — Auto-Research &amp; Handteig ({n_opt} Kekse)</title>
<style>
  *, *::before, *::after {{ box-sizing: border-box; }}
  html, body {{
    margin: 0;
    padding: 0;
    font-family: var(--font-sans, system-ui, -apple-system, sans-serif);
    color: var(--foreground, #eaeaea);
    line-height: 1.4;
    -webkit-font-smoothing: antialiased;
  }}
  .wrap {{
    display: flex;
    flex-direction: column;
    gap: 10px;
    width: 100%;
  }}
  .toolbar {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 6px;
  }}
  .tabs {{
    display: inline-flex;
    flex-wrap: wrap;
    gap: 3px;
    background: var(--secondary, rgba(128,128,128,0.14));
    padding: 3px;
    border-radius: var(--radius, 10px);
    border: 1px solid var(--border, rgba(128,128,128,0.22));
  }}
  .tab {{
    appearance: none;
    border: none;
    background: transparent;
    color: var(--muted-foreground, #9a9a9a);
    font: inherit;
    font-size: 11.6px;
    font-weight: 500;
    padding: 5px 8.5px;
    border-radius: calc(var(--radius, 10px) - 3px);
    cursor: pointer;
    transition: background 0.15s, color 0.15s;
  }}
  .tab:hover {{ color: var(--foreground, #fff); }}
  .tab.active {{
    background: var(--card, #222);
    color: var(--foreground, #fff);
    box-shadow: 0 1px 3px rgba(0,0,0,0.22);
  }}
  .btn {{
    appearance: none;
    border: 1px solid var(--border, rgba(128,128,128,0.28));
    background: var(--card, rgba(128,128,128,0.08));
    color: var(--foreground, #eaeaea);
    font: inherit;
    font-size: 11.6px;
    font-weight: 500;
    padding: 5px 9.5px;
    border-radius: var(--radius, 9px);
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    gap: 5px;
    transition: border-color 0.15s, background 0.15s;
    white-space: nowrap;
  }}
  .btn:hover {{ border-color: var(--primary, #3b82f6); }}
  .btn.active-warn {{
    border-color: var(--warning, #eab308);
    background: var(--warning-surface, rgba(234,179,8,0.15));
  }}
  .btn.active-run {{
    border-color: var(--primary, #3b82f6);
    background: var(--accent-surface, rgba(59,130,246,0.16));
  }}
  .dot-ind {{
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: var(--muted-foreground, #888);
  }}
  .btn.active-warn .dot-ind {{ background: var(--warning, #eab308); }}

  .anim-bar {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
    background: var(--card, rgba(128,128,128,0.07));
    border: 1px solid var(--border, rgba(128,128,128,0.2));
    border-radius: var(--radius, 10px);
    padding: 8px 12px;
  }}
  .scrubber {{
    flex: 1 1 130px;
    min-width: 100px;
    accent-color: var(--primary, #3b82f6);
    cursor: pointer;
  }}
  .anim-status {{
    font-size: 11.3px;
    font-family: var(--font-mono, ui-monospace, monospace);
    color: var(--muted-foreground, #aaa);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    max-width: 270px;
  }}
  .anim-status strong {{ color: var(--foreground, #fff); }}

  .kpis {{
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 8px;
  }}
  @media (max-width: 560px) {{
    .kpis {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
  }}
  .kpi {{
    background: var(--card, rgba(128,128,128,0.08));
    border: 1px solid var(--border, rgba(128,128,128,0.2));
    border-radius: var(--radius, 10px);
    padding: 9px 11px;
  }}
  .kpi-label {{
    font-size: 11px;
    color: var(--muted-foreground, #999);
    font-weight: 600;
  }}
  .kpi-val {{
    font-size: 18px;
    font-weight: 700;
    font-variant-numeric: tabular-nums;
    margin-top: 1px;
  }}
  .kpi-val.good {{ color: var(--success, #22c55e); }}
  .kpi-val.warn {{ color: var(--warning, #f59e0b); }}
  .kpi-val.bad  {{ color: var(--destructive, #ef4444); }}
  .kpi-sub {{
    font-size: 11px;
    color: var(--muted-foreground, #999);
    font-family: var(--font-mono, ui-monospace, monospace);
    margin-top: 1px;
  }}

  .stage {{
    position: relative;
    background: var(--card, rgba(128,128,128,0.07));
    border: 1px solid var(--border, rgba(128,128,128,0.2));
    border-radius: var(--radius, 10px);
    padding: 14px 16px;
  }}
  .stage svg {{
    display: block;
    width: 100%;
    height: 365px;
    user-select: none;
  }}
  .piece-group {{
    cursor: pointer;
    transition: opacity 0.14s;
  }}
  .piece-group.dimmed {{ opacity: 0.22; }}
  .piece-group.highlighted .piece-fill {{ filter: brightness(1.18); }}
  .piece-group.highlighted .piece-rim {{ stroke-width: 0.14; }}

  .tooltip {{
    position: absolute;
    pointer-events: none;
    background: var(--popover, #18181b);
    color: var(--popover-foreground, #f4f4f5);
    border: 1px solid var(--border, rgba(255,255,255,0.18));
    border-radius: 8px;
    padding: 6px 9px;
    font-size: 11.5px;
    box-shadow: 0 8px 20px rgba(0,0,0,0.3);
    opacity: 0;
    transition: opacity 0.12s;
    z-index: 10;
    white-space: nowrap;
  }}
  .tooltip.show {{ opacity: 1; }}
  .tooltip strong {{ display: block; font-size: 12px; margin-bottom: 1px; }}
  .tooltip span {{
    font-family: var(--font-mono, ui-monospace, monospace);
    font-size: 10.5px;
    color: var(--muted-foreground, #a1a1aa);
  }}

  .analytics {{
    display: grid;
    grid-template-columns: 1.05fr 1fr;
    gap: 8px;
  }}
  @media (max-width: 600px) {{
    .analytics {{ grid-template-columns: 1fr; }}
  }}
  .panel {{
    background: var(--card, rgba(128,128,128,0.07));
    border: 1px solid var(--border, rgba(128,128,128,0.2));
    border-radius: var(--radius, 10px);
    padding: 12px 14px;
    display: flex;
    flex-direction: column;
    gap: 7px;
  }}
  .panel-title {{
    font-size: 11.5px;
    font-weight: 600;
    color: var(--muted-foreground, #aaa);
    display: flex;
    justify-content: space-between;
    align-items: center;
  }}
  .panel-title code {{
    font-family: var(--font-mono, ui-monospace, monospace);
    font-size: 10.5px;
    color: var(--foreground, #fff);
  }}
  .conv-svg {{
    width: 100%;
    height: 118px;
    display: block;
  }}

  .bar-row {{
    display: grid;
    grid-template-columns: 130px 1fr 56px;
    align-items: center;
    gap: 8px;
    font-size: 11.2px;
  }}
  .bar-name {{
    color: var(--muted-foreground, #aaa);
    font-weight: 500;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }}
  .bar-row.is-active .bar-name {{
    color: var(--foreground, #fff);
    font-weight: 700;
  }}
  .bar-track {{
    height: 12px;
    border-radius: 999px;
    background: var(--secondary, rgba(128,128,128,0.18));
    overflow: hidden;
    display: flex;
  }}
  .bar-used {{ height: 100%; background: var(--success, #22c55e); }}
  .bar-waste {{ height: 100%; background: var(--destructive, #ef4444); opacity: 0.72; }}
  .bar-pct {{
    text-align: right;
    font-family: var(--font-mono, ui-monospace, monospace);
    font-size: 11px;
    font-variant-numeric: tabular-nums;
  }}

  .legend {{
    display: grid;
    grid-template-columns: repeat(5, minmax(0, 1fr));
    gap: 5px;
  }}
  @media (max-width: 600px) {{
    .legend {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
  }}
  .chip {{
    display: flex;
    align-items: center;
    gap: 5px;
    background: var(--card, rgba(128,128,128,0.07));
    border: 1px solid var(--border, rgba(128,128,128,0.2));
    border-radius: var(--radius, 8px);
    padding: 5px 6px;
    cursor: pointer;
    transition: border-color 0.15s, background 0.15s;
  }}
  .chip:hover, .chip.active {{
    border-color: var(--primary, #3b82f6);
    background: var(--accent-surface, rgba(59,130,246,0.12));
  }}
  .chip svg {{ width: 19px; height: 19px; flex-shrink: 0; }}
  .chip-meta {{ min-width: 0; display: flex; flex-direction: column; }}
  .chip-title {{
    font-size: 10.7px;
    font-weight: 600;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }}
  .chip-sub {{
    font-size: 10px;
    color: var(--muted-foreground, #999);
    font-family: var(--font-mono, ui-monospace, monospace);
  }}
</style>
</head>
<body>
<div class="wrap">
  <div class="toolbar">
    <div class="tabs" role="tablist">
      <button class="tab active" data-mode="full_sheet" role="tab">Handteig ({n_opt})</button>
      <button class="tab" data-mode="squircle_sheet" role="tab">Abger. Rechteck ({n_sq})</button>
      <button class="tab" data-mode="ellipse_sheet" role="tab">Ellipse ({n_ell})</button>
      <button class="tab" data-mode="naive_sheet" role="tab">Naiv-Raster ({n_naive})</button>
      <button class="tab" data-mode="compact_10" role="tab">10er-Set (10)</button>
    </div>
    <button class="btn" id="wasteToggle" type="button">
      <span class="dot-ind"></span>Restteig
    </button>
  </div>

  <div class="anim-bar">
    <button class="btn" id="btnAutoPlay" type="button">▶ Auto-Research</button>
    <button class="btn" id="btnStampPlay" type="button">▶ Ausstech-Sequenz</button>
    <input class="scrubber" id="scrubber" type="range" min="0" max="1000" value="1000" aria-label="Animationszeitlinie" />
    <div class="anim-status" id="animStatus"><strong>Handteig</strong> · {n_opt} Kekse ({rho_end} % Rest)</div>
  </div>

  <div class="kpis" id="kpis"></div>

  <div class="stage" id="stage">
    <svg id="canvas" xmlns="http://www.w3.org/2000/svg"></svg>
    <div class="tooltip" id="tooltip"></div>
  </div>

  <div class="analytics">
    <div class="panel">
      <div class="panel-title">
        <span>Auto-Research Konvergenz (ρ)</span>
        <code>{rho_start} % → {rho_end} %</code>
      </div>
      <svg class="conv-svg" id="convSvg" viewBox="0 0 340 118" xmlns="http://www.w3.org/2000/svg"></svg>
    </div>
    <div class="panel">
      <div class="panel-title">
        <span>Restteig-Vergleich (A<sub>Teig</sub> = 363 cm²)</span>
        <code>n<sub>i</sub> ≥ 2</code>
      </div>
      <div id="bars"></div>
    </div>
  </div>

  <div class="legend" id="legend"></div>
</div>

<script>
const DATA = {data_json};

const ORDER = [
  "Lebkuchenmann", "Sternschnuppe", "Tannenbaum", "Schwein", "Glocke",
  "Stern", "Hahn", "Zuckerstange", "Engel", "Schaf"
];

const PALETTE = {{
  Lebkuchenmann: "#f59e0b",
  Sternschnuppe: "#fde047",
  Tannenbaum:    "#34d399",
  Schwein:       "#fb7185",
  Glocke:        "#38bdf8",
  Stern:         "#c084fc",
  Hahn:          "#fb923c",
  Zuckerstange:  "#f472b6",
  Engel:         "#60a5fa",
  Schaf:         "#a3e635"
}};

function getSolution(mode) {{
  if (mode === "full_sheet") return DATA.full_sheet;
  if (mode === "squircle_sheet") return DATA.ablation_sheet.squircle;
  if (mode === "ellipse_sheet") return DATA.ablation_sheet.ellipse;
  if (mode === "naive_sheet") return DATA.naive_sheet;
  return DATA.compact_10;
}}

let activeMode = "full_sheet";
let highlightWaste = false;
let hoveredShape = null;

// animKind: "none" | "autoresearch" | "stamp"
let animKind = "none";
let animPlaying = false;
let animT = 1.0;
let rafId = null;
let lastTs = null;

function fmt(n, d = 1) {{
  return n.toFixed(d).replace(".", ",");
}}

function transformVerts(verts, tx, ty, th) {{
  const c = Math.cos(th), s = Math.sin(th);
  return verts.map(([x, y]) => [x * c - y * s + tx, x * s + y * c + ty]);
}}

function ptsStr(pts) {{
  return pts.map(([x, y]) => `${{x.toFixed(3)}},${{y.toFixed(3)}}`).join(" ");
}}

function doughRadius(prof, phi, a, b) {{
  let rBase;
  if (prof.fixed_aspect) {{
    rBase = a;
  }} else {{
    const cp = Math.pow(Math.abs(Math.cos(phi)) / a, prof.p);
    const sp = Math.pow(Math.abs(Math.sin(phi)) / b, prof.p);
    rBase = Math.pow(cp + sp, -1.0 / prof.p);
  }}
  let delta = 0.0;
  for (const [k, ak, bk] of prof.harmonics) {{
    delta += ak * Math.cos(k * phi) + bk * Math.sin(k * phi);
  }}
  return rBase * (1.0 + delta);
}}

function buildDoughContour(profKey, a, b, inset = 0.0, n = 180) {{
  const prof = DATA.profiles[profKey];
  const pts = [];
  const eps = 1e-3;
  for (let i = 0; i < n; i++) {{
    const phi = (2.0 * Math.PI * i) / n;
    const r0 = doughRadius(prof, phi, a, b);
    let r = r0;
    if (inset > 0) {{
      const dr = (doughRadius(prof, phi + eps, a, b) - doughRadius(prof, phi - eps, a, b)) / (2.0 * eps);
      const cosPsi = Math.max(0.35, r0 / Math.hypot(r0, dr));
      r = Math.max(0.1, r0 - inset / cosPsi);
    }}
    pts.push([r * Math.cos(phi), r * Math.sin(phi)]);
  }}
  return pts;
}}

function lerp(u, v, t) {{ return u + (v - u) * t; }}

function lerpAngle(a0, a1, t) {{
  let diff = ((a1 - a0 + Math.PI) % (2 * Math.PI) + 2 * Math.PI) % (2 * Math.PI) - Math.PI;
  return a0 + diff * t;
}}

function easeInOut(t) {{
  return t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2;
}}

// Smoothly match cookies of the same shape between two Auto-Research frames (nearest-neighbor per shape)
function matchFrames(f0, f1) {{
  const used1 = new Set();
  const pairs = [];
  // Greedy nearest-neighbor match for identical shapes
  for (let i = 0; i < f0.placements.length; i++) {{
    const p0 = f0.placements[i];
    let bestJ = -1, bestD = 1e9;
    for (let j = 0; j < f1.placements.length; j++) {{
      if (used1.has(j) || f1.placements[j][0] !== p0[0]) continue;
      const d = Math.hypot(f1.placements[j][1] - p0[1], f1.placements[j][2] - p0[2]);
      if (d < bestD) {{ bestD = d; bestJ = j; }}
    }}
    if (bestJ >= 0) {{
      used1.add(bestJ);
      pairs.push({{ kind: "move", p0, p1: f1.placements[bestJ] }});
    }} else {{
      pairs.push({{ kind: "out", p0 }});
    }}
  }}
  for (let j = 0; j < f1.placements.length; j++) {{
    if (!used1.has(j)) {{
      pairs.push({{ kind: "in", p1: f1.placements[j] }});
    }}
  }}
  return pairs;
}}

const FRAME_MATCHES = [];
for (let i = 0; i < DATA.anim_frames.length - 1; i++) {{
  FRAME_MATCHES.push(matchFrames(DATA.anim_frames[i], DATA.anim_frames[i + 1]));
}}

function getAutoResearchState(t) {{
  const frames = DATA.anim_frames;
  const segs = frames.length - 1;
  if (segs <= 0) return {{ ...frames[0], progressExp: frames[0].exp_id, renderPieces: frames[0].placements.map(p => ({{ pl: p, alpha: 1, scale: 1 }})) }};

  const scaled = Math.max(0, Math.min(segs, t * segs));
  const i0 = Math.min(segs - 1, Math.floor(scaled));
  const i1 = i0 + 1;
  const rawU = scaled - i0;
  // Hold briefly on each milestone (0..0.15 hold, 0.15..0.85 smooth morph, 0.85..1.0 hold)
  const u = rawU < 0.12 ? 0.0 : (rawU > 0.88 ? 1.0 : easeInOut((rawU - 0.12) / 0.76));
  const f0 = frames[i0], f1 = frames[i1];
  const pairs = FRAME_MATCHES[i0];

  const renderPieces = [];
  for (const pr of pairs) {{
    if (pr.kind === "move") {{
      renderPieces.push({{
        pl: [pr.p0[0], lerp(pr.p0[1], pr.p1[1], u), lerp(pr.p0[2], pr.p1[2], u), lerpAngle(pr.p0[3], pr.p1[3], u)],
        alpha: 1.0,
        scale: 1.0
      }});
    }} else if (pr.kind === "out" && u < 0.98) {{
      renderPieces.push({{ pl: pr.p0, alpha: 1.0 - u, scale: 1.0 - 0.18 * u }});
    }} else if (pr.kind === "in" && u > 0.02) {{
      renderPieces.push({{ pl: pr.p1, alpha: u, scale: 0.82 + 0.18 * u }});
    }}
  }}

  const activeF = u < 0.5 ? f0 : f1;
  const figArea = lerp(f0.figures_area, f1.figures_area, u);
  const doughArea = lerp(f0.dough_area, f1.dough_area, u);
  const wastePct = (1.0 - figArea / doughArea) * 100.0;

  return {{
    profile: f1.profile,
    a: lerp(f0.a, f1.a, u),
    b: lerp(f0.b, f1.b, u),
    width_cm: lerp(f0.width_cm, f1.width_cm, u),
    height_cm: lerp(f0.height_cm, f1.height_cm, u),
    dough_area: doughArea,
    figures_area: figArea,
    waste_area: doughArea - figArea,
    waste_pct: wastePct,
    efficiency_pct: 100.0 - wastePct,
    min_dist_cm: lerp(f0.min_dist_cm, f1.min_dist_cm, u),
    min_edge_cm: lerp(f0.min_edge_cm, f1.min_edge_cm, u),
    n_pieces: Math.round(lerp(f0.n_pieces, f1.n_pieces, u)),
    placements: activeF.placements,
    renderPieces,
    exp_id: activeF.exp_id,
    title: activeF.title,
    progressExp: lerp(f0.exp_id, f1.exp_id, u),
  }};
}}

function renderKPIs(sol, visibleCount = null) {{
  const wasteClass = sol.waste_pct <= 31.5 ? "good" : (sol.waste_pct <= 45 ? "warn" : "bad");
  const nShown = visibleCount !== null ? visibleCount : (sol.n_pieces || sol.placements.length);
  const wCm = sol.width_cm || (sol.a * 2);
  const hCm = sol.height_cm || (sol.b * 2);
  const dmm = sol.min_dist_cm * 10;
  const contactLabel = dmm <= 0.25 ? "Kante-an-Kante" : `${{fmt(dmm, 1)}} mm`;
  document.getElementById("kpis").innerHTML = `
    <div class="kpi">
      <div class="kpi-label">Restteig ρ</div>
      <div class="kpi-val ${{wasteClass}}">${{fmt(sol.waste_pct, 2)}} %</div>
      <div class="kpi-sub">${{fmt(sol.waste_area, 1)}} cm² Verschnitt</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Ausnutzung η</div>
      <div class="kpi-val">${{fmt(sol.efficiency_pct, 2)}} %</div>
      <div class="kpi-sub">${{fmt(sol.figures_area, 1)}} cm² · ${{nShown}} Kekse</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Teigblatt (B × H)</div>
      <div class="kpi-val">${{fmt(wCm, 1)}} × ${{fmt(hCm, 1)}}</div>
      <div class="kpi-sub">cm · A<sub>Teig</sub> = ${{fmt(sol.dough_area, 1)}} cm²</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Abstand d<sub>min</sub></div>
      <div class="kpi-val">${{contactLabel}}</div>
      <div class="kpi-sub">min ${{fmt(dmm, 2)}} mm · 0 Überlappung</div>
    </div>
  `;
}}

function renderConvergenceChart(activeExpId = null) {{
  const log = DATA.research_log;
  const svg = document.getElementById("convSvg");
  const W = 340, H = 118;
  const padL = 34, padR = 14, padT = 10, padB = 22;
  const pw = W - padL - padR, ph = H - padT - padB;
  const minY = 22, maxY = 62;
  const maxX = Math.max(1, log.length - 1);

  const sx = i => padL + (i / maxX) * pw;
  const sy = y => padT + (1.0 - (y - minY) / (maxY - minY)) * ph;

  let bestSoFar = 100;
  const bestPts = log.map((e, i) => {{
    if (e.status === "keep") bestSoFar = Math.min(bestSoFar, e.waste_pct);
    return [sx(i), sy(bestSoFar)];
  }});

  const bestLine = bestPts.map(([x, y]) => `${{x.toFixed(1)}},${{y.toFixed(1)}}`).join(" ");
  const areaLine = `${{sx(0).toFixed(1)}},${{(padT + ph).toFixed(1)}} ` + bestLine + ` ${{sx(maxX).toFixed(1)}},${{(padT + ph).toFixed(1)}}`;

  const gridHtml = [25, 30, 40, 50, 60].map(v => {{
    const y = sy(v);
    const isTarget = v === 30;
    return `
      <line x1="${{padL}}" y1="${{y.toFixed(1)}}" x2="${{W - padR}}" y2="${{y.toFixed(1)}}" stroke="${{isTarget ? "var(--success, #22c55e)" : "var(--border, rgba(128,128,128,0.22))"}}" stroke-opacity="${{isTarget ? "0.55" : "1"}}" stroke-width="${{isTarget ? "1.0" : "0.8"}}" stroke-dasharray="${{isTarget ? "4 3" : "2 2"}}"/>
      <text x="${{padL - 5}}" y="${{(y + 3).toFixed(1)}}" text-anchor="end" fill="${{isTarget ? "var(--success, #22c55e)" : "var(--muted-foreground, #999)"}}" font-size="8.5" font-weight="${{isTarget ? "700" : "400"}}" font-family="var(--font-mono, monospace)">${{v}}%</text>
    `;
  }}).join("");

  const xLabels = log.map(e => `
    <text x="${{sx(e.id).toFixed(1)}}" y="${{H - 5}}" text-anchor="middle" fill="var(--muted-foreground, #999)" font-size="9" font-family="var(--font-mono, monospace)">E${{e.id}}</text>
  `).join("");

  const dots = log.map((e, i) => {{
    const cx = sx(i), cy = sy(Math.min(maxY, e.waste_pct));
    const isKeep = e.status === "keep";
    const isAct = activeExpId !== null && Math.round(activeExpId) === e.id;
    const r = isAct ? 4.8 : (isKeep ? 3.3 : 2.3);
    const fill = isAct ? "var(--primary, #3b82f6)" : (isKeep ? "var(--success, #22c55e)" : "var(--card, #18181b)");
    const stroke = isAct ? "#fff" : (isKeep ? "var(--success, #22c55e)" : "var(--muted-foreground, #777)");
    return `<circle cx="${{cx.toFixed(1)}}" cy="${{cy.toFixed(1)}}" r="${{r}}" fill="${{fill}}" stroke="${{stroke}}" stroke-width="1.3"><title>Exp ${{e.id}} (${{e.status}}): ${{e.title}} — ${{e.n_pieces}} Kekse, ρ = ${{fmt(e.waste_pct, 2)}} %</title></circle>`;
  }}).join("");

  let playhead = "";
  if (activeExpId !== null) {{
    const px = sx(Math.max(0, Math.min(maxX, activeExpId)));
    playhead = `<line x1="${{px.toFixed(1)}}" y1="${{padT}}" x2="${{px.toFixed(1)}}" y2="${{padT + ph}}" stroke="var(--primary, #3b82f6)" stroke-width="1.2" stroke-dasharray="2 2"/>`;
  }}

  svg.innerHTML = `
    <defs>
      <linearGradient id="convFill" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="var(--success, #22c55e)" stop-opacity="0.24"/>
        <stop offset="100%" stop-color="var(--success, #22c55e)" stop-opacity="0.01"/>
      </linearGradient>
    </defs>
    ${{gridHtml}}
    <polygon points="${{areaLine}}" fill="url(#convFill)"/>
    <polyline points="${{bestLine}}" fill="none" stroke="var(--success, #22c55e)" stroke-width="1.8" stroke-linejoin="round"/>
    ${{playhead}}
    ${{dots}}
    ${{xLabels}}
  `;
}}

function renderBars() {{
  const rows = [
    ["naive_sheet",    `Naiv-Raster (${{DATA.naive_sheet.n_pieces}})`],
    ["squircle_sheet", `Abger. Rechteck (${{DATA.ablation_sheet.squircle.n_pieces}})`],
    ["ellipse_sheet",  `Reine Ellipse (${{DATA.ablation_sheet.ellipse.n_pieces}})`],
    ["full_sheet",     `Handteig Opt. (${{DATA.full_sheet.n_pieces}})`]
  ];
  document.getElementById("bars").innerHTML = rows.map(([key, label]) => {{
    const s = getSolution(key);
    return `
      <div class="bar-row ${{key === activeMode ? "is-active" : ""}}">
        <div class="bar-name">${{label}}</div>
        <div class="bar-track" title="Genutzt ${{fmt(s.efficiency_pct,1)}} % · Restteig ${{fmt(s.waste_pct,1)}} %">
          <div class="bar-used" style="width:${{s.efficiency_pct.toFixed(2)}}%"></div>
          <div class="bar-waste" style="width:${{s.waste_pct.toFixed(2)}}%"></div>
        </div>
        <div class="bar-pct">${{fmt(s.waste_pct, 1)}} %</div>
      </div>
    `;
  }}).join("");
}}

function renderSVG(sol, stampProgress = null, customPieces = null) {{
  const svg = document.getElementById("canvas");
  const outerPts = buildDoughContour(sol.profile, sol.a, sol.b, 0.0, 180);
  const innerPts = buildDoughContour(sol.profile, sol.a, sol.b, DATA.margin_cm, 180);

  let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
  for (const [x, y] of outerPts) {{
    if (x < minX) minX = x; if (x > maxX) maxX = x;
    if (y < minY) minY = y; if (y > maxY) maxY = y;
  }}
  const doughW = maxX - minX;
  const doughH = maxY - minY;
  const halfW = Math.max(doughW * 0.58, 8.0);
  const halfH = Math.max(doughH * 0.61, 7.0);
  const cxView = (minX + maxX) * 0.5;
  const cyView = (minY + maxY) * 0.5;

  svg.setAttribute("viewBox", `${{(cxView - halfW).toFixed(2)}} ${{(cyView - halfH).toFixed(2)}} ${{(2 * halfW).toFixed(2)}} ${{(2 * halfH).toFixed(2)}}`);

  // Subtle flour speckles
  let speckles = "";
  const prof = DATA.profiles[sol.profile];
  for (let i = 0; i < 48; i++) {{
    const ang = i * 2.39996;
    const rMax = doughRadius(prof, ang, sol.a, sol.b);
    const rad = Math.sqrt((i + 0.5) / 48) * 0.91 * rMax;
    const sx = Math.cos(ang) * rad;
    const sy = Math.sin(ang) * rad;
    const sr = 0.055 + (i % 3) * 0.035;
    speckles += `<circle cx="${{sx.toFixed(2)}}" cy="${{sy.toFixed(2)}}" r="${{sr}}" fill="#fff" opacity="0.15"/>`;
  }}

  const list = customPieces || sol.placements.map(pl => ({{ pl, alpha: 1.0, scale: 1.0 }}));
  const totalP = list.length;
  const shownFloat = stampProgress !== null ? stampProgress * totalP : totalP;
  const shownCount = Math.min(totalP, Math.ceil(shownFloat));

  const fontSize = Math.max(0.56, Math.min(0.84, halfW * 0.056));

  const piecesHtml = list.map((item, idx) => {{
    if (stampProgress !== null && idx >= shownCount) return "";
    const [name, tx, ty, th] = item.pl;
    const shapeNum = ORDER.indexOf(name) + 1;
    const pts = transformVerts(DATA.shapes[name].verts, tx, ty, th);
    const col = PALETTE[name];
    const deg = ((th * 180 / Math.PI) % 360 + 360) % 360;
    const dimCls = hoveredShape && hoveredShape !== name ? " dimmed" : (hoveredShape === name ? " highlighted" : "");

    let alpha = item.alpha;
    let sc = item.scale;
    if (stampProgress !== null && idx === shownCount - 1) {{
      const frac = Math.min(1, Math.max(0, shownFloat - idx));
      sc = 1.0 + 0.20 * (1.0 - frac);
      alpha = Math.min(1, frac * 1.9);
    }}
    const tf = sc !== 1.0
      ? ` transform="translate(${{tx.toFixed(2)}} ${{ty.toFixed(2)}}) scale(${{sc.toFixed(3)}}) translate(${{(-tx).toFixed(2)}} ${{(-ty).toFixed(2)}})"`
      : "";
    const opAttr = alpha < 0.999 ? ` opacity="${{alpha.toFixed(2)}}"` : "";

    return `
      <g class="piece-group${{dimCls}}"${{tf}}${{opAttr}} data-name="${{name}}" data-tx="${{tx.toFixed(2)}}" data-ty="${{ty.toFixed(2)}}" data-deg="${{deg.toFixed(1)}}">
        <polygon class="piece-fill" points="${{ptsStr(pts)}}" fill="${{col}}" fill-opacity="${{highlightWaste ? 0.34 : 0.87}}" stroke="#3d2210" stroke-width="0.09" stroke-linejoin="round"/>
        <polygon class="piece-rim" points="${{ptsStr(pts)}}" fill="none" stroke="#ffffff" stroke-opacity="0.72" stroke-width="0.05" stroke-linejoin="round"/>
        <circle cx="${{tx.toFixed(2)}}" cy="${{ty.toFixed(2)}}" r="${{(fontSize * 0.78).toFixed(2)}}" fill="rgba(24,14,8,0.74)"/>
        <text x="${{tx.toFixed(2)}}" y="${{(ty + fontSize * 0.34).toFixed(2)}}" text-anchor="middle" fill="#fff" font-size="${{fontSize.toFixed(2)}}" font-weight="700" font-family="var(--font-mono, monospace)">${{shapeNum}}</text>
      </g>
    `;
  }}).join("");

  const maskPolys = list.slice(0, shownCount).map(item => {{
    const [name, tx, ty, th] = item.pl;
    const pts = transformVerts(DATA.shapes[name].verts, tx, ty, th);
    return `<polygon points="${{ptsStr(pts)}}" fill="black"/>`;
  }}).join("");

  const labelFs = Math.max(0.58, Math.min(0.86, halfW * 0.052));
  const yTop = minY - halfH * 0.09;
  const xRight = maxX + halfW * 0.075;
  const tick = halfW * 0.024;

  svg.innerHTML = `
    <defs>
      <radialGradient id="doughGrad" cx="44%" cy="38%" r="68%">
        <stop offset="0%" stop-color="#aa7244"/>
        <stop offset="68%" stop-color="#8c5830"/>
        <stop offset="100%" stop-color="#6d4020"/>
      </radialGradient>
      <pattern id="wasteHatch" width="0.72" height="0.72" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
        <line x1="0" y1="0" x2="0" y2="0.72" stroke="#ef4444" stroke-width="0.22" stroke-opacity="0.80"/>
      </pattern>
      <mask id="wasteMask">
        <rect x="${{(cxView - halfW - 2).toFixed(1)}}" y="${{(cyView - halfH - 2).toFixed(1)}}" width="${{(2 * halfW + 4).toFixed(1)}}" height="${{(2 * halfH + 4).toFixed(1)}}" fill="white"/>
        ${{maskPolys}}
      </mask>
      <filter id="doughShadow" x="-12%" y="-12%" width="124%" height="124%">
        <feDropShadow dx="0" dy="0.24" stdDeviation="0.40" flood-color="#000" flood-opacity="0.35"/>
      </filter>
    </defs>

    <polygon points="${{ptsStr(outerPts)}}" fill="url(#doughGrad)" stroke="#4a2a12" stroke-width="0.14" stroke-linejoin="round" filter="url(#doughShadow)"/>
    ${{speckles}}
    <polygon points="${{ptsStr(innerPts)}}" fill="none" stroke="rgba(255,245,230,0.24)" stroke-width="0.05" stroke-dasharray="0.30 0.30"/>

    ${{highlightWaste ? `<polygon points="${{ptsStr(outerPts)}}" fill="url(#wasteHatch)" mask="url(#wasteMask)"/>` : ""}}

    ${{piecesHtml}}

    <g stroke="var(--muted-foreground, #9a9a9a)" stroke-width="0.06" fill="var(--muted-foreground, #9a9a9a)">
      <line x1="${{minX.toFixed(2)}}" y1="${{yTop.toFixed(2)}}" x2="${{maxX.toFixed(2)}}" y2="${{yTop.toFixed(2)}}"/>
      <line x1="${{minX.toFixed(2)}}" y1="${{(yTop - tick).toFixed(2)}}" x2="${{minX.toFixed(2)}}" y2="${{(yTop + tick).toFixed(2)}}"/>
      <line x1="${{maxX.toFixed(2)}}" y1="${{(yTop - tick).toFixed(2)}}" x2="${{maxX.toFixed(2)}}" y2="${{(yTop + tick).toFixed(2)}}"/>
      <text x="${{((minX + maxX) * 0.5).toFixed(2)}}" y="${{(yTop - tick * 0.7).toFixed(2)}}" text-anchor="middle" stroke="none" font-size="${{labelFs.toFixed(2)}}" font-family="var(--font-mono, monospace)">B = ${{fmt(doughW, 1)}} cm</text>

      <line x1="${{xRight.toFixed(2)}}" y1="${{minY.toFixed(2)}}" x2="${{xRight.toFixed(2)}}" y2="${{maxY.toFixed(2)}}"/>
      <line x1="${{(xRight - tick).toFixed(2)}}" y1="${{minY.toFixed(2)}}" x2="${{(xRight + tick).toFixed(2)}}" y2="${{minY.toFixed(2)}}"/>
      <line x1="${{(xRight - tick).toFixed(2)}}" y1="${{maxY.toFixed(2)}}" x2="${{(xRight + tick).toFixed(2)}}" y2="${{maxY.toFixed(2)}}"/>
      <text x="${{(xRight + tick * 0.9).toFixed(2)}}" y="${{((minY + maxY) * 0.5).toFixed(2)}}" text-anchor="middle" stroke="none" font-size="${{labelFs.toFixed(2)}}" font-family="var(--font-mono, monospace)" transform="rotate(90 ${{(xRight + tick * 0.9).toFixed(2)}} ${{((minY + maxY) * 0.5).toFixed(2)}})">H = ${{fmt(doughH, 1)}} cm</text>
    </g>
  `;

  const tooltip = document.getElementById("tooltip");
  const stage = document.getElementById("stage");
  svg.querySelectorAll(".piece-group").forEach(g => {{
    g.addEventListener("mouseenter", () => {{
      const name = g.dataset.name;
      const num = ORDER.indexOf(name) + 1;
      const sh = DATA.shapes[name];
      tooltip.innerHTML = `<strong>#${{num}} ${{name}}</strong><span>A = ${{fmt(sh.area, 2)}} cm² · (${{g.dataset.tx}}, ${{g.dataset.ty}}) cm · θ = ${{g.dataset.deg}}°</span>`;
      tooltip.classList.add("show");
    }});
    g.addEventListener("mousemove", e => {{
      const rect = stage.getBoundingClientRect();
      let left = e.clientX - rect.left + 10;
      let top = e.clientY - rect.top - 44;
      if (left + 215 > rect.width) left = e.clientX - rect.left - 220;
      if (top < 6) top = e.clientY - rect.top + 12;
      tooltip.style.left = left + "px";
      tooltip.style.top = top + "px";
    }});
    g.addEventListener("mouseleave", () => tooltip.classList.remove("show"));
  }});
}}

function renderLegend(sol) {{
  const counts = {{}};
  ORDER.forEach(n => counts[n] = 0);
  sol.placements.forEach(([n]) => counts[n]++);

  const el = document.getElementById("legend");
  el.innerHTML = ORDER.map((name, idx) => {{
    const sh = DATA.shapes[name];
    const r = sh.radius * 1.15;
    const col = PALETTE[name];
    const activeCls = hoveredShape === name ? " active" : "";
    return `
      <div class="chip${{activeCls}}" data-shape="${{name}}">
        <svg viewBox="${{-r}} ${{-r}} ${{2 * r}} ${{2 * r}}">
          <polygon points="${{ptsStr(sh.verts)}}" fill="${{col}}" fill-opacity="0.88" stroke="rgba(0,0,0,0.45)" stroke-width="${{(r * 0.08).toFixed(2)}}"/>
        </svg>
        <div class="chip-meta">
          <div class="chip-title">${{idx + 1}}. ${{name}}</div>
          <div class="chip-sub">${{counts[name]}}× · ${{fmt(sh.area, 1)}} cm²</div>
        </div>
      </div>
    `;
  }}).join("");

  el.querySelectorAll(".chip").forEach(ch => {{
    ch.addEventListener("mouseenter", () => {{
      hoveredShape = ch.dataset.shape;
      renderCurrent();
      ch.classList.add("active");
    }});
    ch.addEventListener("mouseleave", () => {{
      hoveredShape = null;
      renderCurrent();
      ch.classList.remove("active");
    }});
  }});
}}

function renderCurrent() {{
  const statusEl = document.getElementById("animStatus");
  const scrub = document.getElementById("scrubber");
  scrub.value = Math.round(animT * 1000);

  if (animKind === "autoresearch") {{
    const st = getAutoResearchState(animT);
    renderKPIs(st);
    renderSVG(st, null, st.renderPieces);
    renderConvergenceChart(st.progressExp);
    renderBars();
    renderLegend(st);
    statusEl.innerHTML = `<strong>Exp ${{String(st.exp_id).padStart(2, "0")}}</strong> · ${{st.n_pieces}} Kekse (${{fmt(st.waste_pct, 1)}} %)`;
  }} else if (animKind === "stamp") {{
    const sol = getSolution(activeMode);
    const shown = Math.max(1, Math.min(sol.placements.length, Math.ceil(animT * sol.placements.length)));
    renderKPIs(sol, shown);
    renderSVG(sol, Math.max(0.015, animT), null);
    renderConvergenceChart(null);
    renderBars();
    renderLegend(sol);
    const curName = sol.placements[shown - 1][0];
    statusEl.innerHTML = `<strong>Ausstich ${{shown}}/${{sol.placements.length}}</strong> · ${{curName}}`;
  }} else {{
    const sol = getSolution(activeMode);
    renderKPIs(sol);
    renderSVG(sol, null, null);
    renderConvergenceChart(activeMode === "full_sheet" ? DATA.anim_frames[DATA.anim_frames.length - 1].exp_id : null);
    renderBars();
    renderLegend(sol);
    const profLabel = sol.profile === "organic" ? "Handteig" : (sol.profile === "squircle" ? "Abger. Rechteck" : "Ellipse");
    statusEl.innerHTML = `<strong>${{profLabel}}</strong> · ${{sol.n_pieces}} Kekse (${{fmt(sol.waste_pct, 1)}} %)`;
  }}
}}

function stopAnim() {{
  animPlaying = false;
  if (rafId) cancelAnimationFrame(rafId);
  rafId = null;
  lastTs = null;
  updateAnimButtons();
}}

function updateAnimButtons() {{
  const bA = document.getElementById("btnAutoPlay");
  const bS = document.getElementById("btnStampPlay");
  bA.classList.toggle("active-run", animKind === "autoresearch");
  bS.classList.toggle("active-run", animKind === "stamp");
  bA.textContent = (animKind === "autoresearch" && animPlaying) ? "⏸ Auto-Research" : "▶ Auto-Research";
  bS.textContent = (animKind === "stamp" && animPlaying) ? "⏸ Ausstechen" : "▶ Ausstech-Sequenz";
}}

function tick(ts) {{
  if (!animPlaying) return;
  if (lastTs === null) lastTs = ts;
  const dt = (ts - lastTs) / 1000.0;
  lastTs = ts;
  const duration = animKind === "autoresearch" ? 9.0 : 8.5;
  animT += dt / duration;
  if (animT >= 1.0) {{
    animT = 1.0;
    renderCurrent();
    stopAnim();
    return;
  }}
  renderCurrent();
  rafId = requestAnimationFrame(tick);
}}

document.getElementById("btnAutoPlay").addEventListener("click", () => {{
  if (animKind === "autoresearch" && animPlaying) {{
    stopAnim();
    return;
  }}
  activeMode = "full_sheet";
  document.querySelectorAll(".tab").forEach(b => b.classList.toggle("active", b.dataset.mode === activeMode));
  animKind = "autoresearch";
  if (animT >= 0.999) animT = 0.0;
  animPlaying = true;
  lastTs = null;
  updateAnimButtons();
  rafId = requestAnimationFrame(tick);
}});

document.getElementById("btnStampPlay").addEventListener("click", () => {{
  if (animKind === "stamp" && animPlaying) {{
    stopAnim();
    return;
  }}
  animKind = "stamp";
  if (animT >= 0.999) animT = 0.0;
  animPlaying = true;
  lastTs = null;
  updateAnimButtons();
  rafId = requestAnimationFrame(tick);
}});

document.getElementById("scrubber").addEventListener("input", e => {{
  stopAnim();
  if (animKind === "none") animKind = "autoresearch";
  animT = Number(e.target.value) / 1000.0;
  updateAnimButtons();
  renderCurrent();
}});

document.querySelectorAll(".tab").forEach(btn => {{
  btn.addEventListener("click", () => {{
    stopAnim();
    animKind = "none";
    animT = 1.0;
    document.querySelectorAll(".tab").forEach(b => b.classList.remove("active"));
    btn.classList.add("active");
    activeMode = btn.dataset.mode;
    hoveredShape = null;
    updateAnimButtons();
    renderCurrent();
  }});
}});

document.getElementById("wasteToggle").addEventListener("click", e => {{
  highlightWaste = !highlightWaste;
  e.currentTarget.classList.toggle("active-warn", highlightWaste);
  renderCurrent();
}});

renderCurrent();
</script>
</body>
</html>
"""

    out_path.write_text(html, encoding="utf-8")
    print(f"Built {out_path} ({len(html)} bytes)")
    return out_path


if __name__ == "__main__":
    build_visualization()
