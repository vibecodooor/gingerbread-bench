"""Parametric & empirical hand-rolled dough domain models for Gingerbread Bench.

Three canonical benchmark domains:
1. `organic` (Empirical Hand-Rolled Dough, extracted directly from IMG_0777.jpg via polar Fourier fit):
       r(phi; R) = R * (1 + sum_{k=1}^6 (alpha_k cos(k*phi) + beta_k sin(k*phi)))
   Mean radial fit error against photograph: 0.94%.
   Exact closed-form area by Parseval's identity (when a = b = R):
       A_emp(R) = pi * R^2 * (1 + 0.5 * sum_{k=1}^6 (alpha_k^2 + beta_k^2))

2. `squircle` (Symmetric Rolled Rounded Rectangle / Lamé Superellipse, p = 3.4):
       (|x/a|^p + |y/b|^p) <= 1,   A = 4ab * Gamma(1 + 1/p)^2 / Gamma(1 + 2/p)

3. `ellipse` (Classical Ellipse baseline, p = 2.0):
       (x/a)^2 + (y/b)^2 <= 1,     A = pi * a * b
"""

from __future__ import annotations

import math
from dataclasses import dataclass
import numpy as np

from .shapes import points_in_poly, point_to_poly_dist_sq, seg_seg_min_dist_sq


@dataclass(frozen=True)
class DoughProfile:
    key: str
    label: str
    p: float
    harmonics: tuple[tuple[int, float, float], ...] = ()
    fixed_aspect: bool = False  # If True, preserve exact empirical contour shape (a == b == R)

    def perturbation(self, phi: np.ndarray) -> np.ndarray:
        delta = np.zeros_like(phi, dtype=np.float64)
        for k, ak, bk in self.harmonics:
            delta += ak * np.cos(k * phi) + bk * np.sin(k * phi)
        return 1.0 + delta

    def radius(self, phi: np.ndarray, a: float, b: float) -> np.ndarray:
        if self.fixed_aspect:
            r_base = np.full_like(phi, a, dtype=np.float64)
        else:
            cp = np.abs(np.cos(phi)) / a
            sp = np.abs(np.sin(phi)) / b
            r_base = (cp ** self.p + sp ** self.p) ** (-1.0 / self.p)
        return r_base * self.perturbation(phi)

    def boundary_points(self, a: float, b: float, n: int = 256) -> np.ndarray:
        phi = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
        r = self.radius(phi, a, b)
        return np.column_stack([r * np.cos(phi), r * np.sin(phi)])

    def bounding_extents(self, a: float, b: float, n: int = 512) -> tuple[float, float]:
        """Exact physical width and height (cm) of the dough contour."""
        pts = self.boundary_points(a, b, n=n)
        return float(pts[:, 0].max() - pts[:, 0].min()), float(pts[:, 1].max() - pts[:, 1].min())

    def exact_area(self, a: float, b: float, n_quad: int = 1024) -> float:
        """Exact area A = (1/2) * integral_0^{2pi} r(phi)^2 dphi."""
        if self.fixed_aspect:
            return self.parseval_area(a)
        phi = np.linspace(0.0, 2.0 * math.pi, n_quad, endpoint=False)
        r = self.radius(phi, a, b)
        return float(0.5 * (2.0 * math.pi / n_quad) * np.sum(r * r))

    def parseval_area(self, R: float) -> float:
        """Exact closed-form area of a polar Fourier contour via Parseval's identity."""
        energy = sum(ak * ak + bk * bk for _, ak, bk in self.harmonics)
        return math.pi * R * R * (1.0 + 0.5 * energy)

    def closed_form_superellipse_area(self, a: float, b: float) -> float:
        """Exact Gamma-function area of an unperturbed Lamé superellipse."""
        g1 = math.gamma(1.0 + 1.0 / self.p)
        g2 = math.gamma(1.0 + 2.0 / self.p)
        return 4.0 * a * b * (g1 * g1) / g2

    def normal_margin_radius(self, phi: np.ndarray, a: float, b: float, margin_cm: float) -> np.ndarray:
        """Inward-offset polar radius accounting for boundary slope dr/dphi."""
        eps = 1e-4
        r0 = self.radius(phi, a, b)
        dr = (self.radius(phi + eps, a, b) - self.radius(phi - eps, a, b)) / (2.0 * eps)
        cos_psi = r0 / np.sqrt(r0 * r0 + dr * dr)
        return np.maximum(1e-6, r0 - margin_cm / np.maximum(cos_psi, 0.35))

    def max_normalized_radius(self, pts: np.ndarray, a: float, b: float, margin_cm: float) -> float:
        phi = np.arctan2(pts[:, 1], pts[:, 0])
        rho = np.hypot(pts[:, 0], pts[:, 1])
        r_lim = self.normal_margin_radius(phi, a, b, margin_cm)
        return float(np.max(rho / r_lim))

    def exact_min_edge_margin(self, pts: np.ndarray, a: float, b: float, n_boundary: int = 320) -> float:
        """Exact signed minimum Euclidean distance from vertex points to boundary polygon."""
        bnd = self.boundary_points(a, b, n=n_boundary)
        inside = points_in_poly(pts, bnd)
        d = np.sqrt(point_to_poly_dist_sq(pts, bnd))
        signed = np.where(inside, d, -d)
        return float(np.min(signed))

    def exact_polygons_edge_margin(
        self,
        polys: list[np.ndarray],
        a: float,
        b: float,
        n_boundary: int = 320,
    ) -> float:
        """Exact whole-polygon signed Euclidean clearance to boundary polygon.

        Checks BOTH vertex interior containment AND exact polygon-edge to boundary-edge
        distance (catching edge grazing against concave boundary segments).
        """
        bnd = self.boundary_points(a, b, n=n_boundary)
        bnd2 = np.roll(bnd, -1, axis=0)
        min_margin = float("inf")
        for poly in polys:
            if not np.all(points_in_poly(poly, bnd)):
                return -1.0
            d2 = seg_seg_min_dist_sq(poly, np.roll(poly, -1, axis=0), bnd, bnd2)
            if d2 <= 0.0:
                return -1.0
            min_margin = min(min_margin, math.sqrt(d2))
        return float(min_margin)


# 1. Empirical Hand-Rolled Dough extracted directly from IMG_0777.jpg (0.94% radial RMS fit error).
# Dominant modes: k=3 (0.105, rounded-trapezoidal rolling asymmetry) and k=2 (0.071, uniaxial elongation).
ORGANIC_DOUGH = DoughProfile(
    key="organic",
    label="Empirischer Handteig (IMG_0777, Fourier K=6)",
    p=2.0,
    harmonics=(
        (1,  0.00651, -0.00280),
        (2,  0.06238,  0.03421),
        (3, -0.05043,  0.09172),
        (4,  0.01624, -0.03225),
        (5, -0.01063, -0.00220),
        (6, -0.00494, -0.02382),
    ),
    fixed_aspect=True,
)

# 2. Symmetric Rolled Rounded Rectangle (Lamé Superellipse, p = 3.4)
SQUIRCLE_DOUGH = DoughProfile(
    key="squircle",
    label="Abgerundetes Rechteck (Superellipse p = 3,4)",
    p=3.4,
    harmonics=(),
    fixed_aspect=False,
)

# 3. Classical Pure Ellipse baseline (p = 2.0)
ELLIPSE_DOUGH = DoughProfile(
    key="ellipse",
    label="Reine Ellipse (p = 2,0)",
    p=2.0,
    harmonics=(),
    fixed_aspect=False,
)

PROFILES: dict[str, DoughProfile] = {
    "organic": ORGANIC_DOUGH,
    "squircle": SQUIRCLE_DOUGH,
    "ellipse": ELLIPSE_DOUGH,
}


def fit_min_dough(
    pts: np.ndarray,
    profile: DoughProfile,
    margin_cm: float,
    allow_rotation: bool = True,
) -> tuple[float, float, float, float, float]:
    """Find minimum-area (a, b, phi_rot, cx, cy) of `profile` enclosing `pts` with exact edge margin."""
    pts = np.asarray(pts, dtype=np.float64)
    mean = np.mean(pts, axis=0)
    centered = pts - mean
    cov = np.cov(centered.T)
    _, eigvecs = np.linalg.eigh(cov)
    v_maj = eigvecs[:, 1]
    phi0 = math.atan2(float(v_maj[1]), float(v_maj[0])) if allow_rotation else 0.0

    def min_ab_for_params(cx: float, cy: float, phi: float, aspect: float) -> tuple[float, float, float]:
        c, s = math.cos(-phi), math.sin(-phi)
        dx = pts[:, 0] - cx
        dy = pts[:, 1] - cy
        lx = dx * c - dy * s
        ly = dx * s + dy * c
        ang = np.arctan2(ly, lx)
        rho = np.hypot(lx, ly)
        eff_ar = 1.0 if profile.fixed_aspect else aspect
        r1 = profile.radius(ang, eff_ar, 1.0)
        eps = 1e-4
        dr1 = (profile.radius(ang + eps, eff_ar, 1.0) - profile.radius(ang - eps, eff_ar, 1.0)) / (2.0 * eps)
        cos_psi = np.maximum(0.35, r1 / np.sqrt(r1 * r1 + dr1 * dr1))
        b_req = float(np.max((rho + margin_cm / cos_psi) / r1))
        a_req = b_req if profile.fixed_aspect else (eff_ar * b_req)
        area = profile.exact_area(a_req, b_req, n_quad=256)
        return a_req, b_req, area

    best_area = 1e18
    best = (1.0, 1.0, phi0, float(mean[0]), float(mean[1]), 1.0 if profile.fixed_aspect else 1.35)

    if not allow_rotation:
        phi_grid = [0.0]
    elif len(profile.harmonics) > 0:
        phi_grid = [phi0 + d for d in np.linspace(0.0, 2.0 * math.pi, 36, endpoint=False)]
    else:
        phi_grid = [phi0 + d for d in np.linspace(-math.pi / 2, math.pi / 2, 19)]

    ar_grid = [1.0] if profile.fixed_aspect else [1.05, 1.20, 1.35, 1.50, 1.68, 1.88]

    for ph in phi_grid:
        c, s = math.cos(-ph), math.sin(-ph)
        lx = centered[:, 0] * c - centered[:, 1] * s
        ly = centered[:, 0] * s + centered[:, 1] * c
        mid_lx = 0.5 * (float(lx.min()) + float(lx.max()))
        mid_ly = 0.5 * (float(ly.min()) + float(ly.max()))
        cx0 = float(mean[0]) + mid_lx * math.cos(ph) - mid_ly * math.sin(ph)
        cy0 = float(mean[1]) + mid_lx * math.sin(ph) + mid_ly * math.cos(ph)
        for ar in ar_grid:
            a, b, area = min_ab_for_params(cx0, cy0, ph, ar)
            if area < best_area:
                best_area = area
                best = (a, b, ph, cx0, cy0, ar)

    a_b, b_b, ph_b, cx_b, cy_b, ar_b = best
    step_xy = 0.28
    step_ph = 0.12 if allow_rotation else 0.0
    step_ar = 0.0 if profile.fixed_aspect else 0.14

    for _ in range(9):
        improved = True
        while improved:
            improved = False
            moves = [
                (cx_b + step_xy, cy_b, ph_b, ar_b),
                (cx_b - step_xy, cy_b, ph_b, ar_b),
                (cx_b, cy_b + step_xy, ph_b, ar_b),
                (cx_b, cy_b - step_xy, ph_b, ar_b),
            ]
            if not profile.fixed_aspect and step_ar > 0:
                moves.extend([
                    (cx_b, cy_b, ph_b, min(2.4, ar_b + step_ar)),
                    (cx_b, cy_b, ph_b, max(0.75, ar_b - step_ar)),
                ])
            if allow_rotation and step_ph > 0:
                moves.extend([
                    (cx_b, cy_b, ph_b + step_ph, ar_b),
                    (cx_b, cy_b, ph_b - step_ph, ar_b),
                ])
            for mcx, mcy, mph, mar in moves:
                a, b, area = min_ab_for_params(mcx, mcy, mph, mar)
                if area < best_area - 1e-6:
                    best_area = area
                    a_b, b_b, ph_b, cx_b, cy_b, ar_b = a, b, mph, mcx, mcy, mar
                    improved = True
        step_xy *= 0.52
        step_ph *= 0.52
        step_ar *= 0.52

    c, s = math.cos(-ph_b), math.sin(-ph_b)
    dx = pts[:, 0] - cx_b
    dy = pts[:, 1] - cy_b
    local_pts = np.column_stack([dx * c - dy * s, dx * s + dy * c])
    for _ in range(6):
        em = profile.exact_min_edge_margin(local_pts, a_b, b_b, n_boundary=320)
        if em >= margin_cm - 1e-4:
            break
        deficit = margin_cm - em + 0.002
        scale = (b_b + deficit) / b_b
        a_b *= scale
        b_b *= scale

    if not profile.fixed_aspect and len(profile.harmonics) == 0 and a_b < b_b and allow_rotation:
        a_b, b_b = b_b, a_b
        ph_b += math.pi / 2.0

    return float(a_b), float(b_b), float(ph_b), float(cx_b), float(cy_b)
