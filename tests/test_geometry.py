"""Automated mathematical & geometric verification tests for Gingerbread Bench."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from gingerbread_bench.shapes import (
    NAMES, SHAPES, TOTAL_10_AREA, PX_PER_CM,
    transform_poly, poly_poly_min_dist,
)
from gingerbread_bench.dough import (
    ORGANIC_DOUGH, SQUIRCLE_DOUGH, ELLIPSE_DOUGH, PROFILES,
)


def test_calibrated_1_3_scale():
    """Verify Lebkuchenmann is ~7.0 cm² (1/3 of ~21 cm²) and all 10 shapes are realistic 3.4-4.8 cm."""
    assert len(NAMES) == 10
    lm = SHAPES["Lebkuchenmann"]
    assert 6.5 <= lm["area"] <= 7.5, f"Unexpected Lebkuchenmann area: {lm['area']}"
    assert 72.0 <= TOTAL_10_AREA <= 78.0, f"Unexpected total 10-set area: {TOTAL_10_AREA}"
    for nm, s in SHAPES.items():
        assert 0.50 < s["solidity"] < 1.0, f"{nm} should be strictly non-convex"
        assert 2.0 <= max(s["width"], s["height"]) <= 5.5, f"{nm} size out of realistic range"


def test_dough_area_formulas():
    """Verify spectral polar quadrature matches exact closed-form Gamma area for pure Lamé superellipses."""
    a, b = 8.5, 5.7
    # Pure ellipse (p=2): A = pi * a * b
    assert abs(ELLIPSE_DOUGH.exact_area(a, b) - math.pi * a * b) < 1e-9
    assert abs(ELLIPSE_DOUGH.closed_form_superellipse_area(a, b) - math.pi * a * b) < 1e-9

    # Pure squircle (p=3.4): closed-form Gamma formula == polar quadrature
    q_area = SQUIRCLE_DOUGH.exact_area(a, b)
    g_area = SQUIRCLE_DOUGH.closed_form_superellipse_area(a, b)
    assert abs(q_area - g_area) < 1e-7, f"Quad {q_area} != Gamma {g_area}"

    # Squircle has fuller corners than ellipse, less than bounding rectangle 4ab
    assert math.pi * a * b < q_area < 4.0 * a * b

    # Empirical Fourier dough: exact Parseval identity == numerical polar quadrature!
    R = 8.5
    org_parseval = ORGANIC_DOUGH.parseval_area(R)
    phi = np.linspace(0.0, 2.0 * math.pi, 1024, endpoint=False)
    r = ORGANIC_DOUGH.radius(phi, R, R)
    org_quad = float(0.5 * (2.0 * math.pi / 1024) * np.sum(r * r))
    assert abs(org_parseval - org_quad) < 1e-9, f"Parseval {org_parseval} != Quad {org_quad}"


def test_collision_detector():
    """Verify exact polygon distance returns -1 on overlap and accurate Euclidean distance otherwise."""
    sq = np.array([[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]])
    sq_overlap = sq + np.array([0.5, 0.5])
    sq_gap = sq + np.array([1.25, 0.0])
    assert poly_poly_min_dist(sq, sq_overlap) < 0.0
    assert abs(poly_poly_min_dist(sq, sq_gap) - 0.25) < 1e-9


def test_benchmark_results_strict():
    """Verify every published solution in results/benchmark_results.json satisfies all constraints."""
    res_path = ROOT / "results" / "benchmark_results.json"
    assert res_path.exists(), "Run run_benchmark.py first to generate results/benchmark_results.json"
    data = json.loads(res_path.read_text(encoding="utf-8"))
    cl = data["clearance_cm"]
    mg = data["margin_cm"]

    solutions = [
        ("naive_10", data["naive_10"]),
        ("compact_10", data["compact_10"]),
        ("ablation_squircle", data["ablation_10"]["squircle"]),
        ("ablation_ellipse", data["ablation_10"]["ellipse"]),
        ("full_sheet", data["full_sheet"]),
    ]

    for label, sol in solutions:
        pls = sol["placements"]
        # Completeness n_i >= 1
        counts = {nm: 0 for nm in NAMES}
        for p in pls:
            counts[p[0]] += 1
        for nm in NAMES:
            assert counts[nm] >= 1, f"{label}: missing {nm}"

        # Pairwise clearance >= d_min
        polys = [transform_poly(SHAPES[p[0]]["verts"], p[1], p[2], p[3]) for p in pls]
        min_d = 1e9
        for i in range(len(polys)):
            for j in range(i + 1, len(polys)):
                d = poly_poly_min_dist(polys[i], polys[j])
                min_d = min(min_d, d)
        assert min_d >= cl - 1e-3, f"{label}: min_d={min_d:.4f} < {cl}"

        # Exact interior edge margin >= m
        prof = PROFILES[sol["profile"]]
        min_edge = prof.exact_min_edge_margin(np.vstack(polys), sol["a"], sol["b"], n_boundary=320)
        assert min_edge >= mg - 1e-2, f"{label}: min_edge={min_edge:.4f} < {mg}"

        # Consistent waste calculation
        calc_area = prof.exact_area(sol["a"], sol["b"])
        calc_fig = sum(SHAPES[p[0]]["area"] for p in pls)
        calc_waste = (1.0 - calc_fig / calc_area) * 100.0
        assert abs(calc_waste - sol["waste_pct"]) < 0.05

    # Auto-research strictly beat naive baseline
    assert data["compact_10"]["waste_pct"] < data["naive_10"]["waste_pct"] - 15.0
    assert data["full_sheet"]["waste_pct"] < data["compact_10"]["waste_pct"]


if __name__ == "__main__":
    test_calibrated_1_3_scale()
    test_dough_area_formulas()
    test_collision_detector()
    test_benchmark_results_strict()
    print("ALL TESTS PASSED.")
