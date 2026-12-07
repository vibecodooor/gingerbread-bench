# Gingerbread Bench

An Applied Mathematics benchmark for **2D irregular non-convex complete-set nesting** inside **empirical hand-rolled dough domains**, with a Lean 4 formal specification, exact-rational SAT primal certificates, interactive animated visualization, and a LaTeX preprint.

## Benchmark Summary (`v0.4.0` · Fixed $A_{\text{Teig}} = 362{,}9\text{ cm}^2$)

Given 10 calibrated non-convex cookie cutters ($\kappa = 33\sqrt{3} \approx 57{,}16\text{ px/cm}$, areas $5{,}3\text{–}10{,}4\text{ cm}^2$) and the empirical hand-rolled dough domain extracted from `IMG_0777.jpg` ($23{,}4 \times 21{,}2\text{ cm}$, $K=6$ polar Fourier contour, $0{,}94\,\%$ RMS radial error, exact Parseval area $362{,}93\text{ cm}^2$):

- **Balanced completeness:** $2 \le n_i \le 6$ for all 10 shapes.
- **Rigid $SE(2)$ cutting:** continuous translations and rotations without reflection.
- **Edge-to-edge contact, zero overlap:** pairwise exact distance $d_{\min} \ge 0{,}10\text{ mm}$ and audit-hardened whole-polygon edge-to-boundary margin $m \ge 0{,}20\text{ mm}$.

| Track | Dough Domain $\Omega$ | Cookies $N$ | Cookie Area | Waste $\rho$ | Utilization $\eta$ | Verified $d_{\min}$ |
|---|---|---:|---:|---:|---:|---:|
| Baseline (Naive Grid, $0^\circ$) | Empirical Hand-Rolled (`IMG_0777`) | 20 | $149{,}3\text{ cm}^2$ | $58{,}86\,\%$ | $41{,}14\,\%$ | $3{,}02\text{ mm}$ |
| Bridge Reference ($1{,}5\text{ mm}$) | Empirical Hand-Rolled (`IMG_0777`) | 26 | $210{,}0\text{ cm}^2$ | $42{,}13\,\%$ | $57{,}87\,\%$ | $1{,}51\text{ mm}$ |
| FFT + Jigsaw Contact (Exp 04) | Empirical Hand-Rolled (`IMG_0777`) | 31 | $254{,}2\text{ cm}^2$ | $29{,}96\,\%$ | $70{,}04\,\%$ | $0{,}10\text{ mm}$ |
| **Auto-Research Optimum (Exp 09, Codex Astra)** | **Empirical Hand-Rolled (`IMG_0777`)** | **33** | **$270{,}8\text{ cm}^2$** | **$25{,}40\,\%$** | **$74{,}60\,\%$** | **$0{,}11\text{ mm}$** |
| Same-Area Ablation | Rounded Rectangle ($p = 3{,}4$) | 34 | $250{,}1\text{ cm}^2$ | $31{,}09\,\%$ | $68{,}91\,\%$ | $0{,}13\text{ mm}$ |
| Same-Area Ablation | Pure Ellipse ($p = 2{,}0$) | 33 | $249{,}7\text{ cm}^2$ | $31{,}19\,\%$ | $68{,}81\,\%$ | $0{,}10\text{ mm}$ |

Cookie mix in the **33-cookie 25.40% optimum**: Lebkuchenmann $2\times$, Sternschnuppe $2\times$, Tannenbaum $2\times$, Schwein $4\times$, Glocke $3\times$, Stern $2\times$, Hahn $6\times$, Zuckerstange $2\times$, Engel $6\times$, Schaf $4\times$.

## Repository Contents

- `paper/gingerbread_bench.tex` & `paper/gingerbread_bench.pdf` — Publication-grade LaTeX paper with native vector TikZ figures (`paper/Makefile`).
- `lean/GingerbreadBench.lean` & `lean/Witness.lean` — English Lean 4 formalization (`separates_implies_disjoint` proved without `sorry`) + exact rational 33-cookie witness.
- `src/gingerbread_bench/export_lean_cert.py` — Ear-clipping triangulation + exact-rational $\mathbb{Q}$ Separating-Axis certificate verifier (`457` AABB + `46,068` triangle-pair hyperplanes verified).
- `src/gingerbread_bench/` — Core benchmark (`shapes.py`, `dough.py`, `optimizer.py`, `run_benchmark.py`, `build_viz.py`, `export_paper_figures.py`).
- `viz/gingerbread_bench.html` — Interactive & animated HTML visualization (Auto-Research replay E0→E9 + step-by-step stamping animation).
- `tests/test_geometry.py` — Audit-hardened verification suite (exact whole-polygon edge-to-boundary checks, exact rational SAT certificate validation).

## Reproduce & Verify

```bash
python3 tests/test_geometry.py
python3 src/gingerbread_bench/export_lean_cert.py
python3 src/gingerbread_bench/build_viz.py
cd paper && make pdf
```
