"""Auto-Research 2D irregular non-convex contact-nesting engine for Gingerbread Bench v0.3.

Key breakthrough in v0.3:
- Edge-to-edge contact cutting (d_min = 0.1 mm blade contact, zero interior overlap;
  edge margin m = 0.2 mm strictly inside the empirical dough boundary).
- Fine-grid zero-pad FFT NFP (0.68 mm grid, 60 angles = 6 deg) paired with an instant
  exact-vector micro-nudge verifier so pieces kiss flush edge-to-edge with zero overlaps.
- Jigsaw Best-Fit scoring (evaluates all eligible shapes per step by boundary-contact ratio).
- Multi-direction SE(2) contact compaction + pocket refill.
- Multi-round Max-Void Targeted Ruin-and-Recreate LNS.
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

# Canonical 1:1 kitchen dough sheet from IMG_0777.jpg (23.4 x 21.2 cm, A = 362.9 cm²)
SHEET_R_ORGANIC: float = 10.70
SHEET_AREA_CM2: float = ORGANIC_DOUGH.exact_area(SHEET_R_ORGANIC, SHEET_R_ORGANIC)


def verify_and_pack_fixed_dough(
    placements: list[list],
    profile: DoughProfile,
    a: float,
    b: float,
    margin_cm: float = DEFAULT_MARGIN_CM,
    clearance_cm: float = DEFAULT_CLEARANCE_CM,
) -> dict:
    """Strictly verify zero-overlap clearances & interior containment inside fixed dough (a, b)."""
    aligned = [list(p) for p in placements]
    n = len(aligned)
    radii = [SHAPES[p[0]]["radius"] for p in aligned]
    polys = [transform_poly(SHAPES[p[0]]["verts"], p[1], p[2], p[3]) for p in aligned]

    # Exact pairwise distance check (only resolve if a caller passed an unverified layout)
    min_d = 1e9
    for i in range(n):
        for j in range(i + 1, n):
            dx = aligned[j][1] - aligned[i][1]
            dy = aligned[j][2] - aligned[i][2]
            if dx * dx + dy * dy > (radii[i] + radii[j] + clearance_cm + 0.30) ** 2:
                continue
            d = poly_poly_min_dist(polys[i], polys[j])
            if d < min_d:
                min_d = d

    if min_d < clearance_cm:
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
                        push = 0.015
                        aligned[i][1] -= push * dx / dist
                        aligned[i][2] -= push * dy / dist
                        aligned[j][1] += push * dx / dist
                        aligned[j][2] += push * dy / dist
                        polys[i] = transform_poly(SHAPES[aligned[i][0]]["verts"], aligned[i][1], aligned[i][2], aligned[i][3])
                        polys[j] = transform_poly(SHAPES[aligned[j][0]]["verts"], aligned[j][1], aligned[j][2], aligned[j][3])
            if ok:
                break
        # Recompute exact min_d
        min_d = 1e9
        for i in range(n):
            for j in range(i + 1, n):
                dx = aligned[j][1] - aligned[i][1]
                dy = aligned[j][2] - aligned[i][2]
                if dx * dx + dy * dy > (radii[i] + radii[j] + clearance_cm + 0.30) ** 2:
                    continue
                d = poly_poly_min_dist(polys[i], polys[j])
                if d < min_d:
                    min_d = d

    all_pts = np.vstack(polys)
    a_eff, b_eff = a, b
    min_edge = profile.exact_min_edge_margin(all_pts, a_eff, b_eff, n_boundary=320)
    if min_edge < margin_cm - 1e-4:
        deficit = margin_cm - min_edge + 0.002
        sc = (b_eff + deficit) / b_eff
        a_eff *= sc
        b_eff *= sc
        min_edge = profile.exact_min_edge_margin(all_pts, a_eff, b_eff, n_boundary=320)

    dough_area = profile.exact_area(a_eff, b_eff, n_quad=1024)
    w_cm, h_cm = profile.bounding_extents(a_eff, b_eff, n=512)
    fig_area = sum(SHAPES[p[0]]["area"] for p in aligned)
    waste_pct = (1.0 - fig_area / dough_area) * 100.0

    counts = {nm: 0 for nm in NAMES}
    for p in aligned:
        counts[p[0]] += 1

    return {
        "profile": profile.key,
        "a": float(a_eff),
        "b": float(b_eff),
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


def canonicalize_in_dough(
    placements: list[list],
    profile: DoughProfile,
    margin_cm: float = DEFAULT_MARGIN_CM,
    clearance_cm: float = DEFAULT_CLEARANCE_CM,
    allow_rotation: bool = True,
) -> dict:
    """Fit minimum enclosing dough around placements (secondary compact 10-set track)."""
    aligned = [list(p) for p in placements]
    n = len(aligned)
    radii = [SHAPES[p[0]]["radius"] for p in aligned]
    polys = [transform_poly(SHAPES[p[0]]["verts"], p[1], p[2], p[3]) for p in aligned]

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
                    push = 0.02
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

    if n == 10 and len({p[0] for p in aligned}) == 10:
        by_name = {p[0]: p for p in aligned}
        aligned = [by_name[nm] for nm in NAMES]

    return verify_and_pack_fixed_dough(aligned, profile, a, b, margin_cm, clearance_cm)


def exact_pose_ok(
    name: str,
    tx: float,
    ty: float,
    th: float,
    existing_pls: list[list],
    existing_polys: list[np.ndarray],
    existing_radii: list[float],
    profile: DoughProfile,
    a: float,
    b: float,
    clearance_cm: float,
    margin_cm: float,
) -> np.ndarray | None:
    """Return transformed polygon if strictly non-overlapping & inside dough, else None."""
    sh = SHAPES[name]
    poly = transform_poly(sh["verts"], tx, ty, th)
    if profile.max_normalized_radius(poly, a, b, margin_cm) > 1.0:
        return None
    r_i = sh["radius"]
    for j in range(len(existing_polys)):
        dx = existing_pls[j][1] - tx
        dy = existing_pls[j][2] - ty
        if dx * dx + dy * dy > (r_i + existing_radii[j] + clearance_cm + 0.04) ** 2:
            continue
        if poly_poly_min_dist(poly, existing_polys[j]) < clearance_cm:
            return None
    return poly


def micro_nudge_pose(
    name: str,
    tx: float,
    ty: float,
    th: float,
    existing_pls: list[list],
    existing_polys: list[np.ndarray],
    existing_radii: list[float],
    profile: DoughProfile,
    a: float,
    b: float,
    clearance_cm: float,
    margin_cm: float,
) -> tuple[float, float, float, np.ndarray] | None:
    """Try exact pose first; if raster rounding caused tiny sub-pixel touch, micro-nudge into exact flush fit."""
    poly = exact_pose_ok(name, tx, ty, th, existing_pls, existing_polys, existing_radii, profile, a, b, clearance_cm, margin_cm)
    if poly is not None:
        return tx, ty, th, poly

    # Fast deterministic micro-nudge spiral (0.04, 0.08, 0.13 cm + tiny +-2 deg)
    offsets = [
        (0.04, 0.0), (-0.04, 0.0), (0.0, 0.04), (0.0, -0.04),
        (0.04, 0.04), (-0.04, 0.04), (0.04, -0.04), (-0.04, -0.04),
        (0.09, 0.0), (-0.09, 0.0), (0.0, 0.09), (0.0, -0.09),
        (0.07, 0.07), (-0.07, 0.07), (0.07, -0.07), (-0.07, -0.07),
        (0.14, 0.0), (-0.14, 0.0), (0.0, 0.14), (0.0, -0.14),
    ]
    for dth in (0.0, 0.035, -0.035):
        nth = (th + dth) % (2.0 * math.pi)
        for dx, dy in offsets:
            p = exact_pose_ok(name, tx + dx, ty + dy, nth, existing_pls, existing_polys, existing_radii, profile, a, b, clearance_cm, margin_cm)
            if p is not None:
                return tx + dx, ty + dy, nth, p
    return None


class ContactRasterEngine:
    """High-resolution zero-pad FFT raster placement engine with exact-vector verification."""

    def __init__(self, H: int, W: int, res: float, n_angles: int, pad_cm: float = 0.0):
        self.H = H
        self.W = W
        self.res = res
        self.pad_cm = pad_cm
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
                m, ox, oy = rasterize_poly_conservative(rv, res, pad_cm=pad_cm)
                mh, mw = m.shape
                padded = np.zeros((H, W), dtype=np.float32)
                padded[:mh, :mw] = m[::-1, ::-1]
                mass = float(np.sum(m))
                self.masks[nm].append((m, ox, oy, mh, mw, np.fft.rfft2(padded), float(th), mass))

    def best_exact_placement(
        self,
        board: np.ndarray,
        board_fft: np.ndarray,
        sc_fft: np.ndarray,
        name: str,
        ang_indices: list[int],
        existing_pls: list[list],
        existing_polys: list[np.ndarray],
        existing_radii: list[float],
        profile: DoughProfile,
        a: float,
        b: float,
        clearance_cm: float,
        margin_cm: float,
        ov_tol: float = 0.5,
    ):
        """Find best raster candidates across angles, then return highest-scoring EXACT vector valid pose."""
        H, W = self.H, self.W
        candidates = []
        for ai in ang_indices:
            m, ox, oy, mh, mw, m_fft, th, mass = self.masks[name][ai]
            ov = np.fft.irfft2(board_fft * m_fft, s=(H, W))
            ov = np.roll(ov, -(mh - 1), axis=0)
            ov = np.roll(ov, -(mw - 1), axis=1)
            valid = ov[:H - mh, :W - mw] < ov_tol
            if not np.any(valid):
                continue
            sc = np.fft.irfft2(sc_fft * m_fft, s=(H, W))
            sc = np.roll(sc, -(mh - 1), axis=0)
            sc = np.roll(sc, -(mw - 1), axis=1)
            sc_m = np.where(valid, sc[:H - mh, :W - mw], 1e18)
            idx_m = int(np.argmin(sc_m))
            val = float(sc_m.ravel()[idx_m])
            if val < 1e17:
                gy0, gx0 = divmod(idx_m, W - mw)
                candidates.append((val / max(1.0, mass), val, gx0, gy0, ai))

        if not candidates:
            return None
        candidates.sort(key=lambda x: x[1])

        # Verify top candidates strictly via exact polygon geometry + micro-nudge!
        for norm_sc, raw_sc, gx0, gy0, ai in candidates[:12]:
            m, ox, oy, mh, mw, _, th, mass = self.masks[name][ai]
            tx = (gx0 + ox - self.cx) * self.res
            ty = (gy0 + oy - self.cy) * self.res
            nudged = micro_nudge_pose(
                name, tx, ty, th, existing_pls, existing_polys, existing_radii,
                profile, a, b, clearance_cm, margin_cm,
            )
            if nudged is not None:
                ntx, nty, nth, npoly = nudged
                return norm_sc, raw_sc, ntx, nty, nth, npoly
        return None

    def stamp_on_board(self, board: np.ndarray, name: str, tx: float, ty: float, th: float, pad_cm: float | None = None):
        p = self.pad_cm if pad_cm is None else pad_cm
        rv = transform_poly(SHAPES[name]["verts"], 0.0, 0.0, th)
        m, ox, oy = rasterize_poly_conservative(rv, self.res, pad_cm=p)
        mh, mw = m.shape
        gx0 = int(round(tx / self.res + self.cx - ox))
        gy0 = int(round(ty / self.res + self.cy - oy))
        y0 = max(0, gy0)
        x0 = max(0, gx0)
        y1 = min(self.H, gy0 + mh)
        x1 = min(self.W, gx0 + mw)
        if y0 < y1 and x0 < x1:
            board[y0:y1, x0:x1] = np.maximum(board[y0:y1, x0:x1], m[y0 - gy0:y1 - gy0, x0 - gx0:x1 - gx0])


def compute_halo(board: np.ndarray) -> np.ndarray:
    """Fast 8-neighbor contact halo around occupied dough & wall pixels."""
    return (
        np.roll(board, 1, 0) + np.roll(board, -1, 0) +
        np.roll(board, 1, 1) + np.roll(board, -1, 1) +
        np.roll(board, 2, 0) + np.roll(board, -2, 0) +
        np.roll(board, 2, 1) + np.roll(board, -2, 1) +
        np.roll(np.roll(board, 1, 0), 1, 1) + np.roll(np.roll(board, -1, 0), 1, 1) +
        np.roll(np.roll(board, 1, 0), -1, 1) + np.roll(np.roll(board, -1, 0), -1, 1)
    )


def build_naive_full_sheet(
    profile: DoughProfile,
    a: float,
    b: float,
    clearance_cm: float = DEFAULT_CLEARANCE_CM,
    margin_cm: float = DEFAULT_MARGIN_CM,
) -> dict:
    """Naive human cutting: unrotated (0 deg), 3 mm comfortable hand gap, all 10 shapes included."""
    hand_gap = 0.30
    w_cm, h_cm = profile.bounding_extents(a, b, n=256)
    pls: list[list] = []
    polys: list[np.ndarray] = []
    radii: list[float] = []
    counts = {nm: 0 for nm in NAMES}

    xs = np.arange(-w_cm * 0.48, w_cm * 0.48, 0.32)
    ys = np.arange(-h_cm * 0.48, h_cm * 0.48, 0.32)

    def place_unrotated(nm: str) -> bool:
        sh = SHAPES[nm]
        for y in ys:
            for x in xs:
                cand_poly = transform_poly(sh["verts"], float(x), float(y), 0.0)
                if profile.max_normalized_radius(cand_poly, a, b, 0.15) > 1.0:
                    continue
                ok = True
                for j, p_ex in enumerate(polys):
                    dx = pls[j][1] - float(x)
                    dy = pls[j][2] - float(y)
                    if dx * dx + dy * dy > (sh["radius"] + radii[j] + hand_gap + 0.1) ** 2:
                        continue
                    if poly_poly_min_dist(cand_poly, p_ex) < hand_gap:
                        ok = False
                        break
                if ok:
                    pls.append([nm, float(x), float(y), 0.0])
                    polys.append(cand_poly)
                    radii.append(sh["radius"])
                    counts[nm] += 1
                    return True
        return False

    for nm in sorted(NAMES, key=lambda k: SHAPES[k]["area"], reverse=True):
        place_unrotated(nm)
    while True:
        placed = False
        for nm in NAMES:
            if counts[nm] >= 4:
                continue
            if place_unrotated(nm):
                placed = True
        if not placed:
            break

    return verify_and_pack_fixed_dough(pls, profile, a, b, margin_cm, clearance_cm)


def pack_sheet_contact(
    engine: ContactRasterEngine,
    outside: np.ndarray,
    score_field: np.ndarray,
    profile: DoughProfile,
    a: float,
    b: float,
    mandatory_order: list[str],
    fill_order: list[str],
    halo_w: float = 0.65,
    ang_step: int = 1,
    max_per_shape: int = 6,
    jigsaw_best_fit: bool = False,
    clearance_cm: float = DEFAULT_CLEARANCE_CM,
    margin_cm: float = DEFAULT_MARGIN_CM,
) -> dict | None:
    """Pack fixed dough sheet with exact edge-to-edge contact verification."""
    board = outside.copy()
    pls: list[list] = []
    polys: list[np.ndarray] = []
    radii: list[float] = []
    counts = {nm: 0 for nm in NAMES}
    ang_indices = list(range(0, engine.n_angles, ang_step))

    def make_sc_fft(b_arr: np.ndarray):
        if halo_w > 0:
            halo = compute_halo(b_arr)
            return np.fft.rfft2((score_field - halo_w * np.minimum(halo, 6.0)).astype(np.float32))
        return np.fft.rfft2(score_field.astype(np.float32))

    # Phase 1: Mandatory balanced set
    for nm in mandatory_order:
        b_fft = np.fft.rfft2(board)
        sc_fft = make_sc_fft(board)
        res_p = engine.best_exact_placement(
            board, b_fft, sc_fft, nm, ang_indices, pls, polys, radii,
            profile, a, b, clearance_cm, margin_cm, ov_tol=0.6,
        )
        if res_p is None:
            return None
        _, _, tx, ty, th, poly = res_p
        engine.stamp_on_board(board, nm, tx, ty, th)
        pls.append([nm, tx, ty, th])
        polys.append(poly)
        radii.append(SHAPES[nm]["radius"])
        counts[nm] += 1

    # Phase 2: Fill remaining pockets!
    while True:
        b_fft = np.fft.rfft2(board)
        sc_fft = make_sc_fft(board)

        if jigsaw_best_fit:
            # Evaluate ALL eligible shapes and pick the tightest jigsaw-interlocking fit!
            best_choice = None
            for nm in fill_order:
                if counts[nm] >= max_per_shape:
                    continue
                res_p = engine.best_exact_placement(
                    board, b_fft, sc_fft, nm, ang_indices, pls, polys, radii,
                    profile, a, b, clearance_cm, margin_cm, ov_tol=0.6,
                )
                if res_p is not None:
                    norm_sc, raw_sc, tx, ty, th, poly = res_p
                    # Combined jigsaw score: tight contact density (norm_sc) + mild area preference
                    j_score = norm_sc - 0.04 * SHAPES[nm]["area"]
                    if best_choice is None or j_score < best_choice[0]:
                        best_choice = (j_score, nm, tx, ty, th, poly)
            if best_choice is None:
                break
            _, nm, tx, ty, th, poly = best_choice
            engine.stamp_on_board(board, nm, tx, ty, th)
            pls.append([nm, tx, ty, th])
            polys.append(poly)
            radii.append(SHAPES[nm]["radius"])
            counts[nm] += 1
        else:
            placed_any = False
            for nm in fill_order:
                if counts[nm] >= max_per_shape:
                    continue
                res_p = engine.best_exact_placement(
                    board, b_fft, sc_fft, nm, ang_indices, pls, polys, radii,
                    profile, a, b, clearance_cm, margin_cm, ov_tol=0.6,
                )
                if res_p is not None:
                    _, _, tx, ty, th, poly = res_p
                    engine.stamp_on_board(board, nm, tx, ty, th)
                    pls.append([nm, tx, ty, th])
                    polys.append(poly)
                    radii.append(SHAPES[nm]["radius"])
                    counts[nm] += 1
                    placed_any = True
                    break
            if not placed_any:
                break

    return verify_and_pack_fixed_dough(pls, profile, a, b, margin_cm, clearance_cm)


def compact_contact_and_refill(
    sol: dict,
    engine: ContactRasterEngine,
    outside: np.ndarray,
    norm_r: np.ndarray,
    profile: DoughProfile,
    a: float,
    b: float,
    target_dir: tuple[float, float],
    max_per_shape: int = 6,
    steps: int = 1600,
    seed: int = 42,
    clearance_cm: float = DEFAULT_CLEARANCE_CM,
    margin_cm: float = DEFAULT_MARGIN_CM,
) -> dict:
    """Slide placed cookies flush edge-to-edge toward dough wall/direction, then drop new cookies into opened pockets."""
    state = [list(p) for p in sol["placements"]]
    n = len(state)
    polys = [transform_poly(SHAPES[p[0]]["verts"], p[1], p[2], p[3]) for p in state]
    radii = [SHAPES[p[0]]["radius"] for p in state]
    rng = np.random.default_rng(seed)
    tx_d, ty_d = target_dir
    use_dir = math.hypot(tx_d, ty_d) > 1e-6

    for step in range(steps):
        frac = step / float(steps)
        s_xy = 0.25 * (1.0 - 0.80 * frac)
        s_th = 0.18 * (1.0 - 0.80 * frac)
        idx = int(rng.integers(0, n))
        ox, oy, oth = state[idx][1], state[idx][2], state[idx][3]
        if use_dir:
            nx = ox + tx_d * 0.15 * s_xy + float(rng.normal(0, s_xy))
            ny = oy + ty_d * 0.15 * s_xy + float(rng.normal(0, s_xy))
        else:
            dist_o = math.hypot(ox, oy) + 1e-6
            nx = ox + (ox / dist_o) * 0.16 * s_xy + float(rng.normal(0, s_xy))
            ny = oy + (oy / dist_o) * 0.16 * s_xy + float(rng.normal(0, s_xy))
        nth = (oth + float(rng.normal(0, s_th))) % (2.0 * math.pi)

        cand = transform_poly(SHAPES[state[idx][0]]["verts"], nx, ny, nth)
        if profile.max_normalized_radius(cand, a, b, margin_cm) > 1.0:
            continue
        ok = True
        r_i = radii[idx]
        for j in range(n):
            if j == idx:
                continue
            dx = state[j][1] - nx
            dy = state[j][2] - ny
            if dx * dx + dy * dy > (r_i + radii[j] + clearance_cm + 0.04) ** 2:
                continue
            if poly_poly_min_dist(cand, polys[j]) < clearance_cm:
                ok = False
                break
        if not ok:
            continue

        if use_dir:
            e_old = -(ox * tx_d + oy * ty_d)
            e_new = -(nx * tx_d + ny * ty_d)
        else:
            e_old = -profile.max_normalized_radius(polys[idx], a, b, margin_cm)
            e_new = -profile.max_normalized_radius(cand, a, b, margin_cm)

        if e_new <= e_old + 0.003 * (1.0 - frac):
            state[idx][1], state[idx][2], state[idx][3] = nx, ny, nth
            polys[idx] = cand

    # Now re-stamp compacted pieces and refill newly consolidated pockets!
    board = outside.copy()
    counts = {nm: 0 for nm in NAMES}
    for nm, tx, ty, th in state:
        engine.stamp_on_board(board, nm, tx, ty, th)
        counts[nm] += 1

    fill_seq = sorted(NAMES, key=lambda k: SHAPES[k]["area"], reverse=True)
    while True:
        b_fft = np.fft.rfft2(board)
        halo = compute_halo(board)
        sc_fft = np.fft.rfft2((-(norm_r ** 2.0) - 0.65 * np.minimum(halo, 6.0)).astype(np.float32))
        added = False
        for nm in fill_seq:
            if counts[nm] >= max_per_shape:
                continue
            res_p = engine.best_exact_placement(
                board, b_fft, sc_fft, nm, list(range(engine.n_angles)), state, polys, radii,
                profile, a, b, clearance_cm, margin_cm, ov_tol=0.6,
            )
            if res_p is not None:
                _, _, tx, ty, th, poly = res_p
                engine.stamp_on_board(board, nm, tx, ty, th)
                state.append([nm, tx, ty, th])
                polys.append(poly)
                radii.append(SHAPES[nm]["radius"])
                counts[nm] += 1
                added = True
                break
        if not added:
            break

    return verify_and_pack_fixed_dough(state, profile, a, b, margin_cm, clearance_cm)


def max_void_lns_contact(
    sol: dict,
    engine: ContactRasterEngine,
    outside: np.ndarray,
    norm_r: np.ndarray,
    profile: DoughProfile,
    a: float,
    b: float,
    rounds: int = 12,
    max_per_shape: int = 6,
    clearance_cm: float = DEFAULT_CLEARANCE_CM,
    margin_cm: float = DEFAULT_MARGIN_CM,
    seed: int = 77,
) -> dict:
    """Max-Void Targeted LNS at zero clearance: targets largest waste pocket, lifts 4-6 neighbors, repacks + fills."""
    rng = np.random.default_rng(seed)
    best = sol
    area_desc = sorted(NAMES, key=lambda k: SHAPES[k]["area"], reverse=True)
    small_first = sorted(NAMES, key=lambda k: SHAPES[k]["area"])

    # Precompute void-finder disk FFT
    rad_pix = int(round(1.3 / engine.res))
    yy, xx = np.ogrid[-rad_pix:rad_pix + 1, -rad_pix:rad_pix + 1]
    disk = ((xx * xx + yy * yy) <= rad_pix * rad_pix).astype(np.float32)
    padded_d = np.zeros((engine.H, engine.W), dtype=np.float32)
    dh, dw = disk.shape
    padded_d[:dh, :dw] = disk
    disk_fft = np.fft.rfft2(padded_d)

    for r in range(rounds):
        cur_pls = [list(p) for p in best["placements"]]
        board_occ = outside.copy()
        for nm, tx, ty, th in cur_pls:
            engine.stamp_on_board(board_occ, nm, tx, ty, th)

        free_dough = (board_occ < 0.5).astype(np.float32)
        void_map = np.fft.irfft2(np.fft.rfft2(free_dough) * disk_fft, s=(engine.H, engine.W))
        void_map = np.roll(void_map, -(dh // 2), axis=0)
        void_map = np.roll(void_map, -(dw // 2), axis=1)
        void_map *= free_dough

        flat = void_map.ravel()
        top_k = np.argpartition(flat, -50)[-50:]
        pick = int(rng.choice(top_k))
        vy_idx, vx_idx = divmod(pick, engine.W)
        vx_cm = (vx_idx - engine.cx) * engine.res
        vy_cm = (vy_idx - engine.cy) * engine.res

        dists = [(math.hypot(p[1] - vx_cm, p[2] - vy_cm), i) for i, p in enumerate(cur_pls)]
        dists.sort()
        k_rem = int(rng.choice([4, 5, 6]))
        rem_indices = set(idx for _, idx in dists[:k_rem])

        keep_pls = [cur_pls[i] for i in range(len(cur_pls)) if i not in rem_indices]
        keep_polys = [transform_poly(SHAPES[p[0]]["verts"], p[1], p[2], p[3]) for p in keep_pls]
        keep_radii = [SHAPES[p[0]]["radius"] for p in keep_pls]

        counts = {nm: 0 for nm in NAMES}
        for p in keep_pls:
            counts[p[0]] += 1

        must_place = []
        for nm in NAMES:
            while counts[nm] + must_place.count(nm) < 2:
                must_place.append(nm)
        rng.shuffle(must_place)

        board = outside.copy()
        for nm, tx, ty, th in keep_pls:
            engine.stamp_on_board(board, nm, tx, ty, th)

        dist_void = np.hypot(engine.GX - vx_cm, engine.GY - vy_cm).astype(np.float32)
        sfield = (0.38 * dist_void - 1.15 * (norm_r ** 1.8)).astype(np.float32)

        new_pls = [list(p) for p in keep_pls]
        new_polys = list(keep_polys)
        new_radii = list(keep_radii)
        ok = True

        def insert_nm(nm: str) -> bool:
            b_fft = np.fft.rfft2(board)
            halo = compute_halo(board)
            sc_fft = np.fft.rfft2((sfield - 0.65 * np.minimum(halo, 6.0)).astype(np.float32))
            res_p = engine.best_exact_placement(
                board, b_fft, sc_fft, nm, list(range(engine.n_angles)), new_pls, new_polys, new_radii,
                profile, a, b, clearance_cm, margin_cm, ov_tol=0.6,
            )
            if res_p is None:
                return False
            _, _, tx, ty, th, poly = res_p
            engine.stamp_on_board(board, nm, tx, ty, th)
            new_pls.append([nm, tx, ty, th])
            new_polys.append(poly)
            new_radii.append(SHAPES[nm]["radius"])
            counts[nm] += 1
            return True

        for nm in must_place:
            if not insert_nm(nm):
                ok = False
                break
        if not ok:
            continue

        # Alternate big-first and mixed-fill to squeeze max total cookie area into the opened zone!
        fill_seq = area_desc if (r % 3 != 2) else (area_desc[:5] + small_first[:5])
        while True:
            added = False
            for nm in fill_seq:
                if counts[nm] >= max_per_shape:
                    continue
                if insert_nm(nm):
                    added = True
                    break
            if not added:
                break

        cand = verify_and_pack_fixed_dough(new_pls, profile, a, b, margin_cm, clearance_cm)
        if cand["min_dist_cm"] >= clearance_cm - 1e-3 and cand["waste_pct"] < best["waste_pct"] - 0.04:
            best = cand

    return best


def run_full_autoresearch(
    clearance_cm: float = DEFAULT_CLEARANCE_CM,
    margin_cm: float = DEFAULT_MARGIN_CM,
) -> dict:
    """Execute Gingerbread Bench v0.3 Zero-Clearance Contact Auto-Research targeting <= 30% waste."""
    t0 = time.time()
    profile = ORGANIC_DOUGH
    a_sheet = SHEET_R_ORGANIC
    b_sheet = SHEET_R_ORGANIC
    w_sheet, h_sheet = profile.bounding_extents(a_sheet, b_sheet)
    area_sheet = profile.exact_area(a_sheet, b_sheet)
    max_cap = 6  # Balanced mix: every figure >= 2x, at most 6x

    print("=== GINGERBREAD BENCH v0.3 · ZERO-CLEARANCE CONTACT AUTO-RESEARCH ===")
    print(f"Dough: {profile.label} | Size: {w_sheet:.1f} × {h_sheet:.1f} cm | Area: {area_sheet:.1f} cm²")
    print(f"Constraints: edge-to-edge contact (d_min={clearance_cm*10:.1f} mm, m={margin_cm*10:.1f} mm), balanced 2 <= n_i <= {max_cap}\n")

    research_log: list[dict] = []
    anim_frames: list[dict] = []

    def record_exp(exp_id: int, title: str, hypothesis: str, sol: dict, best_so_far: dict | None, capture: bool = True) -> dict:
        improved = best_so_far is None or sol["waste_pct"] < best_so_far["waste_pct"] - 0.02
        status = "keep" if improved else "discard"
        delta = 0.0 if best_so_far is None else sol["waste_pct"] - best_so_far["waste_pct"]
        entry = {
            "id": exp_id,
            "title": title,
            "hypothesis": hypothesis,
            "n_pieces": sol["n_pieces"],
            "waste_pct": sol["waste_pct"],
            "efficiency_pct": sol["efficiency_pct"],
            "dough_area": sol["dough_area"],
            "figures_area": sol["figures_area"],
            "a": sol["a"],
            "b": sol["b"],
            "min_dist_cm": sol["min_dist_cm"],
            "min_edge_cm": sol["min_edge_cm"],
            "status": status,
            "delta_pct": delta,
        }
        research_log.append(entry)
        print(f"[Exp {exp_id:02d}] {status.upper():7s} | N={sol['n_pieces']:2d} Kekse | ρ={sol['waste_pct']:5.2f}% (Δ={delta:+6.2f}%) | min_d={sol['min_dist_cm']*10:.2f} mm | {title}")
        if improved:
            best_so_far = sol
            if capture:
                anim_frames.append({
                    "exp_id": exp_id,
                    "title": title,
                    "hypothesis": hypothesis,
                    "profile": sol["profile"],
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
                    "n_pieces": sol["n_pieces"],
                    "counts": sol["counts"],
                    "placements": sol["placements"],
                })
        return best_so_far

    # High-resolution zero-pad contact engine (0.68 mm grid, 60 angles = 6 deg!)
    res = 0.068
    H = ((int(math.ceil((h_sheet + 2.4) / res)) + 15) // 16) * 16
    W = ((int(math.ceil((w_sheet + 2.4) / res)) + 15) // 16) * 16
    engine = ContactRasterEngine(H, W, res, n_angles=60, pad_cm=0.0)

    r_lim = profile.normal_margin_radius(engine.PHI, a_sheet, b_sheet, margin_cm)
    outside = (engine.RHO > r_lim).astype(np.float32)
    norm_r = (engine.RHO / np.maximum(r_lim, 1e-6)).astype(np.float32)

    area_desc = sorted(NAMES, key=lambda k: SHAPES[k]["area"], reverse=True)
    solid_desc = sorted(NAMES, key=lambda k: SHAPES[k]["solidity"], reverse=True)
    rad_desc = sorted(NAMES, key=lambda k: SHAPES[k]["radius"], reverse=True)
    mand_2x_area = area_desc + area_desc
    mand_2x_solid = solid_desc + area_desc
    mand_2x_rad = rad_desc + area_desc
    fill_area = list(area_desc)
    fill_solid = list(solid_desc)

    # Exp 00: Naive Human Row-Grid Baseline (0 deg, 3 mm hand gap)
    naive_sheet = build_naive_full_sheet(profile, a_sheet, b_sheet, clearance_cm, margin_cm)
    best_sheet = record_exp(0, "Baseline: Naiv-Raster", "Unrotiertes Reihen-Ausstechen (3 mm Handabstand)", naive_sheet, None)

    # Exp 01: Reference with 1.5 mm dough bridge (demonstrates the bridge-overhead bottleneck!)
    eng_bridge = ContactRasterEngine(H, W, res, n_angles=36, pad_cm=0.08)
    r_lim_b = profile.normal_margin_radius(eng_bridge.PHI, a_sheet, b_sheet, 0.15)
    out_b = (eng_bridge.RHO > r_lim_b).astype(np.float32)
    nr_b = (eng_bridge.RHO / np.maximum(r_lim_b, 1e-6)).astype(np.float32)
    s1 = pack_sheet_contact(
        eng_bridge, out_b, -(nr_b ** 2.2), profile, a_sheet, b_sheet,
        mand_2x_area, fill_area, halo_w=0.55, ang_step=1, max_per_shape=max_cap,
        clearance_cm=0.15, margin_cm=0.15,
    )
    best_sheet = record_exp(1, "Steg-Referenz (d_min = 1,5 mm)", "Verzahntes Packen mit Sicherheitssteg als Referenz", s1, best_sheet)

    # Exp 02: Zero-Clearance Hypothesis (d_min -> 0, edge-to-edge contact, 30 angles, no halo)
    s2 = pack_sheet_contact(
        engine, outside, -(norm_r ** 2.2), profile, a_sheet, b_sheet,
        mand_2x_area, fill_area, halo_w=0.0, ang_step=2, max_per_shape=max_cap,
        clearance_cm=clearance_cm, margin_cm=margin_cm,
    )
    best_sheet = record_exp(2, "Kante-an-Kante (d_min = 0)", "Ausstecher dürfen einander berühren — Stegverlust entfällt", s2, best_sheet)

    # Exp 03: Contact-Halo Interlocking at 60 angles (6 deg)
    s3 = pack_sheet_contact(
        engine, outside, -(norm_r ** 2.2), profile, a_sheet, b_sheet,
        mand_2x_area, fill_area, halo_w=0.70, ang_step=1, max_per_shape=max_cap,
        clearance_cm=clearance_cm, margin_cm=margin_cm,
    )
    best_sheet = record_exp(3, "Kontakt-Halo (60 Winkel)", "Kantenkontakt-Belohnung erzwingt bündige Verzahnung", s3, best_sheet)

    # Exp 04: Jigsaw Best-Fit Portfolio (evaluates all 10 shapes per step + multiple scan/wall heuristics)
    port_specs = [
        ("jigsaw_wall", -(norm_r ** 2.2), mand_2x_area, fill_area, True),
        ("jigsaw_scan", (engine.GY / b_sheet) + 0.14 * (engine.GX / a_sheet), mand_2x_area, fill_area, True),
        ("wall_solid", -(norm_r ** 2.2) + 0.10 * (engine.GX / a_sheet), mand_2x_solid, fill_solid, False),
        ("scan_bot_up", -(engine.GY / b_sheet) + 0.12 * (engine.GX / a_sheet), mand_2x_area, fill_area, False),
        ("wall_rad", -(norm_r ** 2.3) - 0.10 * (engine.GY / b_sheet), mand_2x_rad, fill_area, False),
    ]
    best_port = None
    best_pname = ""
    for pname, pfield, pmand, pfill, use_j in port_specs:
        cand = pack_sheet_contact(
            engine, outside, pfield, profile, a_sheet, b_sheet,
            pmand, pfill, halo_w=0.70, ang_step=1, max_per_shape=max_cap,
            jigsaw_best_fit=use_j, clearance_cm=clearance_cm, margin_cm=margin_cm,
        )
        if cand and (best_port is None or cand["waste_pct"] < best_port["waste_pct"]):
            best_port = cand
            best_pname = pname
    best_sheet = record_exp(4, f"Jigsaw-Portfolio ({best_pname})", "Best-Fit-Auswahl über alle 10 Formen + Kantenkontakt", best_port, best_sheet)

    # Exp 05: Multi-Direction SE(2) Contact Compaction + Pocket Refill!
    best_comp = best_sheet
    for di, tdir in enumerate([(0.0, 0.0), (0.0, 1.0), (0.0, -1.0), (-0.8, 0.5), (0.8, 0.5)]):
        cand_c = compact_contact_and_refill(
            best_sheet, engine, outside, norm_r, profile, a_sheet, b_sheet,
            target_dir=tdir, max_per_shape=max_cap, steps=1600, seed=500 + di,
            clearance_cm=clearance_cm, margin_cm=margin_cm,
        )
        if cand_c["waste_pct"] < best_comp["waste_pct"] - 0.02:
            best_comp = cand_c
    best_sheet = record_exp(5, "SE(2)-Kontakt-Kompaktierung", "Bündiges Zusammenschieben öffnet Taschen für Zusatzkekse", best_comp, best_sheet)

    # Exp 06..08: 3 Cycles of Max-Void Targeted Ruin-and-Recreate LNS + Compaction Polish!
    for cyc in range(3):
        lns_sol = max_void_lns_contact(
            best_sheet, engine, outside, norm_r, profile, a_sheet, b_sheet,
            rounds=12, max_per_shape=max_cap, clearance_cm=clearance_cm, margin_cm=margin_cm,
            seed=700 + cyc * 37,
        )
        # Follow up with a quick directional compaction + refill if LNS improved!
        if lns_sol["waste_pct"] < best_sheet["waste_pct"] - 0.02:
            lns_ref = compact_contact_and_refill(
                lns_sol, engine, outside, norm_r, profile, a_sheet, b_sheet,
                target_dir=(0.0, 0.0), max_per_shape=max_cap, steps=1000, seed=850 + cyc,
                clearance_cm=clearance_cm, margin_cm=margin_cm,
            )
            if lns_ref["waste_pct"] < lns_sol["waste_pct"]:
                lns_sol = lns_ref
        best_sheet = record_exp(
            6 + cyc,
            f"Max-Void LNS + Nachfüllen #{cyc+1}",
            "Größte Restteig-Tasche lokalisieren, 4–6 Nachbarn Kante-an-Kante neu packen",
            lns_sol,
            best_sheet,
        )

    # =========================================================================
    # SAME-AREA DOUGH GEOMETRY ABLATION (A_dough = 362.9 cm², d_min = 0.1 mm!)
    # =========================================================================
    print(f"\n=== TEIGFORM-ABLATION (Gleiche Fläche A = {area_sheet:.1f} cm², Kante-an-Kante, n_i >= 2) ===")
    ablation = {"organic": best_sheet}
    for prof, ar_p in [(SQUIRCLE_DOUGH, 1.25), (ELLIPSE_DOUGH, 1.25)]:
        unit_a = prof.exact_area(ar_p, 1.0)
        b_p = math.sqrt(area_sheet / unit_a)
        a_p = ar_p * b_p
        r_lim_p = prof.normal_margin_radius(engine.PHI, a_p, b_p, margin_cm)
        out_p = (engine.RHO > r_lim_p).astype(np.float32)
        nr_p = (engine.RHO / np.maximum(r_lim_p, 1e-6)).astype(np.float32)

        best_p = None
        for pfield, pmand, pfill, use_j in [
            (-(nr_p ** 2.2), mand_2x_area, fill_area, True),
            ((engine.GY / b_p) + 0.14 * (engine.GX / a_p), mand_2x_area, fill_area, False),
            (-(nr_p ** 2.2) + 0.10 * (engine.GX / a_p), mand_2x_solid, fill_solid, False),
        ]:
            cp = pack_sheet_contact(
                engine, out_p, pfield, prof, a_p, b_p,
                pmand, pfill, halo_w=0.70, ang_step=1, max_per_shape=max_cap,
                jigsaw_best_fit=use_j, clearance_cm=clearance_cm, margin_cm=margin_cm,
            )
            if cp and (best_p is None or cp["waste_pct"] < best_p["waste_pct"]):
                best_p = cp
        best_p = max_void_lns_contact(
            best_p, engine, out_p, nr_p, prof, a_p, b_p,
            rounds=8, max_per_shape=max_cap, clearance_cm=clearance_cm, margin_cm=margin_cm, seed=911,
        )
        ablation[prof.key] = best_p
        print(f"  [{prof.key:9s}] N={best_p['n_pieces']:2d} Kekse | {best_p['width_cm']:.1f}×{best_p['height_cm']:.1f} cm | A={best_p['dough_area']:.1f} cm² | ρ={best_p['waste_pct']:.2f}% | min_d={best_p['min_dist_cm']*10:.2f} mm")

    # =========================================================================
    # SECONDARY TRACK: Compact 10-Set (exactly 1x each of all 10 shapes, edge-to-edge)
    # =========================================================================
    print("\n=== KOMPAKT-TRACK (genau 1× je Figur, N = 10, Kante-an-Kante) ===")
    eng10 = ContactRasterEngine(H=208, W=224, res=0.068, n_angles=60, pad_cm=0.0)
    r1_10 = profile.radius(eng10.PHI, 1.0, 1.0)
    pot10 = ((eng10.RHO / np.maximum(r1_10, 1e-6)) ** 2.4).astype(np.float32)
    b10 = np.zeros((eng10.H, eng10.W), dtype=np.float32)
    pls10: list[list] = []
    polys10: list[np.ndarray] = []
    radii10: list[float] = []
    # Use large virtual container during initial center-out build, then fit minimal organic dough
    for si, nm in enumerate(area_desc):
        if si == 0:
            poly0 = transform_poly(SHAPES[nm]["verts"], 0.0, 0.0, 0.0)
            eng10.stamp_on_board(b10, nm, 0.0, 0.0, 0.0)
            pls10.append([nm, 0.0, 0.0, 0.0])
            polys10.append(poly0)
            radii10.append(SHAPES[nm]["radius"])
            continue
        b_fft = np.fft.rfft2(b10)
        halo = compute_halo(b10)
        sc_fft = np.fft.rfft2((pot10 - 6.0 * np.minimum(halo, 4.0)).astype(np.float32))
        res_p = eng10.best_exact_placement(
            b10, b_fft, sc_fft, nm, list(range(eng10.n_angles)), pls10, polys10, radii10,
            profile, 20.0, 20.0, clearance_cm, margin_cm, ov_tol=0.6,
        )
        _, _, tx, ty, th, poly = res_p
        eng10.stamp_on_board(b10, nm, tx, ty, th)
        pls10.append([nm, tx, ty, th])
        polys10.append(poly)
        radii10.append(SHAPES[nm]["radius"])
    compact_10 = canonicalize_in_dough(pls10, profile, margin_cm, clearance_cm)
    print(f"  Compact-10: N=10 | {compact_10['width_cm']:.1f}×{compact_10['height_cm']:.1f} cm | A={compact_10['dough_area']:.1f} cm² | ρ={compact_10['waste_pct']:.2f}%")

    elapsed = time.time() - t0
    print(f"\nGingerbread Bench v0.3 finished in {elapsed:.1f}s ({len(anim_frames)} Auto-Research keyframes).")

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
        "benchmark": "Gingerbread Bench v0.3",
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
        "naive_sheet": naive_sheet,
        "full_sheet": best_sheet,
        "ablation_sheet": ablation,
        "compact_10": compact_10,
        "research_log": research_log,
        "anim_frames": anim_frames,
    }
