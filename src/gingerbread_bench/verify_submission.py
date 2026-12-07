"""Canonical submission verifier for the Gingerbread Bench Arena.

Verifies any `submissions/<org>/<model>/submission.json` file against all six
immutable benchmark rules from raw SE(2) placements (never trusting self-reported
metrics):

  1. Fixed empirical dough domain: IMG_0777 K=6 polar Fourier contour at R = 10.70 cm
     (exact Parseval area 362.932636 cm^2).
  2. Valid rigid SE(2) poses (no reflections, finite x/y/theta, valid calibrated shapes).
  3. Balanced shape multiplicity: every one of the 10 shapes appears 2 <= n_i <= 6 times.
  4. Pairwise non-overlap clearance: exact polygon-polygon distance >= 0.01 cm (0.10 mm)
     across all n*(n-1)/2 pairs.
  5. Whole-polygon boundary containment: exact polygon-edge to dough-boundary clearance
     >= 0.02 cm (0.20 mm) across all 320 empirical boundary segments.
  6. Exact-rational Q SAT certificate: ear-clip triangulates all placed polygons at
     10^-6 cm rational precision and proves strict separating hyperplanes in Q^3 for
     every single pair of cookies.

Usage:
  python3 src/gingerbread_bench/verify_submission.py submissions/anthropic/claude-fable-5-2/submission.json
  python3 src/gingerbread_bench/verify_submission.py --all
  python3 src/gingerbread_bench/verify_submission.py --all --json
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from gingerbread_bench.dough import ORGANIC_DOUGH
from gingerbread_bench.export_lean_cert import (
    ear_clip_triangulate,
    find_exact_separating_line_q,
    to_rat,
)
from gingerbread_bench.shapes import (
    DEFAULT_CLEARANCE_CM,
    DEFAULT_MARGIN_CM,
    NAMES,
    SHAPES,
    poly_poly_min_dist,
    transform_poly,
)

FIXED_RADIUS_CM: float = 10.70
MIN_COPIES: int = 2
MAX_COPIES: int = 6
N_BOUNDARY: int = 320
ALLOWED_CATEGORIES = {"frontier", "open-weights", "classical", "baseline"}

_TRIANGULATION_CACHE: dict[str, list[tuple[int, int, int]]] | None = None


def _get_triangulations() -> dict[str, list[tuple[int, int, int]]]:
    global _TRIANGULATION_CACHE
    if _TRIANGULATION_CACHE is None:
        tris_map: dict[str, list[tuple[int, int, int]]] = {}
        for nm in NAMES:
            verts = SHAPES[nm]["verts"]
            tris = ear_clip_triangulate(verts)
            tri_area = 0.0
            for ia, ib, ic in tris:
                a, b, c = verts[ia], verts[ib], verts[ic]
                tri_area += 0.5 * abs(
                    (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
                )
            if abs(tri_area - SHAPES[nm]["area"]) >= 1e-9:
                raise RuntimeError(f"Triangulation area mismatch for {nm}")
            tris_map[nm] = tris
        _TRIANGULATION_CACHE = tris_map
    return _TRIANGULATION_CACHE


@dataclass
class VerificationResult:
    path: Path
    ok: bool
    errors: list[str]
    model: dict[str, Any]
    run: dict[str, Any]
    n_pieces: int
    counts: dict[str, int]
    dough_area_cm2: float
    figures_area_cm2: float
    waste_area_cm2: float
    waste_pct: float
    utilization_pct: float
    min_dist_cm: float
    min_edge_cm: float
    sat_verified: bool
    aabb_pairs: int
    tri_sat_certs: int
    placements: list[list[Any]]

    def to_public_dict(self) -> dict[str, Any]:
        return {
            "path": str(self.path.relative_to(ROOT))
            if self.path.is_relative_to(ROOT)
            else str(self.path),
            "ok": self.ok,
            "errors": self.errors,
            "model": self.model,
            "run": self.run,
            "metrics": {
                "n_pieces": self.n_pieces,
                "counts": self.counts,
                "dough_area_cm2": self.dough_area_cm2,
                "figures_area_cm2": self.figures_area_cm2,
                "waste_area_cm2": self.waste_area_cm2,
                "waste_pct": self.waste_pct,
                "utilization_pct": self.utilization_pct,
                "min_dist_cm": self.min_dist_cm,
                "min_edge_cm": self.min_edge_cm,
                "sat_verified": self.sat_verified,
                "aabb_pairs": self.aabb_pairs,
                "tri_sat_certs": self.tri_sat_certs,
            },
            "placements": self.placements,
        }


def verify_exact_rational_sat(
    placements: list[list[Any]],
) -> tuple[bool, int, int, str | None]:
    """Prove pairwise disjointness over exact fractions.Fraction arithmetic."""
    triangulations = _get_triangulations()
    n = len(placements)
    placed_tris_q: list[list[tuple[tuple[Fraction, Fraction], ...]]] = []
    bboxes_q: list[tuple[Fraction, Fraction, Fraction, Fraction]] = []

    for nm, tx, ty, th in placements:
        poly = transform_poly(SHAPES[nm]["verts"], float(tx), float(ty), float(th))
        pts_q = [(to_rat(float(x)), to_rat(float(y))) for x, y in poly]
        xs = [p[0] for p in pts_q]
        ys = [p[1] for p in pts_q]
        bboxes_q.append((min(xs), max(xs), min(ys), max(ys)))
        placed_tris_q.append(
            [(pts_q[ia], pts_q[ib], pts_q[ic]) for ia, ib, ic in triangulations[nm]]
        )

    aabb_seps = 0
    tri_seps = 0
    for i in range(n):
        minx_i, maxx_i, miny_i, maxy_i = bboxes_q[i]
        for j in range(i + 1, n):
            minx_j, maxx_j, miny_j, maxy_j = bboxes_q[j]
            if maxx_i < minx_j or maxx_j < minx_i or maxy_i < miny_j or maxy_j < miny_i:
                aabb_seps += 1
                continue
            for ta_idx, ta in enumerate(placed_tris_q[i]):
                for tb_idx, tb in enumerate(placed_tris_q[j]):
                    sep = find_exact_separating_line_q(ta, tb)
                    if sep is None:
                        return (
                            False,
                            aabb_seps,
                            tri_seps,
                            f"Exact-Q SAT failed for cookie pair ({i}, {j}) triangles ({ta_idx}, {tb_idx})",
                        )
                    tri_seps += 1
    return True, aabb_seps, tri_seps, None


def verify_submission_file(
    path: Path,
    run_sat: bool = True,
) -> VerificationResult:
    errors: list[str] = []
    raw = json.loads(path.read_text(encoding="utf-8"))

    if not isinstance(raw, dict):
        raise ValueError(f"{path}: root must be a JSON object")

    if raw.get("schema_version") != "1.0":
        errors.append(f"schema_version must be '1.0', got {raw.get('schema_version')!r}")

    model = raw.get("model")
    if not isinstance(model, dict):
        errors.append("missing 'model' object")
        model = {}
    else:
        for req in ("name", "slug", "provider", "category", "open_weights"):
            if req not in model:
                errors.append(f"model.{req} is required")
        cat = model.get("category")
        if cat not in ALLOWED_CATEGORIES:
            errors.append(
                f"model.category must be one of {sorted(ALLOWED_CATEGORIES)}, got {cat!r}"
            )
        if not isinstance(model.get("open_weights"), bool):
            errors.append("model.open_weights must be boolean")

    run = raw.get("run")
    if not isinstance(run, dict):
        errors.append("missing 'run' object")
        run = {}
    else:
        for req in ("submitted_date", "solver_summary", "hardware"):
            if not run.get(req):
                errors.append(f"run.{req} is required")

    placements = raw.get("placements")
    if not isinstance(placements, list) or len(placements) == 0:
        errors.append("placements must be a non-empty list of [shape, x, y, theta]")
        placements = []

    counts: dict[str, int] = {nm: 0 for nm in NAMES}
    polys: list[np.ndarray] = []
    figures_area = 0.0
    clean_placements: list[list[Any]] = []

    for idx, entry in enumerate(placements):
        if not isinstance(entry, (list, tuple)) or len(entry) != 4:
            errors.append(f"placement[{idx}] must be [name, x, y, theta]")
            continue
        nm, tx, ty, th = entry
        if nm not in SHAPES:
            errors.append(f"placement[{idx}] unknown shape {nm!r}")
            continue
        try:
            fx, fy, fth = float(tx), float(ty), float(th)
        except (TypeError, ValueError):
            errors.append(f"placement[{idx}] non-numeric pose")
            continue
        if not (math.isfinite(fx) and math.isfinite(fy) and math.isfinite(fth)):
            errors.append(f"placement[{idx}] non-finite pose")
            continue
        if not (-2.0 * math.pi - 1e-9 <= fth <= 2.0 * math.pi + 1e-9):
            errors.append(f"placement[{idx}] theta={fth} outside [-2pi, 2pi]")
        counts[nm] += 1
        figures_area += float(SHAPES[nm]["area"])
        polys.append(transform_poly(SHAPES[nm]["verts"], fx, fy, fth))
        clean_placements.append([nm, fx, fy, fth])

    for nm, c in counts.items():
        if c < MIN_COPIES or c > MAX_COPIES:
            errors.append(
                f"shape {nm} count={c} violates {MIN_COPIES} <= n_i <= {MAX_COPIES}"
            )

    dough_area = float(ORGANIC_DOUGH.exact_area(FIXED_RADIUS_CM, FIXED_RADIUS_CM))
    waste_area = dough_area - figures_area
    waste_pct = 100.0 * waste_area / dough_area
    utilization_pct = 100.0 * figures_area / dough_area

    # Exact all-pairs polygon clearance
    min_dist = float("inf")
    if len(polys) >= 2:
        for i in range(len(polys)):
            for j in range(i + 1, len(polys)):
                d = poly_poly_min_dist(polys[i], polys[j])
                if d < min_dist:
                    min_dist = d
    if min_dist < DEFAULT_CLEARANCE_CM - 1e-9:
        errors.append(
            f"min_dist_cm={min_dist:.6f} < required {DEFAULT_CLEARANCE_CM:.4f} cm"
        )

    # Exact whole-polygon boundary clearance against 320 empirical contour segments
    min_edge = (
        float(
            ORGANIC_DOUGH.exact_polygons_edge_margin(
                polys, FIXED_RADIUS_CM, FIXED_RADIUS_CM, n_boundary=N_BOUNDARY
            )
        )
        if polys
        else -1.0
    )
    if min_edge < DEFAULT_MARGIN_CM - 1e-9:
        errors.append(
            f"min_edge_cm={min_edge:.6f} < required {DEFAULT_MARGIN_CM:.4f} cm"
        )

    sat_ok = False
    aabb_pairs = 0
    tri_certs = 0
    if run_sat and not errors:
        sat_ok, aabb_pairs, tri_certs, sat_err = verify_exact_rational_sat(
            clean_placements
        )
        if not sat_ok:
            errors.append(sat_err or "Exact-Q SAT verification failed")

    return VerificationResult(
        path=path,
        ok=(len(errors) == 0),
        errors=errors,
        model=model,
        run=run,
        n_pieces=len(clean_placements),
        counts=counts,
        dough_area_cm2=dough_area,
        figures_area_cm2=figures_area,
        waste_area_cm2=waste_area,
        waste_pct=waste_pct,
        utilization_pct=utilization_pct,
        min_dist_cm=min_dist,
        min_edge_cm=min_edge,
        sat_verified=sat_ok,
        aabb_pairs=aabb_pairs,
        tri_sat_certs=tri_certs,
        placements=clean_placements,
    )


def discover_submissions(submissions_dir: Path | None = None) -> list[Path]:
    base = submissions_dir or (ROOT / "submissions")
    if not base.exists():
        return []
    return sorted(base.glob("*/*/submission.json"))


def _rank_key(r: VerificationResult) -> tuple[bool, float, str, float]:
    """Rank valid submissions by lowest waste, then earliest timestamp, then largest d_min."""
    ts = str(r.run.get("submitted_at") or r.run.get("submitted_date") or "9999-99-99")
    return (not r.ok, round(r.waste_pct, 9), ts, -r.min_dist_cm)


def verify_all_submissions(
    submissions_dir: Path | None = None,
    run_sat: bool = True,
) -> list[VerificationResult]:
    files = discover_submissions(submissions_dir)
    results = [verify_submission_file(p, run_sat=run_sat) for p in files]
    results.sort(key=_rank_key)
    return results


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Verify Gingerbread Bench Arena submissions."
    )
    parser.add_argument(
        "paths",
        nargs="*",
        type=Path,
        help="Submission JSON file(s) to verify.",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Verify all submissions/*/*/submission.json files.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit verified results as JSON.",
    )
    parser.add_argument(
        "--skip-sat",
        action="store_true",
        help="Skip exact-Q SAT check (local debugging only; never use in CI).",
    )
    args = parser.parse_args()

    targets: list[Path] = []
    if args.all:
        targets = discover_submissions()
        if not targets:
            print("No submissions found under submissions/*/*/submission.json", file=sys.stderr)
            return 1
    elif args.paths:
        targets = args.paths
    else:
        parser.print_help()
        return 2

    results = [verify_submission_file(p, run_sat=not args.skip_sat) for p in targets]
    results.sort(key=_rank_key)

    if args.json:
        print(json.dumps([r.to_public_dict() for r in results], indent=2))
    else:
        print(
            f"{'Rank':>4}  {'Model':<26} {'Cat':<12} {'Util %':>8} {'Waste %':>8} "
            f"{'Area cm2':>9} {'N':>3} {'d_min mm':>9} {'edge mm':>8} {'Q-SAT':>6}  Status"
        )
        print("-" * 116)
        for rank, r in enumerate(results, start=1):
            name = r.model.get("name", r.path.parent.name)[:26]
            cat = r.model.get("category", "?")[:12]
            sat_str = "PASS" if r.sat_verified else ("SKIP" if args.skip_sat else "FAIL")
            status = "OK" if r.ok else f"FAIL: {'; '.join(r.errors)}"
            print(
                f"{rank:>4}  {name:<26} {cat:<12} {r.utilization_pct:>8.4f} {r.waste_pct:>8.4f} "
                f"{r.figures_area_cm2:>9.4f} {r.n_pieces:>3d} {r.min_dist_cm*10:>9.4f} "
                f"{r.min_edge_cm*10:>8.4f} {sat_str:>6}  {status}"
            )

    return 0 if all(r.ok for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
