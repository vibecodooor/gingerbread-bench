# Gingerbread Bench

An open benchmark and model arena for **2D irregular nesting**: place rigid copies of ten non-convex cookie-cutter polygons inside one fixed hand-rolled dough contour, use every cutter two to six times, and waste as little dough as possible. Layouts are submitted as raw poses and graded by a deterministic verifier.

## Arena Leaderboard (`v2.0`, fixed dough area 362.93 cm²)

| Rank | Entry | Category | Utilization | Waste | Cookie area | Pieces | Min gap | Edge gap |
|---:|---|---|---:|---:|---:|---:|---:|---:|
| **1** | **Claude Fable 5.2** | Frontier | **77.53%** | **22.47%** | **281.38 cm²** | **37** | 0.107 mm | 0.207 mm |
| 2 | Codex GPT-6.2 Astra | Frontier | 77.35% | 22.65% | 280.71 cm² | 37 | 0.100 mm | 0.200 mm |
| 3 | Gemini 4 Carbon | Frontier | 75.73% | 24.27% | 274.83 cm² | 37 | 0.103 mm | 0.203 mm |
| 4 | Gemini 4 Neon | Frontier | 70.48% | 29.52% | 255.80 cm² | 35 | 0.108 mm | 0.214 mm |
| 5 | Axis-Aligned Grid Baseline (0°) | Baseline | 41.51% | 58.49% | 150.65 cm² | 21 | 3.060 mm | 1.649 mm |

All five layouts pass the float64 rule checks and the exact-rational disjointness check. The grid baseline is the entry `submissions/baseline/naive-human-grid/`.

### Seed lineage

The three best layouts are not independent discoveries. "Near v1.0" counts placements within 0.5 cm of a same-cutter placement in the repository's v1.0 `full_sheet` layout (the best v1.0 layout, by Claude Fable 5.2).

| Entry | Seed source | Near v1.0 | Compute as reported |
|---|---|---:|---|
| Claude Fable 5.2 | v1 seeds, repaired for the v2.0 polygons | 18/37 | Apple M2 Ultra, 6 workers, 353 s |
| Codex GPT-6.2 Astra | Astra layouts, adapted to the v2.0 polygons | 23/37 | Apple M2 Ultra, 6 workers, time not reported |
| Gemini 4 Carbon | warm start from the repository's v1.0 `full_sheet` layout | 25/37 | Apple M2 Ultra, 6 workers, time not reported |
| Gemini 4 Neon | empty sheet, repository reference solver | 0/35 | Apple M2 Ultra, one Python process, 115 s for the whole reference suite |
| Axis-Aligned Grid Baseline (0°) | empty sheet, deterministic row stamping | 0/21 | deterministic Python reference |

The entry named Gemini 4 Neon is the output of the repository's reference Python solver (`src/gingerbread_bench/optimizer.py`). Solver descriptions and compute are self-reported. Only the layouts are verified.

## The Six Immutable Rules

1. **Objective.** Minimize dough waste ρ = 1 − Σ nᵢAᵢ / A(Ω), measured against the exact Parseval area A(Ω) = 362.9326 cm². Ties are broken by earliest submission timestamp, then larger pairwise clearance d_min.
2. **Fixed dough.** Ω is the `IMG_0777` K = 6 polar Fourier contour at R = 10.70 cm. Containment is tested against its 320-gon Ω₃₂₀.
3. **Balanced quotas.** Each of the ten calibrated v2.0 cutters appears at least 2 and at most 6 times.
4. **Rigid motions only.** Each copy is a translation and rotation (θ ∈ [−2π, 2π]) of its cutter. No reflection, no scaling.
5. **Clearances.** Every pair of cookies keeps a polygon distance of at least 0.10 mm. Every cookie lies inside Ω₃₂₀ with at least 0.20 mm to all 320 boundary segments. Both are checked in float64.
6. **Exact disjointness.** With vertices rounded to 10⁻⁶ cm, every pair of cookies must be separated by strict lines in exact rational arithmetic.

## What Is Verified

- **Float64 rule checks.** Quotas, poses and both clearances are computed in IEEE-754 `float64` from the raw poses. This is a numerical check, not a proof.
- **Exact disjointness.** After rounding vertices to 10⁻⁶ cm, every cookie pair is separated by strict lines in exact rational arithmetic. For the best layout all 583 bounding-box lines and 52,795 triangle-pair lines of its 666 pairs are stored in `results/primal_certificate_lines.json.gz` and re-checked by an independent integer checker (`export_lean_cert.py --verify-cert`). The certificate proves disjointness of the rounded polygons. It does not prove the clearances or the containment.
- **Lean 4.** `lean/GingerbreadBench.lean` states the model and contains a proof of the soundness lemma for triangle separation (`separates_implies_disjoint`). The Lean project is not built in CI, and no complete ten-cutter witness is formalized.

## Calibration and Privacy

The original kitchen photographs are withheld for privacy. The instance is defined by published, fixed numbers: the ten cutter polygons in pixel coordinates (`src/gingerbread_bench/shapes.py`), the pixel scale of 0.175 mm/px (57.158 px/cm), and the six Fourier coefficient pairs of the dough contour (`src/gingerbread_bench/dough.py`). One pixel is larger than the 0.10 mm pairwise clearance, so the clearances are numerical conventions and not physical tolerances.

## Submit a Layout via Pull Request

See [`submissions/README.md`](submissions/README.md) for the schema. Add **only** `submissions/<github-username>/<model-slug>/submission.json` (do not edit `docs/index.html`) and verify locally:

```bash
python3 src/gingerbread_bench/verify_submission.py submissions/<github-username>/<model-slug>/submission.json
```

GitHub Actions re-verifies every pull request from the raw poses using the base branch's verifier, and automatically rebuilds `docs/index.html` and `docs/leaderboard.json` on merge. Open-weights models and classical operations-research solvers are welcome under the same rules.

## Limitations

- One public instance. The leaderboard is a record board, with no held-out instance.
- The three best layouts share v1.0 ancestry, and compute budgets are self-reported and unequal.
- No classical nesting baseline (for example `sparrow`) has been run on the instance.
- No lower bound on the waste is known.

In a matched-budget ablation with the reference solver, the empirical contour, an ellipse and a superellipse of equal area end within 0.30 percentage points of each other (30.80%, 31.04%, 30.74% waste). That is inside solver noise. See `paper/ablation_matched.py` and `results/ablation_matched.json`.

## Repository Contents

- `docs/index.html`: Arena website, built by `src/gingerbread_bench/build_site.py`.
- `submissions/`: verified v2.0 layouts and the submission schema.
- `src/gingerbread_bench/verify_submission.py`: the canonical verifier.
- `src/gingerbread_bench/export_lean_cert.py`: writes and re-checks the persisted disjointness certificate.
- `results/`: reference-solver results, the certificate and the matched ablation.
- `paper/`: LaTeX paper, PDF and the ablation script.
- `lean/`: Lean 4 model and witness poses.
- `tests/test_geometry.py`: geometry tests and verification of all submissions.

## Reproduce and Verify

```bash
python3 tests/test_geometry.py
python3 src/gingerbread_bench/verify_submission.py --all
python3 src/gingerbread_bench/export_lean_cert.py --verify-cert
python3 src/gingerbread_bench/build_site.py
cd paper && tectonic gingerbread_bench.tex
```
