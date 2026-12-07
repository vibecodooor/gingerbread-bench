# Gingerbread Bench — Mathematical Model & Auto-Research Methodology

## 1. Empirical Geometry of the 10 Cutters

All 10 cutting-edge silhouettes were traced from overhead kitchen photography (`1152 × 1536 px`) and calibrated to physical scale $\kappa = 33\sqrt{3} \approx 57{,}158\text{ px/cm}$ (cross-verified against a standard dinner fork and Austrian $3{,}4\text{–}4{,}8\text{ cm}$ Christmas cookie cutters). Each cutter $i \in \{1,\dots,10\}$ is represented as a simple non-convex polygon $P_i \subset \mathbb{R}^2$ centered at its area centroid, with exact Shoelace area $A_i$ and convexity ratio (solidity) $\sigma_i = A_i / A(\operatorname{conv}(P_i))$:

| # | Figure | Bounding Box ($\text{cm}$) | Area $A_i$ ($\text{cm}^2$) | Solidity $\sigma_i$ |
|---:|---|---:|---:|---:|
| 1 | Lebkuchenmann | $3{,}76 \times 3{,}33$ | $6{,}98$ | $0{,}69$ |
| 2 | Sternschnuppe | $4{,}72 \times 3{,}45$ | $6{,}06$ | $0{,}61$ |
| 3 | Tannenbaum | $4{,}37 \times 3{,}15$ | $6{,}57$ | $0{,}68$ |
| 4 | Schwein | $4{,}16 \times 2{,}66$ | $7{,}45$ | $0{,}87$ |
| 5 | Glocke | $3{,}15 \times 3{,}53$ | $6{,}14$ | $0{,}77$ |
| 6 | Stern (6-zackig) | $3{,}57 \times 3{,}46$ | $6{,}51$ | $0{,}72$ |
| 7 | Hahn | $4{,}06 \times 4{,}65$ | $10{,}20$ | $0{,}80$ |
| 8 | Zuckerstange | $2{,}45 \times 4{,}06$ | $5{,}29$ | $0{,}62$ |
| 9 | Engel | $3{,}99 \times 4{,}44$ | $10{,}36$ | $0{,}74$ |
| 10 | Schaf | $4{,}65 \times 3{,}15$ | $9{,}09$ | $0{,}76$ |

Total 10-set area: $\sum_{i=1}^{10} A_i = 74{,}65\text{ cm}^2$. Low solidity ($\sigma_i \in [0{,}61, 0{,}87]$) creates deep concave pockets that reward non-convex interlocking.

---

## 2. Rheological Dough Domain Models

Hand-rolled gingerbread dough rolled with alternating passes of a rolling pin (*Nudelholz*) is neither a sharp rectangle nor a pure conic ellipse. We benchmark three nested domain families $\Omega$:

### 2.1 Empirical Hand-Rolled Dough $\Omega_{\text{emp}}(R)$ (Primary Track)
Segmented directly from empirical rolled gingerbread dough (`IMG_0777.jpg`) and parameterized by $K = 6$ polar Fourier descriptors (mean radial RMS error $0{,}94\,\%$):

$$r_{\text{emp}}(\varphi;\, R) = R \left(1 + \sum_{k=1}^{6}\Big(\alpha_k \cos(k\varphi) + \beta_k \sin(k\varphi)\Big)\right)$$

with empirically measured coefficients:

| Mode $k$ | $\alpha_k$ | $\beta_k$ | Amplitude $\sqrt{\alpha_k^2 + \beta_k^2}$ | Physical Interpretation |
|---:|---:|---:|---:|---|
| 1 | $+0{,}00651$ | $-0{,}00280$ | $0{,}0071$ | Centroid residual |
| 2 | $+0{,}06238$ | $+0{,}03421$ | $0{,}0711$ | Uniaxial rolling elongation |
| 3 | $-0{,}05043$ | $+0{,}09172$ | $0{,}1047$ | Dominant rounded-trapezoidal / 3-pass asymmetry |
| 4 | $+0{,}01624$ | $-0{,}03225$ | $0{,}0361$ | Orthogonal corner flattening (squircle mode) |
| 5 | $-0{,}01063$ | $-0{,}00220$ | $0{,}0109$ | Edge undulation |
| 6 | $-0{,}00494$ | $-0{,}02382$ | $0{,}0243$ | Fine edge undulation |

By **Parseval's identity** for orthogonal trigonometric polynomials on $[0, 2\pi)$, the exact domain area has the closed form:

$$A_{\text{emp}}(R) = \frac{1}{2}\int_0^{2\pi} r_{\text{emp}}(\varphi;\, R)^2 \, d\varphi = \pi R^2 \left(1 + \frac{1}{2}\sum_{k=1}^{6}\left(\alpha_k^2 + \beta_k^2\right)\right) \approx 1{,}00874\,\pi R^2.$$

### 2.2 Rolled Rounded Rectangle — Lamé Superellipse $\Omega_{\text{sq}}(a, b, p)$
Orthogonal two-axis rolling without odd asymmetry yields a Lamé superellipse ($p = 3{,}4$):

$$\left|\frac{x}{a}\right|^p + \left|\frac{y}{b}\right|^p \le 1, \qquad A_{\text{sq}}(a, b, p) = 4 a b \cdot \frac{\Gamma\!\left(1 + \frac{1}{p}\right)^2}{\Gamma\!\left(1 + \frac{2}{p}\right)}.$$

### 2.3 Classical Ellipse $\Omega_{\text{ell}}(a, b)$
Special case $p = 2{,}0$, $A_{\text{ell}}(a, b) = \pi a b$.

---

## 3. Formal Optimization Problem

Each placed copy $k \in \{1,\dots,n_i\}$ of figure $i$ undergoes a rigid motion in $SE(2)$ (rotation without reflection):

$$P_{i,k}(\mathbf{t}_{i,k}, \theta_{i,k}) = R(\theta_{i,k})\, P_i + \mathbf{t}_{i,k}, \qquad \mathbf{t}_{i,k} \in \mathbb{R}^2,\; \theta_{i,k} \in [0, 2\pi).$$

Minimize relative dough waste $\rho$:

$$\min_{\substack{\Omega,\; \{n_i\}_{i=1}^{10} \\ \{(\mathbf{t}_{i,k},\,\theta_{i,k})\}}} \;\rho = 1 - \frac{\sum_{i=1}^{10} n_i A_i}{A(\Omega)}$$

subject to:

1. **Complete-Set Requirement:** $n_i \ge 2$ (balanced cap $n_i \le 6$) on the primary full-sheet track; $n_i = 1$ on the compact track.
2. **Interior Containment ($m = 0{,}2\text{ mm}$):** $\forall (i,k),\; P_{i,k} \subset \Omega$ and $\operatorname{dist}(P_{i,k}, \partial\Omega) \ge m$.
3. **Edge-to-Edge Non-Overlap ($d_{\min} = 0{,}1\text{ mm}$):** Cutters may touch flush along their blades without overlapping interiors: $\forall (i,k) \neq (j,l),\; \operatorname{int}(P_{i,k}) \cap \operatorname{int}(P_{j,l}) = \emptyset$ and $\operatorname{dist}(P_{i,k}, P_{j,l}) \ge d_{\min}$.

---

## 4. Auto-Research Optimization Loop (`v0.3`, $A_{\text{Teig}} = 362{,}9\text{ cm}^2$)

Following an iterative hypothesis–experiment–verify–keep/discard loop (`results/autoresearch_log.json`) on the real 1:1 `IMG_0777.jpg` dough sheet ($23{,}4 \times 21{,}2\text{ cm}$, balanced $2 \le n_i \le 6$):

| Exp | Method / Hypothesis | Cookies $N$ | $\rho$ (%) | $\Delta\rho$ | $d_{\min}$ ($\text{mm}$) | Decision |
|---:|---|---:|---:|---:|---:|---|
| 00 | Naive unrotated row-grid baseline ($0^\circ$, $3\text{ mm}$ hand gap) | 20 | $58{,}86$ | — | $3{,}02$ | `keep` |
| 01 | Interlocked packing with $1{,}5\text{ mm}$ dough-bridge constraint | 26 | $42{,}13$ | $-16{,}74$ | $1{,}51$ | `keep` |
| 02 | **Edge-to-edge contact ($d_{\min} \to 0$)**, zero-pad FFT + micro-nudge | 30 | $32{,}23$ | $-9{,}90$ | $0{,}10$ | `keep` |
| 03 | Contact-halo interlocking at 60 angles ($6^\circ$ resolution) | 30 | $32{,}01$ | $-0{,}22$ | $0{,}11$ | `keep` |
| 04 | Jigsaw Best-Fit & Wall-Radius Portfolio (`wall_rad`) | 31 | $29{,}96$ | $-2{,}05$ | $0{,}10$ | `keep` |
| 05 | Multi-direction $SE(2)$ contact compaction + pocket refill | 31 | $29{,}96$ | $+0{,}00$ | $0{,}10$ | `discard` |
| 06–08 | Max-Void Targeted Ruin-and-Recreate LNS #1–3 (convergence check) | 31 | $29{,}96$ | $+0{,}00$ | $0{,}10$ | `discard` |
| 09 | Global continuous $SE(2)$ compaction + shape substitution (`codex/gpt-6.2-astra`) | **33** | **$25{,}40$** | **$-4{,}56$** | **$0{,}11$** | **`keep`** |

### Key Applied-Mathematics Findings
1. **The Bridge-Overhead Bottleneck:** Removing the artificial $1{,}5\text{ mm}$ dough bridge between cuts (allowing flush edge-to-edge cutter contact) immediately recovered **$9{,}90$ percentage points** of dough area in a single step (`Exp 01 → Exp 02`), because the total cutter perimeter across 30 cookies exceeds $4{,}5\text{ m}$ ($450\text{ cm} \times 0{,}075\text{ cm} \approx 34\text{ cm}^2$ of dead buffer).
2. **Breaking $30\,\%$ and Reaching $25{,}40\,\%$:** Combining edge-to-edge contact, 60-angle zero-pad FFT with exact-vector micro-nudging, and global continuous $SE(2)$ compaction + larger-shape substitution (`Codex Astra`) reached **$\rho = 25{,}40\,\%$ waste ($74{,}60\,\%$ utilization, 33 cookies, $270{,}75\text{ cm}^2$)** — reducing leftover dough by **$56{,}8\,\%$** compared to naive cutting ($92{,}2\text{ cm}^2$ vs. $213{,}6\text{ cm}^2$, $+13$ cookies from the exact same dough sheet).
3. **Exact-Rational Primal Certificate & Audit Hardening:** Verified by **457 AABB + 46,068 triangle-pair separating hyperplanes over $\mathbb{Q}$** (`results/primal_certificate.json`) and whole-polygon edge-to-boundary clearance ($0{,}213\text{ mm} \ge 0{,}20\text{ mm}$).
