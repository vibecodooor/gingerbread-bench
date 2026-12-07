# Gingerbread Bench

An Applied Mathematics benchmark for **2D irregular non-convex complete-set nesting** inside **empirical hand-rolled dough domains**.

## Problem Summary

Given 10 real-world non-convex stainless-steel cookie cutters (calibrated to $\kappa = 33\sqrt{3} \approx 57{,}16\text{ px/cm}$, areas $5{,}3\text{–}10{,}4\text{ cm}^2$, total 10-set area $74{,}65\text{ cm}^2$) and a realistic 1:1 kitchen dough sheet extracted directly from photography (`IMG_0777.jpg`, $23{,}4 \times 21{,}2\text{ cm}$, $A_{\text{Teig}} = 362{,}9\text{ cm}^2$) via polar Fourier descriptors ($K = 6$, $0{,}94\,\%$ mean radial error):

- **Constraint 1 (Balanced Completeness):** All 10 figures appear at least twice ($n_i \ge 2$, diversity cap $n_i \le 5$) on the primary full-sheet track; $n_i = 1$ on the secondary compact track.
- **Constraint 2 (Rigid $SE(2)$ cutting):** Continuous translations and rotations $\theta \in [0, 2\pi)$ without reflection.
- **Constraint 3 (Physical separation):** Exact pairwise polygon distance $\operatorname{dist}(P_{i,k}, P_{j,l}) \ge d_{\min} = 1{,}5\text{ mm}$ and exact Euclidean rim margin $\ge m = 1{,}5\text{ mm}$.
- **Objective:** Minimize relative dough waste $\rho = 1 - \frac{\sum_{i=1}^{10} n_i A_i}{A(\Omega)}$.

## Reference Benchmark Results (`v0.2.0` · Fixed $A_{\text{Teig}} = 362{,}9\text{ cm}^2$)

| Track | Dough Domain $\Omega$ | Cookies $N$ | Size ($B \times H$) | Waste $\rho$ | Utilization $\eta$ | Verified $d_{\min}$ |
|---|---|---:|---:|---:|---:|---:|
| Baseline (Naive Grid, $0^\circ$) | Empirical Hand-Rolled (`IMG_0777`) | 20 | $23{,}4 \times 21{,}2\text{ cm}$ | $58{,}86\,\%$ | $41{,}14\,\%$ | $3{,}02\text{ mm}$ |
| **Auto-Research Optimum ($n_i \ge 2$)** | **Empirical Hand-Rolled (`IMG_0777`)** | **28** | **$23{,}4 \times 21{,}2\text{ cm}$** | **$39{,}64\,\%$** | **$60{,}36\,\%$** | **$1{,}58\text{ mm}$** |
| Same-Area Ablation ($n_i \ge 2$) | Pure Ellipse ($p = 2{,}0$) | 27 | $24{,}0 \times 19{,}2\text{ cm}$ | $40{,}94\,\%$ | $59{,}06\,\%$ | $1{,}55\text{ mm}$ |
| Same-Area Ablation ($n_i \ge 2$) | Rounded Rectangle ($p = 3{,}4$) | 27 | $22{,}4 \times 17{,}9\text{ cm}$ | $41{,}17\,\%$ | $58{,}83\,\%$ | $1{,}60\text{ mm}$ |

Cookie mix in the 28-cookie optimum: Lebkuchenmann $2\times$, Sternschnuppe $2\times$, Tannenbaum $2\times$, Schwein $3\times$, Glocke $4\times$, Stern $2\times$, Hahn $5\times$, Zuckerstange $2\times$, Engel $3\times$, Schaf $3\times$.

## Reproduce

```bash
python3 src/gingerbread_bench/run_benchmark.py
python3 tests/test_geometry.py
python3 src/gingerbread_bench/build_viz.py
```
