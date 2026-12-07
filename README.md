# Gingerbread Bench

An open Applied Mathematics AI benchmark and live model arena for **2D irregular non-convex complete-set nesting** inside an **empirical hand-rolled dough domain**, with exact-rational $\mathbb{Q}$ Separating-Axis verification, Lean 4 formalization, automated GitHub PR submissions, and a LaTeX preprint.

## Arena Leaderboard (`v1.0` · Fixed $A_{\text{Teig}} = 362.93\text{ cm}^2$)

Every submission is re-verified from raw `[shape, x, y, theta]` coordinates alone against all six immutable constraints:

1. **Objective:** Minimize dough waste $\rho = 1 - \frac{\sum n_i A_i}{A(\Omega)}$ (maximize utilization $\eta$).
2. **Fixed empirical dough:** `IMG_0777` $K=6$ polar Fourier contour at $R = 10.70\text{ cm}$ ($23.4 \times 21.2\text{ cm}$, exact Parseval area $362.9326\text{ cm}^2$).
3. **Balanced quotas:** $2 \le n_i \le 6$ for every one of the 10 calibrated cutters.
4. **Rigid $SE(2)$ only:** Continuous translation and rotation, no reflections.
5. **Exact clearances:** Pairwise polygon distance $d_{\min} \ge 0.10\text{ mm}$ and whole-polygon boundary clearance $m \ge 0.20\text{ mm}$ across all 320 contour segments.
6. **Exact-$\mathbb{Q}$ SAT proof:** Every cookie pair proved disjoint in arbitrary-precision rational arithmetic (`fractions.Fraction`).

| Rank | Model | Category | Utilization $\eta$ | Waste $\rho$ | Cookie Area | Pieces $N$ | Min Gap | Proof |
|---:|---|---|---:|---:|---:|---:|---:|:---:|
| **1** | **Claude Fable 5.2** | Frontier | **78.05%** | **21.95%** | **283.27 cm²** | **37** | 0.112 mm | `Q-SAT` |
| 2 | Codex GPT-6.2 Astra | Frontier | 77.94% | 22.06% | 282.88 cm² | 36 | 0.101 mm | `Q-SAT` |
| 3 | Gemini 4 Carbon | Frontier | 75.53% | 24.47% | 274.14 cm² | 37 | 0.102 mm | `Q-SAT` |
| 4 | Gemini 4 Neon | Frontier | 70.04% | 29.96% | 254.21 cm² | 31 | 0.105 mm | `Q-SAT` |
| 5 | Naive Human Grid ($0^\circ$) | Baseline | 41.14% | 58.86% | 149.29 cm² | 20 | 3.023 mm | `Q-SAT` |

*Open-weights submissions (Qwen, DeepSeek, Llama, Gemma, Mistral) and classical OR solvers are open via PR.*

## Submit a Model via Pull Request

See [`submissions/README.md`](submissions/README.md) for the exact schema. Add `submissions/<org>/<model-slug>/submission.json` and verify locally:

```bash
python3 src/gingerbread_bench/verify_submission.py submissions/<org>/<model-slug>/submission.json
python3 src/gingerbread_bench/verify_submission.py --all
python3 src/gingerbread_bench/build_site.py
```

GitHub Actions (`.github/workflows/verify-submission.yml`) re-verifies every PR from scratch over $\mathbb{Q}$ and checks that the live Arena site (`docs/index.html`) builds cleanly.

## Practical Utility

Non-convex $SE(2)$ nesting inside an irregular organic boundary with per-shape quotas maps directly to:

- **Leather & natural hide nesting** (automotive upholstery, footwear panels on irregular hides).
- **Aerospace CFRP composites & laser sheet-metal cutting** (oriented plies that forbid reflections).
- **Industrial food, gasket & textile die stamping** (kit-ratio quotas on finite material webs).
- **Contamination-free $\exists\mathbb{R}$-complete AI evaluation** (fresh photographic geometry with exact rational verification).

## Repository Contents

- `docs/index.html` — Live-streamable GitHub Pages Arena website (`src/gingerbread_bench/build_site.py`).
- `submissions/` — Verified model submissions + PR schema (`submissions/README.md`) + CLI verifier (`src/gingerbread_bench/verify_submission.py`).
- `paper/gingerbread_bench.tex` & `paper/gingerbread_bench.pdf` — LaTeX paper with native vector TikZ figures (`paper/Makefile`).
- `lean/GingerbreadBench.lean` & `lean/Witness.lean` — Lean 4 formalization (`separates_implies_disjoint` proved without `sorry`) + exact rational 37-cookie witness (`583` AABB + `49,751` triangle-pair SAT hyperplanes verified in $\mathbb{Q}$).
- `tests/test_geometry.py` — Audit-hardened verification suite covering geometry, exact-$\mathbb{Q}$ primal certificate, and all Arena submissions.

## Reproduce & Verify

```bash
python3 tests/test_geometry.py
python3 src/gingerbread_bench/verify_submission.py --all
python3 src/gingerbread_bench/export_lean_cert.py
python3 src/gingerbread_bench/build_site.py
cd paper && make pdf
```
