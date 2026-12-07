# Gingerbread Bench: Mathematical Model and Methodology (v2.0)

## 1. The Ten Cutters

The cutting edges of ten cookie cutters were traced by hand from an overhead photograph (`1152 × 1536 px`) as simple non-convex polygons. The benchmark fixes the pixel scale $\kappa = 33\sqrt{3} \approx 57.158\text{ px/cm}$, so one pixel is $0.175\text{ mm}$. The scale was cross-checked against the tine width of a dinner fork in the same photograph and against nominal cutter sizes of $3.4\text{–}4.8\text{ cm}$. It is a fixed convention, not a metrological measurement.

Each cutter $i$ is a polygon $P_i \subset \mathbb{R}^2$ centred at its area centroid, with shoelace area $A_i$, perimeter $L_i$ and solidity $\sigma_i = A_i / A(\operatorname{conv}(P_i))$:

| # | Name | Schema key | Bounding box (cm) | Area $A_i$ (cm²) | Perimeter $L_i$ (cm) | Solidity $\sigma_i$ |
|---:|---|---|---:|---:|---:|---:|
| 1 | Gingerbread Man | `Lebkuchenmann` | $3.78 \times 3.36$ | $6.98$ | $14.69$ | $0.73$ |
| 2 | Shooting Star | `Sternschnuppe` | $4.83 \times 3.39$ | $5.97$ | $14.53$ | $0.67$ |
| 3 | Pine Tree | `Tannenbaum` | $4.23 \times 2.97$ | $5.96$ | $13.56$ | $0.76$ |
| 4 | Lucky Pig | `Schwein` | $4.20 \times 2.62$ | $7.22$ | $12.44$ | $0.85$ |
| 5 | Bell | `Glocke` | $3.11 \times 3.46$ | $5.97$ | $10.66$ | $0.85$ |
| 6 | Star | `Stern` | $3.53 \times 3.43$ | $6.35$ | $11.64$ | $0.76$ |
| 7 | Rooster | `Hahn` | $3.95 \times 4.58$ | $9.86$ | $15.19$ | $0.81$ |
| 8 | Candy Cane | `Zuckerstange` | $2.45 \times 4.02$ | $5.10$ | $12.46$ | $0.75$ |
| 9 | Angel | `Engel` | $3.81 \times 4.37$ | $9.73$ | $16.78$ | $0.79$ |
| 10 | Sheep | `Schaf` | $4.55 \times 3.01$ | $8.70$ | $15.94$ | $0.78$ |

One complete set has area $\sum_i A_i = 71.84\text{ cm}^2$ (v1: $74.65\text{ cm}^2$, before the v2.0 re-trace). Solidity ranges from $0.67$ to $0.85$.

**Withheld photographs.** The original kitchen photographs are withheld for privacy. The instance is defined by published numbers: the polygons in pixel coordinates (`src/gingerbread_bench/shapes.py`), the pixel scale, and the Fourier coefficients below. The tracing and the scale cannot be re-derived by third parties. One pixel ($0.175\text{ mm}$) is larger than the $0.10\text{ mm}$ pairwise clearance, so the clearances are numerical conventions and not physical tolerances.

---

## 2. Dough Domains

### 2.1 Empirical hand-rolled dough $\Omega(R)$ (the benchmark domain)

The outline of a rolled dough sheet (`IMG_0777`) is fitted by $K = 6$ polar Fourier modes with a mean radial fit error of $0.94\%$:

$$r_{\text{emp}}(\varphi;\, R) = R \left(1 + \sum_{k=1}^{6}\Big(\alpha_k \cos(k\varphi) + \beta_k \sin(k\varphi)\Big)\right)$$

| Mode $k$ | $\alpha_k$ | $\beta_k$ | Amplitude $\sqrt{\alpha_k^2 + \beta_k^2}$ |
|---:|---:|---:|---:|
| 1 | $+0.00651$ | $-0.00280$ | $0.0071$ |
| 2 | $+0.06238$ | $+0.03421$ | $0.0711$ |
| 3 | $-0.05043$ | $+0.09172$ | $0.1047$ |
| 4 | $+0.01624$ | $-0.03225$ | $0.0361$ |
| 5 | $-0.01063$ | $-0.00220$ | $0.0109$ |
| 6 | $-0.00494$ | $-0.02382$ | $0.0243$ |

By Parseval's identity the area has the closed form

$$A(\Omega(R)) = \frac{1}{2}\int_0^{2\pi} r_{\text{emp}}(\varphi;\, R)^2 \, d\varphi = \pi R^2 \left(1 + \frac{1}{2}\sum_{k=1}^{6}\left(\alpha_k^2 + \beta_k^2\right)\right) = 1.009040\,\pi R^2.$$

The benchmark fixes $R = 10.70\text{ cm}$: a sheet of $23.4 \times 21.2\text{ cm}$ with $A(\Omega) = 362.9326\text{ cm}^2$.

**Boundary discretization.** The verifier tests containment against the polygon $\Omega_{320}$ whose 320 vertices lie on the contour at equal steps of $\varphi$. Its area is $362.9036\text{ cm}^2$. On concave arcs its chords run outside $\Omega$ by a sagitta of at most $0.0026\text{ mm}$, which the $0.20\text{ mm}$ boundary clearance covers. Waste is always measured against the Parseval area.

### 2.2 Lamé superellipse $\Omega_{\text{sq}}(a, b, p)$ (ablation only)

$$\left|\frac{x}{a}\right|^p + \left|\frac{y}{b}\right|^p \le 1, \qquad A_{\text{sq}}(a, b, p) = 4 a b \cdot \frac{\Gamma\!\left(1 + \frac{1}{p}\right)^2}{\Gamma\!\left(1 + \frac{2}{p}\right)}, \qquad p = 3.4.$$

### 2.3 Ellipse $\Omega_{\text{ell}}(a, b)$ (ablation only)

The case $p = 2$, with $A_{\text{ell}}(a, b) = \pi a b$.

---

## 3. Optimization Problem

The $k$-th copy of cutter $i$ is a rigid motion without reflection:

$$P_{i,k} = R(\theta_{i,k})\, P_i + \mathbf{t}_{i,k}, \qquad \mathbf{t}_{i,k} \in \mathbb{R}^2,\; \theta_{i,k} \in [-2\pi, 2\pi].$$

Minimize the relative waste over the counts $n_i$ and the poses:

$$\rho = 1 - \frac{\sum_{i=1}^{10} n_i A_i}{A(\Omega)}$$

subject to

1. **Quotas:** $2 \le n_i \le 6$ for every cutter.
2. **Pairwise clearance:** $\operatorname{dist}(P_{i,k}, P_{j,l}) \ge d_{\min} = 0.10\text{ mm}$ for all distinct copies.
3. **Containment:** $P_{i,k} \subset \Omega_{320}$ and $\operatorname{dist}(P_{i,k}, \partial\Omega_{320}) \ge m = 0.20\text{ mm}$, which implies $P_{i,k} \subset \Omega$.

Ties in $\rho$ are broken by earliest submission timestamp, then the larger smallest pairwise distance. The objective depends only on the counts; the poses decide feasibility.

### The Six Immutable Rules

1. **Objective.** Minimize dough waste ρ = 1 − Σ nᵢAᵢ / A(Ω), measured against the exact Parseval area A(Ω) = 362.9326 cm². Ties are broken by earliest submission timestamp, then larger pairwise clearance d_min.
2. **Fixed dough.** Ω is the `IMG_0777` K = 6 polar Fourier contour at R = 10.70 cm. Containment is tested against its 320-gon Ω₃₂₀.
3. **Balanced quotas.** Each of the ten calibrated v2.0 cutters appears at least 2 and at most 6 times.
4. **Rigid motions only.** Each copy is a translation and rotation (θ ∈ [−2π, 2π]) of its cutter. No reflection, no scaling.
5. **Clearances.** Every pair of cookies keeps a polygon distance of at least 0.10 mm. Every cookie lies inside Ω₃₂₀ with at least 0.20 mm to all 320 boundary segments. Both are checked in float64.
6. **Exact disjointness.** With vertices rounded to 10⁻⁶ cm, every pair of cookies must be separated by strict lines in exact rational arithmetic.

---

## 4. Experiments on the Fixed Sheet (v2.0)

E00 to E08 are runs of the repository's reference solver (`results/autoresearch_log.json`). E09 to E11 are the verified arena entries.

| Exp | Method | Cookies $N$ | Area (cm²) | $\rho$ (%) | $d_{\min}$ (mm) | Decision |
|---:|---|---:|---:|---:|---:|---|
| 00 | Axis-aligned grid baseline (0°), 3 mm gap | 21 | $150.65$ | $58.49$ | $3.06$ | `keep` |
| 01 | Interlocked packing with a 1.5 mm bridge | 28 | $221.00$ | $39.11$ | $1.50$ | `keep` |
| 02 | Contact ($d_{\min} = 0.10\text{ mm}$), 30 angles | 30 | $237.09$ | $34.68$ | $0.11$ | `keep` |
| 03† | Contact reward, 60 angles | 30 | $239.43$ | $34.03$ | $0.11$ | `keep` |
| 04† | Portfolio of insertion orders (entry Gemini 4 Neon) | 35 | $255.80$ | $29.52$ | $0.11$ | `keep` |
| 05–08† | Compaction and void-targeted search | 35 | $255.80$ | $29.52$ | $0.11$ | `discard` |
| 09 | Gemini 4 Carbon | 37 | $274.83$ | $24.27$ | $0.10$ | `keep` |
| 10 | Codex GPT-6.2 Astra | 37 | $280.71$ | $22.65$ | $0.10$ | `keep` |
| 11 | Claude Fable 5.2 | **37** | **$281.38$** | **$22.47$** | $0.11$ | `keep` |

† The archived reference-solver layouts of E03 to E08 have a whole-polygon boundary clearance of $0.1957\text{ mm}$, below the $0.20\text{ mm}$ rule, because the solver tests the margin at vertices only. The submitted Neon layout is the E04 layout with one Rooster moved by $0.02\text{ mm}$. It verifies with $0.2145\text{ mm}$.

### Seed lineage

"Near v1.0" counts placements within $0.5\text{ cm}$ of a same-cutter placement in the repository's v1.0 `full_sheet` layout (the best v1.0 layout, by Claude Fable 5.2).

| Entry | Seed source | Near v1.0 | Compute as reported |
|---|---|---:|---|
| Claude Fable 5.2 | v1 seeds, repaired for the v2.0 polygons | 18/37 | Apple M2 Ultra, 6 workers, 353 s |
| Codex GPT-6.2 Astra | Astra layouts, adapted to the v2.0 polygons | 23/37 | Apple M2 Ultra, 6 workers, time not reported |
| Gemini 4 Carbon | warm start from the repository's v1.0 `full_sheet` layout | 25/37 | Apple M2 Ultra, 6 workers, time not reported |
| Gemini 4 Neon | empty sheet, repository reference solver | 0/35 | Apple M2 Ultra, one Python process, 115 s for the whole reference suite |
| Axis-aligned grid baseline | empty sheet, deterministic row stamping | 0/21 | deterministic Python reference |

The three best layouts start from earlier layouts. They are not independent discoveries.

### Findings

1. **Cost of a clearance.** A required distance $d$ between cuts acts like inflating every cookie by $d/2$. The Steiner formula gives the inflated area of a convex body exactly as $A + L\,d/2 + \pi d^2/4$. For non-convex cutters $L\,d/2$ is a first-order estimate. For E01 ($d = 1.5\text{ mm}$, total perimeter $402.8\text{ cm}$) it is $30.2\text{ cm}^2$, or $8.3\%$ of the sheet. The measured step from E01 to E02 is $16.1\text{ cm}^2$ ($4.43$ percentage points), and E02 is still above $30\%$. E01 and E02 also differ in boundary margin, angle count and contact scoring, so the step is not a controlled measurement.
2. **Piece count does not fix waste.** The three best entries all place 37 cookies, but their waste differs by $1.80$ percentage points ($6.54\text{ cm}^2$), because they repeat different cutters.
3. **No dough-shape effect at equal budget.** With one reference-solver configuration on three domains of equal area and equal bounding-box aspect ratio (`paper/ablation_matched.py`, solver margin $0.25\text{ mm}$, all layouts valid):

   | Domain | Size (cm) | $N$ | Area (cm²) | $\rho$ (%) | Portfolio members (%) |
   |---|---:|---:|---:|---:|---:|
   | Empirical contour | $23.4 \times 21.2$ | 33 | $251.13$ | $30.80$ | $30.80$–$33.37$ |
   | Ellipse | $22.6 \times 20.4$ | 32 | $250.27$ | $31.04$ | $31.39$–$33.27$ |
   | Superellipse ($p = 3.4$) | $21.1 \times 19.0$ | 32 | $251.38$ | $30.74$ | $30.74$–$34.78$ |

   The domains differ by $0.30$ percentage points, less than one cookie and less than the spread between portfolio members. Each cell is a single deterministic run.

---

## 5. Verification

1. **Float64 rule checks.** `verify_submission.py` computes quotas, poses, the pairwise clearance for all pairs and the boundary clearance against all 320 segments in IEEE-754 `float64`. This is a numerical check, not a proof.
2. **Exact disjointness.** Vertices are rounded to $10^{-6}\text{ cm}$, the cutters are triangulated by ear clipping, and every cookie pair gets strict separating lines in exact rational arithmetic. For the best layout: 583 bounding-box lines and 52,795 triangle-pair lines for 666 pairs, stored in `results/primal_certificate_lines.json.gz`. `python3 src/gingerbread_bench/export_lean_cert.py --verify-cert` re-checks the stored lines with integer arithmetic and searches nothing. The certificate proves that the rounded polygons are pairwise disjoint. It does not prove the clearances or the containment.
3. **Lean 4.** `lean/GingerbreadBench.lean` states the model and contains a proof of `separates_implies_disjoint`, the soundness lemma for one separating line. The project is not built in CI, and no complete ten-cutter witness is formalized.
