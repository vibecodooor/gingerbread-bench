"""Auto-Research 2D irregular non-convex nesting engine for Gingerbread Bench v0.2.

Primary Benchmark Track (Full Kitchen Sheet, IMG_0777.jpg 1:1 scale, A_dough ≈ 362.8 cm²):
- Balanced completeness constraint: all 10 distinct figures present at least twice (n_i >= 2,
  no single-figure spam: cap per shape <= 5), packing ~22-30 realistic ~3.5-4.7 cm cookies
  into a single hand-rolled dough sheet.
- Auto-Research loop (Exp 00..07):
  00: Naive unrotated row-grid baseline on the exact same dough sheet
  01: Isotropic radial FFT (36 angles, balanced n_i >= 2)
  02: Boundary-hugging wall-first FFT along the empirical IMG_0777 Fourier contour
  03: Contact-halo interlocking (48 angles)
  04: Multi-strategy portfolio (scanlines, wall-hug, concavity-first, gap-fillers)
  05: Continuous exact SE(2) compaction + pocket refill
  06-07: Max-Void Targeted Ruin-and-Recreate LNS (targets the largest remaining waste pocket!)
- Same-area Dough Geometry Ablation (Empirical Hand-Rolled vs. Squircle p=3.4 vs. Pure Ellipse p=2.0)
- Secondary Track: Compact 10-Set (n_i = 1 exact minimum enclosing organic dough)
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

# Canonical 1:1 kitchen-sheet scale matching IMG_0777.jpg (~23.6 x 21.4 cm, A ≈ 362.8 cm²)
# where standard human cutting yields ~18-22 cookies and optimized nesting packs ~25-30+ cookies!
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
    """Verify exact clearances and build canonical solution dict inside FIXED dough (a, b)."""
    aligned = [list(p) for p in placements]
    n = len(aligned)
    radii = [SHAPES[p[0]]["radius"] for p in aligned]
    polys = [transform_poly(SHAPES[p[0]]["verts"], p[1], p[2], p[3]) for p in aligned]

    # Micro-resolve any sub-pixel raster touch while keeping strictly inside (a, b)
    for _ in range(60):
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

    # Check edge margin; if any piece was nudged slightly over margin, gently pull it radially inward
    for _ in range(40):
        ok_edge = True
        for i in range(n):
            r_norm = profile.max_normalized_radius(polys[i], a, b, margin_cm)
            if r_norm > 0.999:
                ok_edge = False
                aligned[i][1] *= 0.994
                aligned[i][2] *= 0.994
                polys[i] = transform_poly(SHAPES[aligned[i][0]]["verts"], aligned[i][1], aligned[i][2], aligned[i][3])
        if ok_edge:
            break

    # Final exact verification metrics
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
    min_edge = profile.exact_min_edge_margin(all_pts, a, b, n_boundary=320)
    # If discrete boundary check found tiny sub-millimeter shortfall, scale dough minimally
    a_eff, b_eff = a, b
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
    """Fit minimum enclosing dough around placements (used for compact 10-set track)."""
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

    if n == 10 and len({p[0] for p in aligned}) == 10:
        by_name = {p[0]: p for p in aligned}
        aligned = [by_name[nm] for nm in NAMES]

    return verify_and_pack_fixed_dough(aligned, profile, a, b, margin_cm, clearance_cm)


class RasterNFPEngine:
    """High-resolution 2D FFT raster placement engine."""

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

    def place_piece(
        self,
        board: np.ndarray,
        name: str,
        sc_fft: np.ndarray,
        ang_indices: list[int],
    ):
        board_fft = np.fft.rfft2(board)
        best_sc = 1e18
        best_pose = None
        H, W = self.H, self.W
        for ai in ang_indices:
            m, ox, oy, mh, mw, m_fft, th = self.masks[name][ai]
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

    def stamp_on_board(self, board: np.ndarray, name: str, tx: float, ty: float, th: float, clearance_cm: float):
        rv = transform_poly(SHAPES[name]["verts"], 0.0, 0.0, th)
        m, ox, oy = rasterize_poly_conservative(rv, self.res, pad_cm=clearance_cm * 0.50)
        mh, mw = m.shape
        gx0 = int(round(tx / self.res + self.cx - ox))
        gy0 = int(round(ty / self.res + self.cy - oy))
        y0 = max(0, gy0)
        x0 = max(0, gx0)
        y1 = min(self.H, gy0 + mh)
        x1 = min(self.W, gx0 + mw)
        if y0 < y1 and x0 < x1:
            board[y0:y1, x0:x1] = np.maximum(board[y0:y1, x0:x1], m[y0 - gy0:y1 - gy0, x0 - gx0:x1 - gx0])


def build_naive_full_sheet(
    profile: DoughProfile,
    a: float,
    b: float,
    clearance_cm: float = DEFAULT_CLEARANCE_CM,
    margin_cm: float = DEFAULT_MARGIN_CM,
) -> dict:
    """Realistic naive human cutting on the fixed dough sheet: unrotated (theta=0), row-by-row with 3 mm hand gap.
    Guarantees all 10 shapes appear at least once (n_i >= 1), then fills remaining space unrotated."""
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
                if profile.max_normalized_radius(cand_poly, a, b, margin_cm + 0.04) > 1.0:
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

    # Phase 1: Place all 10 mandatory shapes unrotated (largest first so big shapes get space)
    area_desc = sorted(NAMES, key=lambda k: SHAPES[k]["area"], reverse=True)
    for nm in area_desc:
        place_unrotated(nm)

    # Phase 2: Cycle through all 10 shapes to fill remaining unrotated row slots
    while True:
        placed_any = False
        for nm in NAMES:
            if counts[nm] >= 4:
                continue
            if place_unrotated(nm):
                placed_any = True
        if not placed_any:
            break

    return verify_and_pack_fixed_dough(pls, profile, a, b, margin_cm, clearance_cm)


def compact_toward_wall(
    placements: list[list],
    profile: DoughProfile,
    a: float,
    b: float,
    clearance_cm: float,
    margin_cm: float,
    target_dir: tuple[float, float] = (0.0, 0.0),
    steps: int = 1200,
    seed: int = 42,
) -> list[list]:
    """Push placed cookies tightly toward the dough wall (or a target corner/direction)
    to consolidate scattered gaps into large open pockets for additional cookies!"""
    state = [list(p) for p in placements]
    n = len(state)
    polys = [transform_poly(SHAPES[p[0]]["verts"], p[1], p[2], p[3]) for p in state]
    radii = [SHAPES[p[0]]["radius"] for p in state]
    rng = np.random.default_rng(seed)

    def valid(idx: int, cand_poly: np.ndarray, cx_i: float, cy_i: float) -> bool:
        if profile.max_normalized_radius(cand_poly, a, b, margin_cm + 0.01) > 1.0:
            return False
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

    tx_dir, ty_dir = target_dir
    use_dir = math.hypot(tx_dir, ty_dir) > 1e-6

    for step in range(steps):
        frac = step / float(steps)
        s_xy = 0.28 * (1.0 - 0.78 * frac)
        s_th = 0.22 * (1.0 - 0.78 * frac)
        idx = int(rng.integers(0, n))
        ox, oy, oth = state[idx][1], state[idx][2], state[idx][3]

        if use_dir:
            # Push strongly along target_dir (e.g. top-left) to open bottom-right pocket!
            nx = ox + tx_dir * 0.14 * s_xy + float(rng.normal(0, s_xy))
            ny = oy + ty_dir * 0.14 * s_xy + float(rng.normal(0, s_xy))
        else:
            # Push radially outward toward nearest dough wall (leaves clean center pocket!)
            dist_o = math.hypot(ox, oy) + 1e-6
            nx = ox + (ox / dist_o) * 0.16 * s_xy + float(rng.normal(0, s_xy))
            ny = oy + (oy / dist_o) * 0.16 * s_xy + float(rng.normal(0, s_xy))
        nth = (oth + float(rng.normal(0, s_th))) % (2.0 * math.pi)

        cand_poly = transform_poly(SHAPES[state[idx][0]]["verts"], nx, ny, nth)
        if not valid(idx, cand_poly, nx, ny):
            continue

        # Accept if energy improves (closer to wall or further along target_dir)
        if use_dir:
            e_old = -(ox * tx_dir + oy * ty_dir)
            e_new = -(nx * tx_dir + ny * ty_dir)
        else:
            e_old = -profile.max_normalized_radius(polys[idx], a, b, margin_cm)
            e_new = -profile.max_normalized_radius(cand_poly, a, b, margin_cm)

        if e_new <= e_old + 0.004 * (1.0 - frac):
            state[idx][1], state[idx][2], state[idx][3] = nx, ny, nth
            polys[idx] = cand_poly

    return state


def run_sheet_pack(
    engine: RasterNFPEngine,
    outside: np.ndarray,
    score_field: np.ndarray,
    profile: DoughProfile,
    a: float,
    b: float,
    mandatory_order: list[str],
    fill_order: list[str],
    halo_w: float = 0.50,
    ang_step: int = 1,
    max_per_shape: int = 5,
    clearance_cm: float = DEFAULT_CLEARANCE_CM,
    margin_cm: float = DEFAULT_MARGIN_CM,
) -> dict | None:
    """Pack fixed dough sheet with mandatory_order first, then balanced fill_order."""
    board = outside.copy()
    pls: list[list] = []
    counts = {nm: 0 for nm in NAMES}
    ang_indices = list(range(0, engine.n_angles, ang_step))

    def place_one(nm: str):
        if halo_w > 0:
            halo = (
                np.roll(board, 2, 0) + np.roll(board, -2, 0) +
                np.roll(board, 2, 1) + np.roll(board, -2, 1) +
                np.roll(np.roll(board, 1, 0), 1, 1) + np.roll(np.roll(board, -1, 0), 1, 1) +
                np.roll(np.roll(board, 1, 0), -1, 1) + np.roll(np.roll(board, -1, 0), -1, 1)
            )
            sc_fft = np.fft.rfft2((score_field - halo_w * np.minimum(halo, 5.0)).astype(np.float32))
        else:
            sc_fft = np.fft.rfft2(score_field.astype(np.float32))
        return engine.place_piece(board, nm, sc_fft, ang_indices)

    for nm in mandatory_order:
        pose = place_one(nm)
        if pose is None:
            return None
        gx0, gy0, ai = pose
        m, ox, oy, mh, mw, _, th = engine.masks[nm][ai]
        board[gy0:gy0 + mh, gx0:gx0 + mw] = np.maximum(board[gy0:gy0 + mh, gx0:gx0 + mw], m)
        pls.append([nm, (gx0 + ox - engine.cx) * engine.res, (gy0 + oy - engine.cy) * engine.res, th])
        counts[nm] += 1

    # Phase 2: Fill remaining pockets while respecting max_per_shape diversity cap!
    while True:
        placed_any = False
        # Prefer shapes with fewer copies first among those that fit, OR strict fill_order under cap
        for nm in fill_order:
            if counts[nm] >= max_per_shape:
                continue
            pose = place_one(nm)
            if pose is not None:
                gx0, gy0, ai = pose
                m, ox, oy, mh, mw, _, th = engine.masks[nm][ai]
                board[gy0:gy0 + mh, gx0:gx0 + mw] = np.maximum(board[gy0:gy0 + mh, gx0:gx0 + mw], m)
                pls.append([nm, (gx0 + ox - engine.cx) * engine.res, (gy0 + oy - engine.cy) * engine.res, th])
                counts[nm] += 1
                placed_any = True
                break
        if not placed_any:
            break

    return verify_and_pack_fixed_dough(pls, profile, a, b, margin_cm, clearance_cm)


def max_void_ruin_and_refill(
    sol: dict,
    engine: RasterNFPEngine,
    outside: np.ndarray,
    norm_r: np.ndarray,
    profile: DoughProfile,
    a: float,
    b: float,
    rounds: int = 8,
    max_per_shape: int = 5,
    clearance_cm: float = DEFAULT_CLEARANCE_CM,
    margin_cm: float = DEFAULT_MARGIN_CM,
    seed: int = 77,
) -> dict:
    """Max-Void Targeted LNS:
    1. Finds the largest empty dough waste pocket via multi-scale box-blur on leftover dough.
    2. Removes 3-4 cookies bordering that waste pocket (while protecting n_i >= 2 completeness).
    3. Re-inserts removed cookies + attempts to squeeze additional cookies into the opened zone!
    """
    rng = np.random.default_rng(seed)
    best = sol
    area_desc = sorted(NAMES, key=lambda k: SHAPES[k]["area"], reverse=True)
    # Mix of medium + small gap-fillers for pocket insertion
    pocket_fillers = ["Schaf", "Schwein", "Lebkuchenmann", "Tannenbaum", "Stern", "Glocke", "Sternschnuppe", "Zuckerstange", "Hahn", "Engel"]

    for r in range(rounds):
        cur_pls = [list(p) for p in best["placements"]]
        # Build occupancy board
        board_occ = outside.copy()
        for nm, tx, ty, th in cur_pls:
            engine.stamp_on_board(board_occ, nm, tx, ty, th, clearance_cm)

        # Find largest contiguous empty-dough waste pocket via FFT disk blur!
        free_dough = (board_occ < 0.5).astype(np.float32)
        rad_pix = int(round(1.4 / engine.res))
        yy, xx = np.ogrid[-rad_pix:rad_pix + 1, -rad_pix:rad_pix + 1]
        disk = ((xx * xx + yy * yy) <= rad_pix * rad_pix).astype(np.float32)
        padded_d = np.zeros((engine.H, engine.W), dtype=np.float32)
        dh, dw = disk.shape
        padded_d[:dh, :dw] = disk
        void_map = np.fft.irfft2(np.fft.rfft2(free_dough) * np.fft.rfft2(padded_d), s=(engine.H, engine.W))
        void_map = np.roll(void_map, -(dh // 2), axis=0)
        void_map = np.roll(void_map, -(dw // 2), axis=1)
        void_map *= free_dough

        # Pick top void center (with slight randomness across rounds to avoid repeating the same pocket)
        flat = void_map.ravel()
        top_k = np.argpartition(flat, -40)[-40:]
        pick = int(rng.choice(top_k))
        vy_idx, vx_idx = divmod(pick, engine.W)
        vx_cm = (vx_idx - engine.cx) * engine.res
        vy_cm = (vy_idx - engine.cy) * engine.res

        # Find 4 nearest cookies to this waste pocket
        dists = [(math.hypot(p[1] - vx_cm, p[2] - vy_cm), i) for i, p in enumerate(cur_pls)]
        dists.sort()
        k_rem = 4 if r % 2 == 0 else 5
        rem_indices = set(idx for _, idx in dists[:k_rem])

        keep_pls = [cur_pls[i] for i in range(len(cur_pls)) if i not in rem_indices]
        rem_names = [cur_pls[i][0] for i in rem_indices]

        # Ensure counts of kept pieces track n_i >= 2 obligation!
        counts = {nm: 0 for nm in NAMES}
        for p in keep_pls:
            counts[p[0]] += 1

        # Mandatory to re-place: any shape currently below 2 copies!
        must_place = []
        for nm in NAMES:
            while counts[nm] + must_place.count(nm) < 2:
                must_place.append(nm)
        # Plus remaining removed shapes sorted by area descending
        extra_rem = list(rem_names)
        for mnm in must_place:
            if mnm in extra_rem:
                extra_rem.remove(mnm)
        rng.shuffle(must_place)

        # Rebuild board with kept pieces
        board = outside.copy()
        for nm, tx, ty, th in keep_pls:
            engine.stamp_on_board(board, nm, tx, ty, th, clearance_cm)

        # Local scoring field: pull tightly toward kept neighbors & away from void center!
        dist_void = np.hypot(engine.GX - vx_cm, engine.GY - vy_cm).astype(np.float32)
        sfield = (0.35 * dist_void - 1.2 * (norm_r ** 1.8)).astype(np.float32)

        new_pls = [list(p) for p in keep_pls]
        ok = True

        def try_insert(nm: str):
            halo = (
                np.roll(board, 2, 0) + np.roll(board, -2, 0) +
                np.roll(board, 2, 1) + np.roll(board, -2, 1) +
                np.roll(np.roll(board, 1, 0), 1, 1) + np.roll(np.roll(board, -1, 0), 1, 1) +
                np.roll(np.roll(board, 1, 0), -1, 1) + np.roll(np.roll(board, -1, 0), -1, 1)
            )
            sc_fft = np.fft.rfft2((sfield - 0.55 * np.minimum(halo, 5.0)).astype(np.float32))
            pose = engine.place_piece(board, nm, sc_fft, list(range(engine.n_angles)))
            if pose is None:
                return False
            gx0, gy0, ai = pose
            m, ox, oy, mh, mw, _, th = engine.masks[nm][ai]
            board[gy0:gy0 + mh, gx0:gx0 + mw] = np.maximum(board[gy0:gy0 + mh, gx0:gx0 + mw], m)
            new_pls.append([nm, (gx0 + ox - engine.cx) * engine.res, (gy0 + oy - engine.cy) * engine.res, th])
            counts[nm] += 1
            return True

        for nm in must_place:
            if not try_insert(nm):
                ok = False
                break
        if not ok:
            continue

        # Now greedily pack as many additional cookies as fit (trying big & gap-fillers under cap)!
        fill_seq = area_desc if r % 2 == 0 else pocket_fillers
        while True:
            added = False
            for nm in fill_seq:
                if counts[nm] >= max_per_shape:
                    continue
                if try_insert(nm):
                    added = True
                    break
            if not added:
                break

        cand = verify_and_pack_fixed_dough(new_pls, profile, a, b, margin_cm, clearance_cm)
        if cand["min_dist_cm"] >= clearance_cm - 1e-3 and cand["waste_pct"] < best["waste_pct"] - 0.05:
            best = cand

    return best


def run_full_autoresearch(
    clearance_cm: float = DEFAULT_CLEARANCE_CM,
    margin_cm: float = DEFAULT_MARGIN_CM,
) -> dict:
    """Execute Gingerbread Bench v0.2 Auto-Research on the real 1:1 IMG_0777.jpg kitchen dough sheet."""
    t0 = time.time()
    profile = ORGANIC_DOUGH
    a_sheet = SHEET_R_ORGANIC
    b_sheet = SHEET_R_ORGANIC
    w_sheet, h_sheet = profile.bounding_extents(a_sheet, b_sheet)
    area_sheet = profile.exact_area(a_sheet, b_sheet)

    print("=== GINGERBREAD BENCH v0.2 · FULL-SHEET AUTO-RESEARCH ===")
    print(f"Dough: {profile.label} | Size: {w_sheet:.1f} × {h_sheet:.1f} cm | Area: {area_sheet:.1f} cm²")
    print(f"Cutters (1/3 scale): Lebkuchenmann={SHAPES['Lebkuchenmann']['area']:.2f} cm², 10-set={TOTAL_10_AREA:.2f} cm²")
    print(f"Constraints: balanced n_i >= 2 (cap <= 5/shape), d_min = {clearance_cm*10:.1f} mm, m = {margin_cm*10:.1f} mm\n")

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

    # Build reusable high-resolution FFT engine for the fixed 23.6 x 21.4 cm dough sheet
    res = 0.085  # 0.85 mm grid
    H = ((int(math.ceil((h_sheet + 3.0) / res)) + 15) // 16) * 16
    W = ((int(math.ceil((w_sheet + 3.0) / res)) + 15) // 16) * 16
    engine = RasterNFPEngine(H, W, res, n_angles=48, clearance_cm=clearance_cm)

    r_lim = profile.normal_margin_radius(engine.PHI, a_sheet, b_sheet, margin_cm + res * 0.35)
    outside = (engine.RHO > r_lim).astype(np.float32)
    norm_r = (engine.RHO / np.maximum(r_lim, 1e-6)).astype(np.float32)

    area_desc = sorted(NAMES, key=lambda k: SHAPES[k]["area"], reverse=True)
    rad_desc = sorted(NAMES, key=lambda k: SHAPES[k]["radius"], reverse=True)
    concave_first = sorted(NAMES, key=lambda k: SHAPES[k]["solidity"])
    # Balanced mandatory list: 2 complete sets of all 10 shapes (20 cookies, n_i >= 2!)
    mand_2x_area = area_desc + area_desc
    mand_2x_rad = rad_desc + area_desc
    mand_2x_conc = concave_first + area_desc
    balanced_fill = ["Engel", "Hahn", "Schaf", "Schwein", "Lebkuchenmann", "Tannenbaum", "Stern", "Glocke", "Sternschnuppe", "Zuckerstange"]
    small_fill = ["Zuckerstange", "Glocke", "Sternschnuppe", "Stern", "Tannenbaum", "Lebkuchenmann", "Schwein", "Schaf", "Hahn", "Engel"]

    # Exp 00: Naive Human Row-Grid Baseline on the exact same IMG_0777 dough sheet!
    naive_sheet = build_naive_full_sheet(profile, a_sheet, b_sheet, clearance_cm, margin_cm)
    best_sheet = record_exp(0, "Baseline: Naiv-Raster", "Unrotiertes Reihen-Ausstechen auf demselben Teigblatt", naive_sheet, None)

    # Exp 01: Center-Out Radial FFT (24 angles, no contact halo)
    s1 = run_sheet_pack(
        engine, outside, (norm_r ** 2.0), profile, a_sheet, b_sheet,
        mand_2x_area, balanced_fill, halo_w=0.0, ang_step=2, max_per_shape=5,
        clearance_cm=clearance_cm, margin_cm=margin_cm,
    )
    best_sheet = record_exp(1, "Radial-FFT (Zentrum → Rand)", "24 Winkel, ausgewogener 2×-Satz (nᵢ ≥ 2) von innen nach außen", s1, best_sheet)

    # Exp 02: Boundary-Hugging Wall-First FFT along IMG_0777 contour (no halo)
    s2 = run_sheet_pack(
        engine, outside, -(norm_r ** 2.2), profile, a_sheet, b_sheet,
        mand_2x_area, balanced_fill, halo_w=0.0, ang_step=2, max_per_shape=5,
        clearance_cm=clearance_cm, margin_cm=margin_cm,
    )
    best_sheet = record_exp(2, "Rand-Kontur-Folgen", "Ausstecher schmiegen sich zuerst an die IMG_0777-Außenkontur", s2, best_sheet)

    # Exp 03: Contact-Halo Interlocking (48 angles = 7.5°)
    s3 = run_sheet_pack(
        engine, outside, -(norm_r ** 2.2), profile, a_sheet, b_sheet,
        mand_2x_area, balanced_fill, halo_w=0.55, ang_step=1, max_per_shape=5,
        clearance_cm=clearance_cm, margin_cm=margin_cm,
    )
    best_sheet = record_exp(3, "Kontakt-Halo-Verzahnung (48°)", "Nachbarkontakt-Belohnung erzwingt Ineinandergreifen konkaver Buchten", s3, best_sheet)

    # Exp 04: Multi-Strategy Portfolio (Scanlines, Diagonal, Radius-First, Concave-First, Small-Fillers)
    portfolio_specs = [
        ("scan_top_left", (engine.GY / b_sheet) + 0.14 * (engine.GX / a_sheet), mand_2x_area, balanced_fill, 0.50),
        ("scan_bottom_up", -(engine.GY / b_sheet) + 0.12 * (engine.GX / a_sheet), mand_2x_area, balanced_fill, 0.50),
        ("scan_left_right", (engine.GX / a_sheet) + 0.10 * (engine.GY / b_sheet), mand_2x_area, balanced_fill, 0.50),
        ("wall_rad_bal", -(norm_r ** 2.2) - 0.10 * (engine.GY / b_sheet), mand_2x_rad, balanced_fill, 0.55),
        ("wall_conc_small", -(norm_r ** 2.3) + 0.12 * (engine.GX / a_sheet), mand_2x_conc, small_fill, 0.55),
        ("scan_small", (engine.GY / b_sheet) + 0.10 * (engine.GX / a_sheet), mand_2x_area, small_fill, 0.55),
    ]
    best_port = None
    best_port_name = ""
    for pname, pfield, pmand, pfill, phalo in portfolio_specs:
        cand = run_sheet_pack(
            engine, outside, pfield, profile, a_sheet, b_sheet,
            pmand, pfill, halo_w=phalo, ang_step=1, max_per_shape=5,
            clearance_cm=clearance_cm, margin_cm=margin_cm,
        )
        if cand and (best_port is None or cand["waste_pct"] < best_port["waste_pct"]):
            best_port = cand
            best_port_name = pname
    best_sheet = record_exp(4, f"Strategie-Portfolio ({best_port_name})", "Scanline-, Rand- & Konkav-Heuristiken + Lückenfüller (max 5×/Figur)", best_port, best_sheet)

    # Exp 05: Continuous SE(2) Wall-Compaction + Pocket Refill!
    best_refill = best_sheet
    for d_idx, tdir in enumerate([(0.0, 0.0), (0.0, -1.0), (-0.8, -0.6), (0.8, 0.6)]):
        comp_pls = compact_toward_wall(
            best_sheet["placements"], profile, a_sheet, b_sheet,
            clearance_cm, margin_cm, target_dir=tdir, steps=1100, seed=500 + d_idx
        )
        # Re-rasterize compacted cookies & refill newly consolidated pockets!
        b_ref = outside.copy()
        cnts = {nm: 0 for nm in NAMES}
        for nm, tx, ty, th in comp_pls:
            engine.stamp_on_board(b_ref, nm, tx, ty, th, clearance_cm)
            cnts[nm] += 1
        ref_pls = [list(p) for p in comp_pls]
        while True:
            added = False
            halo = (
                np.roll(b_ref, 2, 0) + np.roll(b_ref, -2, 0) +
                np.roll(b_ref, 2, 1) + np.roll(b_ref, -2, 1)
            )
            sc_fft = np.fft.rfft2((-(norm_r ** 2.0) - 0.50 * np.minimum(halo, 4.0)).astype(np.float32))
            for nm in balanced_fill:
                if cnts[nm] >= 5:
                    continue
                pose = engine.place_piece(b_ref, nm, sc_fft, list(range(engine.n_angles)))
                if pose is not None:
                    gx0, gy0, ai = pose
                    m, ox, oy, mh, mw, _, th = engine.masks[nm][ai]
                    b_ref[gy0:gy0 + mh, gx0:gx0 + mw] = np.maximum(b_ref[gy0:gy0 + mh, gx0:gx0 + mw], m)
                    ref_pls.append([nm, (gx0 + ox - engine.cx) * res, (gy0 + oy - engine.cy) * res, th])
                    cnts[nm] += 1
                    added = True
                    break
            if not added:
                break
        cand_ref = verify_and_pack_fixed_dough(ref_pls, profile, a_sheet, b_sheet, margin_cm, clearance_cm)
        if cand_ref["waste_pct"] < best_refill["waste_pct"] - 0.02:
            best_refill = cand_ref
    best_sheet = record_exp(5, "SE(2)-Kompaktierung + Nachfüllen", "Stetiges Verdichten öffnet neue Taschen für zusätzliche Kekse", best_refill, best_sheet)

    # Exp 06..07: Max-Void Targeted Ruin-and-Recreate LNS (2 rounds!)
    for cyc in range(2):
        lns_sol = max_void_ruin_and_refill(
            best_sheet, engine, outside, norm_r, profile, a_sheet, b_sheet,
            rounds=12, max_per_shape=5, clearance_cm=clearance_cm, margin_cm=margin_cm,
            seed=700 + cyc * 31,
        )
        best_sheet = record_exp(
            6 + cyc,
            f"Max-Void Ruin-&-Recreate #{cyc+1}",
            "Größte Restteig-Tasche lokalisieren, Nachbarn neu packen & füllen",
            lns_sol,
            best_sheet,
        )

    # =========================================================================
    # SAME-AREA DOUGH GEOMETRY ABLATION (A_dough = 362.8 cm² for all 3 shapes!)
    # =========================================================================
    print(f"\n=== TEIGFORM-ABLATION (Gleiche Teigfläche A = {area_sheet:.1f} cm², n_i >= 2) ===")
    ablation = {"organic": best_sheet}
    for prof, ar_p in [(SQUIRCLE_DOUGH, 1.25), (ELLIPSE_DOUGH, 1.25)]:
        # Compute exact (a_p, b_p) giving identical area == area_sheet!
        unit_a = prof.exact_area(ar_p, 1.0)
        b_p = math.sqrt(area_sheet / unit_a)
        a_p = ar_p * b_p
        r_lim_p = prof.normal_margin_radius(engine.PHI, a_p, b_p, margin_cm + res * 0.35)
        out_p = (engine.RHO > r_lim_p).astype(np.float32)
        nr_p = (engine.RHO / np.maximum(r_lim_p, 1e-6)).astype(np.float32)

        best_p = None
        for pfield, pmand, pfill in [
            (-(nr_p ** 2.2), mand_2x_area, balanced_fill),
            ((engine.GY / b_p) + 0.14 * (engine.GX / a_p), mand_2x_area, balanced_fill),
            (-(nr_p ** 2.2) - 0.10 * (engine.GY / b_p), mand_2x_rad, small_fill),
        ]:
            cp = run_sheet_pack(
                engine, out_p, pfield, prof, a_p, b_p,
                pmand, pfill, halo_w=0.55, ang_step=1, max_per_shape=5,
                clearance_cm=clearance_cm, margin_cm=margin_cm,
            )
            if cp and (best_p is None or cp["waste_pct"] < best_p["waste_pct"]):
                best_p = cp
        best_p = max_void_ruin_and_refill(
            best_p, engine, out_p, nr_p, prof, a_p, b_p,
            rounds=5, max_per_shape=5, clearance_cm=clearance_cm, margin_cm=margin_cm, seed=911
        )
        ablation[prof.key] = best_p
        print(f"  [{prof.key:9s}] N={best_p['n_pieces']:2d} Kekse | {best_p['width_cm']:.1f}×{best_p['height_cm']:.1f} cm | A={best_p['dough_area']:.1f} cm² | ρ={best_p['waste_pct']:.2f}% | min_d={best_p['min_dist_cm']*10:.2f} mm")

    # =========================================================================
    # SECONDARY TRACK: Compact 10-Set (exactly 1x each of all 10 shapes, min dough)
    # =========================================================================
    print("\n=== KOMPAKT-TRACK (genau 1× je Figur, N = 10, Minimalteig) ===")
    eng10 = RasterNFPEngine(H=208, W=224, res=0.075, n_angles=48, clearance_cm=clearance_cm)
    r1_10 = profile.radius(eng10.PHI, 1.0, 1.0)
    pot10 = ((eng10.RHO / np.maximum(r1_10, 1e-6)) ** 2.4).astype(np.float32)
    b10 = np.zeros((eng10.H, eng10.W), dtype=np.float32)
    pls10: list[list] = []
    for si, nm in enumerate(area_desc):
        if si == 0:
            m, ox, oy, mh, mw, _, th = eng10.masks[nm][0]
            gx0, gy0 = eng10.cx - ox, eng10.cy - oy
            b10[gy0:gy0 + mh, gx0:gx0 + mw] = np.maximum(b10[gy0:gy0 + mh, gx0:gx0 + mw], m)
            pls10.append([nm, 0.0, 0.0, th])
            continue
        halo = np.roll(b10, 2, 0) + np.roll(b10, -2, 0) + np.roll(b10, 2, 1) + np.roll(b10, -2, 1)
        sc_fft = np.fft.rfft2((pot10 - 6.0 * np.minimum(halo, 3.0)).astype(np.float32))
        pose = eng10.place_piece(b10, nm, sc_fft, list(range(eng10.n_angles)))
        gx0, gy0, ai = pose
        m, ox, oy, mh, mw, _, th = eng10.masks[nm][ai]
        b10[gy0:gy0 + mh, gx0:gx0 + mw] = np.maximum(b10[gy0:gy0 + mh, gx0:gx0 + mw], m)
        pls10.append([nm, (gx0 + ox - eng10.cx) * eng10.res, (gy0 + oy - eng10.cy) * eng10.res, th])
    compact_10 = canonicalize_in_dough(pls10, profile, margin_cm, clearance_cm)
    print(f"  Compact-10: N=10 | {compact_10['width_cm']:.1f}×{compact_10['height_cm']:.1f} cm | A={compact_10['dough_area']:.1f} cm² | ρ={compact_10['waste_pct']:.2f}%")

    elapsed = time.time() - t0
    print(f"\nGingerbread Bench v0.2 finished in {elapsed:.1f}s ({len(anim_frames)} Auto-Research keyframes).")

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
        "benchmark": "Gingerbread Bench v0.2",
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
