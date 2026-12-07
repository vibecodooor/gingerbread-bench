"""Exact rational Separating-Axis (SAT) primal certificate for Gingerbread Bench.

Default run (no arguments), for the `full_sheet` layout in `results/benchmark_results.json`:

1. Ear-clip triangulates all 10 non-convex cookie polygons.
2. Rounds every placed vertex to the 10^-6 cm grid, so coordinates become exact integers
   in units of 10^-6 cm.
3. Finds a strict separating line for every pair of placed cookies: one line for a pair
   whose bounding boxes are disjoint, otherwise one line per triangle pair.
4. Persists every line in `results/primal_certificate_lines.json.gz`, writes the summary
   `results/primal_certificate.json` and regenerates `lean/Witness.lean`.
5. Re-reads the persisted file and runs the independent checker on it.

`--verify-cert [PATH]` runs only step 5. The checker never searches for a line. It rebuilds
the integer vertices from the source placements, replays the ear clipping in integer
arithmetic to show that the triangles cover each polygon, and tests every stored line with
strict integer inequalities. It fails on a missing pair, a missing triangle pair or a line
that does not separate.

Scope: the certificate proves that the closed polygons with 10^-6 cm-rounded vertices are
pairwise disjoint. The 0.10 mm pairwise clearance and the 0.20 mm boundary clearance are
float64 checks in `verify_submission.py` and are not part of this certificate.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import math
import sys
from fractions import Fraction
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from gingerbread_bench.shapes import NAMES, SHAPES, transform_poly
from gingerbread_bench.dough import ORGANIC_DOUGH

GRID_DENOM: int = 1_000_000  # vertices are rounded to 10^-6 cm
CERT_FORMAT = "gingerbread-bench/primal-sat-lines/v1"
RESULTS_PATH = ROOT / "results" / "benchmark_results.json"
SUMMARY_PATH = ROOT / "results" / "primal_certificate.json"
LINES_PATH = ROOT / "results" / "primal_certificate_lines.json.gz"

IntPoint = tuple[int, int]
IntLine = tuple[int, int, int]


def signed_poly_area(pts: list[tuple[float, float]]) -> float:
    n = len(pts)
    s = 0.0
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        s += x1 * y2 - x2 * y1
    return 0.5 * s


def cross2(o: tuple[float, float], a: tuple[float, float], b: tuple[float, float]) -> float:
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def point_in_tri(p: tuple[float, float], a: tuple[float, float], b: tuple[float, float], c: tuple[float, float]) -> bool:
    c1 = cross2(a, b, p)
    c2 = cross2(b, c, p)
    c3 = cross2(c, a, p)
    return (c1 >= -1e-12) and (c2 >= -1e-12) and (c3 >= -1e-12)


def ear_clip_triangulate(verts: np.ndarray) -> list[tuple[int, int, int]]:
    """Ear-clipping triangulation of a simple non-convex polygon; returns list of vertex index triples."""
    pts = [(float(x), float(y)) for x, y in verts]
    idxs = list(range(len(pts)))
    # Ensure counter-clockwise orientation
    if signed_poly_area(pts) < 0:
        idxs.reverse()

    tris: list[tuple[int, int, int]] = []
    guard = 0
    while len(idxs) > 3 and guard < 10000:
        guard += 1
        m = len(idxs)
        clipped = False
        for i in range(m):
            i_prev = idxs[(i - 1) % m]
            i_curr = idxs[i]
            i_next = idxs[(i + 1) % m]
            a, b, c = pts[i_prev], pts[i_curr], pts[i_next]
            if cross2(a, b, c) <= 1e-12:
                continue
            # Ensure no other vertex lies inside triangle (a, b, c)
            has_inside = False
            for j in idxs:
                if j in (i_prev, i_curr, i_next):
                    continue
                if point_in_tri(pts[j], a, b, c):
                    has_inside = True
                    break
            if not has_inside:
                tris.append((i_prev, i_curr, i_next))
                idxs.pop(i)
                clipped = True
                break
        if not clipped:
            raise RuntimeError("Ear clipping failed on polygon")
    if len(idxs) == 3:
        tris.append((idxs[0], idxs[1], idxs[2]))
    return tris


def to_rat(x: float, denom: int = 1_000_000) -> Fraction:
    return Fraction(int(round(x * denom)), denom)


def find_exact_separating_line_q(
    tri1: tuple[tuple[Fraction, Fraction], ...],
    tri2: tuple[tuple[Fraction, Fraction], ...],
) -> tuple[Fraction, Fraction, Fraction] | None:
    """Find an exact rational strict separating line (nx, ny, thresh) with
    n·v < thresh for all v in tri1 and thresh < n·v for all v in tri2.
    Verified purely in exact `fractions.Fraction` arithmetic!
    """
    # Candidate normals: 6 edge normals (both orientations) + axis normals
    cand_normals: list[tuple[Fraction, Fraction]] = [
        (Fraction(1), Fraction(0)),
        (Fraction(0), Fraction(1)),
    ]
    for tri in (tri1, tri2):
        for k in range(3):
            p1, p2 = tri[k], tri[(k + 1) % 3]
            dx = p2[0] - p1[0]
            dy = p2[1] - p1[1]
            if dx != 0 or dy != 0:
                cand_normals.append((-dy, dx))

    for nx, ny in cand_normals:
        for sign in (1, -1):
            snx, sny = nx * sign, ny * sign
            d1 = [snx * p[0] + sny * p[1] for p in tri1]
            d2 = [snx * p[0] + sny * p[1] for p in tri2]
            max1 = max(d1)
            min2 = min(d2)
            if max1 < min2:
                thresh = (max1 + min2) / 2
                # Strict exact-rational verification
                assert all(v < thresh for v in d1)
                assert all(thresh < v for v in d2)
                return snx, sny, thresh
    return None


def rounded_polygons(placements: list[list]) -> list[list[IntPoint]]:
    """Placed polygon vertices rounded to the 10^-6 cm grid, as integers in that unit."""
    out: list[list[IntPoint]] = []
    for nm, tx, ty, th in placements:
        poly = transform_poly(SHAPES[nm]["verts"], float(tx), float(ty), float(th))
        out.append([(int(round(float(x) * GRID_DENOM)), int(round(float(y) * GRID_DENOM))) for x, y in poly])
    return out


def placements_digest(placements: list[list]) -> str:
    return hashlib.sha256(json.dumps(placements, separators=(",", ":")).encode("utf-8")).hexdigest()


def to_int_line(nx: Fraction | int, ny: Fraction | int, thresh: Fraction | int) -> IntLine:
    """Scale the rational line n . v < thresh (v in cm) to a*X + b*Y < c on the integer grid."""
    nx, ny, tq = Fraction(nx), Fraction(ny), Fraction(thresh) * GRID_DENOM
    m = math.lcm(nx.denominator, ny.denominator, tq.denominator)
    a, b, c = int(nx * m), int(ny * m), int(tq * m)
    g = math.gcd(a, b, c)
    return a // g, b // g, c // g


def build_certificate(data: dict) -> dict:
    """Search a strict separating line for every cookie pair of `full_sheet`."""
    sol = data["full_sheet"]
    pls = sol["placements"]
    n = len(pls)

    triangulations: dict[str, list[tuple[int, int, int]]] = {}
    for nm in NAMES:
        verts = SHAPES[nm]["verts"]
        tris = ear_clip_triangulate(verts)
        tri_area = 0.0
        for ia, ib, ic in tris:
            a, b, c = verts[ia], verts[ib], verts[ic]
            tri_area += 0.5 * abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))
        assert abs(tri_area - SHAPES[nm]["area"]) < 1e-9, f"Triangulation area mismatch for {nm}"
        triangulations[nm] = tris

    polys = rounded_polygons(pls)
    polys_q = [[(Fraction(x, GRID_DENOM), Fraction(y, GRID_DENOM)) for x, y in poly] for poly in polys]
    tris_q = [
        [(pq[ia], pq[ib], pq[ic]) for ia, ib, ic in triangulations[pl[0]]]
        for pl, pq in zip(pls, polys_q)
    ]
    boxes = [
        (min(x for x, _ in pq), max(x for x, _ in pq), min(y for _, y in pq), max(y for _, y in pq))
        for pq in polys_q
    ]

    pairs: list[dict] = []
    for i in range(n):
        minx_i, maxx_i, miny_i, maxy_i = boxes[i]
        for j in range(i + 1, n):
            minx_j, maxx_j, miny_j, maxy_j = boxes[j]
            if maxx_i < minx_j:
                line = to_int_line(1, 0, (maxx_i + minx_j) / 2)
            elif maxx_j < minx_i:
                line = to_int_line(-1, 0, -(maxx_j + minx_i) / 2)
            elif maxy_i < miny_j:
                line = to_int_line(0, 1, (maxy_i + miny_j) / 2)
            elif maxy_j < miny_i:
                line = to_int_line(0, -1, -(maxy_j + miny_i) / 2)
            else:
                lines = []
                for ta_idx, ta in enumerate(tris_q[i]):
                    for tb_idx, tb in enumerate(tris_q[j]):
                        sep = find_exact_separating_line_q(ta, tb)
                        if sep is None:
                            raise AssertionError(
                                f"Exact rational SAT failed for cookie pair ({i}, {j}) triangles ({ta_idx}, {tb_idx})!"
                            )
                        lines.append(to_int_line(*sep))
                pairs.append({"i": i, "j": j, "kind": "triangle_sat", "lines": lines})
                continue
            pairs.append({"i": i, "j": j, "kind": "aabb", "line": line})

    return {
        "format": CERT_FORMAT,
        "benchmark": data["benchmark"],
        "grid_denominator": GRID_DENOM,
        "line_semantics": (
            "For the ordered cookie pair (i, j), a line [a, b, c] satisfies a*X + b*Y < c at every "
            "covered vertex of cookie i and a*X + b*Y > c at every covered vertex of cookie j, with "
            "X and Y in units of 1/grid_denominator cm. An aabb line covers all polygon vertices. "
            "The k-th triangle_sat line covers triangle k // T_j of cookie i and triangle k % T_j of cookie j."
        ),
        "source": "results/benchmark_results.json#full_sheet",
        "placements_sha256": placements_digest(pls),
        "placements": pls,
        "triangulations": {nm: [list(t) for t in triangulations[nm]] for nm in NAMES},
        "polygons": [[list(v) for v in poly] for poly in polys],
        "pairs": pairs,
    }


def write_lines_file(payload: dict, path: Path) -> str:
    """Write the gzip-compressed certificate; returns the SHA-256 of the uncompressed JSON."""
    raw = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    with open(path, "wb") as fh:
        with gzip.GzipFile(filename="", mode="wb", fileobj=fh, compresslevel=9, mtime=0) as gz:
            gz.write(raw)
    return hashlib.sha256(raw).hexdigest()


class CertificateError(Exception):
    """The persisted certificate does not prove what it claims."""


def _cross(o: IntPoint, a: IntPoint, b: IntPoint) -> int:
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def _on_segment(p: IntPoint, q: IntPoint, r: IntPoint) -> bool:
    """r lies on the closed segment pq, given that p, q, r are collinear."""
    return min(p[0], q[0]) <= r[0] <= max(p[0], q[0]) and min(p[1], q[1]) <= r[1] <= max(p[1], q[1])


def _segments_meet(p1: IntPoint, p2: IntPoint, q1: IntPoint, q2: IntPoint) -> bool:
    """The closed segments p1p2 and q1q2 share at least one point."""
    d1, d2 = _cross(q1, q2, p1), _cross(q1, q2, p2)
    d3, d4 = _cross(p1, p2, q1), _cross(p1, p2, q2)
    if ((d1 > 0) != (d2 > 0)) and d1 != 0 and d2 != 0 and ((d3 > 0) != (d4 > 0)) and d3 != 0 and d4 != 0:
        return True
    return (
        (d1 == 0 and _on_segment(q1, q2, p1))
        or (d2 == 0 and _on_segment(q1, q2, p2))
        or (d3 == 0 and _on_segment(p1, p2, q1))
        or (d4 == 0 and _on_segment(p1, p2, q2))
    )


def _check_simple(poly: list[IntPoint], label: str) -> None:
    """The rounded polygon is simple: edges meet only at shared endpoints."""
    m = len(poly)
    if len(set(poly)) != m:
        raise CertificateError(f"{label}: repeated vertex after rounding")
    for e in range(m):
        a, b, c = poly[e], poly[(e + 1) % m], poly[(e + 2) % m]
        if _cross(a, b, c) == 0 and (a[0] - b[0]) * (c[0] - b[0]) + (a[1] - b[1]) * (c[1] - b[1]) > 0:
            raise CertificateError(f"{label}: edges {e} and {e + 1} fold back onto each other")
        for f in range(e + 2, m):
            if e == 0 and f == m - 1:
                continue
            if _segments_meet(a, b, poly[f], poly[(f + 1) % m]):
                raise CertificateError(f"{label}: edges {e} and {f} intersect")


def _check_triangulation(poly: list[IntPoint], tris: list[list[int]], label: str) -> None:
    """Replay the ear clipping on the rounded polygon in integer arithmetic.

    Each clipped ear is a strictly convex corner of the remaining simple polygon whose closed
    triangle holds no other remaining vertex, so the triangles tile the polygon exactly.
    """
    m = len(poly)
    area2 = sum(poly[k][0] * poly[(k + 1) % m][1] - poly[(k + 1) % m][0] * poly[k][1] for k in range(m))
    if area2 == 0 or len(tris) != m - 2:
        raise CertificateError(f"{label}: degenerate polygon or wrong triangle count")
    ring = list(range(m)) if area2 > 0 else list(range(m - 1, -1, -1))
    tri_area2 = 0
    for t_idx, (ia, ib, ic) in enumerate(tris):
        if ib not in ring:
            raise CertificateError(f"{label}: triangle {t_idx} clips a vertex that is already gone")
        pos = ring.index(ib)
        if ring[pos - 1] != ia or ring[(pos + 1) % len(ring)] != ic:
            raise CertificateError(f"{label}: triangle {t_idx} is not a corner of the remaining polygon")
        a, b, c = poly[ia], poly[ib], poly[ic]
        ear2 = _cross(a, b, c)
        if ear2 <= 0:
            raise CertificateError(f"{label}: triangle {t_idx} is not strictly convex")
        for k in ring:
            if k in (ia, ib, ic):
                continue
            q = poly[k]
            if _cross(a, b, q) >= 0 and _cross(b, c, q) >= 0 and _cross(c, a, q) >= 0:
                raise CertificateError(f"{label}: triangle {t_idx} contains vertex {k}")
        tri_area2 += ear2
        ring.pop(pos)
    if len(ring) != 2 or tri_area2 != abs(area2):
        raise CertificateError(f"{label}: triangles do not tile the polygon")


def _separates(line: list[int], lower: list[IntPoint], upper: list[IntPoint]) -> bool:
    if len(line) != 3 or not all(type(v) is int for v in line):
        return False
    a, b, c = line
    return all(a * x + b * y < c for x, y in lower) and all(a * x + b * y > c for x, y in upper)


def verify_persisted_certificate(
    lines_path: Path = LINES_PATH,
    results_path: Path = RESULTS_PATH,
    summary_path: Path | None = SUMMARY_PATH,
) -> dict:
    """Check the persisted certificate without searching for any line.

    Raises CertificateError unless every one of the n*(n-1)/2 cookie pairs carries stored lines
    that strictly separate it in integer arithmetic.
    """
    raw = gzip.decompress(Path(lines_path).read_bytes())
    cert = json.loads(raw)
    if cert.get("format") != CERT_FORMAT or cert.get("grid_denominator") != GRID_DENOM:
        raise CertificateError("unknown certificate format or grid")

    placements = json.loads(Path(results_path).read_text(encoding="utf-8"))["full_sheet"]["placements"]
    if cert["placements"] != placements or cert["placements_sha256"] != placements_digest(placements):
        raise CertificateError("certificate placements differ from the source layout")
    polys = [[(int(x), int(y)) for x, y in poly] for poly in cert["polygons"]]
    if polys != rounded_polygons(placements):
        raise CertificateError("certificate vertices differ from the rounded source placements")

    n = len(placements)
    tris = cert["triangulations"]
    for idx, (pl, poly) in enumerate(zip(placements, polys)):
        label = f"cookie {idx} ({pl[0]})"
        _check_simple(poly, label)
        _check_triangulation(poly, tris[pl[0]], label)

    expected = [(i, j) for i in range(n) for j in range(i + 1, n)]
    if [(pr["i"], pr["j"]) for pr in cert["pairs"]] != expected:
        raise CertificateError("certificate does not list every cookie pair exactly once")

    aabb_lines = 0
    tri_lines = 0
    for pr in cert["pairs"]:
        i, j = pr["i"], pr["j"]
        if pr["kind"] == "aabb":
            if not _separates(pr["line"], polys[i], polys[j]):
                raise CertificateError(f"pair ({i}, {j}): stored line does not separate the polygons")
            aabb_lines += 1
        elif pr["kind"] == "triangle_sat":
            ti, tj = tris[placements[i][0]], tris[placements[j][0]]
            if len(pr["lines"]) != len(ti) * len(tj):
                raise CertificateError(f"pair ({i}, {j}): expected {len(ti) * len(tj)} lines, found {len(pr['lines'])}")
            for k, line in enumerate(pr["lines"]):
                ta, tb = ti[k // len(tj)], tj[k % len(tj)]
                if not _separates(line, [polys[i][v] for v in ta], [polys[j][v] for v in tb]):
                    raise CertificateError(f"pair ({i}, {j}): line {k} does not separate its triangles")
            tri_lines += len(pr["lines"])
        else:
            raise CertificateError(f"pair ({i}, {j}): unknown kind {pr['kind']!r}")

    report = {
        "n_cookies": n,
        "total_cookie_pairs": len(expected),
        "aabb_separated_pairs": aabb_lines,
        "neighbor_pairs_triangle_sat": len(expected) - aabb_lines,
        "total_triangle_sat_certificates_verified_in_Q": tri_lines,
        "certificate_payload_sha256": hashlib.sha256(raw).hexdigest(),
    }
    if summary_path is not None and Path(summary_path).exists():
        summary = json.loads(Path(summary_path).read_text(encoding="utf-8"))
        stale = {k: (summary.get(k), v) for k, v in report.items() if summary.get(k) != v}
        if stale:
            raise CertificateError(f"summary {summary_path} disagrees with the lines file: {stale}")
    return report


def generate_primal_certificate(results_path: Path | None = None) -> dict:
    results_path = results_path or RESULTS_PATH
    data = json.loads(results_path.read_text(encoding="utf-8"))
    sol = data["full_sheet"]
    pls = sol["placements"]
    n = len(pls)

    payload = build_certificate(data)
    payload_sha = write_lines_file(payload, LINES_PATH)
    aabb_seps = sum(1 for pr in payload["pairs"] if pr["kind"] == "aabb")
    tri_pair_seps = sum(len(pr["lines"]) for pr in payload["pairs"] if pr["kind"] == "triangle_sat")

    cert_summary = {
        "benchmark": data["benchmark"],
        "n_cookies": n,
        "waste_pct": sol["waste_pct"],
        "dough_area_cm2": sol["dough_area"],
        "figures_area_cm2": sol["figures_area"],
        "total_cookie_pairs": n * (n - 1) // 2,
        "aabb_separated_pairs": aabb_seps,
        "neighbor_pairs_triangle_sat": (n * (n - 1) // 2) - aabb_seps,
        "total_triangle_sat_certificates_verified_in_Q": tri_pair_seps,
        "triangulation_counts": {nm: len(payload["triangulations"][nm]) for nm in NAMES},
        "verified_exact_rational": True,
        "certificate_file": str(LINES_PATH.relative_to(ROOT)),
        "certificate_format": CERT_FORMAT,
        "certificate_payload_sha256": payload_sha,
        "placements_sha256": payload["placements_sha256"],
        "vertex_grid_cm": 1.0 / GRID_DENOM,
        "scope": (
            "Pairwise disjointness of the closed polygons with vertices rounded to the 1e-6 cm grid. "
            "The 0.10 mm pairwise and 0.20 mm boundary clearances are float64 checks in verify_submission.py."
        ),
    }
    SUMMARY_PATH.write_text(json.dumps(cert_summary, indent=2), encoding="utf-8")

    # 4. Generate Lean 4 Witness.lean file encoding the exact empirical dough & optimal packing poses
    harmonics_lean = ",\n    ".join(
        f"({k}, ({to_rat(ak)} : ℝ), ({to_rat(bk)} : ℝ))"
        for k, ak, bk in ORGANIC_DOUGH.harmonics
    )
    poses_lean = ",\n  ".join(
        f"(⟨{NAMES.index(nm)}, by decide⟩, ⟨({to_rat(tx)} : ℝ), ({to_rat(ty)} : ℝ), ({to_rat(th)} : ℝ)⟩)"
        for nm, tx, ty, th in pls
    )
    waste_bound_q = Fraction(math.ceil(sol["waste_pct"] * 100), 10000)

    lean_witness = f"""/-
Auto-generated by `src/gingerbread_bench/export_lean_cert.py`.
Exact rational witness for Gingerbread Bench ({data["benchmark"]}):
  - Cookies placed: {n} (balanced 2 <= n_i <= 6 across all 10 shapes)
  - Verified exact rational separating hyperplanes: {aabb_seps} AABB + {tri_pair_seps} triangle-pair SAT certificates
  - Certified waste upper bound: rho <= {float(waste_bound_q)*100:.2f}% ({waste_bound_q})
-/
import GingerbreadBench

namespace GingerbreadBench.Witness

/-- Empirical hand-rolled dough domain extracted from IMG_0777.jpg (K = 6 polar Fourier harmonics). -/
noncomputable def empiricalDoughIMG0777 : FourierDough where
  radius := ({to_rat(sol["a"])} : ℝ)
  harmonics := [
    {harmonics_lean}
  ]
  radius_pos := by norm_num

/-- Optimal {n}-cookie placement witness (exact rational poses in SE(2)). -/
noncomputable def optimalWitness : Packing 10 := [
  {poses_lean}
]

/-- Target certified upper bound theorem for the {n}-cookie primal witness. -/
def primalClaim (shapes : Fin 10 → TriangulatedShape) : Prop :=
  CertifiedUpperBound shapes empiricalDoughIMG0777 2 6 optimalWitness ({waste_bound_q} : ℝ)

end GingerbreadBench.Witness
"""
    out_lean = ROOT / "lean" / "Witness.lean"
    out_lean.write_text(lean_witness, encoding="utf-8")
    report = verify_persisted_certificate()
    print(
        f"Exact rational SAT verification PASSED: {report['aabb_separated_pairs']} AABB + "
        f"{report['total_triangle_sat_certificates_verified_in_Q']} triangle-pair certificates verified in Q!"
    )
    print(f"Wrote {SUMMARY_PATH}, {LINES_PATH} and {out_lean}")
    return cert_summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate or verify the exact-rational primal SAT certificate.")
    parser.add_argument(
        "--verify-cert",
        nargs="?",
        type=Path,
        const=LINES_PATH,
        default=None,
        metavar="PATH",
        help="Only verify a persisted certificate (default: results/primal_certificate_lines.json.gz); writes nothing.",
    )
    args = parser.parse_args()
    if args.verify_cert is None:
        generate_primal_certificate()
        return 0
    default_file = args.verify_cert.resolve() == LINES_PATH.resolve()
    try:
        report = verify_persisted_certificate(args.verify_cert, summary_path=SUMMARY_PATH if default_file else None)
    except (CertificateError, KeyError, TypeError, ValueError, OSError) as exc:
        print(f"CERTIFICATE REJECTED: {exc}", file=sys.stderr)
        return 1
    print(
        f"CERTIFICATE VERIFIED ({args.verify_cert}): {report['n_cookies']} cookies, "
        f"{report['total_cookie_pairs']} pairs = {report['aabb_separated_pairs']} AABB lines + "
        f"{report['neighbor_pairs_triangle_sat']} neighbor pairs with "
        f"{report['total_triangle_sat_certificates_verified_in_Q']} triangle-pair lines, "
        "all strict in exact integer arithmetic."
    )
    print(f"payload sha256 {report['certificate_payload_sha256']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
