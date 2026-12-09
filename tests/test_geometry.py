"""Strict mathematical & geometric verification tests for Gingerbread Bench v0.4 (audit-hardened)."""

from __future__ import annotations

import json
import math
import re
import subprocess
import tempfile
import sys
from pathlib import Path
from unittest.mock import patch
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from gingerbread_bench.shapes import (
    DEFAULT_CLEARANCE_CM, DEFAULT_MARGIN_CM, NAMES, SHAPES, TOTAL_10_AREA, transform_poly, poly_poly_min_dist,
)
from gingerbread_bench.dough import (
    ORGANIC_DOUGH, SQUIRCLE_DOUGH, ELLIPSE_DOUGH, PROFILES,
)
from gingerbread_bench.optimizer import SHEET_R_ORGANIC


def test_calibrated_1_3_scale():
    assert len(NAMES) == 10
    lm = SHAPES["Lebkuchenmann"]
    assert 6.5 <= lm["area"] <= 7.5
    assert 70.0 <= TOTAL_10_AREA <= 78.0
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

    R = SHEET_R_ORGANIC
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
    """Audit-hardened verification: exact whole-polygon edge margin, zero tolerance slop,
    balanced 2 <= n_i <= 6 caps, exact fixed organic radius R = 10.70 cm."""
    res_path = ROOT / "results" / "benchmark_results.json"
    assert res_path.exists()
    data = json.loads(res_path.read_text(encoding="utf-8"))
    assert data["clearance_cm"] == DEFAULT_CLEARANCE_CM
    assert data["margin_cm"] == DEFAULT_MARGIN_CM

    solutions = [
        ("naive_sheet", data["naive_sheet"], 1, 6, True),
        ("full_sheet", data["full_sheet"], 2, 6, True),
        *((f"ablation_{name}", sheet, 2, 6, name == "organic") for name, sheet in data["ablation_sheet"].items()),
        ("compact_10", data["compact_10"], 1, 1, False),
    ]

    assert set(data["ablation_sheet"]) == {"organic", "squircle", "ellipse"}
    for label, sol, min_c, max_c, check_fixed_r in solutions:
        pls = sol["placements"]
        counts = {nm: 0 for nm in NAMES}
        for p in pls:
            counts[p[0]] += 1
        for nm in NAMES:
            assert min_c <= counts[nm] <= max_c, f"{label}: {nm} count={counts[nm]} outside [{min_c}, {max_c}]"

        if check_fixed_r:
            assert abs(sol["a"] - SHEET_R_ORGANIC) < 1e-6 and abs(sol["b"] - SHEET_R_ORGANIC) < 1e-6, (
                f"{label}: fixed radius drifted ({sol['a']}, {sol['b']})"
            )

        polys = [transform_poly(SHAPES[p[0]]["verts"], p[1], p[2], p[3]) for p in pls]
        min_d = float("inf")
        for i in range(len(polys)):
            for j in range(i + 1, len(polys)):
                d = poly_poly_min_dist(polys[i], polys[j])
                min_d = min(min_d, d)
        assert min_d >= DEFAULT_CLEARANCE_CM, f"{label}: pairwise clearance {min_d:.6f} cm"

        # Stronger whole-polygon edge-to-boundary check (catches concave boundary grazing!)
        prof = PROFILES[sol["profile"]]
        min_edge = prof.exact_polygons_edge_margin(polys, sol["a"], sol["b"], n_boundary=320)
        assert min_edge >= DEFAULT_MARGIN_CM, f"{label}: boundary clearance {min_edge:.6f} cm"
        if label.startswith("ablation_"):
            assert math.isclose(min_edge, sol["min_edge_cm"], abs_tol=1e-10)
            assert math.isclose(min_d, sol["min_dist_cm"], abs_tol=1e-10)

        calc_area = prof.exact_area(sol["a"], sol["b"])
        calc_fig = sum(SHAPES[p[0]]["area"] for p in pls)
        calc_waste = (1.0 - calc_fig / calc_area) * 100.0
        assert abs(calc_waste - sol["waste_pct"]) < 1e-4

    # Sub-30% breakthrough verified
    assert data["full_sheet"]["n_pieces"] >= 31
    assert data["full_sheet"]["waste_pct"] < 30.0

    # Verify primal rational SAT certificate matches full_sheet
    cert_path = ROOT / "results" / "primal_certificate.json"
    assert cert_path.exists()
    cert = json.loads(cert_path.read_text(encoding="utf-8"))
    assert cert["verified_exact_rational"] is True
    assert cert["n_cookies"] == data["full_sheet"]["n_pieces"]


def test_arena_submissions():
    from gingerbread_bench.verify_submission import verify_all_submissions

    subs = verify_all_submissions(run_sat=True)
    assert len(subs) >= 5, f"Expected >=5 Arena submissions, found {len(subs)}"
    for r in subs:
        assert r.ok, f"Submission failed ({r.path}): {r.errors}"
        assert r.sat_verified is True
        assert r.min_dist_cm >= DEFAULT_CLEARANCE_CM and r.min_edge_cm >= DEFAULT_MARGIN_CM


def test_runner_rejects_insufficient_boundary_clearance():
    from gingerbread_bench.run_benchmark import verify_solution_strict

    data = json.loads((ROOT / "results/benchmark_results.json").read_bytes())
    sheet = data["ablation_sheet"]["organic"]
    # The archived Hahn pose had only 0.19570 mm of whole-polygon boundary clearance.
    pose = next(p for p in sheet["placements"] if p[0] == "Hahn" and p[1] > 8)
    pose[1:3] = [8.188, 6.76]
    try:
        verify_solution_strict(sheet, DEFAULT_CLEARANCE_CM, DEFAULT_MARGIN_CM, "organic", min_copies=2)
    except ValueError as exc:
        assert "Boundary clearance too small" in str(exc)
    else:
        raise AssertionError("The runner accepted a sub-0.20 mm boundary gap")


def test_v3_pilot_archive():
    from gingerbread_bench.optimizer import polygon_clearances
    from gingerbread_bench.shapes import polygon_area_and_centroid
    from gingerbread_bench.v3_sheets import cutters, sheets

    results = json.loads((ROOT / "results/v3_gonogo.json").read_bytes())
    shapes, instances = cutters(), sheets()
    expected_areas = {"tile": 12, "diamond": 9, "house": 17.5, "elbow": 11, "horseshoe": 11, "fork": 14}
    assert set(shapes) == set(expected_areas)
    for n, v in shapes.items():
        assert math.isclose(polygon_area_and_centroid(v)[0], expected_areas[n])
    runs = results["runs"]
    methods = ["row_grid", "angle_greedy", "random_multistart"]
    expected = {(n, m, seed) for n in instances for m in methods for seed in results["seeds"]}
    assert len(runs) == len(expected)
    assert {(r["sheet"], r["solver"], r["seed"]) for r in runs} == expected
    for run in runs:
        sheet = instances[run["sheet"]]
        sheet_area = sheet.profile.exact_area(sheet.a, sheet.b)
        assert math.isclose(sheet_area, 362.93, abs_tol=.005)
        poses = run["placements"]
        counts = {n: sum(p[0] == n for p in poses) for n in shapes}
        assert counts == run["counts"] and all(2 <= n <= 6 for n in counts.values())
        polys = [transform_poly(shapes[n], x, y, theta) for n, x, y, theta in poses]
        pair, edge = polygon_clearances(polys, sheet.profile, sheet.a, sheet.b)
        assert pair >= DEFAULT_CLEARANCE_CM and math.isclose(pair, run["pair_gap_cm"])
        assert edge >= DEFAULT_MARGIN_CM and math.isclose(edge, run["edge_gap_cm"])
        utilization = 100 * sum(expected_areas[n] * c for n, c in counts.items()) / sheet_area
        assert run["quotas_met"] and math.isclose(utilization, run["utilization_pct"])


def test_inline_submission_json():
    from gingerbread_bench import build_site

    value = {"model": {"name": "</ScRiPt> '\" & \u2028\u2029"}}
    with tempfile.TemporaryDirectory(dir=ROOT) as temp, patch.object(build_site, "build_payload", return_value=value):
        page = build_site.build_site(Path(temp) / "index.html").read_text(encoding="utf-8")
    encoded = page.split('id="arena-data">', 1)[1].split("</script>", 1)[0]
    assert json.loads(encoded) == value
    for ch in "<>&\u2028\u2029":
        assert ch not in encoded


def test_site_check():
    cli = [sys.executable, str(SRC / "gingerbread_bench/build_site.py"), "--skip-sat"]
    assert subprocess.run(cli, capture_output=True).returncode != 0
    with tempfile.TemporaryDirectory(dir=ROOT) as temp:
        out = Path(temp) / "preview.html"
        subprocess.run([*cli, "--out", str(out)], check=True, capture_output=True)
        check = [*cli, "--out", str(out), "--check"]
        subprocess.run(check, check=True, capture_output=True)
        altered = out.read_bytes().replace(b"\n", b"\r\n")
        out.write_bytes(altered)
        result = subprocess.run(check, capture_output=True)
        assert result.returncode != 0 and b"differs from a fresh build" in result.stderr
        assert out.read_bytes() == altered


def test_site_cookie_blocker_and_svg_hardening():
    """Guard against Chrome cookie-consent blockers hiding SVG art and <use>+clipPath bugs."""
    for rel in ("docs/index.html", "docs/cookies/index.html"):
        html = (ROOT / rel).read_text(encoding="utf-8")
        # No class/id attribute or CSS selector may contain 'cookie' (adblockers match .cookie-* / #*cookie*)
        assert not re.search(r'(?:class|id)="[^"]*cookie[^"]*"', html, re.IGNORECASE), (
            f"Found 'cookie' inside an HTML/SVG class or id attribute in {rel}"
        )
        style_block = html.split("<style>", 1)[1].split("</style>", 1)[0]
        assert not re.search(r"[.#@][A-Za-z0-9_-]*cookie", style_block, re.IGNORECASE), (
            f"Found 'cookie' inside a CSS selector or keyframe in {rel}"
        )
        assert "<use " not in html and "<use\n" not in html, (
            f"Found <use> element in {rel}; inline piece geometry instead for Chrome/Blink reliability"
        )
        assert 'id="hero-svg" xmlns="http://www.w3.org/2000/svg"' in html
        assert 'id="insp-svg" xmlns="http://www.w3.org/2000/svg"' in html

    main_html = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    egg_html = (ROOT / "docs" / "cookies" / "index.html").read_text(encoding="utf-8")
    assert 'id="dough-gate"' not in main_html
    assert 'id="dough-gate"' in egg_html
    assert 'id="btn-gate-all"' in egg_html
    assert 'id="btn-gate-essential"' in egg_html
    assert 'id="btn-gate-reject"' in egg_html


if __name__ == "__main__":
    test_calibrated_1_3_scale()
    test_dough_area_formulas()
    test_collision_detector()
    test_benchmark_results_strict()
    test_arena_submissions()
    test_runner_rejects_insufficient_boundary_clearance()
    test_v3_pilot_archive()
    test_inline_submission_json()
    test_site_check()
    test_site_cookie_blocker_and_svg_hardening()
    print("ALL AUDIT-HARDENED TESTS PASSED.")
