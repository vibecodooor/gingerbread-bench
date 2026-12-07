"""Calibrated 10-figure cookie cutter dataset and exact 2D polygon geometry primitives."""

from __future__ import annotations

import math
import numpy as np

# Calibrated scale: 1/3 area of the 33 px/cm estimate => 33 * sqrt(3) ≈ 57.1577 px/cm.
# Cross-checked against dinner fork prongs (~1.9 cm) and standard Austrian ~3.5-4.8 cm cutters:
# Lebkuchenmann = 3.76 x 3.33 cm (6.98 cm²), total 10-set = 74.65 cm².
PX_PER_CM: float = 33.0 * math.sqrt(3.0)

# Physical zero-bridge contact clearances: cutters may touch flush edge-to-edge
# without overlapping interiors (0.1 mm numerical safety margin for strict non-crossing).
DEFAULT_CLEARANCE_CM: float = 0.01  # 0.1 mm (edge-to-edge blade contact, zero overlap)
DEFAULT_MARGIN_CM: float = 0.02     # 0.2 mm (flush to dough boundary, strictly inside)

# Exact cutting-edge silhouettes traced from the source photograph (pixel coords on 1152x1536 image)
RAW_POLYGONS_PX: dict[str, list[tuple[float, float]]] = {
    "Lebkuchenmann": [
        (218, 265), (212, 245), (222, 224), (245, 220), (266, 232),
        (272, 210), (270, 188), (282, 174), (302, 175), (316, 192), (320, 220),
        (344, 224), (376, 206), (404, 198), (422, 208), (425, 226), (408, 246), (374, 268),
        (368, 276),
        (398, 286), (422, 305), (428, 326), (416, 342), (392, 342), (362, 322), (336, 314),
        (324, 344), (314, 362), (292, 364), (274, 352), (270, 328), (274, 304),
        (254, 294), (232, 286),
    ],
    "Sternschnuppe": [
        (404, 264), (446, 246), (508, 232), (546, 224),
        (544, 184), (584, 184), (608, 145), (630, 186), (674, 186),
        (650, 224), (664, 268), (620, 266), (592, 304), (566, 268),
        (536, 278), (506, 308), (486, 342), (465, 312), (442, 308), (445, 286), (406, 276),
    ],
    "Tannenbaum": [
        (318, 434), (366, 398), (382, 405),
        (432, 364), (456, 404),
        (504, 346), (532, 408),
        (568, 392), (568, 466), (534, 462),
        (498, 526), (462, 464),
        (430, 502), (388, 464), (366, 474),
    ],
    "Schwein": [
        (392, 520), (422, 518), (432, 538), (472, 542), (504, 542),
        (514, 522), (540, 526), (532, 558),
        (560, 566), (578, 580), (572, 592), (594, 596), (594, 616), (572, 634),
        (556, 650), (556, 668), (538, 670), (516, 662),
        (468, 668), (418, 656), (388, 636),
        (368, 642), (356, 628), (362, 608), (376, 600), (384, 566),
    ],
    "Glocke": [
        (242, 626), (256, 612), (276, 624), (318, 624), (350, 628),
        (336, 668), (328, 712), (328, 756), (338, 774),
        (314, 788), (308, 804), (292, 814), (278, 804), (274, 790),
        (248, 788), (232, 742), (212, 700), (170, 668), (204, 646),
    ],
    "Stern": [
        (496, 694), (520, 746), (568, 762), (534, 804), (540, 862), (486, 858),
        (434, 892), (416, 834), (364, 808), (402, 764), (396, 714), (448, 728),
    ],
    "Hahn": [
        (290, 886), (296, 866), (314, 862), (332, 866), (352, 876), (364, 894),
        (368, 926), (364, 954), (408, 976),
        (444, 960), (478, 958), (486, 972), (476, 998), (474, 1020), (456, 1044),
        (436, 1058), (414, 1068), (394, 1086), (362, 1102),
        (320, 1104), (314, 1128), (284, 1112), (254, 1094), (264, 1084), (286, 1082), (284, 1062),
        (266, 1026), (264, 984), (280, 952),
        (268, 944), (278, 928), (264, 918), (284, 902),
    ],
    "Zuckerstange": [
        (578, 862), (596, 850), (612, 854), (618, 872), (608, 902),
        (572, 954), (544, 996), (534, 1022), (536, 1036), (548, 1036),
        (570, 1018), (592, 1010), (606, 1022), (606, 1046),
        (592, 1068), (566, 1082), (532, 1082), (500, 1068), (482, 1044), (478, 1008),
        (490, 966), (516, 924), (548, 886),
    ],
    "Engel": [
        (312, 1184), (304, 1158), (316, 1130), (340, 1120), (366, 1128), (376, 1152), (366, 1182),
        (396, 1172), (422, 1188), (436, 1216), (450, 1244), (420, 1252), (384, 1248),
        (394, 1296), (408, 1344), (398, 1364), (378, 1364), (362, 1372), (344, 1374),
        (324, 1370), (304, 1374), (282, 1372), (260, 1366), (238, 1356), (232, 1340),
        (264, 1296), (292, 1248),
        (258, 1246), (222, 1236), (240, 1202), (264, 1178), (290, 1172),
    ],
    "Schaf": [
        (462, 1138), (456, 1118), (468, 1114), (484, 1134), (504, 1154), (524, 1156),
        (538, 1130), (566, 1106), (602, 1094), (636, 1102), (662, 1124), (670, 1144),
        (714, 1142), (718, 1154), (714, 1168), (674, 1174), (674, 1196),
        (716, 1200), (718, 1214), (712, 1226), (670, 1222),
        (656, 1248), (630, 1268), (594, 1274), (560, 1262), (538, 1240), (522, 1214),
        (496, 1214), (478, 1238), (462, 1248), (456, 1230), (466, 1206), (454, 1184), (454, 1162),
    ],
}

NAMES: list[str] = list(RAW_POLYGONS_PX.keys())


def polygon_area_and_centroid(pts: np.ndarray) -> tuple[float, np.ndarray]:
    """Exact Shoelace area and area centroid for a simple 2D polygon."""
    pts = np.asarray(pts, dtype=np.float64)
    x, y = pts[:, 0], pts[:, 1]
    x2, y2 = np.roll(x, -1), np.roll(y, -1)
    cross = x * y2 - x2 * y
    signed_area = 0.5 * float(np.sum(cross))
    cx = float(np.sum((x + x2) * cross)) / (6.0 * signed_area)
    cy = float(np.sum((y + y2) * cross)) / (6.0 * signed_area)
    return abs(signed_area), np.array([cx, cy], dtype=np.float64)


def polygon_perimeter(pts: np.ndarray) -> float:
    pts = np.asarray(pts, dtype=np.float64)
    diffs = np.roll(pts, -1, axis=0) - pts
    return float(np.sum(np.linalg.norm(diffs, axis=1)))


def convex_hull_2d(pts: np.ndarray) -> np.ndarray:
    """Andrew's monotone chain 2D convex hull."""
    p = sorted((float(x), float(y)) for x, y in pts)
    if len(p) <= 2:
        return np.asarray(p, dtype=np.float64)

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower = []
    for pt in p:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], pt) <= 0:
            lower.pop()
        lower.append(pt)
    upper = []
    for pt in reversed(p):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], pt) <= 0:
            upper.pop()
        upper.append(pt)
    return np.asarray(lower[:-1] + upper[:-1], dtype=np.float64)


def load_shapes(px_per_cm: float = PX_PER_CM) -> dict[str, dict]:
    """Return centroid-centered polygons in cm with geometric descriptors (area, convexity, perimeter)."""
    shapes: dict[str, dict] = {}
    for name, pts in RAW_POLYGONS_PX.items():
        arr = np.asarray(pts, dtype=np.float64) / px_per_cm
        area, centroid = polygon_area_and_centroid(arr)
        centered = arr - centroid
        radius = float(np.max(np.linalg.norm(centered, axis=1)))
        w = float(centered[:, 0].max() - centered[:, 0].min())
        h = float(centered[:, 1].max() - centered[:, 1].min())
        hull = convex_hull_2d(centered)
        hull_area, _ = polygon_area_and_centroid(hull)
        shapes[name] = {
            "name": name,
            "verts": centered,
            "area": float(area),
            "hull_area": float(hull_area),
            "solidity": float(area / hull_area),
            "perimeter": polygon_perimeter(centered),
            "radius": radius,
            "width": w,
            "height": h,
        }
    return shapes


SHAPES = load_shapes(PX_PER_CM)
TOTAL_10_AREA: float = sum(SHAPES[n]["area"] for n in NAMES)


def transform_poly(verts: np.ndarray, tx: float, ty: float, theta: float) -> np.ndarray:
    """Apply rigid SE(2) motion: R(theta) * verts + [tx, ty]."""
    c, s = math.cos(theta), math.sin(theta)
    return np.column_stack([
        verts[:, 0] * c - verts[:, 1] * s + tx,
        verts[:, 0] * s + verts[:, 1] * c + ty,
    ])


def points_in_poly(pts: np.ndarray, poly: np.ndarray) -> np.ndarray:
    """Vectorized even-odd ray-casting point-in-polygon test."""
    px = pts[:, 0:1]
    py = pts[:, 1:2]
    x1 = poly[:, 0][None, :]
    y1 = poly[:, 1][None, :]
    x2 = np.roll(poly[:, 0], -1)[None, :]
    y2 = np.roll(poly[:, 1], -1)[None, :]
    cond = ((y1 > py) != (y2 > py)) & (px < (x2 - x1) * (py - y1) / (y2 - y1 + 1e-15) + x1)
    return (np.sum(cond, axis=1) % 2) == 1


def point_to_poly_dist_sq(pts: np.ndarray, poly: np.ndarray) -> np.ndarray:
    """Vectorized minimum squared Euclidean distance from points (M,2) to polygon edges (N,2)."""
    p1 = poly
    p2 = np.roll(poly, -1, axis=0)
    dp = p2 - p1
    dp_len2 = np.sum(dp * dp, axis=1)[None, :] + 1e-15
    rx = pts[:, 0:1] - p1[None, :, 0]
    ry = pts[:, 1:2] - p1[None, :, 1]
    t = np.clip((rx * dp[None, :, 0] + ry * dp[None, :, 1]) / dp_len2, 0.0, 1.0)
    dx = rx - t * dp[None, :, 0]
    dy = ry - t * dp[None, :, 1]
    return np.min(dx * dx + dy * dy, axis=1)


def seg_seg_min_dist_sq(p1: np.ndarray, p2: np.ndarray, q1: np.ndarray, q2: np.ndarray) -> float:
    """Exact minimum squared distance between two sets of 2D line segments (0.0 if intersecting)."""
    dp = p2 - p1
    dq = q2 - q1
    r = q1[None, :, :] - p1[:, None, :]
    dpx, dpy = dp[:, None, 0], dp[:, None, 1]
    dqx, dqy = dq[None, :, 0], dq[None, :, 1]
    rx, ry = r[:, :, 0], r[:, :, 1]

    denom = dpx * dqy - dpy * dqx
    t_num = rx * dqy - ry * dqx
    u_num = rx * dpy - ry * dpx
    non_par = np.abs(denom) > 1e-12
    safe_d = np.where(non_par, denom, 1.0)
    t = np.where(non_par, t_num / safe_d, -1.0)
    u = np.where(non_par, u_num / safe_d, -1.0)
    if np.any(non_par & (t >= 0.0) & (t <= 1.0) & (u >= 0.0) & (u <= 1.0)):
        return 0.0

    dp_len2 = np.sum(dp * dp, axis=1)[:, None] + 1e-15
    proj1 = np.clip((rx * dpx + ry * dpy) / dp_len2, 0.0, 1.0)
    d1 = np.min((rx - proj1 * dpx) ** 2 + (ry - proj1 * dpy) ** 2)

    r2 = q2[None, :, :] - p1[:, None, :]
    proj2 = np.clip((r2[:, :, 0] * dpx + r2[:, :, 1] * dpy) / dp_len2, 0.0, 1.0)
    d2 = np.min((r2[:, :, 0] - proj2 * dpx) ** 2 + (r2[:, :, 1] - proj2 * dpy) ** 2)

    dq_len2 = np.sum(dq * dq, axis=1)[None, :] + 1e-15
    proj3 = np.clip((-rx * dqx - ry * dqy) / dq_len2, 0.0, 1.0)
    d3 = np.min((-rx - proj3 * dqx) ** 2 + (-ry - proj3 * dqy) ** 2)

    r4 = p2[:, None, :] - q1[None, :, :]
    proj4 = np.clip((r4[:, :, 0] * dqx + r4[:, :, 1] * dqy) / dq_len2, 0.0, 1.0)
    d4 = np.min((r4[:, :, 0] - proj4 * dqx) ** 2 + (r4[:, :, 1] - proj4 * dqy) ** 2)
    return float(min(d1, d2, d3, d4))


def poly_poly_min_dist(polyA: np.ndarray, polyB: np.ndarray) -> float:
    """Exact minimum Euclidean distance between two polygons; returns -1.0 if overlapping."""
    if np.any(points_in_poly(polyA[:1], polyB)) or np.any(points_in_poly(polyB[:1], polyA)):
        return -1.0
    d2 = seg_seg_min_dist_sq(polyA, np.roll(polyA, -1, axis=0), polyB, np.roll(polyB, -1, axis=0))
    if d2 <= 0.0:
        return -1.0
    if np.any(points_in_poly(polyA, polyB)) or np.any(points_in_poly(polyB, polyA)):
        return -1.0
    return math.sqrt(d2)


def rasterize_poly_conservative(verts: np.ndarray, res: float, pad_cm: float) -> tuple[np.ndarray, int, int]:
    """Rasterize polygon dilated by exact edge distance."""
    eff_pad = max(0.0, pad_cm)
    minx, miny = verts.min(axis=0) - eff_pad - res
    maxx, maxy = verts.max(axis=0) + eff_pad + res
    ix0 = int(math.floor(minx / res))
    iy0 = int(math.floor(miny / res))
    ix1 = int(math.ceil(maxx / res))
    iy1 = int(math.ceil(maxy / res))
    xs = np.arange(ix0, ix1 + 1) * res
    ys = np.arange(iy0, iy1 + 1) * res
    gx, gy = np.meshgrid(xs, ys)
    pts = np.column_stack([gx.ravel(), gy.ravel()])
    inside = points_in_poly(pts, verts)
    if eff_pad > 1e-6:
        d2 = point_to_poly_dist_sq(pts, verts)
        mask = (inside | (d2 <= eff_pad * eff_pad)).reshape(len(ys), len(xs))
    else:
        mask = inside.reshape(len(ys), len(xs))
    return mask.astype(np.float32), -ix0, -iy0
