"""CLI entrypoint to run the reproducible Gingerbread Bench v0.2 Auto-Research suite."""

from __future__ import annotations

import json
import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from gingerbread_bench.optimizer import run_full_autoresearch
from gingerbread_bench.shapes import NAMES, SHAPES, transform_poly, poly_poly_min_dist
from gingerbread_bench.dough import PROFILES


def verify_solution_strict(
    sol: dict,
    clearance_cm: float,
    margin_cm: float,
    label: str,
    min_copies: int = 1,
) -> None:
    """Assert mathematical validity of a packing solution (zero overlap, d_min, edge margin, n_i >= min_copies)."""
    pls = sol["placements"]
    counts = {nm: 0 for nm in NAMES}
    for p in pls:
        counts[p[0]] += 1
    lacking = {nm: c for nm, c in counts.items() if c < min_copies}
    assert not lacking, f"[{label}] Shapes below min_copies={min_copies}: {lacking}"

    polys = [transform_poly(SHAPES[p[0]]["verts"], p[1], p[2], p[3]) for p in pls]
    n = len(polys)
    min_d = 1e9
    for i in range(n):
        for j in range(i + 1, n):
            d = poly_poly_min_dist(polys[i], polys[j])
            if d < min_d:
                min_d = d
    assert min_d >= clearance_cm - 1e-3, f"[{label}] Clearance violation: min_d={min_d:.4f} < {clearance_cm:.4f}"

    profile = PROFILES[sol["profile"]]
    all_pts = np.vstack(polys)
    min_edge = profile.exact_min_edge_margin(all_pts, sol["a"], sol["b"], n_boundary=320)
    assert min_edge >= margin_cm - 1e-2, f"[{label}] Edge margin violation: min_edge={min_edge:.4f} < {margin_cm:.4f}"
    print(f"  [VERIFIED] {label:20s}: N={n:2d} | min(n_i)={min(counts.values())} | max(n_i)={max(counts.values())} | min_d={min_d*10:.2f} mm | min_edge={min_edge*10:.2f} mm | ρ={sol['waste_pct']:.2f}%")


def main() -> None:
    results = run_full_autoresearch()
    cl = results["clearance_cm"]
    mg = results["margin_cm"]

    print("\n=== MATHEMATICAL VERIFICATION ===")
    verify_solution_strict(results["naive_sheet"], cl, mg, "naive_sheet", min_copies=1)
    verify_solution_strict(results["full_sheet"], cl, mg, "full_sheet_organic", min_copies=2)
    verify_solution_strict(results["ablation_sheet"]["squircle"], cl, mg, "ablation_squircle", min_copies=2)
    verify_solution_strict(results["ablation_sheet"]["ellipse"], cl, mg, "ablation_ellipse", min_copies=2)
    verify_solution_strict(results["compact_10"], cl, mg, "compact_10_organic", min_copies=1)

    out_dir = ROOT / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / "benchmark_results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    with open(out_dir / "autoresearch_log.json", "w", encoding="utf-8") as f:
        json.dump(results["research_log"], f, indent=2, ensure_ascii=False)
    print(f"\nSaved results to {out_dir}")


if __name__ == "__main__":
    main()
