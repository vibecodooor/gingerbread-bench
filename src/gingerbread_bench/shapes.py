"""Calibrated 10-figure cookie cutter dataset and exact 2D polygon geometry primitives."""

from __future__ import annotations

import math
import numpy as np

# Calibrated scale: 1/3 area of the 33 px/cm estimate => 33 * sqrt(3) ≈ 57.1577 px/cm.
# Cross-checked against dinner fork prongs (~1.9 cm) and standard Austrian ~3.5-4.8 cm cutters:
# Lebkuchenmann = 3.78 x 3.36 cm (6.98 cm²), total 10-set = 71.84 cm² (v2.0 polygons).
PX_PER_CM: float = 33.0 * math.sqrt(3.0)

# Physical zero-bridge contact clearances: cutters may touch flush edge-to-edge
# without overlapping interiors (0.1 mm numerical safety margin for strict non-crossing).
DEFAULT_CLEARANCE_CM: float = 0.01  # 0.1 mm (edge-to-edge blade contact, zero overlap)
DEFAULT_MARGIN_CM: float = 0.02     # 0.2 mm (flush to dough boundary, strictly inside)

# Exact cutting-edge silhouettes traced from the source photograph (pixel coords on 1152x1536 image).
# Refined v2.0 tracing verified against zoomed 20px photo grid overlays.
RAW_POLYGONS_PX: dict[str, list[tuple[float, float]]] = {
    "Lebkuchenmann": [
        (210, 266), (206, 248), (214, 228), (232, 218), (252, 222), (266, 232),
        (270, 210), (268, 188), (280, 174), (298, 174), (314, 188), (318, 218),
        (344, 222), (376, 204), (402, 198), (418, 206), (422, 224), (408, 244), (374, 266),
        (366, 276),
        (396, 288), (418, 306), (422, 326), (412, 340), (390, 340), (362, 320), (334, 312),
        (320, 344), (308, 362), (288, 366), (272, 352), (268, 326), (272, 304),
        (252, 294), (228, 286),
    ],
    "Sternschnuppe": [
        (394, 268), (438, 250), (502, 234), (542, 224),
        (542, 184), (582, 184), (606, 150), (628, 188), (670, 190),
        (644, 224), (656, 268), (614, 266), (586, 304), (562, 268),
        (534, 276), (502, 306), (478, 344), (460, 316), (436, 310), (438, 292), (400, 280),
    ],
    "Tannenbaum": [
        (318, 434), (364, 400), (382, 408),
        (428, 368), (452, 404),
        (498, 352), (526, 408),
        (558, 396), (560, 464), (526, 460),
        (492, 522), (458, 462),
        (428, 498), (386, 462), (364, 472),
    ],
    "Schwein": [
        (392, 522), (420, 520), (430, 540), (470, 544), (504, 544),
        (510, 524), (536, 528), (530, 558),
        (558, 566), (576, 582), (570, 594), (592, 598), (592, 616), (570, 634),
        (554, 650), (550, 668), (534, 670), (514, 662),
        (468, 666), (418, 654), (386, 636),
        (364, 642), (352, 628), (360, 608), (376, 600), (384, 566),
    ],
    "Glocke": [
        (240, 626), (256, 614), (274, 626), (318, 628), (348, 632),
        (332, 670), (324, 712), (324, 756), (334, 774),
        (310, 788), (304, 804), (290, 812), (276, 804), (270, 788),
        (244, 786), (228, 742), (208, 700), (170, 668), (204, 646),
    ],
    "Stern": [
        (494, 696), (518, 746), (566, 764), (532, 804), (536, 862), (484, 858),
        (434, 892), (416, 834), (364, 808), (398, 766), (396, 716), (444, 732),
    ],
    "Hahn": [
        (280, 886), (296, 866), (316, 864), (338, 876), (354, 896),
        (360, 926), (358, 954), (400, 976),
        (438, 960), (472, 960), (480, 976), (470, 1002), (464, 1024), (448, 1044),
        (430, 1058), (408, 1070), (388, 1086), (358, 1102),
        (318, 1104), (310, 1126), (282, 1110), (254, 1094), (264, 1084), (284, 1080), (282, 1060),
        (264, 1026), (262, 984), (274, 950),
        (262, 942), (274, 926), (260, 916), (278, 900),
    ],
    "Zuckerstange": [
        (576, 862), (594, 852), (610, 856), (616, 874), (604, 902),
        (568, 954), (540, 996), (530, 1022), (534, 1036), (548, 1034),
        (568, 1018), (590, 1012), (602, 1024), (602, 1046),
        (586, 1066), (562, 1080), (530, 1082), (498, 1068), (480, 1044), (476, 1008),
        (488, 966), (514, 924), (546, 886),
    ],
    "Engel": [
        (312, 1184), (304, 1158), (316, 1130), (340, 1122), (364, 1130), (374, 1154), (364, 1182),
        (392, 1172), (416, 1188), (430, 1216), (440, 1244), (414, 1252), (378, 1246),
        (386, 1296), (400, 1344), (390, 1362),
        (376, 1358), (364, 1370), (350, 1364), (338, 1372), (322, 1366), (306, 1372),
        (290, 1366), (274, 1370), (258, 1360), (242, 1362), (232, 1340),
        (264, 1296), (290, 1248),
        (256, 1246), (222, 1236), (240, 1202), (264, 1178), (288, 1172),
    ],
    "Schaf": [
        (462, 1138), (456, 1118), (470, 1116), (486, 1136), (504, 1154), (524, 1156),
        (540, 1130), (566, 1106), (600, 1098), (634, 1106), (658, 1126), (668, 1146),
        (710, 1144), (714, 1156), (710, 1168), (672, 1174), (672, 1196),
        (712, 1200), (714, 1214), (708, 1226), (668, 1222),
        (654, 1246), (628, 1266), (594, 1270), (560, 1260), (538, 1238), (522, 1214),
        (496, 1214), (478, 1238), (462, 1246), (456, 1228), (466, 1206), (454, 1184), (454, 1162),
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
