"""Run the four-sheet transfer pilot with equal per-solver wall-clock budgets."""

import argparse
import json
import itertools
import math
import platform
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from gingerbread_bench.optimizer import polygon_clearances
from gingerbread_bench.shapes import (
    DEFAULT_CLEARANCE_CM, DEFAULT_MARGIN_CM, point_to_poly_dist_sq, points_in_poly,
    polygon_area_and_centroid, rasterize_poly_conservative, transform_poly,
)
from gingerbread_bench.v3_sheets import Sheet, cutters, sheets

STEP = 0.32
METHODS = ("row_grid", "angle_greedy", "random_multistart")
SEEDS = (17, 41)


def solve(method, sheet: Sheet, shapes, areas, seed, budget):
    start = time.perf_counter()
    deadline = start + budget
    rng = np.random.default_rng(seed)
    boundary = sheet.profile.boundary_points(sheet.a, sheet.b, n=320)
    # Padding keeps cyclic FFT correlation off the opposite side of the sheet.
    pad = math.ceil(max(np.linalg.norm(v, axis=1).max() for v in shapes.values()) / STEP) + 2
    low = np.floor(boundary.min(axis=0) / STEP).astype(int) - pad
    high = np.ceil(boundary.max(axis=0) / STEP).astype(int) + pad
    gx, gy = np.meshgrid(np.arange(low[0], high[0]+1), np.arange(low[1], high[1]+1))
    points = STEP * np.column_stack((gx.ravel(), gy.ravel()))
    half_diagonal = STEP / math.sqrt(2)
    inside = points_in_poly(points, boundary)
    edge_sq = point_to_poly_dist_sq(points, boundary)
    free = (inside & (edge_sq >= (half_diagonal + DEFAULT_MARGIN_CM)**2)).reshape(gx.shape)
    h, w = free.shape
    masks = {}
    angles = [0] if method == "row_grid" else np.arange(4) * math.pi / 4
    for name, verts in shapes.items():
        masks[name] = []
        for angle in angles:
            rotated = transform_poly(verts, 0, 0, angle)
            mask, ox, oy = rasterize_poly_conservative(rotated, STEP, half_diagonal + DEFAULT_CLEARANCE_CM)
            yy, xx = np.nonzero(mask)
            dy, dx = yy - oy, xx - ox
            kernel = np.zeros_like(free, dtype=float)
            kernel[dy % h, dx % w] = 1
            masks[name].append((float(angle), dy, dx, np.fft.rfft2(kernel).conj()))

    names = sorted(shapes, key=areas.get, reverse=True)
    best = []
    best_key = (0, 0.0)
    orders = itertools.permutations(names)
    restarts = 0
    while time.perf_counter() < deadline:
        board = ~free.copy()
        if method == "random_multistart":
            order = list(rng.permutation(names))
            direction = rng.uniform(-math.pi, math.pi)
            priority = gx * math.cos(direction) + gy * math.sin(direction) + rng.random(gx.shape) * 2
        else:
            order = list(next(orders))
            first, second = (gy, gx) if restarts % 2 == 0 else (gx, gy)
            priority = first * (max(h, w) + 1) + second
        placements = []
        counts = Counter()
        area = 0.0
        # First acquire the two mandatory sets, then fill up to the cap.
        for name in order * 2 + names * 4:
            if time.perf_counter() >= deadline:
                break
            board_fft = np.fft.rfft2(board)
            best_position = None
            for angle, dy, dx, kernel in masks[name]:
                overlap = np.fft.irfft2(board_fft * kernel, s=board.shape, axes=(0, 1))
                score = np.where(free & (overlap < 0.5), priority, np.inf)
                y, x = np.unravel_index(score.argmin(), board.shape)
                value = score[y, x]
                if np.isfinite(value) and (best_position is None or value < best_position[0]):
                    best_position = (value, y, x, angle, dy, dx)
            if best_position is None:
                continue
            _, y, x, angle, dy, dx = best_position
            board[y + dy, x + dx] = True
            placements.append([str(name), gx[y, x] * STEP, gy[y, x] * STEP, angle])
            counts[name] += 1
            area += areas[name]
            key = (sum(min(counts[n], 2) for n in names), area)
            if key > best_key and time.perf_counter() < deadline:
                best = list(placements)
                best_key = key
        restarts += 1
        if method != "random_multistart" and restarts == math.factorial(len(names)):
            break
    elapsed = time.perf_counter() - start
    return best, elapsed, restarts


def verify_layout(sheet, shapes, placements):
    counts = Counter(p[0] for p in placements)
    quotas_met = set(counts) == set(shapes) and all(2 <= c <= 6 for c in counts.values())
    polys = [transform_poly(shapes[name], x, y, angle) for name, x, y, angle in placements]
    if not polys:
        return dict(quotas_met=False, counts={}, pair_gap_cm=None, edge_gap_cm=None, utilization_pct=0.0)
    pair, edge = polygon_clearances(polys, sheet.profile, sheet.a, sheet.b)
    if not (pair >= DEFAULT_CLEARANCE_CM and edge >= DEFAULT_MARGIN_CM):
        raise ValueError(f"Clearance failed: {pair=}, {edge=}")
    used = sum(polygon_area_and_centroid(poly)[0] for poly in polys)
    return dict(quotas_met=quotas_met, counts=dict(sorted(counts.items())),
                pair_gap_cm=pair if len(polys) > 1 else None, edge_gap_cm=edge,
                utilization_pct=100 * used / sheet.profile.exact_area(sheet.a, sheet.b) if quotas_met else 0.0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=float, default=2.0, help="Wall-clock cap per solver, sheet and seed.")
    parser.add_argument("--out", type=Path, default=ROOT / "results/v3_gonogo.json")
    args = parser.parse_args()
    if not math.isfinite(args.seconds) or args.seconds <= 0:
        parser.error("--seconds must be finite and positive")
    shapes = cutters()
    areas = {n: polygon_area_and_centroid(v)[0] for n, v in shapes.items()}
    instances = sheets()
    results = {
        "budget_seconds": args.seconds, "seeds": SEEDS, "grid_cm": STEP,
        "pair_min_cm": DEFAULT_CLEARANCE_CM, "edge_min_cm": DEFAULT_MARGIN_CM,
        "boundary_segments": 320, "copies_per_cutter": [2, 6], "cutter_areas_cm2": areas,
        "python": platform.python_version(), "numpy": np.__version__, "platform": platform.platform(),
        "sheet_areas_cm2": {n: s.profile.exact_area(s.a, s.b) for n, s in instances.items()},
        "runs": [],
    }
    for rep, seed in enumerate(SEEDS):
        for i, (name, sheet) in enumerate(instances.items()):
            offset = (i + rep) % len(METHODS)
            for method in METHODS[offset:] + METHODS[:offset]:
                poses, elapsed, attempts = solve(method, sheet, shapes, areas, seed, args.seconds)
                metrics = verify_layout(sheet, shapes, poses)
                results["runs"].append(dict(sheet=name, solver=method, seed=seed, search_seconds=elapsed,
                                            starts=attempts, placements=poses, **metrics))
                print(f"{name:18s} {method:18s} seed {seed}: {metrics['utilization_pct']:.2f}%", flush=True)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(results, indent=2, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
