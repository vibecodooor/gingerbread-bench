"""Matched-budget dough-domain ablation for Gingerbread Bench v2.0.

Runs the repository's reference constructive solver (optimizer.py primitives, unmodified)
with ONE identical configuration on three same-area domains:
  - empirical IMG_0777 Fourier contour (R = 10.70 cm),
  - pure ellipse (p = 2.0),
  - Lame superellipse (p = 3.4),
the latter two area-matched to 362.9326 cm^2 at a given bounding-box aspect ratio.

Identical for every domain: 0.68 mm raster, 60 angles, the five Exp-04 portfolio specs,
halo 0.70, caps 2 <= n_i <= 6, d_min = 0.10 mm, same solver margin, then
max_void_lns_contact(rounds=8, seed=911) on the best portfolio member.
Every layout is re-checked with the canonical whole-polygon checks
(poly_poly_min_dist over all pairs, exact_polygons_edge_margin on the 320-gon)
and with the exact-rational disjointness search of verify_submission.py.

Jobs: the three domains at the empirical bounding-box aspect ratio, plus ellipse and
superellipse at the legacy 1.25 aspect ratio, each at solver margins 0.20 mm and 0.25 mm.
The reference solver tests the boundary margin at vertices only, so the 0.20 mm runs can
end below the 0.20 mm whole-polygon rule; the ablation table of the paper uses the 0.25 mm runs.

Usage: python3 paper/ablation_matched.py [out.json] [workers]
Writes results/ablation_matched.json by default. It never touches benchmark_results.json.
"""
import json, math, sys, time
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np
from gingerbread_bench.optimizer import (
    ContactRasterEngine, pack_sheet_contact, max_void_lns_contact, SHEET_R_ORGANIC,
)
from gingerbread_bench.shapes import NAMES, SHAPES, transform_poly, poly_poly_min_dist
from gingerbread_bench.dough import ORGANIC_DOUGH, SQUIRCLE_DOUGH, ELLIPSE_DOUGH
from gingerbread_bench.verify_submission import verify_exact_rational_sat

CLEARANCE = 0.01
RULE_MARGIN = 0.02
MAX_CAP = 6
RES = 0.068
PROFILES = {"organic": ORGANIC_DOUGH, "ellipse": ELLIPSE_DOUGH, "squircle": SQUIRCLE_DOUGH}


def strict_check(sol):
    polys = [transform_poly(SHAPES[p[0]]["verts"], p[1], p[2], p[3]) for p in sol["placements"]]
    prof = PROFILES[sol["profile"]]
    md = min(poly_poly_min_dist(polys[i], polys[j]) for i in range(len(polys)) for j in range(i + 1, len(polys)))
    me = prof.exact_polygons_edge_margin(polys, sol["a"], sol["b"], n_boundary=320)
    counts = {nm: 0 for nm in NAMES}
    for p in sol["placements"]:
        counts[p[0]] += 1
    quota_ok = all(2 <= c <= MAX_CAP for c in counts.values())
    return float(md), float(me), quota_ok


def summarize(sol, t):
    md, me, qok = strict_check(sol)
    sat_ok = verify_exact_rational_sat(sol["placements"])[0]
    return {
        "n_pieces": sol["n_pieces"], "figures_area": sol["figures_area"], "waste_pct": sol["waste_pct"],
        "strict_min_dist_mm": md * 10, "strict_min_edge_mm": me * 10, "quota_ok": qok,
        "exact_disjoint": sat_ok,
        "strict_valid": bool(md >= CLEARANCE and me >= RULE_MARGIN and qok and sat_ok),
        "counts": sol["counts"], "seconds": t, "placements": sol["placements"],
    }


def run_job(job):
    key, aspect, solver_margin = job
    prof = PROFILES[key]
    area_sheet = ORGANIC_DOUGH.exact_area(SHEET_R_ORGANIC, SHEET_R_ORGANIC)
    w_sheet, h_sheet = ORGANIC_DOUGH.bounding_extents(SHEET_R_ORGANIC, SHEET_R_ORGANIC)
    if key == "organic":
        a_p = b_p = SHEET_R_ORGANIC
    else:
        unit_a = prof.exact_area(aspect, 1.0)
        b_p = math.sqrt(area_sheet / unit_a)
        a_p = aspect * b_p
    H = ((int(math.ceil((h_sheet + 2.4) / RES)) + 15) // 16) * 16
    W = ((int(math.ceil((w_sheet + 2.4) / RES)) + 15) // 16) * 16
    engine = ContactRasterEngine(H, W, RES, n_angles=60, pad_cm=0.0)
    r_lim = prof.normal_margin_radius(engine.PHI, a_p, b_p, solver_margin)
    outside = (engine.RHO > r_lim).astype(np.float32)
    norm_r = (engine.RHO / np.maximum(r_lim, 1e-6)).astype(np.float32)

    area_desc = sorted(NAMES, key=lambda k: SHAPES[k]["area"], reverse=True)
    solid_desc = sorted(NAMES, key=lambda k: SHAPES[k]["solidity"], reverse=True)
    rad_desc = sorted(NAMES, key=lambda k: SHAPES[k]["radius"], reverse=True)
    mand_area, mand_solid, mand_rad = area_desc + area_desc, solid_desc + area_desc, rad_desc + area_desc
    specs = [
        ("jigsaw_wall", -(norm_r ** 2.2), mand_area, area_desc, True),
        ("jigsaw_scan", (engine.GY / b_p) + 0.14 * (engine.GX / a_p), mand_area, area_desc, True),
        ("wall_solid", -(norm_r ** 2.2) + 0.10 * (engine.GX / a_p), mand_solid, solid_desc, False),
        ("scan_bot_up", -(engine.GY / b_p) + 0.12 * (engine.GX / a_p), mand_area, area_desc, False),
        ("wall_rad", -(norm_r ** 2.3) - 0.10 * (engine.GY / b_p), mand_rad, area_desc, False),
    ]
    out = {
        "domain": key, "aspect": (None if key == "organic" else aspect), "solver_margin_cm": solver_margin,
        "a": a_p, "b": b_p, "dough_area": prof.exact_area(a_p, b_p),
        "extents": prof.bounding_extents(a_p, b_p), "portfolio": {},
    }
    best = None
    for name, field, mand, fill, use_j in specs:
        t0 = time.time()
        cand = pack_sheet_contact(
            engine, outside, field, prof, a_p, b_p, mand, list(fill), halo_w=0.70, ang_step=1,
            max_per_shape=MAX_CAP, jigsaw_best_fit=use_j, clearance_cm=CLEARANCE, margin_cm=solver_margin,
        )
        if cand is None:
            out["portfolio"][name] = None
            continue
        out["portfolio"][name] = summarize(cand, time.time() - t0)
        if best is None or cand["waste_pct"] < best["waste_pct"]:
            best = cand
            out["best_spec"] = name
    t0 = time.time()
    lns = max_void_lns_contact(
        best, engine, outside, norm_r, prof, a_p, b_p, rounds=8, max_per_shape=MAX_CAP,
        clearance_cm=CLEARANCE, margin_cm=solver_margin, seed=911,
    )
    out["after_lns"] = summarize(lns, time.time() - t0)
    return out


if __name__ == "__main__":
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "results" / "ablation_matched.json"
    workers = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    w, h = ORGANIC_DOUGH.bounding_extents(SHEET_R_ORGANIC, SHEET_R_ORGANIC)
    emp_aspect = w / h
    jobs = []
    for margin in (0.020, 0.025):
        jobs += [("organic", None, margin), ("ellipse", emp_aspect, margin), ("squircle", emp_aspect, margin),
                 ("ellipse", 1.25, margin), ("squircle", 1.25, margin)]
    t0 = time.time()
    with Pool(workers) as pool:
        results = pool.map(run_job, jobs, chunksize=1)
    payload = {
        "benchmark": "Gingerbread Bench v2.0 matched-budget domain ablation",
        "empirical_bbox_aspect": emp_aspect, "wall_seconds": time.time() - t0, "jobs": results,
    }
    out_path.write_text(json.dumps(payload, indent=1))
    for r in results:
        print(f"== {r['domain']:8s} aspect={r['aspect']} solver_margin={r['solver_margin_cm']} extents={r['extents'][0]:.2f}x{r['extents'][1]:.2f}")
        for nm, s in r["portfolio"].items():
            if s is None:
                print(f"   {nm:12s} FAILED"); continue
            print(f"   {nm:12s} N={s['n_pieces']:2d} area={s['figures_area']:.2f} waste={s['waste_pct']:.2f} dmin={s['strict_min_dist_mm']:.4f} edge={s['strict_min_edge_mm']:.4f} valid={s['strict_valid']} t={s['seconds']:.0f}s")
        s = r["after_lns"]
        print(f"   {'best+LNS':12s} N={s['n_pieces']:2d} area={s['figures_area']:.2f} waste={s['waste_pct']:.2f} dmin={s['strict_min_dist_mm']:.4f} edge={s['strict_min_edge_mm']:.4f} valid={s['strict_valid']} t={s['seconds']:.0f}s (best spec {r['best_spec']})")
    print("wall", payload["wall_seconds"])
