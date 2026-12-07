"""Automated mathematical & geometric verification tests for Gingerbread Bench v0.2."""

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
    NAMES, SHAPES, TOTAL_10_AREA, transform_poly, poly_poly_min_dist,
)
from gingerbread_bench.dough import (
    ORGANIC_DOUGH, SQUIRCLE_DOUGH, ELLIPSE_DOUGH, PROFILES,
)


def test_calibrated_1_3_scale():
    assert len(NAMES) == 10
    lm = SHAPES["Lebkuchenmann"]
    assert 6.5 <= lm["area"] <= 7.5, f"Unexpected Lebkuchenmann area: {lm['area']}"
    assert 72.0 <= TOTAL_10_AREA <= 78.0
    for nm, s in SHAPES.items():
        assert 0.50 < s["solidity"] < 1.0
        assert 2.0 <= max(s["width"], s["height"]) <= 5.5


def test_dough_area_formulas():
    a, b = 8.5, 5.7
    assert abs(ELLIPSE_DOUGH.exact_area(a, b) - math.pi * a * b) < 1e-9
    assert abs(ELLIPSE_DOUGH.closed_form_superellipse_area(a, b) - math.pi * a * b) < 1e-9

    q_area = SQUIRCLE_DOUGH.exact_area(a, b)
    g_area = SQUIRCLE_DOUGH.closed_form_superellipse_area(a, b)
    assert abs(q_area - g_area) < 1e-7
    assert math.pi * a * b < q_area < 4.0 * a * b

    R = 10.7
    org_parseval = ORGANIC_DOUGH.parseval_area(R)
    phi = np.linspace(0.0, 2.0 * math.pi, 1024, endpoint=False)
    r = ORGANIC_DOUGH.radius(phi, R, R)
    org_quad = float(0.5 * (2.0 * math.pi / 1024) * np.sum(r * r))
    assert abs(org_parseval - org_quad) < 1e-9


def test_collision_detector():
    sq = np.array([[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]])
    assert poly_poly_min_dist(sq, sq + np.array([0.5, 0.5])) < 0.0
    assert abs(poly_poly_min_dist(sq, sq + np.array([1.25, 0.0])) - 0.25) < 1e-9


def test_benchmark_results_strict():
    res_path = ROOT / "results" / "benchmark_results.json"
    assert res_path.exists()
    data = json.loads(res_path.read_text(encoding="utf-8"))
    cl = data["clearance_cm"]
    mg = data["margin_cm"]

    solutions = [
        ("naive_sheet", data["naive_sheet"], 1),
        ("full_sheet", data["full_sheet"], 2),
        ("ablation_squircle", data["ablation_sheet"]["squircle"], 2),
        ("ablation_ellipse", data["ablation_sheet"]["ellipse"], 2),
        ("compact_10", data["compact_10"], 1),
    ]

    for label, sol, min_c in solutions:
        pls = sol["placements"]
        counts = {nm: 0 for nm in NAMES}
        for p in pls:
            counts[p[0]] += 1
        for nm in NAMES:
            assert counts[nm] >= min_c, f"{label}: {nm} count={counts[nm]} < {min_c}"

        polys = [transform_poly(SHAPES[p[0]]["verts"], p[1], p[2], p[3]) for p in pls]
        min_d = 1e9
        for i in range(len(polys)):
            for j in range(i + 1, len(polys)):
                d = poly_poly_min_dist(polys[i], polys[j])
                min_d = min(min_d, d)
        assert min_d >= cl - 1e-3, f"{label}: min_d={min_d:.4f} < {cl}"

        prof = PROFILES[sol["profile"]]
        min_edge = prof.exact_min_edge_margin(np.vstack(polys), sol["a"], sol["b"], n_boundary=320)
        assert min_edge >= mg - 1e-2, f"{label}: min_edge={min_edge:.4f} < {mg}"

        calc_area = prof.exact_area(sol["a"], sol["b"])
        calc_fig = sum(SHAPES[p[0]]["area"] for p in pls)
        calc_waste = (1.0 - calc_fig / calc_area) * 100.0
        assert abs(calc_waste - sol["waste_pct"]) < 0.05

    # Realistic 22-30+ cookies on full kitchen sheet and strong beat over naive baseline
    assert data["full_sheet"]["n_pieces"] >= 22
    assert data["full_sheet"]["waste_pct"] < data["naive_sheet"]["waste_pct"] - 12.0


if __name__ == "__main__":
    test_calibrated_1_3_scale()
    test_dough_area_formulas()
    test_collision_detector()
    test_benchmark_results_strict()
    print("ALL TESTS PASSED.")
