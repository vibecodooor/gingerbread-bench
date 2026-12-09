"""Static site generator for the Gingerbread Bench Arena (`docs/index.html`).

Reads every verified submission in `submissions/*/*/submission.json`, runs exact
geometry verification (and exact-Q SAT by default), and generates a single
self-contained, GitHub-Pages-ready, live-streamable Arena site in `docs/index.html`.

Usage:
  python3 src/gingerbread_bench/build_site.py
  python3 src/gingerbread_bench/build_site.py --check
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from gingerbread_bench.dough import ORGANIC_DOUGH
from gingerbread_bench.shapes import NAMES, SHAPES
from gingerbread_bench.verify_submission import (
    FIXED_RADIUS_CM,
    N_BOUNDARY,
    verify_all_submissions,
)

# Warm flat editorial palette (bakery + subtle winter evergreen accents)
SHAPE_COLORS: dict[str, str] = {
    "Lebkuchenmann": "#C97738",
    "Sternschnuppe": "#FCE28B",
    "Tannenbaum": "#3B8C5E",
    "Schwein": "#F7B2C0",
    "Glocke": "#F4C05A",
    "Stern": "#FFF6E5",
    "Hahn": "#FBE7C6",
    "Zuckerstange": "#FFFBF5",
    "Engel": "#A8D8EA",
    "Schaf": "#FFFDF8",
}

# Bespoke cute royal-icing artwork in each cutter's exact local (x, -y) frame.
# Rendered inside an exact polygon clipPath so frosting never crosses the verified cutting edge.
COOKIE_ART_SVG: dict[str, str] = {
    "Lebkuchenmann": (
        '<path d="M-0.72,-1.18 Q-0.38,-1.02 -0.02,-1.20" fill="none" stroke="#FFFDF8" stroke-width="0.16" stroke-linecap="round"/>'
        '<path d="M-0.88,1.08 Q-0.52,0.92 -0.18,1.10" fill="none" stroke="#FFFDF8" stroke-width="0.16" stroke-linecap="round"/>'
        '<path d="M1.12,-0.98 Q1.28,-0.65 1.10,-0.32" fill="none" stroke="#FFFDF8" stroke-width="0.16" stroke-linecap="round"/>'
        '<path d="M1.08,0.38 Q1.26,0.72 1.05,1.02" fill="none" stroke="#FFFDF8" stroke-width="0.16" stroke-linecap="round"/>'
        '<circle cx="-1.46" cy="0.02" r="0.11" fill="#2A160C"/>'
        '<circle cx="-1.50" cy="-0.02" r="0.035" fill="#FFF"/>'
        '<circle cx="-1.46" cy="0.42" r="0.11" fill="#2A160C"/>'
        '<circle cx="-1.50" cy="0.38" r="0.035" fill="#FFF"/>'
        '<circle cx="-1.24" cy="-0.14" r="0.12" fill="#F28B9A" opacity="0.82"/>'
        '<circle cx="-1.24" cy="0.58" r="0.12" fill="#F28B9A" opacity="0.82"/>'
        '<path d="M-1.15,0.06 Q-0.98,0.22 -1.15,0.38" fill="none" stroke="#FFFDF8" stroke-width="0.10" stroke-linecap="round"/>'
        '<circle cx="-0.22" cy="0.06" r="0.20" fill="#E0424F" stroke="#FFFDF8" stroke-width="0.07"/>'
        '<circle cx="0.36" cy="0.02" r="0.20" fill="#3B8C5E" stroke="#FFFDF8" stroke-width="0.07"/>'
    ),
    "Sternschnuppe": (
        '<path d="M-2.25,-0.52 Q-1.05,-0.32 0.15,-0.02" fill="none" stroke="#FFFDF6" stroke-width="0.16" stroke-linecap="round"/>'
        '<path d="M-1.95,-0.92 Q-0.85,-0.55 0.10,-0.25" fill="none" stroke="#FFFDF6" stroke-width="0.12" stroke-linecap="round"/>'
        '<path d="M-1.75,-0.15 Q-0.85,-0.05 -0.05,0.20" fill="none" stroke="#FFFDF6" stroke-width="0.11" stroke-linecap="round"/>'
        '<circle cx="-1.25" cy="-0.62" r="0.09" fill="#E0424F"/>'
        '<circle cx="-0.65" cy="-0.15" r="0.09" fill="#3B8C5E"/>'
        '<circle cx="-1.55" cy="-0.25" r="0.08" fill="#FFD166"/>'
        '<circle cx="0.72" cy="0.14" r="0.11" fill="#2A160C"/>'
        '<circle cx="0.69" cy="0.10" r="0.035" fill="#FFF"/>'
        '<circle cx="1.18" cy="0.14" r="0.11" fill="#2A160C"/>'
        '<circle cx="1.15" cy="0.10" r="0.035" fill="#FFF"/>'
        '<circle cx="0.55" cy="0.32" r="0.12" fill="#F28B9A" opacity="0.85"/>'
        '<circle cx="1.35" cy="0.32" r="0.12" fill="#F28B9A" opacity="0.85"/>'
        '<path d="M0.82,0.34 Q0.95,0.48 1.08,0.34" fill="none" stroke="#2A160C" stroke-width="0.08" stroke-linecap="round"/>'
    ),
    "Tannenbaum": (
        '<rect x="1.20" y="-0.9" width="1.1" height="1.8" fill="#BD6D32"/>'
        '<path d="M-1.10,-0.56 Q-0.82,0.0 -1.10,0.56" fill="none" stroke="#FFFDF8" stroke-width="0.15" stroke-linecap="round"/>'
        '<path d="M-0.20,-0.96 Q0.14,0.0 -0.20,0.96" fill="none" stroke="#FFFDF8" stroke-width="0.15" stroke-linecap="round"/>'
        '<path d="M0.70,-1.14 Q1.00,0.0 0.70,1.14" fill="none" stroke="#FFFDF8" stroke-width="0.15" stroke-linecap="round"/>'
        '<circle cx="-1.68" cy="0.0" r="0.21" fill="#FFD166" stroke="#FFFDF8" stroke-width="0.06"/>'
        '<circle cx="-0.62" cy="-0.30" r="0.16" fill="#E0424F"/>'
        '<circle cx="-0.58" cy="0.36" r="0.16" fill="#FFD166"/>'
        '<circle cx="0.28" cy="-0.54" r="0.16" fill="#FF99B6"/>'
        '<circle cx="0.30" cy="0.04" r="0.17" fill="#E0424F"/>'
        '<circle cx="0.28" cy="0.58" r="0.16" fill="#FFD166"/>'
    ),
    "Schwein": (
        '<ellipse cx="1.56" cy="-0.06" rx="0.38" ry="0.28" fill="#E57A93" stroke="#FFFDF8" stroke-width="0.06"/>'
        '<circle cx="1.48" cy="-0.07" r="0.065" fill="#5A1E2E"/>'
        '<circle cx="1.67" cy="-0.05" r="0.065" fill="#5A1E2E"/>'
        '<circle cx="0.96" cy="-0.38" r="0.12" fill="#2A160C"/>'
        '<circle cx="0.92" cy="-0.42" r="0.04" fill="#FFF"/>'
        '<circle cx="0.98" cy="-0.04" r="0.16" fill="#ED6A87" opacity="0.65"/>'
        '<path d="M1.12,0.20 Q1.30,0.34 1.44,0.22" fill="none" stroke="#5A1E2E" stroke-width="0.07" stroke-linecap="round"/>'
        '<circle cx="-0.32" cy="-0.08" r="0.16" fill="#FFFDF8" opacity="0.92"/>'
        '<circle cx="-0.10" cy="-0.08" r="0.16" fill="#FFFDF8" opacity="0.92"/>'
        '<path d="M-0.46,-0.02 L-0.21,0.28 L0.04,-0.02 Z" fill="#FFFDF8" opacity="0.92"/>'
        '<path d="M-1.52,-0.32 Q-1.82,-0.55 -1.62,-0.12" fill="none" stroke="#FFFDF8" stroke-width="0.10" stroke-linecap="round"/>'
    ),
    "Glocke": (
        '<path d="M-1.35,0.62 Q-0.95,0.92 -0.58,0.72 Q-0.18,1.02 0.22,0.78 Q0.62,1.04 1.08,0.82" fill="none" stroke="#FFFDF8" stroke-width="0.16" stroke-linecap="round"/>'
        '<path d="M-0.30,-0.88 Q0.22,-0.66 -0.22,-0.44 Z" fill="#E0424F" stroke="#FFFDF8" stroke-width="0.06"/>'
        '<path d="M0.74,-0.82 Q0.22,-0.66 0.66,-0.38 Z" fill="#E0424F" stroke="#FFFDF8" stroke-width="0.06"/>'
        '<circle cx="0.22" cy="-0.64" r="0.16" fill="#C9303E" stroke="#FFFDF8" stroke-width="0.06"/>'
        '<path d="M-0.55,-0.25 Q-0.68,0.18 -0.95,0.45" fill="none" stroke="#FFFDF8" stroke-width="0.13" stroke-linecap="round" opacity="0.82"/>'
        '<circle cx="0.15" cy="0.18" r="0.12" fill="#FFFDF8"/>'
        '<circle cx="-0.22" cy="1.18" r="0.18" fill="#E59A24" stroke="#FFFDF8" stroke-width="0.06"/>'
    ),
    "Stern": (
        '<circle cx="0.0" cy="0.0" r="0.72" fill="#FCE7A2" opacity="0.72"/>'
        '<circle cx="-0.38" cy="-1.05" r="0.12" fill="#E0424F"/>'
        '<circle cx="0.88" cy="-0.68" r="0.12" fill="#3B8C5E"/>'
        '<circle cx="1.05" cy="0.45" r="0.12" fill="#E0424F"/>'
        '<circle cx="0.28" cy="1.10" r="0.12" fill="#3B8C5E"/>'
        '<circle cx="-0.85" cy="0.78" r="0.12" fill="#FFD166"/>'
        '<circle cx="-1.10" cy="-0.22" r="0.12" fill="#FF99B6"/>'
        '<circle cx="-0.28" cy="-0.10" r="0.11" fill="#2A160C"/>'
        '<circle cx="-0.31" cy="-0.14" r="0.035" fill="#FFF"/>'
        '<circle cx="0.28" cy="-0.10" r="0.11" fill="#2A160C"/>'
        '<circle cx="0.25" cy="-0.14" r="0.035" fill="#FFF"/>'
        '<circle cx="-0.48" cy="0.10" r="0.12" fill="#F28B9A" opacity="0.85"/>'
        '<circle cx="0.48" cy="0.10" r="0.12" fill="#F28B9A" opacity="0.85"/>'
        '<path d="M-0.14,0.14 Q0.0,0.28 0.14,0.14" fill="none" stroke="#2A160C" stroke-width="0.08" stroke-linecap="round"/>'
    ),
    "Hahn": (
        '<circle cx="-1.00" cy="1.15" r="0.26" fill="#E0424F"/>'
        '<circle cx="-0.84" cy="1.50" r="0.24" fill="#E0424F"/>'
        '<path d="M-0.25,-0.55 Q0.55,-0.75 1.15,-0.10 Q0.65,0.45 -0.15,0.28 Z" fill="#F4B956" stroke="#FFFDF8" stroke-width="0.08"/>'
        '<path d="M0.35,-0.25 Q0.85,-0.32 1.25,0.25" fill="none" stroke="#FFFDF8" stroke-width="0.13" stroke-linecap="round"/>'
        '<path d="M0.85,-0.65 Q1.45,-0.35 1.68,0.35" fill="none" stroke="#E0424F" stroke-width="0.18" stroke-linecap="round"/>'
        '<circle cx="-0.54" cy="1.24" r="0.12" fill="#2A160C"/>'
        '<circle cx="-0.58" cy="1.20" r="0.04" fill="#FFF"/>'
        '<circle cx="-0.38" cy="1.42" r="0.11" fill="#F28B9A" opacity="0.82"/>'
    ),
    "Zuckerstange": (
        '<g stroke="#E03A48" stroke-width="0.34" stroke-linecap="round">'
        '<line x1="-1.1" y1="-1.55" x2="0.1" y2="-1.95"/>'
        '<line x1="-1.0" y1="-0.85" x2="0.4" y2="-1.35"/>'
        '<line x1="0.15" y1="-1.55" x2="1.25" y2="-0.85"/>'
        '<line x1="-0.95" y1="-0.10" x2="0.35" y2="-0.58"/>'
        '<line x1="-0.72" y1="0.62" x2="0.65" y2="0.12"/>'
        '<line x1="-0.32" y1="1.32" x2="1.05" y2="0.82"/>'
        '<line x1="0.15" y1="1.95" x2="1.35" y2="1.48"/>'
        '</g>'
    ),
    "Engel": (
        '<ellipse cx="-1.02" cy="0.56" rx="0.70" ry="0.44" transform="rotate(22 -1.02 0.56)" fill="#FFFDF8" stroke="#D8E9F0" stroke-width="0.06"/>'
        '<ellipse cx="1.05" cy="0.54" rx="0.70" ry="0.44" transform="rotate(-22 1.05 0.54)" fill="#FFFDF8" stroke="#D8E9F0" stroke-width="0.06"/>'
        '<circle cx="0.08" cy="1.52" r="0.56" fill="#E6AE75"/>'
        '<path d="M-0.36,1.96 Q0.08,2.18 0.52,1.96" fill="none" stroke="#FFD166" stroke-width="0.14" stroke-linecap="round"/>'
        '<path d="M-0.16,1.52 Q-0.08,1.42 0.0,1.52" fill="none" stroke="#2A160C" stroke-width="0.08" stroke-linecap="round"/>'
        '<path d="M0.16,1.52 Q0.24,1.42 0.32,1.52" fill="none" stroke="#2A160C" stroke-width="0.08" stroke-linecap="round"/>'
        '<circle cx="-0.24" cy="1.64" r="0.10" fill="#F28B9A" opacity="0.85"/>'
        '<circle cx="0.40" cy="1.64" r="0.10" fill="#F28B9A" opacity="0.85"/>'
        '<path d="M-1.22,-1.24 Q-0.60,-1.00 0.0,-1.24 Q0.60,-1.00 1.22,-1.24" fill="none" stroke="#FFFDF8" stroke-width="0.15" stroke-linecap="round"/>'
        '<circle cx="-0.44" cy="-0.44" r="0.12" fill="#FFD166"/>'
        '<circle cx="0.44" cy="-0.44" r="0.12" fill="#FFD166"/>'
        '<circle cx="0.0" cy="-0.82" r="0.13" fill="#FFFDF8"/>'
    ),
    "Schaf": (
        '<rect x="-2.4" y="-1.6" width="1.42" height="3.2" fill="#C97E41"/>'
        '<rect x="1.25" y="-1.6" width="1.25" height="3.2" fill="#C97E41"/>'
        '<g fill="#FFFDF8" stroke="#E5DAC9" stroke-width="0.06">'
        '<circle cx="0.22" cy="0.04" r="0.96"/>'
        '<circle cx="-0.45" cy="-0.46" r="0.40"/>'
        '<circle cx="0.25" cy="-0.70" r="0.42"/>'
        '<circle cx="0.86" cy="-0.44" r="0.40"/>'
        '<circle cx="0.96" cy="0.18" r="0.40"/>'
        '<circle cx="0.56" cy="0.70" r="0.42"/>'
        '<circle cx="-0.15" cy="0.70" r="0.42"/>'
        '<circle cx="-0.60" cy="0.22" r="0.38"/>'
        '</g>'
        '<path d="M-0.18,-0.22 Q0.08,-0.44 0.34,-0.18 Q0.58,-0.40 0.72,-0.10" fill="none" stroke="#DED2BF" stroke-width="0.08" stroke-linecap="round"/>'
        '<path d="M-0.25,0.28 Q0.10,0.08 0.42,0.34" fill="none" stroke="#DED2BF" stroke-width="0.08" stroke-linecap="round"/>'
        '<circle cx="-1.52" cy="-0.18" r="0.11" fill="#2A160C"/>'
        '<circle cx="-1.56" cy="-0.22" r="0.035" fill="#FFF"/>'
        '<circle cx="-1.52" cy="0.22" r="0.11" fill="#2A160C"/>'
        '<circle cx="-1.56" cy="0.18" r="0.035" fill="#FFF"/>'
        '<circle cx="-1.32" cy="-0.36" r="0.11" fill="#F28B9A" opacity="0.85"/>'
        '<circle cx="-1.32" cy="0.40" r="0.11" fill="#F28B9A" opacity="0.85"/>'
        '<path d="M-1.76,-0.04 Q-1.88,0.02 -1.76,0.08" fill="none" stroke="#2A160C" stroke-width="0.07" stroke-linecap="round"/>'
    ),
}

SHAPE_LABELS_EN: dict[str, str] = {
    "Lebkuchenmann": "Gingerbread Man",
    "Sternschnuppe": "Shooting Star",
    "Tannenbaum": "Pine Tree",
    "Schwein": "Lucky Pig",
    "Glocke": "Bell",
    "Stern": "Star",
    "Hahn": "Rooster",
    "Zuckerstange": "Candy Cane",
    "Engel": "Angel",
    "Schaf": "Sheep",
}

MILESTONE_HISTORY: list[dict[str, Any]] = [
    {"label": "Naive Grid", "tag": "0 deg, 3 mm", "waste": 58.4903, "util": 41.5097, "n": 21, "slug": "naive-human-grid"},
    {"label": "v2 Bridge", "tag": "1.5 mm gap", "waste": 39.11, "util": 60.89, "n": 28, "slug": None},
    {"label": "Neon v2.0", "tag": "FFT + Jigsaw", "waste": 29.5198, "util": 70.4802, "n": 35, "slug": "gemini-4-neon"},
    {"label": "Carbon v2.0", "tag": "C++ Pockets", "waste": 24.2743, "util": 75.7257, "n": 37, "slug": "gemini-4-carbon"},
    {"label": "Astra v2.0", "tag": "Swap + Polish", "waste": 22.6540, "util": 77.3460, "n": 37, "slug": "codex-gpt-6-2-astra"},
    {"label": "Fable v2.0", "tag": "SDF + L-BFGS", "waste": 22.4715, "util": 77.5285, "n": 37, "slug": "claude-fable-5-2"},
]


def build_payload(run_sat: bool = True) -> dict[str, Any]:
    verified = verify_all_submissions(run_sat=run_sat)
    failed = [r for r in verified if not r.ok]
    if failed:
        msgs = [f"{r.path}: {'; '.join(r.errors)}" for r in failed]
        raise RuntimeError("Submission verification failed:\n" + "\n".join(msgs))

    bnd = ORGANIC_DOUGH.boundary_points(FIXED_RADIUS_CM, FIXED_RADIUS_CM, n=N_BOUNDARY)
    w_cm, h_cm = ORGANIC_DOUGH.bounding_extents(FIXED_RADIUS_CM, FIXED_RADIUS_CM)
    dough_area = float(ORGANIC_DOUGH.exact_area(FIXED_RADIUS_CM, FIXED_RADIUS_CM))

    shapes_payload: dict[str, Any] = {}
    for nm in NAMES:
        sh = SHAPES[nm]
        shapes_payload[nm] = {
            "name": nm,
            "en": SHAPE_LABELS_EN[nm],
            "color": SHAPE_COLORS[nm],
            "art": COOKIE_ART_SVG[nm],
            "area": round(float(sh["area"]), 5),
            "verts": [[round(float(x), 4), round(float(y), 4)] for x, y in sh["verts"]],
        }

    entries = []
    for idx, r in enumerate(verified, start=1):
        d = r.to_public_dict()
        if any(not isinstance(d["model"][key], str) for key in ("name", "slug", "provider", "category")):
            raise ValueError(f"{r.path}: model name, slug, provider and category must be strings")
        d["metrics"] = {k: round(v, 10) if isinstance(v, float) else v for k, v in d["metrics"].items()}
        d["rank"] = idx
        d["placements"] = [
            [nm, round(float(x), 5), round(float(y), 5), round(float(th), 6)]
            for nm, x, y, th in r.placements
        ]
        entries.append(d)

    # Keep milestone history synchronized if a newer submission beats Fable R3
    history = list(MILESTONE_HISTORY)
    best = entries[0]
    if best["metrics"]["waste_pct"] < history[-1]["waste"] - 1e-4:
        history.append(
            {
                "label": best["model"]["name"],
                "tag": "New SOTA",
                "slug": best["model"]["slug"],
                "waste": round(best["metrics"]["waste_pct"], 4),
                "util": round(best["metrics"]["utilization_pct"], 4),
                "n": best["metrics"]["n_pieces"],
            }
        )

    return {
        "benchmark": "Gingerbread Bench Arena",
        "version": "2.0",
        "dough": {
            "radius_cm": FIXED_RADIUS_CM,
            "width_cm": round(w_cm, 2),
            "height_cm": round(h_cm, 2),
            "area_cm2": round(dough_area, 4),
            "boundary": [[round(float(x), 3), round(float(y), 3)] for x, y in bnd],
        },
        "shape_order": NAMES,
        "shapes": shapes_payload,
        "submissions": entries,
        "history": history,
    }


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
<title>Gingerbread Bench — Non-Convex 2D Nesting AI Arena</title>
<meta name="description" content="Pack 10 calibrated non-convex cookie cutters into one empirical dough sheet. Rigid SE(2) only, 2-6 quotas, deterministic exact-Q verification. Submit any model via GitHub PR." />
<link rel="canonical" href="https://gingerbreadbench.com/" />
<link rel="icon" type="image/svg+xml" href="favicon.svg" />
<link rel="apple-touch-icon" sizes="180x180" href="apple-touch-icon.png" />
<link rel="manifest" href="manifest.webmanifest" />
<meta name="apple-mobile-web-app-capable" content="yes" />
<meta name="apple-mobile-web-app-status-bar-style" content="default" />
<meta name="theme-color" content="#1B4332" />
<meta property="og:type" content="website" />
<meta property="og:site_name" content="Gingerbread Bench" />
<meta property="og:url" content="https://gingerbreadbench.com/" />
<meta property="og:title" content="Gingerbread Bench — Non-Convex 2D Nesting AI Arena" />
<meta property="og:description" content="10 non-convex cookie cutters, 1 empirical dough sheet, and exact-rational verification on every model PR. Top verified score: 77.53% utilization (37 cookies)." />
<meta property="og:image" content="https://gingerbreadbench.com/og-preview.png" />
<meta property="og:image:secure_url" content="https://gingerbreadbench.com/og-preview.png" />
<meta property="og:image:type" content="image/png" />
<meta property="og:image:width" content="1200" />
<meta property="og:image:height" content="630" />
<meta property="og:image:alt" content="Gingerbread Bench #1 verified 37-cookie packing at 77.53% dough utilization" />
<meta name="twitter:card" content="summary_large_image" />
<meta name="twitter:title" content="Gingerbread Bench — Non-Convex 2D Nesting AI Arena" />
<meta name="twitter:description" content="10 non-convex cookie cutters, 1 empirical dough sheet, and exact-rational verification on every model PR. Top verified score: 77.53% utilization (37 cookies)." />
<meta name="twitter:image" content="https://gingerbreadbench.com/og-preview.png" />
<meta name="twitter:image:alt" content="Gingerbread Bench #1 verified 37-cookie packing at 77.53% dough utilization" />
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@500;700&family=Plus+Jakarta+Sans:wght@500;600;700;800&display=swap" rel="stylesheet" />
<style>
  :root {
    --ink: #23150E;
    --ink-muted: #5C473B;
    --cream: #FAF6F0;
    --blush: #F8D5C4;
    --pine: #1B4332;
    --pine-light: #2D6A4F;
    --mint: #D8EFE0;
    --butter: #FFD166;
    --butter-soft: #FFF4CC;
    --berry: #C93B4B;
    --dough: #C9854B;
    --dough-rim: #A4622B;
    --border: 2px solid #23150E;
    --shadow-sm: 3px 3px 0 #23150E;
    --shadow-md: 6px 6px 0 #23150E;
    --radius-sm: 12px;
    --radius-md: 20px;
    --radius-pill: 999px;
    --font-sans: "Plus Jakarta Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    --font-mono: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
  }

  * { box-sizing: border-box; }
  html { scroll-behavior: smooth; overflow-x: clip; max-width: 100%; }
  body {
    margin: 0;
    background: var(--cream);
    color: var(--ink);
    font-family: var(--font-sans);
    line-height: 1.45;
    -webkit-font-smoothing: antialiased;
    overflow-x: clip;
    max-width: 100%;
  }
  a { color: inherit; text-decoration: none; -webkit-tap-highlight-color: transparent; }
  button { font: inherit; color: inherit; cursor: pointer; touch-action: manipulation; -webkit-tap-highlight-color: transparent; }
  section[id], #insp-card { scroll-margin-top: 76px; }

  .container {
    width: 100%;
    max-width: 1200px;
    margin: 0 auto;
    padding-left: max(24px, env(safe-area-inset-left));
    padding-right: max(24px, env(safe-area-inset-right));
  }

  /* Announcement strip */
  .ticker {
    background: var(--pine);
    color: var(--cream);
    border-bottom: var(--border);
    font-size: 13px;
    font-weight: 700;
    letter-spacing: 0.02em;
    padding: 10px 16px;
    text-align: center;
  }
  .ticker-inner {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: center;
    gap: 10px 18px;
  }
  .live-dot {
    display: inline-block;
    width: 9px;
    height: 9px;
    border-radius: 50%;
    background: var(--butter);
    vertical-align: middle;
    margin-right: 6px;
    box-shadow: 0 0 0 0 rgba(255, 209, 102, 0.7);
    animation: livePulse 2.2s ease-out infinite;
  }
  @keyframes livePulse {
    0% { box-shadow: 0 0 0 0 rgba(255, 209, 102, 0.72); }
    70% { box-shadow: 0 0 0 7px rgba(255, 209, 102, 0); }
    100% { box-shadow: 0 0 0 0 rgba(255, 209, 102, 0); }
  }
  .ticker code {
    font-family: var(--font-mono);
    background: rgba(255, 255, 255, 0.14);
    padding: 2px 7px;
    border-radius: 6px;
    font-size: 12px;
  }

  /* Sticky nav */
  .nav-wrap {
    position: sticky;
    top: 0;
    z-index: 40;
    background: var(--cream);
    border-bottom: var(--border);
  }
  .nav {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
    min-height: 68px;
  }
  .brand {
    display: inline-flex;
    align-items: center;
    gap: 10px;
    font-weight: 800;
    font-size: 18px;
    letter-spacing: -0.02em;
    white-space: nowrap;
  }
  .brand-mark {
    width: 34px;
    height: 34px;
    border-radius: 10px;
    background: var(--pine);
    color: var(--butter);
    border: var(--border);
    display: grid;
    place-items: center;
    font-family: var(--font-mono);
    font-size: 14px;
    font-weight: 700;
  }
  .nav-links {
    display: flex;
    align-items: center;
    gap: 22px;
    font-size: 14px;
    font-weight: 700;
  }
  .nav-links a { white-space: nowrap; }
  .nav-links a:hover { color: var(--pine-light); }
  .nav-actions {
    display: flex;
    align-items: center;
    gap: 10px;
  }

  /* Buttons & Pills */
  .btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    border: var(--border);
    border-radius: var(--radius-pill);
    padding: 11px 20px;
    font-size: 14px;
    font-weight: 800;
    line-height: 1;
    transition: transform 0.12s ease, box-shadow 0.12s ease, background 0.12s ease;
    box-shadow: var(--shadow-sm);
    white-space: nowrap;
  }
  .btn:hover { transform: translate(-1px, -1px); box-shadow: 4px 4px 0 #23150E; }
  .btn:active { transform: translate(2px, 2px); box-shadow: 1px 1px 0 #23150E; }
  .btn-butter { background: var(--butter); color: var(--ink); }
  .btn-pine { background: var(--pine); color: var(--cream); }
  .btn-cream { background: var(--cream); color: var(--ink); }
  .btn-sm { padding: 8px 14px; font-size: 13px; }
  .btn-ghost {
    background: transparent;
    box-shadow: none;
  }
  .btn-ghost:hover { background: var(--butter-soft); box-shadow: none; transform: none; }

  /* Clean editorial kickers (no decorative pill clutter) */
  .kicker {
    display: inline-block;
    font-family: var(--font-mono);
    font-size: 11.5px;
    font-weight: 700;
    letter-spacing: 0.09em;
    text-transform: uppercase;
    color: var(--pine);
  }
  .band-pine .kicker { color: var(--butter); }
  .status-text {
    font-family: var(--font-mono);
    font-size: 11.5px;
    font-weight: 700;
    color: var(--pine);
    white-space: nowrap;
  }
  .util-readout {
    font-family: var(--font-mono);
    font-size: 13px;
    font-weight: 700;
    color: var(--pine);
    white-space: nowrap;
    flex-shrink: 0;
  }

  /* Band 1: Hero */
  .band {
    border-bottom: var(--border);
    padding: 64px 0;
    overflow-x: clip;
  }
  .band-hero { background: var(--blush); padding: 52px 0 60px; }
  .band-cream { background: var(--cream); }
  .band-mint { background: var(--mint); }
  .band-pine { background: var(--pine); color: var(--cream); }
  .band-butter { background: var(--butter-soft); }

  .hero-grid {
    display: grid;
    grid-template-columns: minmax(0, 1.05fr) minmax(0, 0.95fr);
    gap: 40px;
    align-items: center;
  }
  .hero-title {
    margin: 16px 0 14px;
    font-size: clamp(38px, 5.2vw, 64px);
    line-height: 0.98;
    letter-spacing: -0.04em;
    font-weight: 800;
  }
  .hero-lead {
    margin: 0 0 24px;
    font-size: 17px;
    max-width: 52ch;
    color: var(--ink);
    font-weight: 500;
  }
  .hero-kpis {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 10px;
    margin-bottom: 26px;
  }
  .kpi {
    background: var(--cream);
    border: var(--border);
    border-radius: var(--radius-sm);
    padding: 12px 12px 10px;
    box-shadow: var(--shadow-sm);
  }
  .kpi-val {
    font-family: var(--font-mono);
    font-size: 21px;
    font-weight: 700;
    line-height: 1.1;
  }
  .kpi-lbl {
    margin-top: 4px;
    font-size: 11px;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: var(--ink-muted);
  }
  .hero-ctas {
    display: flex;
    flex-wrap: wrap;
    gap: 12px;
  }

  .hero-card {
    background: var(--cream);
    border: var(--border);
    border-radius: var(--radius-md);
    box-shadow: var(--shadow-md);
    padding: 18px;
  }
  .hero-card-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    margin-bottom: 10px;
    flex-wrap: wrap;
  }
  .hero-card-title {
    font-size: 14px;
    font-weight: 800;
  }
  .hero-card-sub {
    font-family: var(--font-mono);
    font-size: 12px;
    color: var(--ink-muted);
  }
  .svg-stage {
    width: 100%;
    height: auto;
    aspect-ratio: 1.12 / 1;
    display: block;
    border-radius: 14px;
    background: #F4EBDD;
    border: 1.5px solid #23150E;
  }

  /* Section Headings */
  .section-head {
    display: flex;
    align-items: flex-end;
    justify-content: space-between;
    gap: 20px;
    flex-wrap: wrap;
    margin-bottom: 24px;
  }
  .section-title {
    margin: 8px 0 0;
    font-size: clamp(28px, 3.6vw, 42px);
    line-height: 1.04;
    letter-spacing: -0.03em;
    font-weight: 800;
  }
  .section-sub {
    margin: 8px 0 0;
    max-width: 56ch;
    font-size: 15px;
    color: var(--ink-muted);
  }
  .band-pine .section-sub { color: #CBE4D5; }

  /* Filter Row */
  .filter-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    flex-wrap: wrap;
    margin-bottom: 18px;
  }
  .filter-group {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
  }
  .filter-chip {
    border: var(--border);
    border-radius: var(--radius-pill);
    background: var(--cream);
    padding: 7px 14px;
    font-size: 13px;
    font-weight: 800;
    transition: background 0.12s ease;
  }
  .filter-chip.active {
    background: var(--ink);
    color: var(--cream);
  }

  /* Arena Split: Leaderboard + Live Dough Inspector */
  .arena-grid {
    display: grid;
    grid-template-columns: minmax(0, 1.24fr) minmax(0, 0.76fr);
    gap: 22px;
    align-items: start;
  }

  .card {
    background: var(--cream);
    border: var(--border);
    border-radius: var(--radius-md);
    box-shadow: var(--shadow-md);
    overflow: hidden;
  }

  /* Leaderboard Table */
  .lb-table-wrap { overflow-x: auto; }
  table.lb {
    width: 100%;
    border-collapse: collapse;
    font-size: 13.5px;
  }
  table.lb th {
    text-align: left;
    font-size: 11px;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: var(--ink-muted);
    background: #F2EAE0;
    padding: 12px 10px;
    border-bottom: var(--border);
    white-space: nowrap;
  }
  table.lb td {
    padding: 13px 10px;
    border-bottom: 1.5px solid #E3D7C9;
    vertical-align: middle;
  }
  table.lb td.nowrap { white-space: nowrap; }
  table.lb tr:last-child td { border-bottom: none; }
  table.lb tbody tr {
    cursor: pointer;
    transition: background 0.1s ease;
  }
  table.lb tbody tr:hover { background: #F5ECE1; }
  table.lb tbody tr.selected { background: var(--butter-soft); }

  .rank-badge {
    display: inline-grid;
    place-items: center;
    width: 28px;
    height: 28px;
    border-radius: 8px;
    border: 1.5px solid var(--ink);
    font-family: var(--font-mono);
    font-weight: 700;
    font-size: 12.5px;
    background: var(--cream);
  }
  .rank-1 { background: var(--butter); }
  .rank-2 { background: var(--mint); }
  .rank-3 { background: var(--blush); }

  .model-name { background: transparent; border: 0; padding: 0; text-align: left; font-weight: 800; font-size: 13.5px; white-space: nowrap; }
  .model-meta {
    margin-top: 3px;
    font-size: 11.5px;
    color: var(--ink-muted);
    display: flex;
    align-items: center;
    gap: 6px;
    flex-wrap: nowrap;
    white-space: nowrap;
  }
  .cat-tag {
    font-family: var(--font-mono);
    font-size: 10.5px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: var(--ink-muted);
    white-space: nowrap;
  }
  .cat-open { color: var(--pine-light); }
  .cat-frontier { color: var(--ink-muted); }
  .cat-baseline { color: #8A7668; }
  .seed-scratch { color: var(--pine); font-weight: 700; }
  .seed-warm { color: #9A5B2C; font-weight: 700; }

  .mono { font-family: var(--font-mono); font-variant-numeric: tabular-nums; }
  .util-cell { min-width: 112px; }
  .util-num { font-family: var(--font-mono); font-weight: 700; font-size: 13.5px; }
  .util-bar {
    margin-top: 5px;
    height: 8px;
    border-radius: var(--radius-pill);
    background: #E8DDD0;
    border: 1.5px solid var(--ink);
    overflow: hidden;
  }
  .util-bar-fill {
    height: 100%;
    background: var(--pine-light);
    border-right: 1.5px solid var(--ink);
    transition: width 1.05s cubic-bezier(0.22, 1, 0.36, 1);
  }
  .util-waste-sm {
    display: none;
    margin-top: 3px;
    font-family: var(--font-mono);
    font-size: 11px;
    color: var(--ink-muted);
  }
  .sat-pill {
    font-family: var(--font-mono);
    font-size: 11.5px;
    font-weight: 700;
    color: var(--pine);
    white-space: nowrap;
  }

  .lb-footer-note {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    flex-wrap: wrap;
    padding: 12px 14px;
    background: #F6EFE6;
    border-top: 1.5px solid #E3D7C9;
    font-size: 12.5px;
    color: var(--ink-muted);
  }
  .lb-footer-note strong { color: var(--ink); }

  /* Piece & chart animations (avoid "cookie" in CSS selectors/IDs so consent blockers never hide SVG art) */
  .piece-stamp.stamping {
    transform-box: fill-box;
    transform-origin: center;
    animation: pieceStampIn 360ms cubic-bezier(0.34, 1.56, 0.64, 1) both;
  }
  @keyframes pieceStampIn {
    0%   { opacity: 0; transform: scale(1.28) rotate(-5deg); }
    58%  { opacity: 1; transform: scale(0.92) rotate(1.5deg); }
    100% { opacity: 1; transform: scale(1) rotate(0deg); }
  }
  .piece-g {
    transition: filter 0.16s ease, opacity 0.16s ease;
  }
  .piece-g:hover,
  .piece-g.pinned {
    filter: drop-shadow(0 0.25px 0.42px rgba(35, 21, 14, 0.55));
  }
  .flour-puff {
    transform-box: fill-box;
    transform-origin: center;
    opacity: 0;
    animation: flourPuff 520ms ease-out both;
    pointer-events: none;
  }
  @keyframes flourPuff {
    0%   { opacity: 0; transform: scale(0.35); }
    18%  { opacity: 0.9; transform: scale(0.7); }
    100% { opacity: 0; transform: scale(1.75); }
  }
  .sparkle-dot {
    transform-box: fill-box;
    transform-origin: center;
    opacity: 0;
    animation: sparklePop 560ms ease-out both;
    pointer-events: none;
  }
  @keyframes sparklePop {
    0%   { opacity: 0; transform: scale(0.2); }
    35%  { opacity: 1; transform: scale(1.25); }
    100% { opacity: 0; transform: scale(0.4) translateY(-0.45px); }
  }
  .count-chip {
    transition: transform 0.18s cubic-bezier(0.34, 1.56, 0.64, 1), background 0.18s ease;
  }
  .count-chip.chip-pop {
    background: var(--butter-soft);
    transform: scale(1.07);
  }
  .chart-head-row {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 12px;
    flex-wrap: wrap;
    margin-bottom: 12px;
  }
  .chart-head-row .chart-sub { margin-bottom: 0; }
  .frontier-dot {
    transform-box: fill-box;
    transform-origin: center;
    transition: transform 0.32s cubic-bezier(0.34, 1.56, 0.64, 1), opacity 0.24s ease;
  }
  .frontier-dot.clickable { cursor: pointer; }
  .frontier-dot.clickable:hover { transform: scale(1.28); }
  .bar-anim {
    transition: width 0.85s cubic-bezier(0.22, 1, 0.36, 1), height 0.78s cubic-bezier(0.22, 1, 0.36, 1), y 0.78s cubic-bezier(0.22, 1, 0.36, 1);
  }
  .util-bar-fill {
    transition: width 0.65s cubic-bezier(0.22, 1, 0.36, 1);
  }
  @media (prefers-reduced-motion: reduce) {
    .live-dot, .piece-stamp.stamping, .flour-puff, .sparkle-dot { animation: none !important; }
    .bar-anim, .util-bar-fill, .count-chip, .frontier-dot { transition: none !important; }
  }

  /* Inspector Card */
  .inspector-body { padding: 18px; }
  .inspector-head {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 12px;
    margin-bottom: 12px;
  }
  .inspector-title { margin: 0; font-size: 20px; font-weight: 800; letter-spacing: -0.02em; }
  .inspector-controls {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin: 12px 0;
  }
  .toggle-btn {
    border: 1.5px solid var(--ink);
    border-radius: var(--radius-pill);
    background: var(--cream);
    padding: 6px 12px;
    font-size: 12px;
    font-weight: 800;
  }
  .toggle-btn.active {
    background: var(--pine);
    color: var(--cream);
  }
  .hover-readout {
    min-height: 36px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    padding: 8px 12px;
    background: #F2EAE0;
    border: 1.5px solid var(--ink);
    border-radius: 10px;
    font-size: 12px;
    font-family: var(--font-mono);
    margin-bottom: 12px;
  }
  .counts-grid {
    display: grid;
    grid-template-columns: repeat(5, minmax(0, 1fr));
    gap: 6px;
    margin-top: 10px;
  }
  .count-chip {
    border: 1.5px solid var(--ink);
    border-radius: 10px;
    padding: 6px 7px;
    background: #FFFDF9;
    font-size: 11px;
  }
  .count-chip-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 4px;
    font-weight: 800;
  }
  .swatch {
    width: 10px;
    height: 10px;
    border-radius: 3px;
    border: 1.5px solid var(--ink);
    flex-shrink: 0;
  }
  .count-chip-name {
    margin-top: 3px;
    font-size: 10px;
    color: var(--ink-muted);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  /* Charts Grid */
  .charts-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 24px;
  }
  .chart-card {
    background: var(--cream);
    border: var(--border);
    border-radius: var(--radius-md);
    box-shadow: var(--shadow-md);
    padding: 20px;
    min-width: 0;
    max-width: 100%;
    overflow: hidden;
  }
  .chart-card.full { grid-column: 1 / -1; }
  .chart-title { margin: 0 0 4px; font-size: 18px; font-weight: 800; }
  .chart-sub { margin: 0 0 16px; font-size: 13px; color: var(--ink-muted); }
  .chart-scroll { width: 100%; overflow-x: auto; -webkit-overflow-scrolling: touch; }
  .chart-swipe-hint {
    display: none;
    margin: -8px 0 10px;
    font-family: var(--font-mono);
    font-size: 11px;
    font-weight: 700;
    color: var(--pine);
  }
  .chart-svg { width: 100%; height: auto; display: block; }

  /* Rules + Utility Grid (Pine Band) */
  .rules-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 16px;
    margin-bottom: 44px;
  }
  .flat-card {
    background: var(--cream);
    color: var(--ink);
    border: var(--border);
    border-radius: var(--radius-md);
    padding: 20px;
    box-shadow: var(--shadow-sm);
    min-width: 0;
    max-width: 100%;
  }
  .flat-card code {
    font-family: var(--font-mono);
    font-size: 0.9em;
    overflow-wrap: anywhere;
    word-break: break-word;
  }
  .rule-num {
    display: inline-grid;
    place-items: center;
    width: 32px;
    height: 32px;
    border-radius: 10px;
    background: var(--butter);
    border: 1.5px solid var(--ink);
    font-family: var(--font-mono);
    font-weight: 700;
    font-size: 13px;
    margin-bottom: 12px;
  }
  .flat-card h3 { margin: 0 0 6px; font-size: 17px; font-weight: 800; letter-spacing: -0.01em; }
  .flat-card p { margin: 0; font-size: 14px; color: var(--ink-muted); }

  .utility-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 16px;
    margin-bottom: 40px;
  }
  .eval-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 16px;
  }
  .utility-card {
    background: #23533F;
    color: var(--cream);
    border: 2px solid #0E261C;
    border-radius: var(--radius-md);
    padding: 20px;
    box-shadow: 4px 4px 0 #0E261C;
  }
  .utility-tag {
    display: block;
    font-family: var(--font-mono);
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.08em;
    color: var(--butter);
    margin-bottom: 8px;
  }
  .utility-card h3 { margin: 0 0 8px; font-size: 16px; font-weight: 800; }
  .utility-card p { margin: 0; font-size: 13.5px; color: #D7EDE0; }

  /* Submit PR Band */
  .steps-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 16px;
    margin-bottom: 22px;
  }
  .agent-prompt-card {
    margin-top: 18px;
    background: var(--cream);
    border: var(--border);
    border-radius: var(--radius-md);
    box-shadow: var(--shadow-md);
    padding: 20px;
  }
  .agent-prompt-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 14px;
    flex-wrap: wrap;
    margin-bottom: 12px;
  }
  .agent-prompt-head h3 { margin: 0; font-size: 17px; font-weight: 800; }
  .agent-prompt-head p { margin: 3px 0 0; font-size: 13px; color: var(--ink-muted); }
  .agent-prompt-pre {
    margin: 0;
    padding: 16px;
    border-radius: var(--radius-sm);
    background: #F4EDE4;
    border: 1.5px solid #D3C5B6;
    font-family: var(--font-mono);
    font-size: 12.2px;
    line-height: 1.55;
    white-space: pre-wrap;
    word-break: break-word;
    color: var(--ink);
  }
  .code-box {
    background: var(--ink);
    color: var(--cream);
    border: var(--border);
    border-radius: var(--radius-md);
    padding: 18px 20px;
    box-shadow: var(--shadow-md);
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
    flex-wrap: wrap;
    max-width: 100%;
    overflow: hidden;
  }
  .code-box pre {
    margin: 0;
    font-family: var(--font-mono);
    font-size: 13px;
    max-width: 100%;
    min-width: 0;
    overflow-x: auto;
    line-height: 1.55;
  }

  /* Footer */
  footer {
    background: var(--ink);
    color: var(--cream);
    padding: 36px 0;
    font-size: 13.5px;
  }
  .footer-inner {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 18px;
    flex-wrap: wrap;
  }
  .footer-links {
    display: flex;
    flex-wrap: wrap;
    gap: 18px;
    font-weight: 700;
  }
  .footer-links a:hover { color: var(--butter); }

  /* Stream Mode (clean OBS capture layout) */
  body.stream-mode .band-hero,
  body.stream-mode .band-mint,
  body.stream-mode .band-pine,
  body.stream-mode .band-butter,
  body.stream-mode footer { display: none; }
  body.stream-mode .band-cream { padding: 24px 0 36px; border-bottom: none; }
  body.stream-mode .container { max-width: 1440px; }

  /* Responsive: Desktop -> iPad/Foldable/iPhone Duo -> Slab Phone */
  @media (min-width: 740px) {
    #insp-card {
      position: sticky;
      top: 82px;
    }
  }
  @media (max-width: 1080px) and (min-width: 740px) {
    .container {
      padding-left: max(18px, env(safe-area-inset-left, 0px));
      padding-right: max(18px, env(safe-area-inset-right, 0px));
    }
    .nav-links { gap: 14px; font-size: 13.5px; }
    .hero-grid { grid-template-columns: minmax(0, 1.04fr) minmax(0, 0.96fr); gap: 24px; }
    .hero-title { font-size: clamp(34px, 4.8vw, 48px); }
    .hero-kpis { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .arena-grid { grid-template-columns: minmax(0, 1.06fr) minmax(0, 0.94fr); gap: 16px; }
    .charts-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; }
    .rules-grid,
    .steps-grid,
    .utility-grid,
    .eval-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    table.lb .col-hide-md { display: none; }
    table.lb th, table.lb td { padding: 11px 8px; }
    .model-name { white-space: normal; }
    .model-meta { flex-wrap: wrap; white-space: normal; gap: 2px 5px; }
    .util-cell { min-width: 96px; }
    .counts-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
    .inspector-body { padding: 15px; }
    .hover-readout { flex-direction: column; align-items: flex-start; gap: 4px; }
  }
  @media (max-width: 960px) {
    .nav-actions .btn-stream { display: none; }
  }
  @media (max-width: 759px) {
    .nav-links { display: none; }
  }
  @media (max-width: 739px) {
    .hero-grid,
    .arena-grid,
    .charts-grid { grid-template-columns: minmax(0, 1fr); }
    .rules-grid,
    .steps-grid,
    .utility-grid,
    .eval-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .counts-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  }
  /* Dual-screen / unfolded foldables (iPhone Duo, Galaxy Z Fold, Pixel Fold, Surface Duo) */
  @media (horizontal-viewport-segments: 2) {
    .container {
      max-width: none;
      padding-left: max(18px, env(safe-area-inset-left, 0px));
      padding-right: max(18px, env(safe-area-inset-right, 0px));
    }
    .hero-grid,
    .arena-grid,
    .charts-grid {
      grid-template-columns:
        calc(env(viewport-segment-width 0 0) - max(18px, env(safe-area-inset-left, 0px)) - 12px)
        minmax(0, 1fr);
      column-gap: max(24px, calc(env(viewport-segment-left 1 0) - env(viewport-segment-right 0 0) + 24px));
    }
    #insp-card {
      position: sticky;
      top: 82px;
    }
    table.lb .col-hide-md { display: none; }
  }
  @media (max-width: 620px) {
    .container {
      padding-left: max(14px, env(safe-area-inset-left));
      padding-right: max(14px, env(safe-area-inset-right));
    }
    .ticker { padding: 8px 12px; font-size: 11.5px; }
    .ticker-inner { gap: 4px 10px; }
    .ticker-extra { display: none; }
    .nav { min-height: 58px; gap: 10px; }
    .brand { font-size: 16px; gap: 8px; }
    .brand-mark { width: 30px; height: 30px; font-size: 13px; border-radius: 9px; }
    .nav-actions .btn-stream { display: none; }
    .nav-actions .btn-sm { min-height: 40px; padding: 8px 13px; font-size: 12.5px; }

    .band { padding: 36px 0; }
    .band-hero { padding: 28px 0 38px; }
    .hero-grid { gap: 24px; }
    .hero-title { font-size: clamp(34px, 10vw, 46px); margin: 12px 0 10px; }
    .hero-lead { font-size: 15px; margin-bottom: 18px; }
    .hero-kpis { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; margin-bottom: 18px; }
    .kpi { padding: 10px 11px 9px; }
    .kpi-val { font-size: 19px; }
    .hero-ctas { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
    .hero-ctas .btn { min-height: 44px; padding: 11px 12px; font-size: 13px; width: 100%; }
    .hero-ctas .btn:first-child { grid-column: 1 / -1; }
    .hero-card { padding: 14px; }
    .hero-card-sub { font-size: 11px; }

    .section-head { margin-bottom: 18px; }
    .section-title { font-size: clamp(24px, 7.2vw, 32px); }
    .section-sub { font-size: 14px; }

    .filter-bar { gap: 8px; margin-bottom: 14px; }
    .filter-group {
      width: 100%;
      flex-wrap: nowrap;
      overflow-x: auto;
      -webkit-overflow-scrolling: touch;
      scrollbar-width: none;
      padding-bottom: 2px;
    }
    .filter-group::-webkit-scrollbar { display: none; }
    .filter-chip { flex-shrink: 0; min-height: 40px; padding: 8px 14px; font-size: 12.5px; }

    table.lb { font-size: 13px; }
    table.lb th { padding: 10px 8px; font-size: 10.5px; }
    table.lb td { padding: 11px 8px; }
    table.lb .col-hide-sm { display: none; }
    .rank-badge { width: 25px; height: 25px; font-size: 12px; }
    .model-name { white-space: normal; font-size: 13.5px; line-height: 1.25; }
    .model-meta { flex-wrap: wrap; white-space: normal; gap: 2px 5px; font-size: 11px; }
    .util-cell { min-width: 102px; }
    .util-num { font-size: 13px; }
    .util-waste-sm { display: block; }
    .lb-footer-note { padding: 11px 12px; font-size: 12px; }

    .inspector-body { padding: 14px; }
    .inspector-head { flex-wrap: wrap; gap: 6px 10px; }
    .inspector-title { font-size: 18px; }
    .inspector-controls { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; }
    .toggle-btn { min-height: 42px; padding: 8px 10px; font-size: 12px; text-align: center; }
    .hover-readout {
      flex-direction: column;
      align-items: flex-start;
      gap: 4px;
      padding: 9px 10px;
      font-size: 11.5px;
      line-height: 1.35;
    }
    .counts-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 6px; }

    .charts-grid { gap: 16px; }
    .chart-card { padding: 16px 14px; }
    .chart-title { font-size: 16.5px; }
    .chart-sub { font-size: 12.5px; margin-bottom: 12px; }
    .chart-swipe-hint { display: block; }
    #chart-shapes { min-width: 680px; }

    .rules-grid,
    .utility-grid,
    .eval-grid,
    .steps-grid { grid-template-columns: 1fr; gap: 12px; }
    .flat-card, .utility-card { padding: 16px; }
    .code-box { padding: 14px; gap: 12px; }
    .code-box pre { font-size: 12px; }
    .code-box .btn,
    .agent-prompt-head .btn { width: 100%; min-height: 44px; }
    .agent-prompt-card { padding: 16px; }
    .agent-prompt-pre { max-height: 260px; overflow-y: auto; padding: 12px; font-size: 11.5px; }

    footer { padding: 28px 0 calc(28px + env(safe-area-inset-bottom)); }
    .footer-links { gap: 12px 16px; }
    .footer-links a { padding: 4px 0; }
  }
  @media (pointer: coarse) {
    .filter-chip, .toggle-btn, .btn { min-height: 44px; }
  }
</style>
</head>
<body>

<div class="ticker">
  <div class="ticker-inner">
    <span><span class="live-dot"></span>GINGERBREAD BENCH ARENA</span>
    <span>SOTA: <code id="ticker-sota">77.53% UTIL / 22.47% WASTE</code></span>
    <span class="ticker-extra">FIXED DOMAIN: <code>R = 10.70 cm · 2 &le; n_i &le; 6</code></span>
    <span class="ticker-extra">EXACT-Q DISJOINTNESS CHECK</span>
  </div>
</div>

<header class="nav-wrap">
  <div class="container nav">
    <a class="brand" href="#">
      <span class="brand-mark">GB</span>
      <span>Gingerbread Bench</span>
    </a>
    <nav class="nav-links" aria-label="Primary">
      <a href="#arena">Leaderboard</a>
      <a href="#charts">Benchmarks</a>
      <a href="#rules">Rules &amp; Utility</a>
      <a href="#submit">Submit PR</a>
    </nav>
    <div class="nav-actions">
      <button type="button" class="btn btn-cream btn-sm btn-stream" id="btn-stream-mode" aria-pressed="false">Stream View</button>
      <a class="btn btn-butter btn-sm" href="#submit">Submit Model</a>
    </div>
  </div>
</header>

<section class="band band-hero">
  <div class="container hero-grid">
    <div>
      <span class="kicker">Non-Convex 2D Nesting &middot; AI Arena</span>
      <h1 class="hero-title">Waste out.<br/>Cookies in.</h1>
      <p class="hero-lead">
        An open, single-sheet challenge. Pack 2 to 6 copies of each of the 10 cutters inside the published dough contour.
      </p>
      <div class="hero-kpis">
        <div class="kpi">
          <div class="kpi-val" id="hero-util">—</div>
          <div class="kpi-lbl">Top Utilization</div>
        </div>
        <div class="kpi">
          <div class="kpi-val" id="hero-waste">—</div>
          <div class="kpi-lbl">Min Waste</div>
        </div>
        <div class="kpi">
          <div class="kpi-val" id="hero-pieces">—</div>
          <div class="kpi-lbl">Verified Cookies</div>
        </div>
        <div class="kpi">
          <div class="kpi-val" id="hero-models">—</div>
          <div class="kpi-lbl">Verified Models</div>
        </div>
      </div>
      <div class="hero-ctas">
        <a class="btn btn-pine" href="#arena">Inspect Leaderboard</a>
        <a class="btn btn-butter" href="#submit">Submit via GitHub PR</a>
        <a class="btn btn-cream" href="paper/gingerbread_bench.pdf">Read Paper (PDF)</a>
      </div>
    </div>

    <div class="hero-card">
      <div class="hero-card-head">
        <div>
          <div class="hero-card-title" id="hero-card-model">#1 Verified Packing</div>
          <div class="hero-card-sub" id="hero-card-stats">Loading verified geometry...</div>
        </div>
        <span class="status-text" id="hero-proof"></span>
      </div>
      <svg id="hero-svg" xmlns="http://www.w3.org/2000/svg" width="252" height="228" class="svg-stage" viewBox="-12.6 -11.4 25.2 22.8" role="img" aria-label="Best verified cookie packing on empirical dough sheet"></svg>
    </div>
  </div>
</section>

<section class="band band-cream" id="arena">
  <div class="container">
    <div class="section-head">
      <div>
        <span class="kicker">Live Verified Leaderboard</span>
        <h2 class="section-title">Model Arena &amp; Dough Inspector</h2>
        <p class="section-sub">Click any model row to inspect its exact verified SE(2) cookie layout, run the stamping animation, or check per-shape copy counts.</p>
      </div>
    </div>

    <div class="filter-bar">
      <div class="filter-group" id="category-filters" role="group" aria-label="Filter models">
        <button type="button" class="filter-chip active" data-cat="all">All Ranked Together</button>
        <button type="button" class="filter-chip" data-cat="models">AI Models (Frontier &amp; Open)</button>
        <button type="button" class="filter-chip" data-cat="scratch">From Scratch Only</button>
        <button type="button" class="filter-chip" data-cat="baseline">Baseline</button>
      </div>
      <div class="filter-group" id="sort-controls" role="group" aria-label="Sort leaderboard">
        <button type="button" class="filter-chip active" data-sort="util">Sort: Utilization</button>
        <button type="button" class="filter-chip" data-sort="gap">Sort: Min Gap</button>
        <button type="button" class="filter-chip" data-sort="pieces">Sort: Pieces</button>
      </div>
    </div>

    <div class="arena-grid">
      <div class="card">
        <div class="lb-table-wrap">
          <table class="lb">
            <thead>
              <tr>
                <th>#</th>
                <th>Model</th>
                <th>Utilization</th>
                <th class="col-hide-sm">Waste</th>
                <th class="col-hide-sm col-hide-md">Area</th>
                <th class="col-hide-sm">N</th>
                <th class="col-hide-sm col-hide-md">Gap</th>
                <th class="col-hide-sm col-hide-md">Proof</th>
              </tr>
            </thead>
            <tbody id="lb-body"></tbody>
          </table>
        </div>
        <div class="lb-footer-note">
          <span><strong>Unified ranking:</strong> Frontier, open-weights (Qwen, DeepSeek, Llama, Gemma), and OR solvers compete in the same leaderboard.</span>
          <a href="#submit" style="font-weight:800;color:var(--pine);text-decoration:underline;white-space:nowrap;">Submit a model PR &rarr;</a>
        </div>
      </div>

      <div class="card" id="insp-card">
        <div class="inspector-body">
          <div class="inspector-head">
            <div>
              <h3 class="inspector-title" id="insp-name">—</h3>
              <div class="hero-card-sub" id="insp-meta">—</div>
            </div>
            <span class="util-readout" id="insp-util-pill">—</span>
          </div>

          <svg id="insp-svg" xmlns="http://www.w3.org/2000/svg" width="252" height="228" class="svg-stage" viewBox="-12.6 -11.4 25.2 22.8" role="img" aria-label="Interactive dough sheet inspector"></svg>

          <div class="inspector-controls">
            <button type="button" class="toggle-btn" id="btn-animate">&#9654; Stamp Sequence</button>
            <button type="button" class="toggle-btn" id="btn-tour">&#10022; Frontier Tour</button>
            <button type="button" class="toggle-btn active" id="btn-iced">Iced Cookies</button>
            <button type="button" class="toggle-btn active" id="btn-hatch">Scrap Dough Hatch</button>
            <button type="button" class="toggle-btn" id="btn-labels">Shape IDs</button>
            <button type="button" class="toggle-btn" id="btn-reset">Show All</button>
          </div>

          <div class="hover-readout" id="hover-readout">
            <span>Hover a cookie to inspect exact SE(2) pose</span>
            <span id="insp-gap-readout">—</span>
          </div>

          <div class="counts-grid" id="counts-grid"></div>
        </div>
      </div>
    </div>
  </div>
</section>

<section class="band band-mint" id="charts">
  <div class="container">
    <div class="section-head">
      <div>
        <span class="kicker">Benchmark Analytics</span>
        <h2 class="section-title">Utilization, Frontier Progress &amp; Mix</h2>
        <p class="section-sub">Every chart is computed directly from verified raw placements on the fixed 362.93 cm&sup2; empirical sheet.</p>
      </div>
    </div>

    <div class="charts-grid">
      <div class="chart-card">
        <h3 class="chart-title">Verified Dough Utilization by Model</h3>
        <p class="chart-sub">Higher is better. Remaining bar shows leftover scrap dough.</p>
        <svg id="chart-bars" xmlns="http://www.w3.org/2000/svg" class="chart-svg" viewBox="0 0 560 280" role="img" aria-label="Model utilization bar chart"></svg>
      </div>

      <div class="chart-card">
        <div class="chart-head-row">
          <div>
            <h3 class="chart-title">Waste Reduction Frontier</h3>
            <p class="chart-sub" id="frontier-sub">Progression from axis-aligned kitchen stamping to strict v2.0 Arena SOTA.</p>
          </div>
          <span class="status-text" id="frontier-live-pill">22.47% WASTE</span>
        </div>
        <svg id="chart-frontier" xmlns="http://www.w3.org/2000/svg" class="chart-svg" viewBox="0 0 560 280" role="img" aria-label="Waste reduction frontier chart"></svg>
      </div>

      <div class="chart-card full">
        <h3 class="chart-title">Area Allocation Across the 10 Calibrated Cutters</h3>
        <p class="chart-sub">Top solvers pack 5&ndash;6 copies of high-area shapes (Angel, Rooster, Lucky Pig) while using slim concave shapes (Candy Cane, Bell) to seal pockets.</p>
        <div class="chart-swipe-hint">Swipe horizontally to inspect all 10 cutters &rarr;</div>
        <div class="chart-scroll">
          <svg id="chart-shapes" xmlns="http://www.w3.org/2000/svg" class="chart-svg" viewBox="0 0 1120 260" role="img" aria-label="Shape area allocation chart"></svg>
        </div>
      </div>
    </div>
  </div>
</section>

<section class="band band-pine" id="rules">
  <div class="container">
    <div class="section-head">
      <div>
        <span class="kicker">Immutable Ruleset</span>
        <h2 class="section-title">Six Fixed Constraints. Zero Loopholes.</h2>
        <p class="section-sub">Every submission is evaluated from raw (shape, x, y, &theta;) coordinates. Self-reported scores are ignored.</p>
      </div>
    </div>

    <div class="rules-grid">
      <div class="flat-card">
        <div class="rule-num">01</div>
        <h3>Minimize Dough Waste</h3>
        <p>Primary score is waste &rho; = 1 &minus; &Sigma;A_i / A(&Omega;), equivalently utilization &eta; = 100 &minus; &rho;. Piece count is secondary.</p>
      </div>
      <div class="flat-card">
        <div class="rule-num">02</div>
        <h3>Fixed Empirical Dough</h3>
        <p>K = 6 polar Fourier contour extracted from a real hand-rolled sheet at R = 10.70 cm (362.9326 cm&sup2; exact Parseval area).</p>
      </div>
      <div class="flat-card">
        <div class="rule-num">03</div>
        <h3>Balanced Quotas (2&ndash;6)</h3>
        <p>Every one of the 10 calibrated cutters must appear at least 2 times and at most 6 times. No spamming a single convenient shape.</p>
      </div>
      <div class="flat-card">
        <div class="rule-num">04</div>
        <h3>Continuous Rigid SE(2)</h3>
        <p>Free translation (x, y) and continuous rotation &theta; &isin; [&minus;2&pi;, 2&pi;]. Reflections are forbidden (physical single-sided steel cutters).</p>
      </div>
      <div class="flat-card">
        <div class="rule-num">05</div>
        <h3>Exact Edge Clearances</h3>
        <p>Every cookie pair requires exact polygon distance &ge; 0.10 mm; every polygon edge requires &ge; 0.20 mm clearance to all 320 contour segments.</p>
      </div>
      <div class="flat-card">
        <div class="rule-num">06</div>
        <h3>Exact-Q disjointness</h3>
        <p>The verifier checks pairwise disjointness of the transformed polygons rounded to a 10<sup>&minus;6</sup> cm grid. It computes clearance distances in float64.</p>
      </div>
    </div>

    <div class="section-head" style="margin-top: 8px;">
      <div>
        <span class="kicker">Practical Utility</span>
        <h2 class="section-title">Why Irregular 2D Nesting Matters Beyond Baking</h2>
        <p class="section-sub">The exact math behind minimizing gingerbread scrap maps directly to high-stakes industrial cutting.</p>
      </div>
    </div>

    <div class="utility-grid">
      <div class="utility-card">
        <span class="utility-tag">01 &middot; NATURAL HIDES</span>
        <h3>Leather &amp; Upholstery</h3>
        <p>Automotive and footwear cutters nest non-convex panels inside organic, defect-bounded hide contours identical in structure to our empirical Fourier sheet.</p>
      </div>
      <div class="utility-card">
        <span class="utility-tag">02 &middot; AEROSPACE &amp; METAL</span>
        <h3>CFRP Plies &amp; Laser Cutting</h3>
        <p>Carbon-fiber prepreg and titanium sheet nesting cannot mirror oriented plies (rigid SE(2) only) and saves millions per 2&ndash;4% scrap reduction.</p>
      </div>
      <div class="utility-card">
        <span class="utility-tag">03 &middot; FOOD &amp; TEXTILES</span>
        <h3>High-Volume Die Stamping</h3>
        <p>Industrial biscuit lines, foam gaskets, and apparel markers face strict kit-ratio quotas (analogous to 2 &le; n_i &le; 6) on finite material webs.</p>
      </div>
    </div>

    <div class="section-head">
      <div>
        <span class="kicker">Open challenge</span>
        <h2 class="section-title">What the score measures</h2>
        <p class="section-sub">The leaderboard ranks submitted layouts on one public instance.</p>
      </div>
    </div>

    <div class="eval-grid">
      <div class="utility-card">
        <span class="utility-tag">FRESH KITCHEN GEOMETRY</span>
        <h3>Fixed outlines</h3>
        <p>The dataset fixes the outlines of ten physical cutters and one hand-rolled dough sheet.</p>
      </div>
      <div class="utility-card">
        <span class="utility-tag">SOLVER DESIGN</span>
        <h3>Search methods</h3>
        <p>Entries can use grid search, continuous optimization, or other methods. Each submission supplies the final cutter poses.</p>
      </div>
      <div class="utility-card">
        <span class="utility-tag">DETERMINISTIC VERIFIER</span>
        <h3>Exact-Q Verification</h3>
        <p>The verifier reconstructs each polygon, measures clearances and checks copy counts. Exact rational arithmetic checks disjointness after coordinate rounding.</p>
      </div>
      <div class="utility-card">
        <span class="utility-tag">LEADERBOARD</span>
        <h3>Best known layout</h3>
        <p>The highest verified utilization gives a lower bound on the best possible packing. The optimum is unknown.</p>
      </div>
    </div>
  </div>
</section>

<section class="band band-butter" id="submit">
  <div class="container">
    <div class="section-head">
      <div>
        <span class="kicker">Open Benchmark Submissions</span>
        <h2 class="section-title">Submit Any Model via GitHub PR</h2>
        <p class="section-sub">Test any frontier model, open-weights model (Qwen, DeepSeek, Llama, Gemma, Mistral), or classical OR solver. You do not need to beat #1&mdash;every verified from-scratch score helps map how models perform.</p>
      </div>
    </div>

    <div class="steps-grid">
      <div class="flat-card">
        <div class="rule-num">1</div>
        <h3>Generate SE(2) Placements</h3>
        <p>Run your solver on your own hardware outputting <code>[shape, x, y, theta]</code> poses inside <code>submissions/&lt;github-username&gt;/&lt;slug&gt;/submission.json</code>.</p>
      </div>
      <div class="flat-card">
        <div class="rule-num">2</div>
        <h3>Run Exact-Q Verifier</h3>
        <p>Validate geometry, 320-segment boundary clearance, copy quotas, and exact rational SAT proofs locally in ~1 second.</p>
      </div>
      <div class="flat-card">
        <div class="rule-num">3</div>
        <h3>Open Pull Request</h3>
        <p>Commit only your single <code>submission.json</code> file (never edit <code>docs/index.html</code>). CI verifies from base and rebuilds the Arena automatically on merge.</p>
      </div>
    </div>

    <div class="code-box">
      <pre id="cli-snippet">python3 src/gingerbread_bench/verify_submission.py submissions/&lt;github-username&gt;/&lt;model-slug&gt;/submission.json</pre>
      <button type="button" class="btn btn-butter btn-sm" id="btn-copy-cli">Copy Command</button>
    </div>

    <div class="agent-prompt-card">
      <div class="agent-prompt-head">
        <div>
          <h3>Copy-Paste Instructions for Your Coding Agent</h3>
          <p>Paste straight into Claude Code, Codex, Cursor, Aider, Antigravity, or any open-weights agent harness.</p>
        </div>
        <button type="button" class="btn btn-pine btn-sm" id="btn-copy-prompt">Copy Agent Prompt</button>
      </div>
      <pre class="agent-prompt-pre" id="agent-prompt-text">Solve Gingerbread Bench v2.0 from scratch and prepare a verified PR submission.
You do NOT need to beat #1 (22.47% waste / 77.53% utilization) — every verified score from any model is a valuable data point on the leaderboard.

1. Read `src/gingerbread_bench/shapes.py` (10 calibrated v2.0 polygons, total 10-set area 71.84 cm^2),
   `src/gingerbread_bench/dough.py` (`ORGANIC_DOUGH` at fixed R = 10.70 cm, 362.9326 cm^2),
   and `submissions/README.md`.
2. Build and run your own solver (C/C++/Rust/Python) from an empty sheet on your own hardware
   to minimize dough waste (maximize area utilization) under all six immutable rules:
   - Fixed empirical dough `ORGANIC_DOUGH` at a = b = 10.70 cm (tested against 320-gon)
   - Every one of the 10 shapes appears 2 <= n_i <= 6 times
   - Rigid SE(2) poses `[shape_name, x, y, theta]` with -2*pi <= theta <= 2*pi (no reflections)
   - Pairwise polygon clearance `poly_poly_min_dist >= 0.01 cm` (0.10 mm, float64)
   - Whole-polygon boundary clearance `exact_polygons_edge_margin(..., n_boundary=320) >= 0.02 cm` (0.20 mm, float64)
   - Exact-Q SAT disjointness on 10^-6 cm rounded vertices
   - Do NOT copy poses from existing `submissions/` files if submitting as `seed_source: "from scratch"`.
3. Write your best verified layout to `submissions/&lt;github-username&gt;/&lt;model-slug&gt;/submission.json` (schema_version "1.0").
   Record `seed_source: "from scratch"` (or the exact seed layout if warm-started) and wall-clock time in `hardware`.
   Set `open_weights: true` and `category: "open-weights"` for open models (Qwen, DeepSeek, Llama, Gemma, etc.).
4. Verify locally with exact-Q SAT:
     python3 src/gingerbread_bench/verify_submission.py submissions/&lt;github-username&gt;/&lt;model-slug&gt;/submission.json
5. Open a GitHub Pull Request containing ONLY your single `submission.json` file.
   Do NOT edit `docs/index.html`, `shapes.py`, `dough.py`, or `verify_submission.py` (CI rebuilds the site on merge).</pre>
    </div>
  </div>
</section>

<footer>
  <div class="container footer-inner">
    <div>
      <strong>Gingerbread Bench</strong> &middot; Calibrated Empirical Non-Convex 2D Nesting Arena &middot; MIT License
    </div>
    <div class="footer-links">
      <a href="https://github.com/vibecodooor/gingerbread-bench/blob/main/submissions/README.md">Submission Schema</a>
      <a href="paper/gingerbread_bench.pdf">Paper (PDF)</a>
      <a href="leaderboard.json">Leaderboard JSON</a>
      <a href="https://github.com/vibecodooor/gingerbread-bench/blob/main/lean/GingerbreadBench.lean">Lean 4 Spec</a>
      <a href="https://github.com/vibecodooor/gingerbread-bench/blob/main/METHODOLOGY.md">Methodology</a>
      <a href="https://github.com/vibecodooor/gingerbread-bench/blob/main/docs/v3-roadmap.md">v3 Roadmap</a>
    </div>
  </div>
</footer>

<script type="application/json" id="arena-data">__ARENA_DATA_JSON__</script>
<script>
const DATA = JSON.parse(document.getElementById("arena-data").textContent);
const REDUCED_MOTION = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
const IS_COARSE = window.matchMedia && window.matchMedia("(hover: none), (pointer: coarse)").matches;
const DEFAULT_INSPECT_HINT = IS_COARSE ? "Tap a cookie to inspect exact SE(2) pose" : "Hover or tap a cookie to inspect exact SE(2) pose";
const SVG_NS = "http://www.w3.org/2000/svg";

const state = {
  category: "all",
  sortBy: "util",
  selectedSlug: DATA.submissions[0].model.slug,
  icedMode: true,
  showHatch: true,
  showLabels: false,
  visibleCount: null,
  animTimer: null,
  tourTimer: null,
  barsRaf: null,
  frontierRaf: null,
  shapesRaf: null,
  seen: { arena: false, inspector: false, bars: false, frontier: false, shapes: false },
};

function escHtml(value) {
  const entities = {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"};
  return String(value).replace(/[&<>"']/g, ch => entities[ch]);
}

function satLabel(metrics) {
  return metrics.sat_verified ? "✓ Q-SAT" : "FLOAT64 ONLY";
}

function transformPoly(verts, tx, ty, th) {
  const c = Math.cos(th);
  const s = Math.sin(th);
  return verts.map(([x, y]) => [x * c - y * s + tx, x * s + y * c + ty]);
}

function ptsToPath(pts) {
  if (!pts.length) return "";
  return "M" + pts.map(([x, y]) => `${x.toFixed(3)},${(-y).toFixed(3)}`).join("L") + "Z";
}

function shouldAnimate() {
  return !REDUCED_MOTION && !document.hidden;
}

const SHAPE_LOCAL_D = {};
DATA.shape_order.forEach((nm) => {
  SHAPE_LOCAL_D[nm] = ptsToPath(DATA.shapes[nm].verts);
});

function parseSvgFragment(markup) {
  if (typeof DOMParser !== "undefined") {
    try {
      const doc = new DOMParser().parseFromString(
        `<svg xmlns="${SVG_NS}">${markup}</svg>`,
        "image/svg+xml"
      );
      const root = doc && doc.documentElement;
      if (root && !root.querySelector("parsererror") && root.firstElementChild) {
        return document.importNode(root.firstElementChild, true);
      }
    } catch {
      // Fallback below
    }
  }
  const temp = document.createElementNS(SVG_NS, "g");
  temp.innerHTML = markup;
  return temp.firstElementChild;
}

function countUp(el, target, suffix = "", decimals = 2, duration = 820) {
  if (!el) return;
  if (!shouldAnimate()) {
    el.textContent = target.toFixed(decimals) + suffix;
    return;
  }
  const start = performance.now();
  function frame(now) {
    const t = Math.min(1, (now - start) / duration);
    const eased = 1 - Math.pow(1 - t, 3);
    el.textContent = (target * eased).toFixed(decimals) + suffix;
    if (t < 1) requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
}

function buildPieceMarkup(uid, placement, idx, opts = {}) {
  const { icedMode = true, showLabels = false, stamp = false, delayMs = 0 } = opts;
  const [nm, tx, ty, th] = placement;
  const sIdx = DATA.shape_order.indexOf(nm);
  const sh = DATA.shapes[nm];
  const localD = SHAPE_LOCAL_D[nm];
  const deg = (th * 180) / Math.PI;
  const animateStamp = stamp && shouldAnimate();
  const stampCls = animateStamp ? "piece-stamp stamping" : "piece-stamp";
  const delayAttr = animateStamp && delayMs > 0 ? ` style="animation-delay:${delayMs}ms"` : "";

  let bodyMarkup;
  if (icedMode) {
    bodyMarkup = `
      <g transform="translate(${tx.toFixed(4)},${(-ty).toFixed(4)}) rotate(${(-deg).toFixed(4)})">
        <g class="${stampCls}"${delayAttr}>
          <path d="${localD}" fill="#BC6C32" />
          <g clip-path="url(#${uid}-cl-${sIdx})">
            <path d="${localD}" transform="scale(0.86)" fill="${sh.color}" stroke="#FFFDF8" stroke-width="0.08" stroke-linejoin="round" />
            ${sh.art}
          </g>
          <path class="piece-outline" d="${localD}" fill="none" stroke="#3F1C09" stroke-width="0.115" stroke-linejoin="round" />
        </g>
      </g>
    `;
  } else {
    const poly = transformPoly(sh.verts, tx, ty, th);
    const d = ptsToPath(poly);
    bodyMarkup = `<g class="${stampCls}"${delayAttr}><path class="piece-outline" d="${d}" fill="${sh.color}" stroke="#23150E" stroke-width="0.13" stroke-linejoin="round" /></g>`;
  }

  return `
    <g class="piece-g" data-idx="${idx}" data-name="${escHtml(nm)}" data-en="${escHtml(sh.en)}" data-area="${sh.area.toFixed(2)}" data-x="${tx.toFixed(2)}" data-y="${ty.toFixed(2)}" data-deg="${deg.toFixed(1)}" style="cursor:pointer">
      ${bodyMarkup}
      ${showLabels ? `<circle cx="${tx.toFixed(3)}" cy="${(-ty).toFixed(3)}" r="0.46" fill="#23150E" fill-opacity="0.82" pointer-events="none"/><text x="${tx.toFixed(3)}" y="${(-ty).toFixed(3)}" text-anchor="middle" dominant-baseline="central" font-size="0.52" font-weight="800" fill="#FAF6F0" font-family="JetBrains Mono, monospace" pointer-events="none">${idx + 1}</text>` : ""}
    </g>
  `;
}

function buildFlourBurstMarkup(tx, ty, delayMs = 0) {
  if (!shouldAnimate()) return "";
  const sx = tx.toFixed(3);
  const sy = (-ty).toFixed(3);
  const d = delayMs > 0 ? `animation-delay:${delayMs}ms;` : "";
  const offsets = [
    [-0.95, -0.75, "#FFFDF8"],
    [0.98, -0.62, "#FFD166"],
    [-0.78, 0.88, "#FFD166"],
    [0.86, 0.78, "#FFFDF8"],
  ];
  const sparkles = offsets
    .map(
      ([ox, oy, col], k) =>
        `<circle class="sparkle-dot" cx="${(tx + ox).toFixed(3)}" cy="${(-ty + oy).toFixed(3)}" r="${k % 2 === 0 ? 0.16 : 0.13}" fill="${col}" stroke="#3F1C09" stroke-width="0.04" style="${d}" />`
    )
    .join("");
  return `
    <g class="burst-g" pointer-events="none">
      <circle class="flour-puff" cx="${sx}" cy="${sy}" r="1.25" fill="none" stroke="#FFFDF8" stroke-width="0.14" stroke-dasharray="0.45 0.35" style="${d}" />
      ${sparkles}
    </g>
  `;
}

function pieceReadoutText(g) {
  return `#${Number(g.dataset.idx) + 1} ${g.dataset.en} (${g.dataset.area} cm²) · x=${g.dataset.x}, y=${g.dataset.y}, θ=${g.dataset.deg}°`;
}

function attachPieceHover(svgEl, g) {
  const readout = document.getElementById("hover-readout").firstElementChild;
  g.addEventListener("mouseenter", () => {
    g.style.opacity = "0.92";
    readout.textContent = pieceReadoutText(g);
  });
  g.addEventListener("mouseleave", () => {
    g.style.opacity = "1";
    const pinned = svgEl.querySelector(".piece-g.pinned");
    readout.textContent = pinned ? pieceReadoutText(pinned) : DEFAULT_INSPECT_HINT;
  });
  g.addEventListener("click", (e) => {
    e.stopPropagation();
    const wasPinned = g.classList.contains("pinned");
    svgEl.querySelectorAll(".piece-g.pinned").forEach((el) => el.classList.remove("pinned"));
    if (wasPinned) {
      readout.textContent = DEFAULT_INSPECT_HINT;
    } else {
      g.classList.add("pinned");
      readout.textContent = pieceReadoutText(g);
    }
  });
}

function clearPendingStamps(root) {
  (root || document).querySelectorAll(".piece-stamp.stamping").forEach((el) => {
    el.classList.remove("stamping");
    el.style.animationDelay = "";
  });
}

function renderDoughSVG(svgEl, submission, opts = {}) {
  const {
    interactive = false,
    visibleCount = null,
    icedMode = true,
    showHatch = true,
    showLabels = false,
    cascade = false,
    cascadeStepMs = 24,
  } = opts;
  const uid = svgEl.id || "svg";
  const bndPath = ptsToPath(DATA.dough.boundary);
  const pls = submission.placements;
  const limit = visibleCount === null ? pls.length : Math.min(visibleCount, pls.length);
  const doCascade = cascade && shouldAnimate();

  if (svgEl._stampCleanupTimer) {
    clearTimeout(svgEl._stampCleanupTimer);
    svgEl._stampCleanupTimer = null;
  }

  let defs = `
      <pattern id="${uid}-hatch" width="0.62" height="0.62" patternUnits="userSpaceOnUse" patternTransform="rotate(35)">
        <line x1="0" y1="0" x2="0" y2="0.62" stroke="#9C602C" stroke-width="0.10" stroke-opacity="0.28" />
        <circle cx="0.22" cy="0.34" r="0.045" fill="#FFF9F0" fill-opacity="0.38" />
      </pattern>
      <radialGradient id="${uid}-dough-grad" cx="46%" cy="44%" r="60%">
        <stop offset="0%" stop-color="#E7BC88" />
        <stop offset="82%" stop-color="#D7A166" />
        <stop offset="100%" stop-color="#C68A4D" />
      </radialGradient>
  `;

  DATA.shape_order.forEach((nm, sIdx) => {
    const localD = SHAPE_LOCAL_D[nm];
    defs += `<clipPath id="${uid}-cl-${sIdx}"><path d="${localD}" /></clipPath>`;
  });

  let piecesHtml = "";
  let burstsHtml = "";
  let maxDelay = 0;
  for (let i = 0; i < limit; i++) {
    const delayMs = doCascade ? i * cascadeStepMs : 0;
    if (delayMs > maxDelay) maxDelay = delayMs;
    piecesHtml += buildPieceMarkup(uid, pls[i], i, {
      icedMode,
      showLabels,
      stamp: doCascade,
      delayMs,
    });
    if (doCascade && i % 3 === 0) {
      burstsHtml += buildFlourBurstMarkup(pls[i][1], pls[i][2], delayMs);
    }
  }

  svgEl.innerHTML = `
    <defs>${defs}</defs>
    <path d="${bndPath}" transform="translate(0.18, 0.22)" fill="#23150E" fill-opacity="0.12" />
    <path d="${bndPath}" fill="url(#${uid}-dough-grad)" stroke="#3F1C09" stroke-width="0.22" stroke-linejoin="round" />
    ${showHatch ? `<path d="${bndPath}" fill="url(#${uid}-hatch)" pointer-events="none" />` : ""}
    <g class="pieces-layer">${piecesHtml}</g>
    <g class="bursts-layer">${burstsHtml}</g>
  `;

  if (doCascade && limit > 0) {
    svgEl._stampCleanupTimer = setTimeout(() => {
      clearPendingStamps(svgEl);
      svgEl._stampCleanupTimer = null;
    }, maxDelay + 550);
  }

  if (interactive) {
    svgEl.querySelectorAll(".piece-g").forEach((g) => attachPieceHover(svgEl, g));
  }
}

function appendStampedPiece(svgEl, submission, idx) {
  const uid = svgEl.id || "svg";
  const layer = svgEl.querySelector(".pieces-layer");
  const burstLayer = svgEl.querySelector(".bursts-layer");
  if (!layer) return;

  const p = submission.placements[idx];
  const pieceNode = parseSvgFragment(
    buildPieceMarkup(uid, p, idx, {
      icedMode: state.icedMode,
      showLabels: state.showLabels,
      stamp: true,
      delayMs: 0,
    })
  );
  if (!pieceNode) return;
  layer.appendChild(pieceNode);
  attachPieceHover(svgEl, pieceNode);
  setTimeout(() => clearPendingStamps(pieceNode), 460);

  if (burstLayer && shouldAnimate()) {
    const burstNode = parseSvgFragment(buildFlourBurstMarkup(p[1], p[2], 0));
    if (burstNode) {
      burstLayer.appendChild(burstNode);
      setTimeout(() => burstNode.remove(), 620);
    }
  }
}

function getSelectedSubmission() {
  return DATA.submissions.find((s) => s.model.slug === state.selectedSlug) || DATA.submissions[0];
}

function renderHero(animateCascade = false) {
  const best = DATA.submissions[0];
  const m = best.metrics;
  const doAnim = animateCascade && shouldAnimate();
  document.getElementById("ticker-sota").textContent = `${m.utilization_pct.toFixed(2)}% UTIL / ${m.waste_pct.toFixed(2)}% WASTE`;
  if (doAnim) {
    countUp(document.getElementById("hero-util"), m.utilization_pct, "%", 2, 850);
    countUp(document.getElementById("hero-waste"), m.waste_pct, "%", 2, 850);
    countUp(document.getElementById("hero-pieces"), m.n_pieces, "", 0, 750);
    countUp(document.getElementById("hero-models"), DATA.submissions.length, "", 0, 600);
  } else {
    document.getElementById("hero-util").textContent = `${m.utilization_pct.toFixed(2)}%`;
    document.getElementById("hero-waste").textContent = `${m.waste_pct.toFixed(2)}%`;
    document.getElementById("hero-pieces").textContent = String(m.n_pieces);
    document.getElementById("hero-models").textContent = String(DATA.submissions.length);
  }
  document.getElementById("hero-proof").textContent = satLabel(m);
  document.getElementById("hero-card-model").textContent = `#1 ${best.model.name}`;
  document.getElementById("hero-card-stats").textContent =
    `${m.figures_area_cm2.toFixed(2)} / ${m.dough_area_cm2.toFixed(2)} cm² · ${m.n_pieces} cookies · gap ${(m.min_dist_cm * 10).toFixed(3)} mm`;
  renderDoughSVG(document.getElementById("hero-svg"), best, {
    interactive: false,
    icedMode: true,
    showHatch: true,
    showLabels: false,
    cascade: doAnim,
    cascadeStepMs: 15,
  });
}

function isFromScratch(s) {
  const src = String((s.run && s.run.seed_source) || "").toLowerCase();
  if (!src) return false;
  if (src.includes("warm") || src.includes("v1") || src.includes("adapted") || src.includes("repaired") || src.includes("seed")) {
    return false;
  }
  return src.includes("scratch") || src.includes("empty") || src.includes("clean") || src.includes("deterministic") || src.includes("grid");
}

function renderLeaderboard() {
  let rows = DATA.submissions.filter((s) => {
    if (state.category === "all") return true;
    if (state.category === "models") return ["frontier", "open-weights"].includes(s.model.category);
    if (state.category === "scratch") return isFromScratch(s);
    return s.model.category === state.category;
  });

  rows = [...rows].sort((a, b) => {
    if (state.sortBy === "gap") return b.metrics.min_dist_cm - a.metrics.min_dist_cm;
    if (state.sortBy === "pieces") return b.metrics.n_pieces - a.metrics.n_pieces || a.metrics.waste_pct - b.metrics.waste_pct;
    return a.metrics.waste_pct - b.metrics.waste_pct;
  });

  const tbody = document.getElementById("lb-body");
  const showFullBars = REDUCED_MOTION || state.seen.arena;
  tbody.innerHTML = rows
    .map((s, idx) => {
      const m = s.metrics;
      const sel = s.model.slug === state.selectedSlug ? "selected" : "";
      const rankClass = s.rank <= 3 ? `rank-${s.rank}` : "";
      const catClass =
        s.model.category === "open-weights"
          ? "cat-open"
          : s.model.category === "baseline"
            ? "cat-baseline"
            : "cat-frontier";
      const catLabel = s.model.open_weights && s.model.category !== "baseline" ? "Open Weights" : s.model.category;
      const scratch = isFromScratch(s);
      const seedLabel = scratch ? "From Scratch" : "Warm Start";
      const seedClass = scratch ? "seed-scratch" : "seed-warm";
      const pctStr = m.utilization_pct.toFixed(2);
      const barW = showFullBars ? `${pctStr}%` : "0%";
      const barDelay = showFullBars ? "" : `transition-delay:${idx * 75}ms;`;
      return `
        <tr class="${sel}" data-slug="${escHtml(s.model.slug)}">
          <td><span class="rank-badge ${rankClass}">${s.rank}</span></td>
          <td>
            <button type="button" class="model-name" aria-pressed="${Boolean(sel)}">${escHtml(s.model.name)}</button>
            <div class="model-meta">
              <span>${escHtml(s.model.provider)}</span>
              <span>&middot;</span>
              <span class="cat-tag ${catClass}">${escHtml(catLabel)}</span>
              <span>&middot;</span>
              <span class="cat-tag ${seedClass}">${seedLabel}</span>
            </div>
          </td>
          <td class="util-cell">
            <div class="util-num">${pctStr}%</div>
            <div class="util-bar"><div class="util-bar-fill" data-target="${pctStr}" style="width:${barW};${barDelay}"></div></div>
            <div class="util-waste-sm">${m.waste_pct.toFixed(2)}% waste &middot; ${m.n_pieces} pcs</div>
          </td>
          <td class="mono nowrap col-hide-sm">${m.waste_pct.toFixed(2)}%</td>
          <td class="mono nowrap col-hide-sm col-hide-md">${m.figures_area_cm2.toFixed(1)}</td>
          <td class="mono nowrap col-hide-sm">${m.n_pieces}</td>
          <td class="mono nowrap col-hide-sm col-hide-md">${(m.min_dist_cm * 10).toFixed(2)} mm</td>
          <td class="nowrap col-hide-sm col-hide-md"><span class="sat-pill">${satLabel(m)}</span></td>
        </tr>
      `;
    })
    .join("");

  tbody.querySelectorAll("tr").forEach((tr) => {
    tr.addEventListener("click", () => {
      stopAllArenaAnimations();
      state.seen.arena = true;
      state.seen.inspector = true;
      state.selectedSlug = tr.dataset.slug;
      state.visibleCount = null;
      const restoreFocus = tr.contains(document.activeElement);
      renderLeaderboard();
      if (restoreFocus) tbody.querySelector("tr.selected button")?.focus();
      renderInspector({ cascade: true, cascadeStepMs: 16 });
      if (window.innerWidth < 740) {
        document.getElementById("insp-card")?.scrollIntoView({ behavior: "smooth", block: "start" });
      }
    });
  });
}

function animateLeaderboardBars() {
  const fills = document.querySelectorAll("#lb-body .util-bar-fill");
  requestAnimationFrame(() => {
    fills.forEach((el) => {
      const target = el.dataset.target;
      if (target) el.style.width = `${target}%`;
    });
  });
}

function renderCountsGrid(countsObj, highlightShape = null) {
  const countsGrid = document.getElementById("counts-grid");
  countsGrid.innerHTML = DATA.shape_order
    .map((nm) => {
      const sh = DATA.shapes[nm];
      const c = countsObj[nm] || 0;
      const pop = nm === highlightShape ? " chip-pop" : "";
      return `
        <div class="count-chip${pop}" data-shape="${nm}" title="${sh.en} · ${sh.area.toFixed(2)} cm² each">
          <div class="count-chip-top">
            <span class="swatch" style="background:${sh.color}"></span>
            <span class="mono">&times;${c}</span>
          </div>
          <div class="count-chip-name">${sh.en}</div>
        </div>
      `;
    })
    .join("");
}

function renderInspector(opts = {}) {
  const { cascade = false, cascadeStepMs = 18 } = opts;
  const s = getSelectedSubmission();
  const m = s.metrics;
  document.getElementById("insp-name").textContent = s.model.name;
  document.getElementById("insp-meta").textContent =
    `${s.model.provider} · ${m.waste_pct.toFixed(2)}% waste · ${m.n_pieces} cookies · ${satLabel(m)}`;
  document.getElementById("insp-util-pill").textContent = `${m.utilization_pct.toFixed(2)}% UTIL`;
  document.getElementById("insp-gap-readout").textContent =
    `d_min ${(m.min_dist_cm * 10).toFixed(3)} mm · edge ${(m.min_edge_cm * 10).toFixed(3)} mm`;

  renderDoughSVG(document.getElementById("insp-svg"), s, {
    interactive: true,
    visibleCount: state.visibleCount,
    icedMode: state.icedMode,
    showHatch: state.showHatch,
    showLabels: state.showLabels,
    cascade,
    cascadeStepMs,
  });

  renderCountsGrid(m.counts);
}

function stopStampAnimation() {
  if (state.animTimer) {
    clearInterval(state.animTimer);
    state.animTimer = null;
  }
  const btn = document.getElementById("btn-animate");
  if (btn) {
    btn.classList.remove("active");
    btn.innerHTML = "&#9654; Stamp Sequence";
  }
}

function stopTour() {
  if (state.tourTimer) {
    clearInterval(state.tourTimer);
    state.tourTimer = null;
  }
  const btn = document.getElementById("btn-tour");
  if (btn) {
    btn.classList.remove("active");
    btn.innerHTML = "&#10022; Frontier Tour";
  }
}

function stopAllArenaAnimations() {
  stopStampAnimation();
  stopTour();
}

function startStampAnimation() {
  const s = getSelectedSubmission();
  const m = s.metrics;
  stopAllArenaAnimations();
  state.visibleCount = 0;

  const btn = document.getElementById("btn-animate");
  btn.classList.add("active");
  btn.textContent = "■ Stop";

  const svgEl = document.getElementById("insp-svg");
  const pillEl = document.getElementById("insp-util-pill");
  const metaEl = document.getElementById("insp-meta");

  // Render empty dough sheet once, then lovingly stamp cookie-by-cookie
  renderDoughSVG(svgEl, s, {
    interactive: true,
    visibleCount: 0,
    icedMode: state.icedMode,
    showHatch: state.showHatch,
    showLabels: state.showLabels,
  });

  const liveCounts = {};
  DATA.shape_order.forEach((nm) => { liveCounts[nm] = 0; });
  let liveArea = 0;
  let idx = 0;
  pillEl.textContent = "0.00% UTIL";
  renderCountsGrid(liveCounts);

  state.animTimer = setInterval(() => {
    if (idx >= s.placements.length) {
      state.visibleCount = null;
      stopStampAnimation();
      renderCountsGrid(m.counts);
      pillEl.textContent = `${m.utilization_pct.toFixed(2)}% UTIL`;
      metaEl.textContent = `${s.model.provider} · ${m.waste_pct.toFixed(2)}% waste · ${m.n_pieces} cookies · ${satLabel(m)}`;
      return;
    }
    const nm = s.placements[idx][0];
    liveCounts[nm] += 1;
    liveArea += DATA.shapes[nm].area;
    const liveUtil = (100 * liveArea) / m.dough_area_cm2;
    const liveWaste = 100 - liveUtil;

    appendStampedPiece(svgEl, s, idx);
    pillEl.textContent = `${liveUtil.toFixed(2)}% UTIL`;
    metaEl.textContent = `Stamping ${idx + 1} / ${m.n_pieces} · ${liveWaste.toFixed(2)}% waste · ${liveArea.toFixed(1)} cm²`;
    renderCountsGrid(liveCounts, nm);
    idx += 1;
  }, 135);
}

function startFrontierTour() {
  stopAllArenaAnimations();
  const order = [...DATA.submissions].sort((a, b) => b.metrics.waste_pct - a.metrics.waste_pct);
  let step = 0;
  const btn = document.getElementById("btn-tour");
  btn.classList.add("active");
  btn.textContent = "■ Stop Tour";

  function showStep() {
    const s = order[step % order.length];
    state.selectedSlug = s.model.slug;
    state.visibleCount = null;
    renderLeaderboard();
    renderInspector({ cascade: true, cascadeStepMs: 22 });
    step += 1;
  }

  showStep();
  state.tourTimer = setInterval(showStep, 2600);
}

function renderBarsChart(mode = "static") {
  if (state.barsRaf) {
    cancelAnimationFrame(state.barsRaf);
    state.barsRaf = null;
  }
  const svg = document.getElementById("chart-bars");
  const rows = DATA.submissions;
  const padL = 192;
  const padR = 58;
  const padT = 18;
  const rowH = 44;
  const barW = 560 - padL - padR;
  const height = padT + rows.length * rowH + 26;
  svg.setAttribute("viewBox", `0 0 560 ${height}`);

  const startZero = !REDUCED_MOTION && (mode === "empty" || mode === "animate");

  let html = "";
  [0, 25, 50, 75, 100].forEach((tick) => {
    const x = padL + (tick / 100) * barW;
    html += `<line x1="${x}" y1="${padT - 6}" x2="${x}" y2="${height - 24}" stroke="#D8CBBF" stroke-width="1" stroke-dasharray="3 3" />`;
    html += `<text x="${x}" y="${height - 8}" text-anchor="middle" font-size="11" font-family="JetBrains Mono, monospace" fill="#5C473B">${tick}%</text>`;
  });

  const targets = [];
  rows.forEach((s, i) => {
    const y = padT + i * rowH;
    const u = s.metrics.utilization_pct;
    const w = (u / 100) * barW;
    targets.push({ w, u, delay: i * 110 });
    const fill = i === 0 ? "#1B4332" : s.model.category === "baseline" ? "#9C8B7E" : "#2D6A4F";
    const shortName = s.model.name.length > 24 ? s.model.name.slice(0, 23) + "…" : s.model.name;
    html += `
      <text x="${padL - 10}" y="${y + 18}" text-anchor="end" font-size="12" font-weight="800" fill="#23150E">${escHtml(shortName)}</text>
      <rect x="${padL}" y="${y + 4}" width="${barW}" height="22" rx="7" fill="#EFE6DA" stroke="#23150E" stroke-width="1.5" />
      <rect class="util-rect" x="${padL}" y="${y + 4}" width="${startZero ? "0" : w.toFixed(1)}" height="22" rx="7" fill="${fill}" stroke="#23150E" stroke-width="1.5" />
      <text class="util-lbl" x="${padL + barW + 8}" y="${y + 19}" font-size="12" font-weight="700" font-family="JetBrains Mono, monospace" fill="#23150E">${startZero ? "0.0%" : u.toFixed(1) + "%"}</text>
    `;
  });

  svg.innerHTML = html;
  if (mode !== "animate" || REDUCED_MOTION) return;

  const rects = [...svg.querySelectorAll(".util-rect")];
  const lbls = [...svg.querySelectorAll(".util-lbl")];
  const start = performance.now();
  const dur = 1150;

  function tick(now) {
    let anyActive = false;
    targets.forEach((tg, i) => {
      const elapsed = now - start - tg.delay;
      const p = Math.max(0, Math.min(1, elapsed / dur));
      if (p < 1) anyActive = true;
      const eased = 1 - Math.pow(1 - p, 3);
      rects[i].setAttribute("width", (tg.w * eased).toFixed(1));
      lbls[i].textContent = `${(tg.u * eased).toFixed(1)}%`;
    });
    if (anyActive) {
      state.barsRaf = requestAnimationFrame(tick);
    } else {
      state.barsRaf = null;
    }
  }
  state.barsRaf = requestAnimationFrame(tick);
}

function renderFrontierChart(mode = "static") {
  if (state.frontierRaf) {
    cancelAnimationFrame(state.frontierRaf);
    state.frontierRaf = null;
  }
  const svg = document.getElementById("chart-frontier");
  const hist = DATA.history;
  const subEl = document.getElementById("frontier-sub");
  const livePill = document.getElementById("frontier-live-pill");
  if (subEl && hist.length >= 2) {
    subEl.textContent = `From kitchen grid (${hist[0].waste.toFixed(1)}%) to v2.0 SOTA (${hist[hist.length - 1].waste.toFixed(2)}%). Click any model dot to inspect.`;
  }
  const W = 560;
  const H = 264;
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
  const padL = 56;
  const padR = 34;
  const padT = 26;
  const padB = 56;
  const plotW = W - padL - padR;
  const plotH = H - padT - padB;
  const maxY = 66;
  const minY = 14;

  const startZero = !REDUCED_MOTION && (mode === "empty" || mode === "animate");

  const xOf = (i) => padL + (i / Math.max(1, hist.length - 1)) * plotW;
  const yOf = (v) => padT + ((maxY - v) / (maxY - minY)) * plotH;

  let html = `
    <defs>
      <clipPath id="frontier-area-clip">
        <rect id="frontier-clip-rect" x="${padL}" y="0" width="${startZero ? 0 : plotW + padR}" height="${H}" />
      </clipPath>
    </defs>
  `;
  [20, 30, 40, 50, 60].forEach((tick) => {
    const y = yOf(tick);
    html += `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="#DDD0C3" stroke-width="1" stroke-dasharray="3 3" />`;
    html += `<text x="${padL - 10}" y="${y + 4}" text-anchor="end" font-size="11" font-family="JetBrains Mono, monospace" fill="#5C473B">${tick}%</text>`;
  });

  const pts = hist.map((d, i) => [xOf(i), yOf(d.waste)]);
  const areaD =
    `M${pts[0][0]},${padT + plotH} ` +
    pts.map(([x, y]) => `L${x.toFixed(1)},${y.toFixed(1)}`).join(" ") +
    ` L${pts[pts.length - 1][0]},${padT + plotH} Z`;
  html += `<path d="${areaD}" fill="#F8D5C4" fill-opacity="0.58" clip-path="url(#frontier-area-clip)" />`;

  const lineD = "M" + pts.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(" L");
  html += `<path id="frontier-line" d="${lineD}" fill="none" stroke="#23150E" stroke-width="3" stroke-linejoin="round" stroke-linecap="round" />`;

  hist.forEach((d, i) => {
    const [x, y] = pts[i];
    const isFirst = i === 0;
    const isLast = i === hist.length - 1;
    const labelDy = isFirst ? -12 : isLast ? -13 : i % 2 === 0 ? -12 : 18;
    const anchor = isFirst ? "start" : isLast ? "end" : "middle";
    const lx = isFirst ? x + 4 : isLast ? x + 4 : x;
    const hiddenStyle = startZero ? ' style="opacity:0;transform:scale(0.3)"' : "";
    const clickCls = d.slug ? " clickable" : "";
    html += `
      <g class="frontier-dot${clickCls}" data-idx="${i}" data-slug="${escHtml(d.slug || "")}"${hiddenStyle}>
        <circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${isLast ? 7 : 5.2}" fill="${isLast ? "#FFD166" : "#1B4332"}" stroke="#23150E" stroke-width="2" />
        <text x="${lx.toFixed(1)}" y="${(y + labelDy).toFixed(1)}" text-anchor="${anchor}" font-size="10.5" font-weight="700" font-family="JetBrains Mono, monospace" fill="#23150E">${d.waste.toFixed(1)}%</text>
      </g>
      <text x="${x.toFixed(1)}" y="${padT + plotH + 18}" text-anchor="middle" font-size="10" font-weight="800" fill="#23150E">${escHtml(d.label)}</text>
      <text x="${x.toFixed(1)}" y="${padT + plotH + 32}" text-anchor="middle" font-size="9.5" fill="#5C473B">${d.n} pcs</text>
    `;
  });

  // Glowing traveler dot for animation
  const startPt = pts[0];
  html += `
    <g id="frontier-traveler" style="opacity:${mode === "animate" && !REDUCED_MOTION ? 1 : 0}" pointer-events="none">
      <circle id="frontier-halo" cx="${startPt[0].toFixed(1)}" cy="${startPt[1].toFixed(1)}" r="11" fill="#FFD166" fill-opacity="0.45" />
      <circle id="frontier-runner" cx="${startPt[0].toFixed(1)}" cy="${startPt[1].toFixed(1)}" r="5.5" fill="#FFD166" stroke="#23150E" stroke-width="2" />
    </g>
  `;

  svg.innerHTML = html;

  svg.querySelectorAll(".frontier-dot.clickable").forEach((g) => {
    g.addEventListener("click", () => {
      const slug = g.dataset.slug;
      if (!slug) return;
      stopAllArenaAnimations();
      state.seen.arena = true;
      state.seen.inspector = true;
      state.selectedSlug = slug;
      state.visibleCount = null;
      renderLeaderboard();
      renderInspector({ cascade: true, cascadeStepMs: 18 });
      document.getElementById("arena").scrollIntoView({ behavior: "smooth" });
    });
  });

  const lineEl = svg.querySelector("#frontier-line");
  if (mode === "empty" && !REDUCED_MOTION) {
    const totalLen = lineEl.getTotalLength();
    lineEl.style.strokeDasharray = `${totalLen}`;
    lineEl.style.strokeDashoffset = `${totalLen}`;
    if (livePill && hist.length) livePill.textContent = `${hist[0].waste.toFixed(2)}% WASTE`;
    return;
  }

  if (mode !== "animate" || REDUCED_MOTION) {
    if (livePill) livePill.textContent = `${hist[hist.length - 1].waste.toFixed(2)}% WASTE`;
    return;
  }

  const clipRect = svg.querySelector("#frontier-clip-rect");
  const traveler = svg.querySelector("#frontier-traveler");
  const halo = svg.querySelector("#frontier-halo");
  const runner = svg.querySelector("#frontier-runner");
  const dots = [...svg.querySelectorAll(".frontier-dot")];
  const totalLen = lineEl.getTotalLength();

  lineEl.style.strokeDasharray = `${totalLen}`;
  lineEl.style.strokeDashoffset = `${totalLen}`;

  const duration = 2050;
  const start = performance.now();

  function step(now) {
    const rawT = Math.min(1, (now - start) / duration);
    const t = 1 - Math.pow(1 - rawT, 2.3);
    const curLen = t * totalLen;
    lineEl.style.strokeDashoffset = `${totalLen - curLen}`;

    const pt = lineEl.getPointAtLength(curLen);
    clipRect.setAttribute("width", Math.max(0, pt.x - padL).toFixed(1));
    halo.setAttribute("cx", pt.x.toFixed(1));
    halo.setAttribute("cy", pt.y.toFixed(1));
    runner.setAttribute("cx", pt.x.toFixed(1));
    runner.setAttribute("cy", pt.y.toFixed(1));

    // Interpolate live waste readout cleanly from y coordinate
    const liveWaste = maxY - ((pt.y - padT) / plotH) * (maxY - minY);
    if (livePill) livePill.textContent = `${liveWaste.toFixed(2)}% WASTE`;

    dots.forEach((dot, i) => {
      if (pt.x >= pts[i][0] - 2) {
        dot.style.opacity = "1";
        dot.style.transform = "scale(1)";
      }
    });

    if (rawT < 1) {
      state.frontierRaf = requestAnimationFrame(step);
    } else {
      state.frontierRaf = null;
      if (livePill) livePill.textContent = `${hist[hist.length - 1].waste.toFixed(2)}% WASTE`;
      traveler.style.opacity = "0";
      dots.forEach((dot) => {
        dot.style.opacity = "1";
        dot.style.transform = "scale(1)";
      });
    }
  }
  state.frontierRaf = requestAnimationFrame(step);
}

function renderShapesChart(mode = "static") {
  if (state.shapesRaf) {
    cancelAnimationFrame(state.shapesRaf);
    state.shapesRaf = null;
  }
  const svg = document.getElementById("chart-shapes");
  const top3 = DATA.submissions.slice(0, 3);
  const shapes = DATA.shape_order;
  const W = 1120;
  const H = 250;
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`);

  const startZero = !REDUCED_MOTION && (mode === "empty" || mode === "animate");

  const padL = 54;
  const padR = 20;
  const padT = 32;
  const padB = 54;
  const plotW = W - padL - padR;
  const plotH = H - padT - padB;
  const groupW = plotW / shapes.length;
  const maxArea = 65;

  let html = "";
  const modelFills = ["#1B4332", "#E07A5F", "#FFD166"];
  top3.forEach((s, idx) => {
    const lx = padL + idx * 215;
    html += `
      <rect x="${lx}" y="6" width="14" height="14" rx="4" fill="${modelFills[idx]}" stroke="#23150E" stroke-width="1.5" />
      <text x="${lx + 20}" y="17" font-size="12" font-weight="800" fill="#23150E">#${s.rank} ${escHtml(s.model.name)}</text>
    `;
  });

  [0, 20, 40, 60].forEach((tick) => {
    const y = padT + ((maxArea - tick) / maxArea) * plotH;
    html += `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="#DDD0C3" stroke-width="1" stroke-dasharray="3 3" />`;
    html += `<text x="${padL - 8}" y="${y + 4}" text-anchor="end" font-size="11" font-family="JetBrains Mono, monospace" fill="#5C473B">${tick}</text>`;
  });

  const baseY = padT + plotH;
  const barsMeta = [];
  shapes.forEach((nm, i) => {
    const gx = padL + i * groupW + 10;
    const bw = (groupW - 26) / top3.length;
    const unitArea = DATA.shapes[nm].area;
    top3.forEach((s, mIdx) => {
      const cnt = s.metrics.counts[nm];
      const totalA = cnt * unitArea;
      const bh = (totalA / maxArea) * plotH;
      const bx = gx + mIdx * (bw + 2);
      const by = baseY - bh;
      barsMeta.push({ bh, delay: i * 55 + mIdx * 65 });
      const initY = startZero ? baseY : by;
      const initH = startZero ? 0 : bh;
      const initOp = startZero ? 0 : 1;
      html += `
        <rect class="shape-bar" x="${bx.toFixed(1)}" y="${initY.toFixed(1)}" width="${bw.toFixed(1)}" height="${initH.toFixed(1)}" rx="4" fill="${modelFills[mIdx]}" stroke="#23150E" stroke-width="1.5" />
        <text class="shape-cnt" x="${(bx + bw / 2).toFixed(1)}" y="${(by - 5).toFixed(1)}" text-anchor="middle" font-size="10" font-weight="700" font-family="JetBrains Mono, monospace" fill="#23150E" opacity="${initOp}">${cnt}</text>
      `;
    });
    const cx = padL + i * groupW + groupW / 2;
    html += `
      <text x="${cx.toFixed(1)}" y="${baseY + 18}" text-anchor="middle" font-size="11" font-weight="800" fill="#23150E">${DATA.shapes[nm].en}</text>
      <text x="${cx.toFixed(1)}" y="${baseY + 33}" text-anchor="middle" font-size="10" font-family="JetBrains Mono, monospace" fill="#5C473B">${unitArea.toFixed(2)} cm²</text>
    `;
  });

  svg.innerHTML = html;
  if (mode !== "animate" || REDUCED_MOTION) return;

  const rects = [...svg.querySelectorAll(".shape-bar")];
  const cnts = [...svg.querySelectorAll(".shape-cnt")];
  const start = performance.now();
  const dur = 920;

  function tick(now) {
    let anyActive = false;
    barsMeta.forEach((bm, i) => {
      const elapsed = now - start - bm.delay;
      const p = Math.max(0, Math.min(1, elapsed / dur));
      if (p < 1) anyActive = true;
      const eased = 1 - Math.pow(1 - p, 3);
      const curH = bm.bh * eased;
      rects[i].setAttribute("y", (baseY - curH).toFixed(1));
      rects[i].setAttribute("height", curH.toFixed(1));
      cnts[i].setAttribute("opacity", p > 0.62 ? ((p - 0.62) / 0.38).toFixed(2) : "0");
    });
    if (anyActive) {
      state.shapesRaf = requestAnimationFrame(tick);
    } else {
      state.shapesRaf = null;
    }
  }
  state.shapesRaf = requestAnimationFrame(tick);
}

function setupScrollAnimations() {
  if (REDUCED_MOTION) return;
  const targets = [
    { key: "arena", el: document.getElementById("lb-body"), fn: () => animateLeaderboardBars() },
    {
      key: "inspector",
      el: document.getElementById("insp-svg"),
      fn: () => {
        if (!state.animTimer && !state.tourTimer) {
          renderInspector({ cascade: true, cascadeStepMs: 22 });
        }
      },
    },
    { key: "bars", el: document.getElementById("chart-bars"), fn: () => renderBarsChart("animate") },
    { key: "frontier", el: document.getElementById("chart-frontier"), fn: () => renderFrontierChart("animate") },
    { key: "shapes", el: document.getElementById("chart-shapes"), fn: () => renderShapesChart("animate") },
  ];

  function isComfortablyInView(el) {
    const vh = window.innerHeight || document.documentElement.clientHeight;
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) return false;
    // Wait until the element clears the mobile bottom bar / lower viewport edge
    const enterLine = r.height > vh * 0.72 ? vh * 0.68 : vh * 0.74;
    return r.top <= enterLine && r.bottom >= vh * 0.16;
  }

  function triggerIfReady(t) {
    if (!t || !t.el || state.seen[t.key]) return false;
    if (isComfortablyInView(t.el)) {
      state.seen[t.key] = true;
      t.fn();
      return true;
    }
    return false;
  }

  function checkVisible() {
    targets.forEach((t) => triggerIfReady(t));
  }

  if ("IntersectionObserver" in window) {
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (!entry.isIntersecting) return;
          const hit = targets.find((t) => t.el === entry.target);
          if (hit && triggerIfReady(hit)) {
            observer.unobserve(entry.target);
          }
        });
      },
      { threshold: [0.25, 0.45, 0.65], rootMargin: "0px 0px -18% 0px" }
    );
    targets.forEach((t) => { if (t.el) observer.observe(t.el); });
  }
  window.addEventListener("scroll", checkVisible, { passive: true });
  window.addEventListener("resize", checkVisible, { passive: true });
  window.addEventListener("orientationchange", () => setTimeout(checkVisible, 180), { passive: true });
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden) {
      clearPendingStamps(document);
      checkVisible();
    }
  });
  setTimeout(checkVisible, 140);
}

function wireEvents() {
  document.querySelectorAll("#category-filters .filter-chip").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("#category-filters .filter-chip").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      state.seen.arena = true;
      state.category = btn.dataset.cat;
      renderLeaderboard();
    });
  });

  document.querySelectorAll("#sort-controls .filter-chip").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("#sort-controls .filter-chip").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      state.seen.arena = true;
      state.sortBy = btn.dataset.sort;
      renderLeaderboard();
    });
  });

  document.getElementById("btn-animate").addEventListener("click", () => {
    state.seen.inspector = true;
    if (state.animTimer) {
      stopStampAnimation();
      state.visibleCount = null;
      renderInspector();
    } else {
      startStampAnimation();
    }
  });

  document.getElementById("btn-tour").addEventListener("click", () => {
    state.seen.inspector = true;
    if (state.tourTimer) {
      stopTour();
    } else {
      startFrontierTour();
    }
  });

  document.getElementById("btn-iced").addEventListener("click", (e) => {
    stopAllArenaAnimations();
    state.icedMode = !state.icedMode;
    e.currentTarget.classList.toggle("active", state.icedMode);
    renderInspector();
  });

  document.getElementById("btn-hatch").addEventListener("click", (e) => {
    stopAllArenaAnimations();
    state.showHatch = !state.showHatch;
    e.currentTarget.classList.toggle("active", state.showHatch);
    renderInspector();
  });

  document.getElementById("btn-labels").addEventListener("click", (e) => {
    stopAllArenaAnimations();
    state.showLabels = !state.showLabels;
    e.currentTarget.classList.toggle("active", state.showLabels);
    renderInspector();
  });

  document.getElementById("btn-reset").addEventListener("click", () => {
    stopAllArenaAnimations();
    state.visibleCount = null;
    renderInspector();
  });

  document.getElementById("insp-svg").addEventListener("click", (e) => {
    if (e.target && e.target.closest && e.target.closest(".piece-g")) return;
    const svgEl = document.getElementById("insp-svg");
    const hadPinned = svgEl.querySelectorAll(".piece-g.pinned").length > 0;
    if (hadPinned) {
      svgEl.querySelectorAll(".piece-g.pinned").forEach((el) => el.classList.remove("pinned"));
      document.getElementById("hover-readout").firstElementChild.textContent = DEFAULT_INSPECT_HINT;
    }
  });

  const streamBtn = document.getElementById("btn-stream-mode");
  streamBtn.addEventListener("click", () => {
    const on = document.body.classList.toggle("stream-mode");
    streamBtn.setAttribute("aria-pressed", String(on));
    streamBtn.textContent = on ? "Exit Stream View" : "Stream View";
  });

  const copyBtn = document.getElementById("btn-copy-cli");
  copyBtn.addEventListener("click", async () => {
    const text = document.getElementById("cli-snippet").textContent;
    try {
      await navigator.clipboard.writeText(text);
      copyBtn.textContent = "Copied!";
      setTimeout(() => { copyBtn.textContent = "Copy Commands"; }, 1800);
    } catch {
      copyBtn.textContent = "Select & Copy";
    }
  });

  const copyPromptBtn = document.getElementById("btn-copy-prompt");
  copyPromptBtn.addEventListener("click", async () => {
    const text = document.getElementById("agent-prompt-text").textContent;
    try {
      await navigator.clipboard.writeText(text);
      copyPromptBtn.textContent = "Copied!";
      setTimeout(() => { copyPromptBtn.textContent = "Copy Agent Prompt"; }, 1800);
    } catch {
      copyPromptBtn.textContent = "Select & Copy";
    }
  });
}

function bootArena() {
  document.getElementById("hover-readout").firstElementChild.textContent = DEFAULT_INSPECT_HINT;
  renderHero(true);
  renderLeaderboard();
  renderInspector();
  renderBarsChart(REDUCED_MOTION ? "static" : "empty");
  renderFrontierChart(REDUCED_MOTION ? "static" : "empty");
  renderShapesChart(REDUCED_MOTION ? "static" : "empty");
  setupScrollAnimations();
  wireEvents();
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", bootArena, { once: true });
} else {
  bootArena();
}
</script>
</body>
</html>
"""


CONSENT_BANNER_CSS = """
  /* Easter-egg /cookies/ banner (zero "cookie" substring in classes/IDs so consent blockers never hide the joke) */
  .dough-gate-backdrop {
    position: fixed;
    inset: 0;
    z-index: 120;
    display: flex;
    align-items: flex-end;
    justify-content: center;
    padding: 18px 16px max(20px, env(safe-area-inset-bottom));
    background: rgba(35, 21, 14, 0.34);
    backdrop-filter: blur(4px);
    -webkit-backdrop-filter: blur(4px);
    transition: opacity 0.24s ease, visibility 0.24s ease;
  }
  .dough-gate-backdrop.is-hidden {
    opacity: 0;
    visibility: hidden;
    pointer-events: none;
  }
  .dough-gate-card {
    width: min(760px, 100%);
    max-height: calc(100% - 8px);
    overflow-y: auto;
    background: var(--cream);
    color: var(--ink);
    border: 2.5px solid var(--ink);
    border-radius: 22px;
    box-shadow: 6px 6px 0 var(--ink);
    padding: 22px 24px 20px;
    transform: translateY(0);
    transition: transform 0.26s cubic-bezier(0.22, 1, 0.36, 1);
  }
  .dough-gate-backdrop.is-hidden .dough-gate-card {
    transform: translateY(20px);
  }
  .dough-gate-kicker {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 4px 10px;
    border-radius: 999px;
    background: var(--butter);
    border: 1.5px solid var(--ink);
    font-family: var(--font-mono);
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.04em;
    text-transform: uppercase;
  }
  .dough-gate-title {
    margin: 12px 0 6px;
    font-size: clamp(22px, 3vw, 28px);
    line-height: 1.1;
    letter-spacing: -0.025em;
    font-weight: 800;
  }
  .dough-gate-copy {
    margin: 0 0 14px;
    font-size: 14.5px;
    line-height: 1.5;
    color: var(--ink-muted);
    max-width: 66ch;
  }
  .dough-gate-copy strong { color: var(--ink); }
  .dough-gate-tray {
    display: grid;
    grid-template-columns: repeat(10, minmax(0, 1fr));
    gap: 6px;
    padding: 12px 10px 10px;
    margin: 0 0 16px;
    background: #F4EBDD;
    border: 1.5px solid var(--ink);
    border-radius: 16px;
  }
  .dough-gate-item {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 4px;
    min-width: 0;
  }
  .dough-gate-svg {
    width: 100%;
    max-width: 56px;
    aspect-ratio: 1 / 1;
    display: block;
    filter: drop-shadow(0 2px 0 rgba(35, 21, 14, 0.16));
    transition: transform 0.2s cubic-bezier(0.34, 1.56, 0.64, 1);
  }
  .dough-gate-item:hover .dough-gate-svg {
    transform: translateY(-4px) scale(1.12);
  }
  .dough-gate-lbl {
    font-family: var(--font-mono);
    font-size: 9px;
    line-height: 1.15;
    font-weight: 700;
    color: var(--ink-muted);
    text-align: center;
    max-width: 100%;
  }
  .dough-gate-actions {
    display: flex;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
  }
  .dough-gate-btn {
    appearance: none;
    font-family: var(--font-sans);
    font-size: 14px;
    font-weight: 800;
    padding: 11px 16px;
    border-radius: 12px;
    border: 2px solid var(--ink);
    cursor: pointer;
    transition: transform 0.12s ease, box-shadow 0.12s ease, background 0.12s ease;
  }
  .dough-gate-btn:hover { transform: translate(-1px, -1px); }
  .dough-gate-btn:active { transform: translate(1px, 1px); }
  .dough-gate-btn-primary {
    background: var(--pine);
    color: var(--cream);
    box-shadow: 3px 3px 0 var(--ink);
  }
  .dough-gate-btn-secondary {
    background: var(--butter);
    color: var(--ink);
    box-shadow: 3px 3px 0 var(--ink);
  }
  .dough-gate-btn-ghost {
    background: transparent;
    color: var(--ink-muted);
    border-style: dashed;
  }
  .dough-gate-btn-ghost:hover {
    color: var(--ink);
    background: #F4EBDD;
  }
  .dough-gate-foot {
    margin-top: 10px;
    font-family: var(--font-mono);
    font-size: 11px;
    color: var(--ink-muted);
    display: flex;
    justify-content: space-between;
    gap: 10px;
    flex-wrap: wrap;
  }
  .dough-gate-reopen {
    position: fixed;
    right: 16px;
    bottom: max(16px, env(safe-area-inset-bottom));
    z-index: 110;
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 9px 14px;
    border-radius: 999px;
    background: var(--butter);
    color: var(--ink);
    border: 2px solid var(--ink);
    box-shadow: 3px 3px 0 var(--ink);
    font-family: var(--font-mono);
    font-size: 12px;
    font-weight: 700;
    cursor: pointer;
    transition: transform 0.14s ease, opacity 0.2s ease, visibility 0.2s ease;
  }
  .dough-gate-reopen:hover { transform: translate(-1px, -1px); }
  .dough-gate-reopen.is-hidden {
    opacity: 0;
    visibility: hidden;
    pointer-events: none;
  }
  .dough-gate-reopen.is-empty {
    background: var(--pine);
    color: var(--cream);
  }
  @media (max-width: 720px) {
    .dough-gate-card {
      padding: 18px 16px 16px;
      border-radius: 18px;
    }
    .dough-gate-tray {
      grid-template-columns: repeat(5, minmax(0, 1fr));
      gap: 8px 6px;
      padding: 10px 8px;
    }
    .dough-gate-actions {
      flex-direction: column;
      align-items: stretch;
    }
    .dough-gate-btn {
      width: 100%;
      text-align: center;
    }
    .dough-gate-reopen {
      left: 12px;
      right: 12px;
      justify-content: center;
    }
  }
"""

CONSENT_BANNER_HTML = """
<div class="dough-gate-backdrop" id="dough-gate" role="dialog" aria-modal="true" aria-labelledby="dough-gate-title">
  <div class="dough-gate-card">
    <span class="dough-gate-kicker">EU-Grade Bakery Compliance &middot; 0 Trackers &middot; 37 Actual Cookies</span>
    <h2 class="dough-gate-title" id="dough-gate-title">Accept cookies to load the cookie animation</h2>
    <p class="dough-gate-copy">
      This site sets <strong>zero tracking cookies, zero ad pixels, and zero analytics</strong>.
      It only loads <strong>37 calibrated gingerbread cookies</strong> packed into a 362.93 cm&sup2; dough sheet in rigid SE(2).
      We can only run the cookie stamping animation if you accept the cookies.
    </p>
    <div class="dough-gate-tray" id="dough-gate-tray" aria-label="Preview of the 10 calibrated gingerbread cutters"></div>
    <div class="dough-gate-actions">
      <button type="button" class="dough-gate-btn dough-gate-btn-primary" id="btn-gate-all">Accept All 37 Cookies</button>
      <button type="button" class="dough-gate-btn dough-gate-btn-secondary" id="btn-gate-essential">Essential Only (21 Cookies)</button>
      <button type="button" class="dough-gate-btn dough-gate-btn-ghost" id="btn-gate-reject">Reject All (0 Cookies)</button>
    </div>
    <div class="dough-gate-foot">
      <span>10 calibrated cutters &middot; 0.10 mm min gap &middot; exact-Q verified</span>
      <a href="../" style="color:var(--pine);font-weight:700;text-decoration:underline;">Skip to main Arena &rarr;</a>
    </div>
  </div>
</div>
<button type="button" class="dough-gate-reopen is-hidden" id="dough-gate-reopen">Cookie Settings</button>
"""

CONSENT_BANNER_JS = """
const TRAY_UPRIGHT_DEG = {
  Lebkuchenmann: 90,
  Sternschnuppe: 0,
  Tannenbaum: 90,
  Schwein: 0,
  Glocke: 0,
  Stern: 0,
  Hahn: 180,
  Zuckerstange: 0,
  Engel: 180,
  Schaf: 90,
};

let gateChoice = "pending";

function renderGateTray() {
  const tray = document.getElementById("dough-gate-tray");
  if (!tray) return;
  tray.innerHTML = DATA.shape_order
    .map((nm, sIdx) => {
      const sh = DATA.shapes[nm];
      const localD = SHAPE_LOCAL_D[nm];
      const rot = TRAY_UPRIGHT_DEG[nm] || 0;
      const cid = `gate-cl-${sIdx}`;
      return `
        <div class="dough-gate-item" title="${escHtml(sh.en)} · ${sh.area.toFixed(2)} cm²">
          <svg class="dough-gate-svg" xmlns="${SVG_NS}" viewBox="-2.9 -2.9 5.8 5.8" role="img" aria-label="${escHtml(sh.en)}">
            <defs><clipPath id="${cid}"><path d="${localD}" /></clipPath></defs>
            <g transform="rotate(${rot})">
              <path d="${localD}" fill="#BC6C32" />
              <g clip-path="url(#${cid})">
                <path d="${localD}" transform="scale(0.86)" fill="${sh.color}" stroke="#FFFDF8" stroke-width="0.08" stroke-linejoin="round" />
                ${sh.art}
              </g>
              <path d="${localD}" fill="none" stroke="#3F1C09" stroke-width="0.12" stroke-linejoin="round" />
            </g>
          </svg>
          <span class="dough-gate-lbl">${escHtml(sh.en)}</span>
        </div>
      `;
    })
    .join("");
}

function renderEmptyConsentSheets(modeLabel, heroStatsText, inspMetaText) {
  const best = DATA.submissions[0];
  const s = getSelectedSubmission();
  document.getElementById("ticker-sota").textContent = "0.00% UTIL / 100.00% WASTE (CONSENT REQUIRED)";
  document.getElementById("hero-util").textContent = "0.00%";
  document.getElementById("hero-waste").textContent = "100.00%";
  document.getElementById("hero-pieces").textContent = "0";
  document.getElementById("hero-models").textContent = String(DATA.submissions.length);
  document.getElementById("hero-proof").textContent = modeLabel;
  document.getElementById("hero-card-model").textContent = "Bare Rolled Dough Sheet";
  document.getElementById("hero-card-stats").textContent = heroStatsText;
  renderDoughSVG(document.getElementById("hero-svg"), best, {
    interactive: false,
    visibleCount: 0,
    icedMode: true,
    showHatch: true,
    showLabels: false,
    cascade: false,
  });

  document.getElementById("insp-name").textContent = "No Cookies Accepted";
  document.getElementById("insp-meta").textContent = inspMetaText;
  document.getElementById("insp-util-pill").textContent = "0.00% UTIL";
  document.getElementById("insp-gap-readout").textContent = "0 cookies · 362.93 cm² scrap dough";
  renderDoughSVG(document.getElementById("insp-svg"), s, {
    interactive: true,
    visibleCount: 0,
    icedMode: state.icedMode,
    showHatch: state.showHatch,
    showLabels: state.showLabels,
    cascade: false,
  });
  const zeros = {};
  DATA.shape_order.forEach((nm) => { zeros[nm] = 0; });
  renderCountsGrid(zeros);
}

function openDoughGate() {
  document.getElementById("dough-gate").classList.remove("is-hidden");
  document.getElementById("dough-gate-reopen").classList.add("is-hidden");
}

function closeDoughGate(pillText, isEmpty = false) {
  document.getElementById("dough-gate").classList.add("is-hidden");
  const pill = document.getElementById("dough-gate-reopen");
  pill.textContent = pillText;
  pill.classList.toggle("is-empty", isEmpty);
  pill.classList.remove("is-hidden");
}

function applyGateChoice(choice) {
  gateChoice = choice;
  stopAllArenaAnimations();

  if (choice === "all") {
    state.selectedSlug = DATA.submissions[0].model.slug;
    state.visibleCount = null;
    state.seen.inspector = true;
    closeDoughGate("Cookies: 37/37 Accepted · Preferences", false);
    renderLeaderboard();
    renderHero(true);
    renderInspector({ cascade: true, cascadeStepMs: 18 });
    return;
  }

  if (choice === "essential") {
    const human =
      DATA.submissions.find((sub) => sub.model.slug === "naive-human-grid") ||
      DATA.submissions[DATA.submissions.length - 1];
    const m = human.metrics;
    state.selectedSlug = human.model.slug;
    state.visibleCount = null;
    state.seen.inspector = true;
    closeDoughGate("Essential Only: 21 Cookies (58.49% Scrap) · Upgrade to 37", false);
    renderLeaderboard();

    const doAnim = shouldAnimate();
    document.getElementById("ticker-sota").textContent =
      `${m.utilization_pct.toFixed(2)}% UTIL / ${m.waste_pct.toFixed(2)}% WASTE (ESSENTIAL ONLY)`;
    if (doAnim) {
      countUp(document.getElementById("hero-util"), m.utilization_pct, "%", 2, 750);
      countUp(document.getElementById("hero-waste"), m.waste_pct, "%", 2, 750);
      countUp(document.getElementById("hero-pieces"), m.n_pieces, "", 0, 680);
      countUp(document.getElementById("hero-models"), DATA.submissions.length, "", 0, 500);
    } else {
      document.getElementById("hero-util").textContent = `${m.utilization_pct.toFixed(2)}%`;
      document.getElementById("hero-waste").textContent = `${m.waste_pct.toFixed(2)}%`;
      document.getElementById("hero-pieces").textContent = String(m.n_pieces);
      document.getElementById("hero-models").textContent = String(DATA.submissions.length);
    }
    document.getElementById("hero-proof").textContent = "ESSENTIAL ONLY";
    document.getElementById("hero-card-model").textContent = "Essential Cookies Only (Human Grid)";
    document.getElementById("hero-card-stats").textContent =
      `${m.figures_area_cm2.toFixed(2)} / ${m.dough_area_cm2.toFixed(2)} cm² · ${m.n_pieces} essential cookies · 58.49% scrap`;
    renderDoughSVG(document.getElementById("hero-svg"), human, {
      interactive: false,
      icedMode: true,
      showHatch: true,
      showLabels: false,
      cascade: doAnim,
      cascadeStepMs: 28,
    });
    renderInspector({ cascade: true, cascadeStepMs: 24 });
    return;
  }

  // choice === "none"
  state.visibleCount = 0;
  state.seen.inspector = true;
  closeDoughGate("0 Cookies Loaded · Reconsider Cookies", true);
  renderEmptyConsentSheets(
    "0 COOKIES LOADED",
    "0.00 / 362.93 cm² · 0 cookies · enjoy your unbaked scrap dough",
    "You rejected all cookies. Click 'Reconsider Cookies' below to run the animation."
  );
}

function bootCookiesEasterEgg() {
  document.getElementById("hover-readout").firstElementChild.textContent = DEFAULT_INSPECT_HINT;
  state.seen.inspector = true; // Prevent scroll-reveal from bypassing cookie consent
  renderLeaderboard();
  renderGateTray();
  renderEmptyConsentSheets(
    "CONSENT REQUIRED",
    "0.00 / 362.93 cm² · 0 cookies · accept cookies to run animation",
    "Accept cookies in the banner to load the stamping animation."
  );
  renderBarsChart(REDUCED_MOTION ? "static" : "empty");
  renderFrontierChart(REDUCED_MOTION ? "static" : "empty");
  renderShapesChart(REDUCED_MOTION ? "static" : "empty");
  setupScrollAnimations();
  wireEvents();

  document.getElementById("btn-gate-all").addEventListener("click", () => applyGateChoice("all"));
  document.getElementById("btn-gate-essential").addEventListener("click", () => applyGateChoice("essential"));
  document.getElementById("btn-gate-reject").addEventListener("click", () => applyGateChoice("none"));
  document.getElementById("dough-gate-reopen").addEventListener("click", openDoughGate);

  // If user tries to trigger Stamp Sequence while cookies are rejected, politely reopen the banner
  document.getElementById("btn-animate").addEventListener("click", (e) => {
    if (gateChoice === "pending" || gateChoice === "none") {
      e.stopImmediatePropagation();
      openDoughGate();
    }
  }, true);

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && gateChoice !== "pending") {
      document.getElementById("dough-gate").classList.add("is-hidden");
      document.getElementById("dough-gate-reopen").classList.remove("is-hidden");
    }
  });
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", bootCookiesEasterEgg, { once: true });
} else {
  bootCookiesEasterEgg();
}
"""


def render_cookies_easter_egg_html(base_html: str) -> str:
    """Build the /cookies/ easter-egg page with a gingerbread cookie-consent banner."""
    html = base_html
    replacements = [
        (
            "<title>Gingerbread Bench — Non-Convex 2D Nesting AI Arena</title>",
            "<title>Gingerbread Bench — Accept Cookies to Load Cookie Animation</title>",
        ),
        (
            '<link rel="canonical" href="https://gingerbreadbench.com/" />',
            '<link rel="canonical" href="https://gingerbreadbench.com/cookies/" />',
        ),
        (
            '<link rel="icon" type="image/svg+xml" href="favicon.svg" />',
            '<link rel="icon" type="image/svg+xml" href="../favicon.svg" />',
        ),
        (
            '<link rel="apple-touch-icon" sizes="180x180" href="apple-touch-icon.png" />',
            '<link rel="apple-touch-icon" sizes="180x180" href="../apple-touch-icon.png" />',
        ),
        (
            '<link rel="manifest" href="manifest.webmanifest" />',
            '<link rel="manifest" href="../manifest.webmanifest" />',
        ),
        (
            'href="paper/gingerbread_bench.pdf"',
            'href="../paper/gingerbread_bench.pdf"',
        ),
        (
            'href="leaderboard.json"',
            'href="../leaderboard.json"',
        ),
    ]
    for old, new in replacements:
        assert old in html, f"Expected pattern not found for /cookies/ page: {old}"
        html = html.replace(old, new)

    assert "</style>" in html
    html = html.replace("</style>", CONSENT_BANNER_CSS + "</style>", 1)

    assert "<footer>" in html
    html = html.replace("<footer>", CONSENT_BANNER_HTML + "\n<footer>", 1)

    boot_block = (
        'if (document.readyState === "loading") {\n'
        '  document.addEventListener("DOMContentLoaded", bootArena, { once: true });\n'
        "} else {\n"
        "  bootArena();\n"
        "}"
    )
    assert boot_block in html, "Expected bootArena block not found"
    html = html.replace(boot_block, CONSENT_BANNER_JS.strip(), 1)
    return html


def inline_json(value: Any) -> str:
    escapes = str.maketrans({"<": r"\u003c", ">": r"\u003e", "&": r"\u0026"})
    return json.dumps(value, ensure_ascii=True, allow_nan=False, separators=(",", ":")).translate(escapes)


def build_leaderboard_json(payload: dict[str, Any]) -> bytes:
    """Compact machine-readable leaderboard feed (docs/leaderboard.json)."""
    feed = {
        "schema_version": "1.0",
        "benchmark": "gingerbread-bench-v2.0",
        "dough_area_cm2": payload["dough"]["area_cm2"],
        "radius_cm": payload["dough"]["radius_cm"],
        "entries": [
            {
                "rank": s["rank"],
                "model": s["model"],
                "run": s["run"],
                "metrics": s["metrics"],
                "submission_path": s.get("submission_path"),
            }
            for s in payload["submissions"]
        ],
    }
    return (json.dumps(feed, indent=2, ensure_ascii=True) + "\n").encode("utf-8")


def _sync_docs_papers(docs_dir: Path) -> None:
    paper_dir = ROOT / "paper"
    dst_dir = docs_dir / "paper"
    dst_dir.mkdir(parents=True, exist_ok=True)
    src = paper_dir / "gingerbread_bench.pdf"
    if src.is_file():
        shutil.copy2(src, dst_dir / "gingerbread_bench.pdf")
    de_pdf = dst_dir / "gingerbread_bench_de.pdf"
    if de_pdf.exists():
        de_pdf.unlink()


def build_site(output_path: Path | None = None, run_sat: bool = True, check_only: bool = False) -> Path:
    if not run_sat and output_path is None and not check_only:
        raise ValueError("--skip-sat requires an explicit --out for a preview")
    out = output_path or (ROOT / "docs" / "index.html")
    payload = build_payload(run_sat=run_sat)
    base_html = HTML_TEMPLATE.replace("__ARENA_DATA_JSON__", inline_json(payload))
    html = base_html.encode("utf-8")
    cookies_bytes = render_cookies_easter_egg_html(base_html).encode("utf-8") if output_path is None else None
    cookies_path = out.parent / "cookies" / "index.html"
    lb_bytes = build_leaderboard_json(payload) if output_path is None else None
    lb_path = out.parent / "leaderboard.json"
    if check_only:
        if not out.is_file() or out.read_bytes() != html:
            raise ValueError(f"{out} differs from a fresh build. Regenerate it with build_site.py.")
        if cookies_bytes is not None and (not cookies_path.is_file() or cookies_path.read_bytes() != cookies_bytes):
            raise ValueError(f"{cookies_path} differs from a fresh build. Regenerate it with build_site.py.")
        if lb_bytes is not None and (not lb_path.is_file() or lb_path.read_bytes() != lb_bytes):
            raise ValueError(f"{lb_path} differs from a fresh build. Regenerate it with build_site.py.")
    else:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(html)
        if cookies_bytes is not None:
            cookies_path.parent.mkdir(parents=True, exist_ok=True)
            cookies_path.write_bytes(cookies_bytes)
        if lb_bytes is not None:
            lb_path.write_bytes(lb_bytes)
            _sync_docs_papers(out.parent)
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Gingerbread Bench Arena site.")
    parser.add_argument("--out", type=Path, default=None, help="Output HTML path (default: docs/index.html).")
    parser.add_argument("--check", action="store_true", help="Compare the generated HTML with the output file byte for byte.")
    parser.add_argument("--skip-sat", action="store_true", help="Skip exact-Q SAT (local UI iteration only).")
    args = parser.parse_args()

    try:
        out = build_site(output_path=args.out, run_sat=not args.skip_sat, check_only=args.check)
    except ValueError as exc:
        parser.exit(1, f"{exc}\n")
    if args.check:
        print("Arena site check PASSED.")
    else:
        size_kb = out.stat().st_size / 1024.0
        print(f"Built {out} ({size_kb:.1f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
