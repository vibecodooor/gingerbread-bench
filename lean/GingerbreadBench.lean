/-
Gingerbread Bench — Formal Lean 4 Specification & Certificate Soundness
Applied Mathematics benchmark for 2D irregular non-convex complete-set nesting
inside empirical hand-rolled dough domains.
-/
import Mathlib.Data.Real.Basic
import Mathlib.Data.Rat.Cast.Defs
import Mathlib.Analysis.SpecialFunctions.Trigonometric.Basic
import Mathlib.Analysis.Complex.Arg
import Mathlib.Topology.Basic

namespace GingerbreadBench

abbrev Point := ℝ × ℝ

/-- Rigid planar motion in SE(2) without reflection (cutters stamp blade-side down). -/
structure Pose where
  tx    : ℝ
  ty    : ℝ
  theta : ℝ

/-- Apply SE(2) rigid motion R(theta) * v + (tx, ty). -/
def transform (p : Pose) (v : Point) : Point :=
  (v.1 * Real.cos p.theta - v.2 * Real.sin p.theta + p.tx,
   v.1 * Real.sin p.theta + v.2 * Real.cos p.theta + p.ty)

/-- A closed 2D triangle given by its three vertices. -/
structure Triangle where
  a : Point
  b : Point
  c : Point

/-- Interior points of a triangle (strictly positive barycentric coordinates). -/
def Triangle.openInterior (t : Triangle) : Set Point :=
  { x | ∃ u v w : ℝ, 0 < u ∧ 0 < v ∧ 0 < w ∧ u + v + w = 1 ∧
        x.1 = u * t.a.1 + v * t.b.1 + w * t.c.1 ∧
        x.2 = u * t.a.2 + v * t.b.2 + w * t.c.2 }

/-- Closed triangle (non-negative barycentric coordinates). -/
def Triangle.closed (t : Triangle) : Set Point :=
  { x | ∃ u v w : ℝ, 0 ≤ u ∧ 0 ≤ v ∧ 0 ≤ w ∧ u + v + w = 1 ∧
        x.1 = u * t.a.1 + v * t.b.1 + w * t.c.1 ∧
        x.2 = u * t.a.2 + v * t.b.2 + w * t.c.2 }

/-- A separating line witness (nx, ny, thresh):
    all vertices of t1 satisfy n · v ≤ thresh and all vertices of t2 satisfy n · v ≥ thresh
    (with strict inequality on at least one vertex per side, or strict margin ε > 0). -/
structure SeparatingLine where
  nx     : ℝ
  ny     : ℝ
  thresh : ℝ

def dot (n : ℝ × ℝ) (p : Point) : ℝ := n.1 * p.1 + n.2 * p.2

/-- Strict linear separation certificate between two triangles. -/
def Separates (L : SeparatingLine) (t1 t2 : Triangle) : Prop :=
  let n := (L.nx, L.ny)
  dot n t1.a < L.thresh ∧ dot n t1.b < L.thresh ∧ dot n t1.c < L.thresh ∧
  L.thresh < dot n t2.a ∧ L.thresh < dot n t2.b ∧ L.thresh < dot n t2.c

/-- Soundness of separating-line certificates:
    any strict separating line proves two triangles have completely disjoint closed regions. -/
theorem separates_implies_disjoint (L : SeparatingLine) (t1 t2 : Triangle)
    (h : Separates L t1 t2) : Disjoint t1.closed t2.closed := by
  rw [Set.disjoint_left]
  intro x hx1 hx2
  rcases hx1 with ⟨u1, v1, w1, hu1, hv1, hw1, hsum1, hx1a, hx1b⟩
  rcases hx2 with ⟨u2, v2, w2, hu2, hv2, hw2, hsum2, hx2a, hx2b⟩
  rcases h with ⟨ha1, hb1, hc1, ha2, hb2, hc2⟩
  have hlt : dot (L.nx, L.ny) x < L.thresh := by
    unfold dot at ha1 hb1 hc1 ⊢
    have hcomb : L.nx * x.1 + L.ny * x.2 =
        u1 * (L.nx * t1.a.1 + L.ny * t1.a.2) +
        v1 * (L.nx * t1.b.1 + L.ny * t1.b.2) +
        w1 * (L.nx * t1.c.1 + L.ny * t1.c.2) := by
      rw [hx1a, hx1b]; ring
    rw [hcomb]
    have h1 : u1 * (L.nx * t1.a.1 + L.ny * t1.a.2) ≤ u1 * L.thresh :=
      mul_le_mul_of_nonneg_left (le_of_lt ha1) hu1
    have h2 : v1 * (L.nx * t1.b.1 + L.ny * t1.b.2) ≤ v1 * L.thresh :=
      mul_le_mul_of_nonneg_left (le_of_lt hb1) hv1
    have h3 : w1 * (L.nx * t1.c.1 + L.ny * t1.c.2) ≤ w1 * L.thresh :=
      mul_le_mul_of_nonneg_left (le_of_lt hc1) hw1
    -- Since u1 + v1 + w1 = 1 and all are ≥ 0, at least one is strictly positive.
    by_cases hup : 0 < u1
    · have hs := mul_lt_mul_of_pos_left ha1 hup
      nlinarith
    · by_cases hvp : 0 < v1
      · have hs := mul_lt_mul_of_pos_left hb1 hvp
        nlinarith
      · have hwp : 0 < w1 := by linarith
        have hs := mul_lt_mul_of_pos_left hc1 hwp
        nlinarith
  have hgt : L.thresh < dot (L.nx, L.ny) x := by
    unfold dot at ha2 hb2 hc2 ⊢
    have hcomb : L.nx * x.1 + L.ny * x.2 =
        u2 * (L.nx * t2.a.1 + L.ny * t2.a.2) +
        v2 * (L.nx * t2.b.1 + L.ny * t2.b.2) +
        w2 * (L.nx * t2.c.1 + L.ny * t2.c.2) := by
      rw [hx2a, hx2b]; ring
    rw [hcomb]
    have h1 : u2 * L.thresh ≤ u2 * (L.nx * t2.a.1 + L.ny * t2.a.2) :=
      mul_le_mul_of_nonneg_left (le_of_lt ha2) hu2
    have h2 : v2 * L.thresh ≤ v2 * (L.nx * t2.b.1 + L.ny * t2.b.2) :=
      mul_le_mul_of_nonneg_left (le_of_lt hb2) hv2
    have h3 : w2 * L.thresh ≤ w2 * (L.nx * t2.c.1 + L.ny * t2.c.2) :=
      mul_le_mul_of_nonneg_left (le_of_lt hc2) hw2
    by_cases hup : 0 < u2
    · have hs := mul_lt_mul_of_pos_left ha2 hup
      nlinarith
    · by_cases hvp : 0 < v2
      · have hs := mul_lt_mul_of_pos_left hb2 hvp
        nlinarith
      · have hwp : 0 < w2 := by linarith
        have hs := mul_lt_mul_of_pos_left hc2 hwp
        nlinarith
  linarith

/-- A non-convex cookie cutter represented by its ear-clipping triangulation and exact area. -/
structure TriangulatedShape where
  name      : String
  triangles : List Triangle
  area      : ℝ
  area_pos  : 0 < area

def TriangulatedShape.region (s : TriangulatedShape) : Set Point :=
  ⋃ t ∈ s.triangles, t.closed

/-- Polar Fourier contour extracted from empirical hand-rolled dough (IMG_0777.jpg, K = 6). -/
structure FourierDough where
  radius     : ℝ
  harmonics  : List (ℕ × ℝ × ℝ) -- (k, alpha_k, beta_k)
  radius_pos : 0 < radius

def FourierDough.radialBound (d : FourierDough) (phi : ℝ) : ℝ :=
  d.radius * (1 + (d.harmonics.map fun h =>
    h.2.1 * Real.cos (h.1 * phi) + h.2.2 * Real.sin (h.1 * phi)).sum)

/-- Exact closed-form area of the empirical dough domain via Parseval's identity. -/
def FourierDough.area (d : FourierDough) : ℝ :=
  Real.pi * d.radius ^ 2 *
    (1 + (1 / 2 : ℝ) * (d.harmonics.map fun h => h.2.1 ^ 2 + h.2.2 ^ 2).sum)

/-- Full-quadrant polar interior domain Ω = { x ∈ ℝ² | ‖x‖ ≤ r_emp(arg(x)) }. -/
def FourierDough.domain (d : FourierDough) : Set Point :=
  { x | Real.sqrt (x.1 ^ 2 + x.2 ^ 2) ≤ d.radialBound (Complex.arg ⟨x.1, x.2⟩) }

/-- A packing is a finite list of (cutter index, SE(2) pose) placements. -/
abbrev Packing (m : ℕ) := List (Fin m × Pose)

def placed {m : ℕ} (shapes : Fin m → TriangulatedShape) (item : Fin m × Pose) : Set Point :=
  transform item.2 '' (shapes item.1).region

/-- Feasibility constraints:
    1. Every cookie lies inside the empirical dough domain Ω.
    2. Distinct cookies have disjoint interiors (flush edge-to-edge contact allowed).
    3. Every cutter appears between `minCopies` and `maxCopies` times. -/
def ValidPacking {m : ℕ} (shapes : Fin m → TriangulatedShape) (Ω : Set Point)
    (minCopies maxCopies : ℕ) (W : Packing m) : Prop :=
  (∀ x ∈ W, placed shapes x ⊆ Ω) ∧
  (W.Pairwise fun a b =>
    Disjoint (interior (placed shapes a)) (interior (placed shapes b))) ∧
  (∀ i : Fin m,
    let cnt := (W.filter fun x => x.1 = i).length
    minCopies ≤ cnt ∧ cnt ≤ maxCopies)

def totalCookieArea {m : ℕ} (shapes : Fin m → TriangulatedShape) (W : Packing m) : ℝ :=
  (W.map fun x => (shapes x.1).area).sum

def waste {m : ℕ} (shapes : Fin m → TriangulatedShape) (A_dough : ℝ) (W : Packing m) : ℝ :=
  1 - totalCookieArea shapes W / A_dough

/-- Level 1 — Primal Certificate: witness W* is valid and achieves waste ≤ bound. -/
def CertifiedUpperBound {m : ℕ} (shapes : Fin m → TriangulatedShape) (d : FourierDough)
    (minC maxC : ℕ) (W_star : Packing m) (bound : ℝ) : Prop :=
  ValidPacking shapes d.domain minC maxC W_star ∧
  waste shapes d.area W_star ≤ bound

/-- Level 2 — Discrete Grid Optimality: W* is optimal over a finite candidate library C. -/
def IsGridOptimum {m : ℕ} (shapes : Fin m → TriangulatedShape) (d : FourierDough)
    (minC maxC : ℕ) (C : Finset (Fin m × Pose)) (W_star : Packing m) : Prop :=
  (∀ x ∈ W_star, x ∈ C) ∧
  ValidPacking shapes d.domain minC maxC W_star ∧
  ∀ W : Packing m, (∀ x ∈ W, x ∈ C) → ValidPacking shapes d.domain minC maxC W →
    waste shapes d.area W_star ≤ waste shapes d.area W

/-- Level 3 — Global Continuous Optimality over SE(2)^N. -/
def IsGlobalOptimum {m : ℕ} (shapes : Fin m → TriangulatedShape) (d : FourierDough)
    (minC maxC : ℕ) (W_star : Packing m) : Prop :=
  ValidPacking shapes d.domain minC maxC W_star ∧
  ∀ W : Packing m, ValidPacking shapes d.domain minC maxC W →
    waste shapes d.area W_star ≤ waste shapes d.area W

end GingerbreadBench
