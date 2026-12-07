# Gingerbread Bench

An Applied Mathematics benchmark for **2D irregular non-convex complete-set nesting** inside **empirical hand-rolled dough domains**.

## Problem Summary

Given 10 real-world non-convex stainless-steel cookie cutters (calibrated to $57{,}16\text{ px/cm}$, areas $5{,}3\text{–}10{,}4\text{ cm}^2$, total 10-set area $74{,}65\text{ cm}^2$) and a realistic hand-rolled dough domain $\Omega$ extracted directly from kitchen photography via polar Fourier descriptors ($K = 6$, $0{,}94\,\%$ mean radial error):

- **Constraint 1 (Completeness):** Every figure $i \in \{1,\dots,10\}$ must be stamped at least once ($n_i \ge 1$).
- **Constraint 2 (Rigid $SE(2)$ cutting):** Continuous translations and rotations $\theta \in [0, 2\pi)$ without reflection (cutters stamp blade-side down).
- **Constraint 3 (Physical separation):** Exact pairwise polygon distance $\operatorname{dist}(P_{i,k}, P_{j,l}) \ge d_{\min} = 1{,}5\text{ mm}$ and exact Euclidean rim margin $\ge m = 1{,}5\text{ mm}$.
- **Objective:** Minimize relative dough waste $\rho = 1 - \frac{\sum_{i=1}^{10} n_i A_i}{A(\Omega)}$.

## Reference Benchmark Results (`v0.1.0`)

| Track | Dough Domain $\Omega$ | Pieces $N$ | Size ($B \times H$) | Dough Area | Waste $\rho$ | Utilization $\eta$ | Verified $d_{\min}$ |
|---|---|---:|---:|---:|---:|---:|---:|
| Baseline (Naive $2\times 5$) | Empirical Hand-Rolled (`IMG_0777`) | 10 | $22{,}8 \times 20{,}8\text{ cm}$ | $347{,}4\text{ cm}^2$ | $78{,}51\,\%$ | $21{,}49\,\%$ | $3{,}50\text{ mm}$ |
| **Compact Complete Set ($n_i=1$)** | **Empirical Hand-Rolled (`IMG_0777`)** | **10** | **$13{,}8 \times 12{,}5\text{ cm}$** | **$126{,}7\text{ cm}^2$** | **$41{,}06\,\%$** | **$58{,}94\,\%$** | **$1{,}50\text{ mm}$** |
| Ablation ($n_i=1$) | Pure Ellipse ($p = 2{,}0$) | 10 | $13{,}2 \times 12{,}4\text{ cm}$ | $128{,}9\text{ cm}^2$ | $42{,}10\,\%$ | $57{,}90\,\%$ | $1{,}51\text{ mm}$ |
| Ablation ($n_i=1$) | Rounded Rectangle ($p = 3{,}4$) | 10 | $12{,}2 \times 12{,}0\text{ cm}$ | $132{,}1\text{ cm}^2$ | $43{,}48\,\%$ | $56{,}52\,\%$ | $1{,}51\text{ mm}$ |
| **Full Kitchen Sheet ($n_i \ge 1$)** | **Empirical Hand-Rolled (`IMG_0777`)** | **26** | **$24{,}2 \times 22{,}0\text{ cm}$** | **$390{,}5\text{ cm}^2$** | **$40{,}43\,\%$** | **$59{,}57\,\%$** | **$1{,}73\text{ mm}$** |

## Repository Layout

- `src/gingerbread_bench/shapes.py` — Calibrated 10-figure polygon dataset, solidity metrics, exact segment-segment collision distance.
- `src/gingerbread_bench/dough.py` — Polar Fourier empirical dough (Parseval exact area), Lamé superellipse (Gamma exact area), pure ellipse, and minimum-area enclosing domain fitter.
- `src/gingerbread_bench/optimizer.py` — Auto-Research engine (FFT raster NFP, contact-halo interlocking, Ruin-and-Recreate LNS, continuous $SE(2)$ compaction, full-sheet packing).
- `src/gingerbread_bench/run_benchmark.py` — Reproducible CLI runner with strict mathematical verification.
- `src/gingerbread_bench/build_viz.py` — Generates `viz/gingerbread_bench.html` (interactive & animated visualization).
- `tests/test_geometry.py` — Automated verification of scale calibration, Parseval/Gamma area identities, collision primitives, and all saved benchmark solutions.
- `METHODOLOGY.md` — Formal Applied Mathematics formulation and Auto-Research protocol.

## Reproduce

```bash
python3 src/gingerbread_bench/run_benchmark.py
python3 tests/test_geometry.py
python3 src/gingerbread_bench/build_viz.py
```
