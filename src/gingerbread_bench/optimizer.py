"""Auto-Research 2D irregular non-convex nesting engine for organic hand-rolled dough domains.

Combines:
1. High-resolution FFT raster NFP (72 orientations) with domain-aware anisotropic potentials
2. Contact-halo interlocking scoring (rewards concave pocket nesting)
3. Multi-order randomized portfolio search
4. Ruin-and-Recreate Large Neighborhood Search (LNS) targeting hull-defining pieces
5. Continuous exact polygon compaction (SE(2) moves + 90/180-deg flip escapes + min-area dough fitting)
6. Full-sheet multi-copy nesting (n_i >= 1 completeness constraint)
7. Dough geometry ablation (Organic Hand-Rolled vs. Squircle vs. Pure Ellipse)
"""

from __future__ import annotations

import math
import time
import numpy as np

from .shapes import (
    NAMES, SHAPES, TOTAL_10_AREA, DEFAULT_CLEARANCE_CM, DEFAULT_MARGIN_CM,
    transform_poly, poly_poly_min_dist, rasterize_poly_conservative,
)
from .dough import (
    DoughProfile, ORGANIC_DOUGH, SQUIRCLE_DOUGH, ELLIPSE_DOUGH, fit_min_dough,
)


def canonicalize_in_dough(
    placements: list[list],
    profile: DoughProfile,
    margin_cm: float = DEFAULT_MARGIN_CM,
    clearance_cm: float = DEFAULT_CLEARANCE_CM,
    allow_rotation: bool = True,
) -> dict:
    """Align placements to minimum-area enclosing dough, enforce exact clearance & margin, and verify."""
    aligned = [list(p) for p in placements]
    n = len(aligned)
    radii = [SHAPES[p[0]]["radius"] for p in aligned]
    polys = [transform_poly(SHAPES[p[0]]["verts"], p[1], p[2], p[3]) for p in aligned]

    # Resolve any sub-pixel raster clearance touch strictly
    for _ in range(80):
        ok = True
        for i in range(n):
            for j in range(i + 1, n):
                dx = aligned[j][1] - aligned[i][1]
                dy = aligned[j][2] - aligned[i][2]
                if dx * dx + dy * dy > (radii[i] + radii[j] + clearance_cm + 0.05) ** 2:
                    continue
                d = poly_poly_min_dist(polys[i], polys[j])
                if d < clearance_cm:
                    ok = False
                    dist = math.hypot(dx, dy) + 1e-6
                    push = 0.025
                    aligned[i][1] -= push * dx / dist
                    aligned[i][2] -= push * dy / dist
                    aligned[j][1] += push * dx / dist
                    aligned[j][2] += push * dy / dist
                    polys[i] = transform_poly(SHAPES[aligned[i][0]]["verts"], aligned[i][1], aligned[i][2], aligned[i][3])
                    polys[j] = transform_poly(SHAPES[aligned[j][0]]["verts"], aligned[j][1], aligned[j][2], aligned[j][3])
        if ok:
            break

    all_pts = np.vstack(polys)
    a, b, phi, cx, cy = fit_min_dough(all_pts, profile, margin_cm, allow_rotation=allow_rotation)
    c_p, s_p = math.cos(-phi), math.sin(-phi)
    for i in range(n):
        dx, dy = aligned[i][1] - cx, aligned[i][2] - cy
        aligned[i][1] = dx * c_p - dy * s_p
        aligned[i][2] = dx * s_p + dy * c_p
        aligned[i][3] = (aligned[i][3] - phi) % (2.0 * math.pi)
        polys[i] = transform_poly(SHAPES[aligned[i][0]]["verts"], aligned[i][1], aligned[i][2], aligned[i][3])

    # Exact pairwise distance verification
    min_d = 1e9
    for i in range(n):
        for j in range(i + 1, n):
            dx = aligned[j][1] - aligned[i][1]
            dy = aligned[j][2] - aligned[i][2]
            if dx * dx + dy * dy > (radii[i] + radii[j] + clearance_cm + 0.25) ** 2:
                continue
            d = poly_poly_min_dist(polys[i], polys[j])
            if d < min_d:
                min_d = d

    all_pts_aligned = np.vstack(polys)
    min_edge = profile.exact_min_edge_margin(all_pts_aligned, a, b, n_boundary=320)
    # If discrete boundary check found tiny sub-millimeter shortfall, inflate minimally
    if min_edge < margin_cm - 1e-4:
        deficit = margin_cm - min_edge + 0.002
        scale = (b + deficit) / b
        a *= scale
        b *= scale
        min_edge = profile.exact_min_edge_margin(all_pts_aligned, a, b, n_boundary=320)

    dough_area = profile.exact_area(a, b, n_quad=1024)
    w_cm, h_cm = profile.bounding_extents(a, b, n=512)
    fig_area = sum(SHAPES[p[0]]["area"] for p in aligned)
    waste_pct = (1.0 - fig_area / dough_area) * 100.0

    # Canonical NAMES ordering for 10-set solutions (enables smooth animation interpolation)
    if n == 10 and len({p[0] for p in aligned}) == 10:
        by_name = {p[0]: p for p in aligned}
        aligned = [by_name[nm] for nm in NAMES]

    counts = {nm: 0 for nm in NAMES}
    for p in aligned:
        counts[p[0]] += 1

    return {
        "profile": profile.key,
        "a": float(a),
        "b": float(b),
        "width_cm": float(w_cm),
        "height_cm": float(h_cm),
        "dough_area": float(dough_area),
        "figures_area": float(fig_area),
        "waste_area": float(dough_area - fig_area),
        "waste_pct": float(waste_pct),
        "efficiency_pct": float(100.0 - waste_pct),
        "min_dist_cm": float(min_d),
        "min_edge_cm": float(min_edge),
        "n_pieces": n,
        "counts": counts,
        "placements": aligned,
    }


def exact_compact_in_dough(
    placements: list[list],
    profile: DoughProfile,
    clearance_cm: float = DEFAULT_CLEARANCE_CM,
    margin_cm: float = DEFAULT_MARGIN_CM,
    steps: int = 2400,
    seed: int = 42,
    record_delta: float = 0.0,
) -> tuple[dict, list[dict]]:
    """Continuous exact SE(2) compaction minimizing enclosing dough area under exact constraints."""
    sol = canonicalize_in_dough(placements, profile, margin_cm, clearance_cm)
    state = [list(p) for p in sol["placements"]]
    n = len(state)
    polys = [transform_poly(SHAPES[p[0]]["verts"], p[1], p[2], p[3]) for p in state]
    radii = [SHAPES[p[0]]["radius"] for p in state]

    cur_a, cur_b = sol["a"], sol["b"]
    cur_area = sol["dough_area"]
    best_area = cur_area
    best_state = [list(p) for p in state]
    rng = np.random.default_rng(seed)
    snapshots: list[dict] = []

    def valid_move(idx: int, cand_poly: np.ndarray, cx_i: float, cy_i: float) -> bool:
        for j in range(n):
            if j == idx:
                continue
            dx = state[j][1] - cx_i
            dy = state[j][2] - cy_i
            if dx * dx + dy * dy > (radii[idx] + radii[j] + clearance_cm + 0.04) ** 2:
                continue
            if poly_poly_min_dist(cand_poly, polys[j]) < clearance_cm:
                return False
        return True

    def piece_norm_r(poly: np.ndarray, aa: float, bb: float) -> float:
        return profile.max_normalized_radius(poly, aa, bb, margin_cm)

    for step in range(steps):
        frac = step / float(steps)
        s_xy = 0.34 * ((1.0 - frac) ** 1.35 + 0.04)
        s_th = 0.34 * ((1.0 - frac) ** 1.35 + 0.04)

        piece_rs = [piece_norm_r(p, cur_a, cur_b) for p in polys]
        if rng.random() < 0.65:
            top_k = np.argsort(piece_rs)[-3:]
            idx = int(rng.choice(top_k))
        else:
            idx = int(rng.integers(0, n))

        ox, oy, oth = state[idx][1], state[idx][2], state[idx][3]
        if rng.random() < 0.08:
            nth = (oth + float(rng.choice([math.pi / 2, math.pi, 1.5 * math.pi])) + float(rng.normal(0, 0.12))) % (2.0 * math.pi)
            nx = ox + float(rng.normal(0, s_xy * 0.55))
            ny = oy + float(rng.normal(0, s_xy * 0.55))
        else:
            pull = 0.28 * s_xy if piece_rs[idx] > 0.80 else 0.08 * s_xy
            nx = ox - pull * (ox / (cur_a + 1e-6)) + float(rng.normal(0, s_xy))
            ny = oy - pull * (oy / (cur_b + 1e-6)) + float(rng.normal(0, s_xy))
            nth = (oth + float(rng.normal(0, s_th))) % (2.0 * math.pi)

        cand_poly = transform_poly(SHAPES[state[idx][0]]["verts"], nx, ny, nth)
        if not valid_move(idx, cand_poly, nx, ny):
            continue

        new_r = piece_norm_r(cand_poly, cur_a, cur_b)
        if new_r <= max(1.0005, piece_rs[idx]):
            old_poly = polys[idx]
            polys[idx] = cand_poly
            state[idx][1], state[idx][2], state[idx][3] = nx, ny, nth

            # Fast radial shrink check first; full dough refit every 14 steps!
            if step % 14 == 0:
                all_pts = np.vstack(polys)
                na, nb, nphi, ncx, ncy = fit_min_dough(all_pts, profile, margin_cm, allow_rotation=True)
                new_area = profile.exact_area(na, nb, n_quad=256)
                temp = 0.45 * (1.0 - frac) ** 2
                if new_area <= cur_area or (temp > 0.015 and rng.random() < math.exp((cur_area - new_area) / temp)):
                    c_p, s_p = math.cos(-nphi), math.sin(-nphi)
                    for k in range(n):
                        dx, dy = state[k][1] - ncx, state[k][2] - ncy
                        state[k][1] = dx * c_p - dy * s_p
                        state[k][2] = dx * s_p + dy * c_p
                        state[k][3] = (state[k][3] - nphi) % (2.0 * math.pi)
                        polys[k] = transform_poly(SHAPES[state[k][0]]["verts"], state[k][1], state[k][2], state[k][3])
                    cur_a, cur_b = na, nb
                    cur_area = new_area
                    if cur_area < best_area:
                        best_area = cur_area
                        best_state = [list(p) for p in state]
                        if record_delta > 0 and (len(snapshots) == 0 or snapshots[-1]["dough_area"] - best_area >= record_delta):
                            snapshots.append(canonicalize_in_dough(best_state, profile, margin_cm, clearance_cm))
                else:
                    polys[idx] = old_poly
                    state[idx][1], state[idx][2], state[idx][3] = ox, oy, oth
            else:
                # Quick uniform shrink check
                max_r_all = max(piece_norm_r(p, cur_a, cur_b) for p in polys)
                if max_r_all < 0.9995:
                    # Shrink proportionally while preserving margin
                    shrink = max(0.95, max_r_all)
                    na = cur_a * shrink + margin_cm * (1.0 - shrink)
                    nb = cur_b * shrink + margin_cm * (1.0 - shrink)
                    if max(piece_norm_r(p, na, nb) for p in polys) <= 1.0:
                        cur_a, cur_b = na, nb
                        cur_area = profile.exact_area(cur_a, cur_b, n_quad=256)
                        if cur_area < best_area:
                            best_area = cur_area
                            best_state = [list(p) for p in state]

    final_sol = canonicalize_in_dough(best_state, profile, margin_cm, clearance_cm)
    return final_sol, snapshots


def build_naive_10(profile: DoughProfile, clearance_cm: float = DEFAULT_CLEARANCE_CM, margin_cm: float = DEFAULT_MARGIN_CM) -> dict:
    """Naive human-style 2x5 upright grid (no interlocking rotations)."""
    gap = 0.35

    def layout_row(rnames: list[str], y_c: float):
        items = []
        tot_w = 0.0
        for nm in rnames:
            v = SHAPES[nm]["verts"]
            w = float(v[:, 0].max() - v[:, 0].min())
            h = float(v[:, 1].max() - v[:, 1].min())
            items.append((nm, w, h, float(v[:, 0].min()), float(v[:, 1].min())))
            tot_w += w
        tot_w += gap * (len(rnames) - 1)
        xc = -tot_w / 2.0
        out = []
        for nm, w, h, minx, miny in items:
            out.append([nm, xc - minx, y_c - (miny + h / 2.0), 0.0])
            xc += w + gap
        return out, max(it[2] for it in items)

    _, h1 = layout_row(NAMES[:5], 0.0)
    _, h2 = layout_row(NAMES[5:], 0.0)
    r1, _ = layout_row(NAMES[:5], -(h1 / 2.0 + gap / 2.0))
    r2, _ = layout_row(NAMES[5:], +(h2 / 2.0 + gap / 2.0))
    return canonicalize_in_dough(r1 + r2, profile, margin_cm, clearance_cm, allow_rotation=False)


class RasterNFPEngine:
    """Reusable high-resolution 2D FFT raster placement engine."""

    def __init__(self, H: int, W: int, res: float, n_angles: int, clearance_cm: float):
        self.H = H
        self.W = W
        self.res = res
        self.cy = H // 2
        self.cx = W // 2
        self.n_angles = n_angles
        self.angles = np.linspace(0.0, 2.0 * math.pi, n_angles, endpoint=False)
        ys = (np.arange(H) - self.cy) * res
        xs = (np.arange(W) - self.cx) * res
        self.GX, self.GY = np.meshgrid(xs, ys)
        self.PHI = np.arctan2(self.GY, self.GX)
        self.RHO = np.hypot(self.GX, self.GY)

        self.masks: dict[str, list] = {}
        for nm in NAMES:
            v = SHAPES[nm]["verts"]
            self.masks[nm] = []
            for th in self.angles:
                rv = transform_poly(v, 0.0, 0.0, float(th))
                m, ox, oy = rasterize_poly_conservative(rv, res, pad_cm=clearance_cm * 0.50)
                mh, mw = m.shape
                padded = np.zeros((H, W), dtype=np.float32)
                padded[:mh, :mw] = m[::-1, ::-1]
                self.masks[nm].append((m, ox, oy, mh, mw, np.fft.rfft2(padded), float(th)))

    def domain_potential(self, profile: DoughProfile, ar: float, power: float = 2.4) -> np.ndarray:
        """Normalized radial potential matching the exact target dough contour shape!"""
        r1 = profile.radius(self.PHI, ar, 1.0)
        norm_r = self.RHO / np.maximum(r1, 1e-6)
        return (norm_r ** power).astype(np.float32)

    def place_piece(
        self,
        board: np.ndarray,
        name: str,
        sc_fft: np.ndarray,
        ang_indices: list[int],
        first: bool = False,
        raw_field: np.ndarray | None = None,
    ):
        board_fft = None if first else np.fft.rfft2(board)
        best_sc = 1e18
        best_pose = None
        H, W = self.H, self.W
        for ai in ang_indices:
            m, ox, oy, mh, mw, m_fft, th = self.masks[name][ai]
            if first:
                gx0, gy0 = self.cx - ox, self.cy - oy
                sc = float(np.sum(raw_field[gy0:gy0 + mh, gx0:gx0 + mw] * m))
                if sc < best_sc:
                    best_sc = sc
                    best_pose = (gx0, gy0, ai)
                continue
            ov = np.fft.irfft2(board_fft * m_fft, s=(H, W))
            ov = np.roll(ov, -(mh - 1), axis=0)
            ov = np.roll(ov, -(mw - 1), axis=1)
            valid = ov[:H - mh, :W - mw] < 0.15
            if not np.any(valid):
                continue
            sc = np.fft.irfft2(sc_fft * m_fft, s=(H, W))
            sc = np.roll(sc, -(mh - 1), axis=0)
            sc = np.roll(sc, -(mw - 1), axis=1)
            sc_m = np.where(valid, sc[:H - mh, :W - mw], 1e18)
            idx_m = int(np.argmin(sc_m))
            val = float(sc_m.ravel()[idx_m])
            if val < best_sc:
                best_sc = val
                gy0, gx0 = divmod(idx_m, W - mw)
                best_pose = (gx0, gy0, ai)
        return best_pose

    def build_layout(
        self,
        order: list[str],
        profile: DoughProfile,
        ar: float,
        contact_w: float = 0.0,
        ang_step: int = 2,
        clearance_cm: float = DEFAULT_CLEARANCE_CM,
        margin_cm: float = DEFAULT_MARGIN_CM,
    ) -> dict | None:
        field = self.domain_potential(profile, ar, power=2.4)
        field_fft = np.fft.rfft2(field)
        board = np.zeros((self.H, self.W), dtype=np.float32)
        pls = []
        ang_indices = list(range(0, self.n_angles, ang_step))
        for si, nm in enumerate(order):
            if si > 0 and contact_w > 0:
                halo = (
                    np.roll(board, 2, 0) + np.roll(board, -2, 0) +
                    np.roll(board, 2, 1) + np.roll(board, -2, 1) +
                    np.roll(np.roll(board, 1, 0), 1, 1) + np.roll(np.roll(board, -1, 0), 1, 1) +
                    np.roll(np.roll(board, 1, 0), -1, 1) + np.roll(np.roll(board, -1, 0), -1, 1)
                )
                sc_fft = np.fft.rfft2((field - contact_w * np.minimum(halo, 3.5)).astype(np.float32))
            else:
                sc_fft = field_fft
            pose = self.place_piece(board, nm, sc_fft, ang_indices, first=(si == 0), raw_field=field)
            if pose is None:
                return None
            gx0, gy0, ai = pose
            m, ox, oy, mh, mw, _, th = self.masks[nm][ai]
            board[gy0:gy0 + mh, gx0:gx0 + mw] = np.maximum(board[gy0:gy0 + mh, gx0:gx0 + mw], m)
            pls.append([nm, (gx0 + ox - self.cx) * self.res, (gy0 + oy - self.cy) * self.res, th])
        return canonicalize_in_dough(pls, profile, margin_cm, clearance_cm)

    def ruin_and_recreate(
        self,
        sol: dict,
        profile: DoughProfile,
        rounds: int = 24,
        seed: int = 11,
        clearance_cm: float = DEFAULT_CLEARANCE_CM,
        margin_cm: float = DEFAULT_MARGIN_CM,
    ) -> dict:
        rng = np.random.default_rng(seed)
        cur = sol
        best = sol
        H, W = self.H, self.W
        for r in range(rounds):
            ar = max(1.05, min(1.85, cur["a"] / cur["b"] + float(rng.uniform(-0.14, 0.14))))
            field = self.domain_potential(profile, ar, power=2.5)
            cw = float(rng.choice([2.5, 6.0, 10.0]))

            # Identify hull-defining pieces pushing the organic dough edge outward
            rs = []
            for p in cur["placements"]:
                poly = transform_poly(SHAPES[p[0]]["verts"], p[1], p[2], p[3])
                rs.append(profile.max_normalized_radius(poly, cur["a"], cur["b"], margin_cm))

            k_rem = 3 if r % 2 == 0 else 2
            rem_set = set(int(i) for i in np.argsort(rs)[-2:])
            while len(rem_set) < k_rem:
                rem_set.add(int(rng.integers(0, 10)))

            keep_pls = [cur["placements"][i] for i in range(10) if i not in rem_set]
            rem_names = [cur["placements"][i][0] for i in rem_set]
            rng.shuffle(rem_names)

            board = np.zeros((H, W), dtype=np.float32)
            for nm, tx, ty, th in keep_pls:
                rv = transform_poly(SHAPES[nm]["verts"], 0.0, 0.0, th)
                m, ox, oy = rasterize_poly_conservative(rv, self.res, pad_cm=clearance_cm * 0.50)
                mh, mw = m.shape
                gx0 = int(round(tx / self.res + self.cx - ox))
                gy0 = int(round(ty / self.res + self.cy - oy))
                if 0 <= gx0 and gx0 + mw <= W and 0 <= gy0 and gy0 + mh <= H:
                    board[gy0:gy0 + mh, gx0:gx0 + mw] = np.maximum(board[gy0:gy0 + mh, gx0:gx0 + mw], m)

            new_pls = [list(p) for p in keep_pls]
            ok = True
            for nm in rem_names:
                halo = (
                    np.roll(board, 2, 0) + np.roll(board, -2, 0) +
                    np.roll(board, 2, 1) + np.roll(board, -2, 1) +
                    np.roll(np.roll(board, 1, 0), 1, 1) + np.roll(np.roll(board, -1, 0), 1, 1) +
                    np.roll(np.roll(board, 1, 0), -1, 1) + np.roll(np.roll(board, -1, 0), -1, 1)
                )
                sc_fft = np.fft.rfft2((field - cw * np.minimum(halo, 3.5)).astype(np.float32))
                pose = self.place_piece(board, nm, sc_fft, list(range(0, self.n_angles, 2)), first=False)
                if pose is None:
                    ok = False
                    break
                gx0, gy0, ai = pose
                m, ox, oy, mh, mw, _, th = self.masks[nm][ai]
                board[gy0:gy0 + mh, gx0:gx0 + mw] = np.maximum(board[gy0:gy0 + mh, gx0:gx0 + mw], m)
                new_pls.append([nm, (gx0 + ox - self.cx) * self.res, (gy0 + oy - self.cy) * self.res, th])

            if not ok:
                continue
            cand = canonicalize_in_dough(new_pls, profile, margin_cm, clearance_cm)
            if cand["waste_pct"] < best["waste_pct"] - 0.02:
                best = cand
                cur = cand
            elif cand["waste_pct"] < cur["waste_pct"] + 0.55:
                cur = cand
        return best


def solve_full_organic_sheet(
    profile: DoughProfile,
    a_target: float = 11.8,
    b_target: float = 8.0,
    clearance_cm: float = DEFAULT_CLEARANCE_CM,
    margin_cm: float = DEFAULT_MARGIN_CM,
) -> dict:
    """Pack a realistic hand-rolled kitchen dough sheet (~23.6 x 16.0 cm) with n_i >= 1."""
    res = 0.085
    H = ((int(math.ceil((2 * b_target + 3.0) / res)) + 15) // 16) * 16
    W = ((int(math.ceil((2 * a_target + 3.0) / res)) + 15) // 16) * 16
    engine = RasterNFPEngine(H, W, res, n_angles=48, clearance_cm=clearance_cm)

    # Exact organic dough boundary mask (slightly inset by margin + 0.35*res)
    r_lim = profile.normal_margin_radius(engine.PHI, a_target, b_target, margin_cm + res * 0.35)
    outside = (engine.RHO > r_lim).astype(np.float32)
    norm_r = (engine.RHO / np.maximum(r_lim, 1e-6)).astype(np.float32)

    area_desc = sorted(NAMES, key=lambda k: SHAPES[k]["area"], reverse=True)
    rad_desc = sorted(NAMES, key=lambda k: SHAPES[k]["radius"], reverse=True)
    compact_fill = ["Schaf", "Hahn", "Engel", "Schwein", "Lebkuchenmann", "Tannenbaum", "Stern", "Glocke", "Sternschnuppe", "Zuckerstange"]
    small_fill = ["Zuckerstange", "Glocke", "Stern", "Tannenbaum", "Sternschnuppe", "Lebkuchenmann", "Schwein", "Schaf", "Hahn", "Engel"]

    strategies = [
        ("wall_hug_area", -(norm_r ** 2.2), area_desc, area_desc),
        ("wall_hug_left", -(norm_r ** 2.0) + 0.14 * (engine.GX / a_target), area_desc, compact_fill),
        ("scan_top_left", (engine.GY / b_target) + 0.12 * (engine.GX / a_target), area_desc, area_desc),
        ("wall_hug_radius", -(norm_r ** 2.2) - 0.10 * (engine.GY / b_target), rad_desc, compact_fill),
        ("wall_hug_small", -(norm_r ** 2.4), area_desc, small_fill),
    ]

    best_sheet = None
    for sname, sfield, mandatory, fill_ord in strategies:
        board = outside.copy()
        pls = []

        def place_one(nm: str, b_arr: np.ndarray):
            halo = (
                np.roll(b_arr, 2, 0) + np.roll(b_arr, -2, 0) +
                np.roll(b_arr, 2, 1) + np.roll(b_arr, -2, 1) +
                np.roll(np.roll(b_arr, 1, 0), 1, 1) + np.roll(np.roll(b_arr, -1, 0), 1, 1) +
                np.roll(np.roll(b_arr, 1, 0), -1, 1) + np.roll(np.roll(b_arr, -1, 0), -1, 1)
            )
            sc_fft = np.fft.rfft2((sfield - 0.50 * np.minimum(halo, 5.0)).astype(np.float32))
            return engine.place_piece(b_arr, nm, sc_fft, list(range(engine.n_angles)), first=False)

        ok = True
        for nm in mandatory:
            pose = place_one(nm, board)
            if pose is None:
                ok = False
                break
            gx0, gy0, ai = pose
            m, ox, oy, mh, mw, _, th = engine.masks[nm][ai]
            board[gy0:gy0 + mh, gx0:gx0 + mw] = np.maximum(board[gy0:gy0 + mh, gx0:gx0 + mw], m)
            pls.append([nm, (gx0 + ox - engine.cx) * res, (gy0 + oy - engine.cy) * res, th])
        if not ok:
            continue

        # Phase 2: Greedily fill remaining space according to fill_ord
        while True:
            placed_any = False
            for nm in fill_ord:
                pose = place_one(nm, board)
                if pose is not None:
                    gx0, gy0, ai = pose
                    m, ox, oy, mh, mw, _, th = engine.masks[nm][ai]
                    board[gy0:gy0 + mh, gx0:gx0 + mw] = np.maximum(board[gy0:gy0 + mh, gx0:gx0 + mw], m)
                    pls.append([nm, (gx0 + ox - engine.cx) * res, (gy0 + oy - engine.cy) * res, th])
                    placed_any = True
                    break
            if not placed_any:
                break

        sol = canonicalize_in_dough(pls, profile, margin_cm, clearance_cm, allow_rotation=False)
        print(f"  Full-sheet [{sname:15s}]: N={sol['n_pieces']:2d} Kekse | a={sol['a']:.2f}, b={sol['b']:.2f} | ρ={sol['waste_pct']:.2f}% | min_d={sol['min_dist_cm']*10:.2f} mm")
        if best_sheet is None or sol["waste_pct"] < best_sheet["waste_pct"]:
            best_sheet = sol

    # Continuous compaction + post-compaction pocket refill on winning full sheet!
    if best_sheet is not None:
        polished, _ = exact_compact_in_dough(best_sheet["placements"], profile, clearance_cm, margin_cm, steps=1400, seed=808)
        if polished["waste_pct"] < best_sheet["waste_pct"]:
            best_sheet = polished
        # Try inserting extra pieces into newly opened space within original target sheet (a_target, b_target)!
        board_refill = outside.copy()
        for nm, tx, ty, th in best_sheet["placements"]:
            rv = transform_poly(SHAPES[nm]["verts"], 0.0, 0.0, th)
            m, ox, oy = rasterize_poly_conservative(rv, res, pad_cm=clearance_cm * 0.50)
            mh, mw = m.shape
            gx0 = int(round(tx / res + engine.cx - ox))
            gy0 = int(round(ty / res + engine.cy - oy))
            if 0 <= gx0 and gx0 + mw <= W and 0 <= gy0 and gy0 + mh <= H:
                board_refill[gy0:gy0 + mh, gx0:gx0 + mw] = np.maximum(board_refill[gy0:gy0 + mh, gx0:gx0 + mw], m)
        refill_pls = [list(p) for p in best_sheet["placements"]]
        added = 0
        while True:
            placed_any = False
            b_halo = (
                np.roll(board_refill, 2, 0) + np.roll(board_refill, -2, 0) +
                np.roll(board_refill, 2, 1) + np.roll(board_refill, -2, 1)
            )
            sc_fft = np.fft.rfft2((-(norm_r ** 2.0) - 0.50 * np.minimum(b_halo, 4.0)).astype(np.float32))
            for nm in area_desc:
                pose = engine.place_piece(board_refill, nm, sc_fft, list(range(engine.n_angles)), first=False)
                if pose is not None:
                    gx0, gy0, ai = pose
                    m, ox, oy, mh, mw, _, th = engine.masks[nm][ai]
                    board_refill[gy0:gy0 + mh, gx0:gx0 + mw] = np.maximum(board_refill[gy0:gy0 + mh, gx0:gx0 + mw], m)
                    refill_pls.append([nm, (gx0 + ox - engine.cx) * res, (gy0 + oy - engine.cy) * res, th])
                    added += 1
                    placed_any = True
                    break
            if not placed_any:
                break
        if added > 0:
            refilled, _ = exact_compact_in_dough(refill_pls, profile, clearance_cm, margin_cm, steps=1200, seed=909)
            if refilled["waste_pct"] < best_sheet["waste_pct"]:
                best_sheet = refilled
                print(f"  Post-compaction refill added +{added} cookie(s) -> ρ={best_sheet['waste_pct']:.2f}%")
        print(f"  Full-sheet WINNER: N={best_sheet['n_pieces']} Kekse | 2a×2b={best_sheet['a']*2:.1f}×{best_sheet['b']*2:.1f} cm | ρ={best_sheet['waste_pct']:.2f}% | min_d={best_sheet['min_dist_cm']*10:.2f} mm")
    return best_sheet


def run_full_autoresearch(
    clearance_cm: float = DEFAULT_CLEARANCE_CM,
    margin_cm: float = DEFAULT_MARGIN_CM,
) -> dict:
    """Execute the full Gingerbread Bench Auto-Research loop, ablation study, and full-sheet packing."""
    t0 = time.time()
    profile = ORGANIC_DOUGH
    print("=== GINGERBREAD BENCH · AUTO-RESEARCH LOOP ===")
    print(f"Primary domain: {profile.label}")
    print(f"10-set area: {TOTAL_10_AREA:.2f} cm² (Lebkuchenmann = {SHAPES['Lebkuchenmann']['area']:.2f} cm²)")
    print(f"Constraints: d_min = {clearance_cm*10:.1f} mm, rim margin m = {margin_cm*10:.1f} mm\n")

    research_log: list[dict] = []
    anim_frames: list[dict] = []

    def record_exp(exp_id: int, title: str, hypothesis: str, sol: dict, best_so_far: dict | None, capture: bool = True) -> dict:
        improved = best_so_far is None or sol["waste_pct"] < best_so_far["waste_pct"] - 0.01
        status = "keep" if improved else "discard"
        delta = 0.0 if best_so_far is None else sol["waste_pct"] - best_so_far["waste_pct"]
        entry = {
            "id": exp_id,
            "title": title,
            "hypothesis": hypothesis,
            "waste_pct": sol["waste_pct"],
            "efficiency_pct": sol["efficiency_pct"],
            "dough_area": sol["dough_area"],
            "a": sol["a"],
            "b": sol["b"],
            "min_dist_cm": sol["min_dist_cm"],
            "min_edge_cm": sol["min_edge_cm"],
            "status": status,
            "delta_pct": delta,
        }
        research_log.append(entry)
        print(f"[Exp {exp_id:02d}] {status.upper():7s} | ρ={sol['waste_pct']:5.2f}% (Δ={delta:+5.2f}%) | A={sol['dough_area']:6.2f} cm² | {title}")
        if improved:
            best_so_far = sol
            if capture:
                anim_frames.append({
                    "exp_id": exp_id,
                    "title": title,
                    "hypothesis": hypothesis,
                    "a": sol["a"],
                    "b": sol["b"],
                    "width_cm": sol["width_cm"],
                    "height_cm": sol["height_cm"],
                    "dough_area": sol["dough_area"],
                    "figures_area": sol["figures_area"],
                    "waste_area": sol["waste_area"],
                    "waste_pct": sol["waste_pct"],
                    "efficiency_pct": sol["efficiency_pct"],
                    "min_dist_cm": sol["min_dist_cm"],
                    "min_edge_cm": sol["min_edge_cm"],
                    "placements": sol["placements"],
                })
        return best_so_far

    # Exp 00: Naive 2x5 Baseline in Organic Dough
    naive_10 = build_naive_10(profile, clearance_cm, margin_cm)
    best_10 = record_exp(0, "Baseline: 2×5 Raster", "Unrotierte Reihenanordnung ohne Verzahnung", naive_10, None)

    # Build reusable high-res FFT engine for 10-set (0.7 mm resolution, 72 angles = 5 deg)
    engine = RasterNFPEngine(H=224, W=256, res=0.07, n_angles=72, clearance_cm=clearance_cm)
    area_desc = sorted(NAMES, key=lambda k: SHAPES[k]["area"], reverse=True)

    # Exp 01: Isotropic Radial FFT (ar = 1.05, no contact halo)
    s1 = engine.build_layout(area_desc, profile, ar=1.05, contact_w=0.0, ang_step=2, clearance_cm=clearance_cm, margin_cm=margin_cm)
    best_10 = record_exp(1, "Radial-FFT (isotrop)", "Fläche absteigend, 36 Winkel, r²-Zentrierung", s1, best_10)

    # Exp 02: Domain-Matched Empirical Polar Potential
    s2 = engine.build_layout(area_desc, profile, ar=1.0, contact_w=0.0, ang_step=2, clearance_cm=clearance_cm, margin_cm=margin_cm)
    best_10 = record_exp(2, "Empirisches Teig-Potenzial", "Potenzialfeld direkt an die IMG_0777-Fourier-Kontur angepasst", s2, best_10)

    # Exp 03: Contact-Halo Interlocking
    best_halo = None
    for cw in [3.0, 6.5, 10.0]:
        for ar in [1.22, 1.38, 1.54]:
            cand = engine.build_layout(area_desc, profile, ar=ar, contact_w=cw, ang_step=2, clearance_cm=clearance_cm, margin_cm=margin_cm)
            if cand and (best_halo is None or cand["waste_pct"] < best_halo["waste_pct"]):
                best_halo = cand
    best_10 = record_exp(3, "Kontakt-Halo-Verzahnung", "Belohnung direkter Nachbarkontakte schließt Innenlücken", best_halo, best_10)

    # Exp 04: Multi-Order Portfolio (50 diverse orders + aspect ratios)
    rng = np.random.default_rng(2026)
    pool = [best_10]
    for tr in range(50):
        ar = float(rng.choice([1.15, 1.28, 1.40, 1.55, 1.70]))
        cw = float(rng.choice([0.0, 3.0, 6.5, 10.5]))
        if tr == 0:
            ord_t = ["Engel", "Hahn", "Schaf", "Schwein", "Lebkuchenmann", "Tannenbaum", "Sternschnuppe", "Stern", "Glocke", "Zuckerstange"]
        elif tr == 1:
            ord_t = sorted(NAMES, key=lambda k: SHAPES[k]["radius"], reverse=True)
        elif tr == 2:
            # Lowest solidity (most concave) first!
            ord_t = sorted(NAMES, key=lambda k: SHAPES[k]["solidity"])
        else:
            ord_t = list(area_desc)
            for _ in range(int(rng.integers(2, 11))):
                i, j = rng.integers(0, 10, size=2)
                ord_t[i], ord_t[j] = ord_t[j], ord_t[i]
        cand = engine.build_layout(ord_t, profile, ar=ar, contact_w=cw, ang_step=3, clearance_cm=clearance_cm, margin_cm=margin_cm)
        if cand:
            pool.append(cand)
    pool.sort(key=lambda s: s["waste_pct"])
    best_10 = record_exp(4, "Reihenfolgen-Portfolio (50×)", "Konkave Anker zuerst, schlanke Füller an den Rand", pool[0], best_10)

    # Exp 05: Ruin-and-Recreate LNS on Top-5
    lns_pool = []
    for idx, cand in enumerate(pool[:5]):
        lns_pool.append(engine.ruin_and_recreate(cand, profile, rounds=22, seed=40 + idx, clearance_cm=clearance_cm, margin_cm=margin_cm))
    lns_pool.sort(key=lambda s: s["waste_pct"])
    best_10 = record_exp(5, "Ruin-&-Recreate (LNS)", "Rand-bestimmende Figuren auslösen & 72°-FFT neu einpassen", lns_pool[0], best_10)

    # Exp 06: Exact SE(2) Continuous Compaction (Round 1)
    comp_pool = []
    for idx, cand in enumerate(lns_pool[:4]):
        cs, snaps = exact_compact_in_dough(cand["placements"], profile, clearance_cm, margin_cm, steps=2600, seed=100 + idx, record_delta=2.0)
        comp_pool.append((cs, snaps))
    comp_pool.sort(key=lambda x: x[0]["waste_pct"])
    winner_r1, snaps_r1 = comp_pool[0]
    best_10 = record_exp(6, "Exakte SE(2)-Kompaktierung", "Stetige Rotation/Translation + 360°-Teighüllen-Fit", winner_r1, best_10)

    # Exp 07..09: Hybrid LNS + Deep Polish Cycles (Auto-Research Breakthrough Loop)
    cur_elite = winner_r1
    for cyc in range(3):
        exp_id = 7 + cyc
        jumped = engine.ruin_and_recreate(cur_elite, profile, rounds=24, seed=700 + cyc * 19, clearance_cm=clearance_cm, margin_cm=margin_cm)
        polished, _ = exact_compact_in_dough(jumped["placements"], profile, clearance_cm, margin_cm, steps=3000, seed=900 + cyc * 29)
        if polished["waste_pct"] < cur_elite["waste_pct"] - 0.04:
            cur_elite = polished
            best_10 = record_exp(exp_id, f"Hybrid LNS + Politur #{cyc+1}", "Topologischer Sprung + exakte Restspalt-Minimierung", polished, best_10)
        else:
            deep, _ = exact_compact_in_dough(cur_elite["placements"], profile, clearance_cm, margin_cm, steps=3000, seed=1200 + cyc * 23)
            if deep["waste_pct"] < cur_elite["waste_pct"] - 0.02:
                cur_elite = deep
                best_10 = record_exp(exp_id, f"Tiefen-Kompaktierung #{cyc+1}", "90°/180°-Wende-Moves & feine Winkeloptimierung", deep, best_10)
            else:
                best_10 = record_exp(exp_id, f"Konvergenz-Prüfung #{cyc+1}", "Kein tieferes Minimum gefunden (verworfen)", deep, best_10, capture=False)

    # Exp 10: Cross-Domain Transfer (Squircle-seeded LNS transferred to Organic Dough)
    sq_seed = engine.build_layout(area_desc, SQUIRCLE_DOUGH, ar=1.38, contact_w=6.5, ang_step=2, clearance_cm=clearance_cm, margin_cm=margin_cm)
    sq_lns = engine.ruin_and_recreate(sq_seed, SQUIRCLE_DOUGH, rounds=18, seed=555, clearance_cm=clearance_cm, margin_cm=margin_cm)
    transfer_comp, _ = exact_compact_in_dough(sq_lns["placements"], profile, clearance_cm, margin_cm, steps=3000, seed=556)
    best_10 = record_exp(10, "Superellipsen-Transfer → Organisch", "Symmetrisches Squircle-Optimum in organischen Teig übertragen & poliert", transfer_comp, best_10)

    # =========================================================================
    # DOUGH GEOMETRY ABLATION (Organic vs. Squircle vs. Pure Ellipse)
    # Optimize top layouts specifically inside Squircle and Pure Ellipse for fair comparison!
    # =========================================================================
    print("\n=== TEIGFORM-ABLATION (10er-Set: Organisch vs. Abgerundetes Rechteck vs. Ellipse) ===")
    ablation = {"organic": best_10}
    for prof in [SQUIRCLE_DOUGH, ELLIPSE_DOUGH]:
        # Run LNS + continuous compaction specifically tuned to `prof`!
        seed_sol = engine.build_layout(area_desc, prof, ar=1.42, contact_w=6.5, ang_step=2, clearance_cm=clearance_cm, margin_cm=margin_cm)
        cands_p = [
            seed_sol,
            canonicalize_in_dough(best_10["placements"], prof, margin_cm, clearance_cm),
            canonicalize_in_dough(lns_pool[0]["placements"], prof, margin_cm, clearance_cm),
        ]
        best_p = None
        for idx, cp in enumerate(cands_p):
            lns_p = engine.ruin_and_recreate(cp, prof, rounds=14, seed=200 + idx, clearance_cm=clearance_cm, margin_cm=margin_cm)
            comp_p, _ = exact_compact_in_dough(lns_p["placements"], prof, clearance_cm, margin_cm, steps=1800, seed=300 + idx)
            if best_p is None or comp_p["waste_pct"] < best_p["waste_pct"]:
                best_p = comp_p
        ablation[prof.key] = best_p
        print(f"  [{prof.key:9s}] 2a×2b={best_p['a']*2:.1f}×{best_p['b']*2:.1f} cm | A={best_p['dough_area']:.2f} cm² | ρ={best_p['waste_pct']:.2f}% | min_d={best_p['min_dist_cm']*10:.2f} mm")

    # =========================================================================
    # MODE 2: Full Kitchen Dough Sheet matching IMG_0777.jpg (~24.5 x 22.8 cm, R = 11.2 cm, n_i >= 1)
    # =========================================================================
    print("\n=== VOLLES BACKBLATT (Empirischer Handteig aus IMG_0777 ~24,5 × 22,8 cm, n_i >= 1) ===")
    full_sheet = solve_full_organic_sheet(profile, a_target=11.2, b_target=11.2, clearance_cm=clearance_cm, margin_cm=margin_cm)

    elapsed = time.time() - t0
    print(f"\nGingerbread Bench finished in {elapsed:.1f}s ({len(anim_frames)} animation keyframes).")

    profiles_meta = {
        prof.key: {
            "key": prof.key,
            "label": prof.label,
            "p": prof.p,
            "harmonics": [list(h) for h in prof.harmonics],
            "fixed_aspect": prof.fixed_aspect,
        }
        for prof in [ORGANIC_DOUGH, SQUIRCLE_DOUGH, ELLIPSE_DOUGH]
    }

    return {
        "benchmark": "Gingerbread Bench v0.1",
        "elapsed_sec": elapsed,
        "px_per_cm": float(33.0 * math.sqrt(3.0)),
        "clearance_cm": clearance_cm,
        "margin_cm": margin_cm,
        "profiles": profiles_meta,
        "shapes": {
            nm: {
                "verts": SHAPES[nm]["verts"].tolist(),
                "area": SHAPES[nm]["area"],
                "hull_area": SHAPES[nm]["hull_area"],
                "solidity": SHAPES[nm]["solidity"],
                "perimeter": SHAPES[nm]["perimeter"],
                "radius": SHAPES[nm]["radius"],
                "width": SHAPES[nm]["width"],
                "height": SHAPES[nm]["height"],
            }
            for nm in NAMES
        },
        "naive_10": naive_10,
        "compact_10": best_10,
        "ablation_10": ablation,
        "full_sheet": full_sheet,
        "research_log": research_log,
        "anim_frames": anim_frames,
    }
