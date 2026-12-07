# Gingerbread Bench

An Applied Mathematics benchmark for **2D irregular non-convex complete-set nesting** inside **empirical hand-rolled dough domains**.

## Problem Summary

Given 10 real-world non-convex stainless-steel cookie cutters (calibrated to $\kappa = 33\sqrt{3} \approx 57{,}16\text{ px/cm}$, areas $5{,}3\text{–}10{,}4\text{ cm}^2$, total 10-set area $74{,}65\text{ cm}^2$) and a realistic 1:1 kitchen dough sheet extracted directly from photography (`IMG_0777.jpg`, $23{,}4 \times 21{,}2\text{ cm}$, $A_{\text{Teig}} = 362{,}9\text{ cm}^2$) via polar Fourier descriptors ($K = 6$, $0{,}94\,\%$ mean radial error):

- **Constraint 1 (Balanced Completeness):** All 10 figures appear at least twice ($n_i \ge 2$, diversity cap $n_i \le 6$) on the primary full-sheet track; $n_i = 1$ on the secondary compact track.
- **Constraint 2 (Rigid $SE(2)$ cutting):** Continuous translations and rotations $\theta \in [0, 2\pi)$ without reflection.
- **Constraint 3 (Edge-to-Edge Contact, Zero Overlap):** Adjacent cutters may touch flush edge-to-edge without overlapping interiors ($\operatorname{int}(P_{i,k}) \cap \operatorname{int}(P_{j,l}) = \emptyset$, enforced with numerical safety floor $d_{\min} = 0{,}1\text{ mm}$ and exact interior rim margin $m = 0{,}2\text{ mm}$).
- **Objective:** Minimize relative dough waste $\rho = 1 - \frac{\sum_{i=1}^{10} n_i A_i}{A(\Omega)}$.

## Reference Benchmark Results (`v0.3.0` · Fixed $A_{\text{Teig}} = 362{,}9\text{ cm}^2$)

| Track | Dough Domain $\Omega$ | Cookies $N$ | Size ($B \times H$) | Waste $\rho$ | Utilization $\eta$ | Verified $d_{\min}$ |
|---|---|---:|---:|---:|---:|---:|
| Baseline (Naive Grid, $0^\circ$) | Empirical Hand-Rolled (`IMG_0777`) | 20 | $23{,}4 \times 21{,}2\text{ cm}$ | $58{,}86\,\%$ | $41{,}14\,\%$ | $3{,}02\text{ mm}$ |
| Bridge Reference ($d_{\min} = 1{,}5\text{ mm}$) | Empirical Hand-Rolled (`IMG_0777`) | 26 | $23{,}4 \times 21{,}2\text{ cm}$ | $42{,}13\,\%$ | $57{,}87\,\%$ | $1{,}51\text{ mm}$ |
| **Auto-Research Optimum (Edge-to-Edge)** | **Empirical Hand-Rolled (`IMG_0777`)** | **31** | **$23{,}4 \times 21{,}2\text{ cm}$** | **$29{,}96\,\%$** | **$70{,}04\,\%$** | **$0{,}10\text{ mm}$** |
| Same-Area Ablation (Edge-to-Edge) | Rounded Rectangle ($p = 3{,}4$) | 34 | $22{,}4 \times 17{,}9\text{ cm}$ | $31{,}09\,\%$ | $68{,}91\,\%$ | $0{,}13\text{ mm}$ |
| Same-Area Ablation (Edge-to-Edge) | Pure Ellipse ($p = 2{,}0$) | 33 | $24{,}0 \times 19{,}2\text{ cm}$ | $31{,}19\,\%$ | $68{,}81\,\%$ | $0{,}10\text{ mm}$ |

Cookie mix in the 31-cookie sub-30% optimum: Lebkuchenmann $2\times$, Sternschnuppe $2\times$, Tannenbaum $2\times$, Schwein $3\times$, Glocke $3\times$, Stern $2\times$, Hahn $6\times$, Zuckerstange $2\times$, Engel $6\times$, Schaf $3\times$.

## Reproduce

```bash
python3 src/gingerbread_bench/run_benchmark.py
python3 tests/test_geometry.py
python3 src/gingerbread_bench/build_viz.py
```
