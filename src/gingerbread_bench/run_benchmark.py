"""CLI entrypoint to run the reproducible Gingerbread Bench v0.2 Auto-Research suite."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from gingerbread_bench.optimizer import polygon_clearances, run_full_autoresearch
from gingerbread_bench.shapes import DEFAULT_CLEARANCE_CM, DEFAULT_MARGIN_CM, NAMES, SHAPES, transform_poly
from gingerbread_bench.dough import PROFILES


def verify_solution_strict(
    sol: dict,
    clearance_cm: float,
    margin_cm: float,
    label: str,
    min_copies: int = 1,
    max_copies: int = 6,
) -> None:
    """Assert mathematical validity of a packing solution (zero overlap, d_min, edge margin, n_i >= min_copies)."""
    pls = sol["placements"]
    counts = {nm: 0 for nm in NAMES}
    for p in pls:
        counts[p[0]] += 1
    if any(not min_copies <= c <= max_copies for c in counts.values()):
        raise ValueError(f"[{label}] Counts outside [{min_copies}, {max_copies}]: {counts}")

    polys = [transform_poly(SHAPES[p[0]]["verts"], p[1], p[2], p[3]) for p in pls]
    n = len(polys)
    min_d, min_edge = polygon_clearances(polys, PROFILES[sol["profile"]], sol["a"], sol["b"])
    if not min_d >= max(DEFAULT_CLEARANCE_CM, clearance_cm):
        raise ValueError(f"[{label}] Pairwise clearance too small: {min_d:.8f} cm")
    if not min_edge >= max(DEFAULT_MARGIN_CM, margin_cm):
        raise ValueError(f"[{label}] Boundary clearance too small: {min_edge:.8f} cm")
    print(f"  [VERIFIED] {label:20s}: N={n:2d} | min(n_i)={min(counts.values())} | max(n_i)={max(counts.values())} | min_d={min_d*10:.2f} mm | min_edge={min_edge*10:.2f} mm | ρ={sol['waste_pct']:.2f}%")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    target = parser.add_mutually_exclusive_group()
    target.add_argument("--out-dir", type=Path, help="Output directory (default: results/runs/<UTC timestamp>).")
    target.add_argument("--overwrite-published", action="store_true", help="Replace the two published result files.")
    args = parser.parse_args()
    published = ROOT / "results"
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    out_dir = published if args.overwrite_published else args.out_dir or published / "runs" / stamp
    if not args.overwrite_published and out_dir.resolve() == published.resolve():
        parser.error("Writing published results requires --overwrite-published.")

    names = ("benchmark_results.json", "autoresearch_log.json")
    if not args.overwrite_published and any((out_dir / name).exists() for name in names):
        parser.error(f"Result files already exist in {out_dir}. Choose a fresh output directory.")

    results = run_full_autoresearch()
    cl = results["clearance_cm"]
    mg = results["margin_cm"]

    print("\n=== MATHEMATICAL VERIFICATION ===")
    verify_solution_strict(results["naive_sheet"], cl, mg, "naive_sheet", min_copies=1)
    verify_solution_strict(results["full_sheet"], cl, mg, "full_sheet_organic", min_copies=2)
    for name, sheet in results["ablation_sheet"].items():
        verify_solution_strict(sheet, cl, mg, f"ablation_{name}", min_copies=2)
    verify_solution_strict(results["compact_10"], cl, mg, "compact_10_organic", max_copies=1)

    out_dir.mkdir(parents=True, exist_ok=True)
    for name, data in zip(names, (results, results["research_log"])):
        path = out_dir / name
        with path.open("w" if args.overwrite_published else "x", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    print(f"\nSaved results to {out_dir}")


if __name__ == "__main__":
    main()
